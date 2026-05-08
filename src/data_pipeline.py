"""Data pipeline for scraping, cleaning, and feature engineering.

Scrapes current 2025-26 season team statistics and game results from
Sports Reference (with Bart Torvik as attempted primary source).
"""

import logging
import os
import random
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}

SEASON_YEAR = 2026


def _request_with_retry(url: str, max_retries: int = 3, delay: float = 3.0) -> Optional[requests.Response]:
    """Make an HTTP GET request with retries and rate limiting.

    Args:
        url: URL to fetch.
        max_retries: Number of retry attempts.
        delay: Seconds to wait between retries.

    Returns:
        Response object or None if all retries failed.
    """
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=30)
            if resp.status_code == 200:
                return resp
            logger.warning(f"Got status {resp.status_code} for {url} (attempt {attempt + 1})")
        except requests.RequestException as e:
            logger.warning(f"Request failed for {url}: {e} (attempt {attempt + 1})")
        if attempt < max_retries - 1:
            time.sleep(delay * (attempt + 1))
    return None


def _parse_sr_table(soup: BeautifulSoup, table_id: str) -> List[Dict[str, Any]]:
    """Parse a Sports Reference table using data-stat attributes.

    Sports Reference tables have data-stat attributes on each cell
    which are more reliable than column headers.

    Args:
        soup: Parsed HTML.
        table_id: The id attribute of the target table.

    Returns:
        List of dicts, one per row, keyed by data-stat values.
    """
    table = soup.find("table", {"id": table_id})
    if table is None:
        table = soup.find("table")
    if table is None:
        return []

    rows = []
    for tr in table.find_all("tr"):
        # Skip header rows
        if tr.find("th", {"data-stat": "ranker"}) and not tr.find("td"):
            continue
        cells = tr.find_all(["td", "th"])
        if not cells:
            continue

        row = {}
        for cell in cells:
            stat = cell.get("data-stat", "")
            if stat:
                text = cell.get_text(strip=True)
                # Also grab link text for school names
                link = cell.find("a")
                if link and stat == "school_name":
                    text = link.get_text(strip=True)
                row[stat] = text

        # Only include rows with actual team data
        if row.get("school_name") and row["school_name"] not in ("School", "Overall", ""):
            rows.append(row)

    return rows


def scrape_sports_reference_basic() -> Optional[pd.DataFrame]:
    """Scrape basic team stats from Sports Reference using data-stat attributes.

    Returns:
        DataFrame with basic stats or None if scraping failed.
    """
    url = f"https://www.sports-reference.com/cbb/seasons/men/{SEASON_YEAR}-school-stats.html"
    logger.info(f"Scraping basic stats from {url}")
    resp = _request_with_retry(url)
    if resp is None:
        logger.error("Failed to fetch basic stats from Sports Reference")
        return None

    soup = BeautifulSoup(resp.content, "lxml")
    rows = _parse_sr_table(soup, "basic_school_stats")
    if not rows:
        logger.error("No data rows found in basic stats table")
        return None

    df = pd.DataFrame(rows)

    # Clean school names - remove NCAA tournament indicator
    if "school_name" in df.columns:
        df["school_name"] = df["school_name"].str.replace(r"\s*NCAA$", "", regex=True).str.strip()

    logger.info(f"Scraped basic stats for {len(df)} teams")
    return df


def scrape_sports_reference_advanced() -> Optional[pd.DataFrame]:
    """Scrape advanced team stats from Sports Reference using data-stat attributes.

    Returns:
        DataFrame with advanced stats or None if scraping failed.
    """
    url = f"https://www.sports-reference.com/cbb/seasons/men/{SEASON_YEAR}-advanced-school-stats.html"
    logger.info(f"Scraping advanced stats from {url}")
    resp = _request_with_retry(url)
    if resp is None:
        logger.error("Failed to fetch advanced stats from Sports Reference")
        return None

    soup = BeautifulSoup(resp.content, "lxml")
    rows = _parse_sr_table(soup, "adv_school_stats")
    if not rows:
        logger.error("No data rows found in advanced stats table")
        return None

    df = pd.DataFrame(rows)
    if "school_name" in df.columns:
        df["school_name"] = df["school_name"].str.replace(r"\s*NCAA$", "", regex=True).str.strip()

    logger.info(f"Scraped advanced stats for {len(df)} teams")
    return df


