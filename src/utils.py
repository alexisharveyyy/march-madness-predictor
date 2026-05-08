"""Shared utility functions for the March Madness predictor."""

from typing import Dict

# Mapping from raw column names to human-readable labels
COLUMN_LABELS: Dict[str, str] = {
    "wins": "Wins",
    "losses": "Losses",
    "win_pct": "Win %",
    "srs": "Simple Rating System",
    "sos": "Strength of Schedule",
    "conf_wins": "Conference Wins",
    "conf_losses": "Conference Losses",
    "pts_per_game": "Points Per Game",
    "opp_pts_per_game": "Opp. Points Per Game",
    "fg_pct": "FG%",
    "three_pct": "3P%",
    "ft_pct": "FT%",
    "orb_per_game": "Off. Rebounds Per Game",
    "trb_per_game": "Total Rebounds Per Game",
    "ast_per_game": "Assists Per Game",
    "stl_per_game": "Steals Per Game",
    "blk_per_game": "Blocks Per Game",
    "tov_per_game": "Turnovers Per Game",
    "pace": "Tempo (Pace)",
    "off_rtg": "Adj. Offensive Efficiency",
    "def_rtg": "Adj. Defensive Efficiency",
    "net_rtg": "Net Rating",
    "ftr": "Free Throw Rate",
    "three_par": "3-Point Attempt Rate",
    "ts_pct": "True Shooting %",
    "trb_pct": "Total Rebound %",
    "ast_pct": "Assist %",
    "stl_pct": "Steal %",
    "blk_pct": "Block %",
    "efg_pct": "Effective FG%",
    "tov_pct": "Turnover %",
    "orb_pct": "Off. Rebound %",
    "ft_per_fga": "FT/FGA",
    "seed": "Tournament Seed",
    "point_diff_per_game": "Point Differential",
}


def get_label(col: str) -> str:
    """Get human-readable label for a column name.

    Args:
        col: Raw column name.

    Returns:
        Human-readable label string.
    """
    return COLUMN_LABELS.get(col, col.replace("_", " ").title())


# Features used for modeling (order matters for consistency)
MODEL_FEATURES = [
    "win_pct",
    "srs",
    "sos",
    "pts_per_game",
    "opp_pts_per_game",
    "fg_pct",
    "three_pct",
    "ft_pct",
    "orb_per_game",
    "trb_per_game",
    "ast_per_game",
    "stl_per_game",
    "blk_per_game",
    "tov_per_game",
    "pace",
    "off_rtg",
    "net_rtg",
    "ftr",
    "three_par",
    "ts_pct",
    "trb_pct",
    "ast_pct",
    "stl_pct",
    "blk_pct",
    "efg_pct",
    "tov_pct",
    "orb_pct",
    "ft_per_fga",
    "point_diff_per_game",
]


def get_available_features(df) -> list:
    """Return the subset of MODEL_FEATURES that exist in the DataFrame.

    Args:
        df: pandas DataFrame with team stats.

    Returns:
        List of feature column names present in df.
    """
    return [f for f in MODEL_FEATURES if f in df.columns]