def scrape_torvik() -> Optional[pd.DataFrame]:
    """Attempt to scrape team ratings from Bart Torvik's T-Rank.

    Returns:
        DataFrame with Torvik ratings or None if scraping failed.
    """
    url = f"https://barttorvik.com/trank.php?year={SEASON_YEAR}&sort=&top=0&conlimit=All"
    logger.info(f"Attempting to scrape Torvik data from {url}")
    resp = _request_with_retry(url, max_retries=2)
    if resp is None:
        logger.warning("Failed to fetch Torvik data (likely Cloudflare protected)")
        return None

    if "Verifying your browser" in resp.text or "challenge" in resp.text.lower():
        logger.warning("Torvik is behind Cloudflare browser verification, skipping")
        return None

    soup = BeautifulSoup(resp.content, "lxml")
    table = soup.find("table")
    if table is None:
        logger.warning("No table found on Torvik page")
        return None

    from io import StringIO
    df = pd.read_html(StringIO(str(table)))[0]
    logger.info(f"Scraped Torvik data for {len(df)} teams")
    return df


def clean_and_merge_stats(basic_df: pd.DataFrame, advanced_df: Optional[pd.DataFrame]) -> pd.DataFrame:
    """Clean and merge basic and advanced stats into a unified DataFrame.

    Args:
        basic_df: DataFrame with basic team stats (data-stat column names).
        advanced_df: DataFrame with advanced stats (can be None).

    Returns:
        Cleaned and merged DataFrame with one row per team.
    """
    df = basic_df.copy()

    # Map Sports Reference data-stat names to our standard names
    col_map = {
        "school_name": "school",
        "ranker": "rank",
        "g": "games",
        "wins": "wins",
        "losses": "losses",
        "win_loss_pct": "win_pct",
        "srs": "srs",
        "srs_sos": "sos",
        "pts": "total_pts",
        "opp_pts": "opp_total_pts",
        "mp": "mp",
        "fg": "fg",
        "fga": "fga",
        "fg_pct": "fg_pct",
        "fg3": "three_p",
        "fg3a": "three_pa",
        "fg3_pct": "three_pct",
        "ft": "ft",
        "fta": "fta",
        "ft_pct": "ft_pct",
        "orb": "orb",
        "trb": "trb",
        "ast": "ast",
        "stl": "stl",
        "blk": "blk",
        "tov": "tov",
        "pf": "pf",
        "conf_wins": "conf_wins",
        "conf_losses": "conf_losses",
    }

    # Only rename columns that exist
    rename_map = {k: v for k, v in col_map.items() if k in df.columns}
    df = df.rename(columns=rename_map)

    # Drop separator/empty columns
    df = df[[c for c in df.columns if not c.startswith("x_") and c != "ranker"]]

    # Convert numeric columns
    numeric_cols = [c for c in df.columns if c not in ("school", "rank")]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Drop rows with no games
    if "games" in df.columns:
        df = df[df["games"] > 0].copy()

    # Compute per-game stats
    if "games" in df.columns:
        g = df["games"]
        if "total_pts" in df.columns:
            df["pts_per_game"] = (df["total_pts"] / g).round(1)
        if "opp_total_pts" in df.columns:
            df["opp_pts_per_game"] = (df["opp_total_pts"] / g).round(1)
        if "orb" in df.columns:
            df["orb_per_game"] = (df["orb"] / g).round(1)
        if "trb" in df.columns:
            df["trb_per_game"] = (df["trb"] / g).round(1)
        if "ast" in df.columns:
            df["ast_per_game"] = (df["ast"] / g).round(1)
        if "stl" in df.columns:
            df["stl_per_game"] = (df["stl"] / g).round(1)
        if "blk" in df.columns:
            df["blk_per_game"] = (df["blk"] / g).round(1)
        if "tov" in df.columns:
            df["tov_per_game"] = (df["tov"] / g).round(1)
        if "total_pts" in df.columns and "opp_total_pts" in df.columns:
            df["point_diff_per_game"] = ((df["total_pts"] - df["opp_total_pts"]) / g).round(1)

    # Merge advanced stats if available
    if advanced_df is not None and "school_name" in advanced_df.columns:
        adv = advanced_df.copy()
        adv["school_name"] = adv["school_name"].str.replace(r"\s*NCAA$", "", regex=True).str.strip()

        # Map advanced data-stat names
        adv_col_map = {
            "school_name": "school",
            "pace": "pace",
            "off_rtg": "off_rtg",
            "ftr": "ftr",
            "fg3a_per_fga_pct": "three_par",
            "ts_pct": "ts_pct",
            "trb_pct": "trb_pct",
            "ast_pct": "ast_pct",
            "stl_pct": "stl_pct",
            "blk_pct": "blk_pct",
            "efg_pct": "efg_pct",
            "tov_pct": "tov_pct",
            "orb_pct": "orb_pct",
            "ft_rate": "ft_per_fga",
        }
        adv_rename = {k: v for k, v in adv_col_map.items() if k in adv.columns}
        adv = adv.rename(columns=adv_rename)

        # Keep only the columns we want
        adv_keep = ["school"] + [c for c in adv.columns if c in (
            "pace", "off_rtg", "ftr", "three_par", "ts_pct", "trb_pct",
            "ast_pct", "stl_pct", "blk_pct", "efg_pct", "tov_pct", "orb_pct", "ft_per_fga"
        )]
        adv = adv[[c for c in adv_keep if c in adv.columns]].copy()

        for col in adv.columns:
            if col != "school":
                adv[col] = pd.to_numeric(adv[col], errors="coerce")

        if "school" in adv.columns:
            df = df.merge(adv, on="school", how="left", suffixes=("", "_adv"))

    # Compute net rating and defensive rating
    if "off_rtg" in df.columns and "opp_pts_per_game" in df.columns:
        if "pace" in df.columns:
            # Defensive rating: opponent points per 100 possessions
            pace_safe = df["pace"].replace(0, np.nan)
            df["def_rtg"] = (df["opp_pts_per_game"] / (pace_safe / 100)).round(1)
        else:
            df["def_rtg"] = df["opp_pts_per_game"]
        df["net_rtg"] = df["srs"] if "srs" in df.columns else (df["off_rtg"] - df["def_rtg"])
    elif "pts_per_game" in df.columns:
        df["off_rtg"] = df["pts_per_game"]
        if "opp_pts_per_game" in df.columns:
            df["def_rtg"] = df["opp_pts_per_game"]
        if "point_diff_per_game" in df.columns:
            df["net_rtg"] = df["point_diff_per_game"]
        elif "srs" in df.columns:
            df["net_rtg"] = df["srs"]

    if "net_rtg" not in df.columns:
        if "srs" in df.columns:
            df["net_rtg"] = df["srs"]
        elif "point_diff_per_game" in df.columns:
            df["net_rtg"] = df["point_diff_per_game"]

    # Add placeholder columns
    if "seed" not in df.columns:
        df["seed"] = np.nan
    if "conference" not in df.columns:
        df["conference"] = ""

    # Drop any remaining unnamed/junk columns
    df = df[[c for c in df.columns if not c.startswith("Unnamed")]]

    logger.info(f"Final dataset: {len(df)} teams, {len(df.columns)} columns")
    return df


def scrape_game_results() -> Optional[pd.DataFrame]:
    """Scrape this season's game results from Sports Reference.

    Tries the schedule page with data-stat parsing.

    Returns:
        DataFrame with columns: date, team_a, team_b, score_a, score_b, winner
    """
    logger.info("Scraping game results for the current season...")
    all_games = []

    # Try the main schedule page
    url = f"https://www.sports-reference.com/cbb/seasons/men/{SEASON_YEAR}-schedule.html"
    resp = _request_with_retry(url, max_retries=2)

    if resp is not None:
        soup = BeautifulSoup(resp.content, "lxml")
        table = soup.find("table", {"id": "schedule"})
        if table is None:
            table = soup.find("table")

        if table is not None:
            for tr in table.find_all("tr"):
                cells = tr.find_all(["td", "th"])
                if len(cells) < 4:
                    continue
                data = {}
                for cell in cells:
                    stat = cell.get("data-stat", "")
                    if stat:
                        link = cell.find("a")
                        data[stat] = link.get_text(strip=True) if link else cell.get_text(strip=True)

                team_a = data.get("school_name", "").strip()
                team_b = data.get("opp_name", "").strip()
                score_a_str = data.get("pts", "")
                score_b_str = data.get("opp_pts", "")
                date = data.get("date_game", "")

                if team_a and team_b and score_a_str and score_b_str:
                    try:
                        score_a = int(score_a_str)
                        score_b = int(score_b_str)
                        all_games.append({
                            "date": date,
                            "team_a": team_a,
                            "team_b": team_b,
                            "score_a": score_a,
                            "score_b": score_b,
                            "winner": team_a if score_a > score_b else team_b,
                        })
                    except ValueError:
                        continue

    if all_games:
        df = pd.DataFrame(all_games)
        df = df.drop_duplicates(subset=["date", "team_a", "team_b"])
        logger.info(f"Scraped {len(df)} game results")
        return df

    logger.warning("No game results scraped from schedule page")
    return None


def generate_synthetic_game_results(team_stats: pd.DataFrame) -> pd.DataFrame:
    """Generate synthetic game results based on team strength ratings.

    When real game results can't be scraped, create training data using
    team SRS/win% to simulate likely outcomes.

    Args:
        team_stats: DataFrame with team stats including 'school', 'srs', 'win_pct'.

    Returns:
        DataFrame with synthetic game matchups and outcomes.
    """
    logger.info("Generating synthetic game results from team ratings...")
    random.seed(42)
    np.random.seed(42)

    if "srs" in team_stats.columns:
        strength_col = "srs"
    elif "net_rtg" in team_stats.columns:
        strength_col = "net_rtg"
    elif "win_pct" in team_stats.columns:
        strength_col = "win_pct"
    else:
        strength_col = None

    team_list = team_stats["school"].tolist()
    if strength_col:
        strengths = dict(zip(team_stats["school"], team_stats[strength_col].fillna(0)))
    else:
        strengths = {t: 0 for t in team_list}

    # Normalize strengths if using win_pct
    if strength_col == "win_pct":
        strengths = {t: (s - 0.5) * 30 for t, s in strengths.items()}

    games = []
    n_games = min(5000, len(team_list) * 15)
    for i in range(n_games):
        t1, t2 = random.sample(team_list, 2)
        s1, s2 = strengths[t1], strengths[t2]

        diff = s1 - s2
        prob_t1_wins = 1 / (1 + np.exp(-diff / 8))

        winner = t1 if random.random() < prob_t1_wins else t2
        base_score = 72
        margin = abs(s1 - s2) * 0.5 + random.gauss(0, 8)
        if winner == t1:
            score_a = int(base_score + margin / 2 + random.gauss(0, 5))
            score_b = int(base_score - margin / 2 + random.gauss(0, 5))
        else:
            score_a = int(base_score - margin / 2 + random.gauss(0, 5))
            score_b = int(base_score + margin / 2 + random.gauss(0, 5))

        score_a = max(40, score_a)
        score_b = max(40, score_b)
        if score_a == score_b:
            score_a += 1

        games.append({
            "date": f"2025-{11 + i % 5:02d}-{1 + i % 28:02d}",
            "team_a": t1,
            "team_b": t2,
            "score_a": score_a,
            "score_b": score_b,
            "winner": winner,
        })

    df = pd.DataFrame(games)
    logger.info(f"Generated {len(df)} synthetic game results")
    return df


def build_matchup_features(
    game_results: pd.DataFrame, team_stats: pd.DataFrame, feature_cols: list
) -> Tuple[pd.DataFrame, pd.Series]:
    """Build feature matrix from game results and team stats.

    For each game, compute delta features (team_a_stat - team_b_stat)
    and label (1 if team_a won, 0 otherwise). Randomly swap team_a/team_b
    to avoid ordering bias.

    Args:
        game_results: DataFrame with game outcomes.
        team_stats: DataFrame with per-team season stats.
        feature_cols: List of numeric feature columns to use.

    Returns:
        Tuple of (X feature DataFrame, y label Series).
    """
    np.random.seed(42)

    stats_lookup = team_stats.set_index("school")[feature_cols].to_dict("index")

    X_rows = []
    y_labels = []

    for _, game in game_results.iterrows():
        team_a = game["team_a"]
        team_b = game["team_b"]

        if team_a not in stats_lookup or team_b not in stats_lookup:
            continue

        # Randomly swap to avoid ordering bias
        if np.random.random() > 0.5:
            team_a, team_b = team_b, team_a

        stats_a = stats_lookup[team_a]
        stats_b = stats_lookup[team_b]

        delta = {}
        for col in feature_cols:
            val_a = stats_a.get(col, 0) or 0
            val_b = stats_b.get(col, 0) or 0
            delta[f"delta_{col}"] = val_a - val_b

        for col in feature_cols:
            delta[f"a_{col}"] = stats_a.get(col, 0) or 0
            delta[f"b_{col}"] = stats_b.get(col, 0) or 0

        X_rows.append(delta)
        y_labels.append(1 if game["winner"] == team_a else 0)

    X = pd.DataFrame(X_rows).fillna(0)
    y = pd.Series(y_labels, name="winner")

    logger.info(f"Built {len(X)} matchup feature vectors with {len(X.columns)} features each")
    return X, y


def run_pipeline() -> None:
    """Execute the full data pipeline: scrape, clean, save."""
    logger.info("=" * 60)
    logger.info("Starting data pipeline")
    logger.info("=" * 60)

    # Step 1: Try Torvik first, then Sports Reference
    torvik_df = scrape_torvik()
    basic_df = scrape_sports_reference_basic()
    advanced_df = scrape_sports_reference_advanced()

    if basic_df is None and torvik_df is None:
        logger.error("Failed to scrape any team stats. Cannot continue.")
        raise RuntimeError("No team statistics data available.")

    if basic_df is not None:
        team_stats = clean_and_merge_stats(basic_df, advanced_df)
    else:
        team_stats = torvik_df

    team_stats_path = os.path.join(DATA_DIR, "team_stats_2026.csv")
    team_stats.to_csv(team_stats_path, index=False)
    logger.info(f"Saved team stats to {team_stats_path}")

    # Step 2: Scrape game results
    game_results = scrape_game_results()
    if game_results is None or len(game_results) < 100:
        logger.warning("Insufficient real game results, using synthetic data")
        game_results = generate_synthetic_game_results(team_stats)

    game_results_path = os.path.join(DATA_DIR, "game_results_2026.csv")
    game_results.to_csv(game_results_path, index=False)
    logger.info(f"Saved game results to {game_results_path}")

    # Step 3: Build features
    from utils import get_available_features
    feature_cols = get_available_features(team_stats)
    logger.info(f"Using {len(feature_cols)} features: {feature_cols}")

    X, y = build_matchup_features(game_results, team_stats, feature_cols)

    X.to_csv(os.path.join(DATA_DIR, "X_features.csv"), index=False)
    y.to_csv(os.path.join(DATA_DIR, "y_labels.csv"), index=False)
    logger.info(f"Saved features ({X.shape}) and labels ({y.shape})")

    logger.info("=" * 60)
    logger.info("Data pipeline complete!")
    logger.info(f"Teams: {len(team_stats)}")
    logger.info(f"Games: {len(game_results)}")
    logger.info(f"Feature vectors: {len(X)}")
    logger.info("=" * 60)


if __name__ == "__main__":
    run_pipeline()
