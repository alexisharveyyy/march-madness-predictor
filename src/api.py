"""Flask API server for March Madness predictions.

Loads the trained model and provides endpoints for team lookup
and head-to-head matchup predictions.
"""

import json
import logging
import os
import sys
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from flask import Flask, jsonify, request
from flask_cors import CORS

# Add src to path for utils import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils import get_label, get_available_features, MODEL_FEATURES
from tournament_teams import TOURNAMENT_FIELD

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")

app = Flask(__name__)
CORS(app)

# Global state loaded at startup
model = None
scaler = None
team_stats: pd.DataFrame = pd.DataFrame()
team_names: List[str] = []
feature_columns: List[str] = []
tournament_info: Dict[str, Dict[str, Any]] = {}  # team -> {seed, region}


def load_artifacts() -> None:
    """Load model, scaler, and team data at startup."""
    global model, scaler, team_stats, team_names, feature_columns, tournament_info

    model = joblib.load(os.path.join(MODELS_DIR, "best_model.pkl"))
    scaler = joblib.load(os.path.join(MODELS_DIR, "scaler.pkl"))

    with open(os.path.join(MODELS_DIR, "team_stats.json"), "r") as f:
        team_data = json.load(f)
    team_stats = pd.DataFrame(team_data)

    with open(os.path.join(MODELS_DIR, "feature_columns.json"), "r") as f:
        feature_columns = json.load(f)

    # Build tournament info and inject seed/region into team_stats
    tournament_info = {}
    for name, (seed, region) in TOURNAMENT_FIELD.items():
        tournament_info[name] = {"seed": seed, "region": region}

    # Update team_stats with seed and region from the bracket
    # Ensure columns are the right dtype for mixed assignment
    team_stats["seed"] = team_stats["seed"].astype("object")
    team_stats["conference"] = team_stats["conference"].astype("object")
    all_schools = set(team_stats["school"].tolist())
    for name, info in tournament_info.items():
        if name in all_schools:
            mask = team_stats["school"] == name
            team_stats.loc[mask, "seed"] = info["seed"]
            team_stats.loc[mask, "conference"] = info["region"] + " Region"

    # Only expose tournament teams in the team list
    tournament_team_set = set(TOURNAMENT_FIELD.keys())
    team_names = sorted([t for t in team_stats["school"].unique() if t in tournament_team_set])
    logger.info(f"Loaded model, scaler, and stats for {len(team_names)} tournament teams")


def get_team_stats(team_name: str) -> Dict[str, Any]:
    """Get the stat profile for a team.

    Args:
        team_name: Team name (case-insensitive match).

    Returns:
        Dict of team stats or empty dict if not found.
    """
    matches = team_stats[team_stats["school"].str.lower() == team_name.lower()]
    if matches.empty:
        # Try partial match
        matches = team_stats[team_stats["school"].str.lower().str.contains(team_name.lower())]
    if matches.empty:
        return {}
    row = matches.iloc[0]
    return row.to_dict()


def compute_prediction(team_a_name: str, team_b_name: str) -> Dict[str, Any]:
    """Compute win probability for a head-to-head matchup.

    Args:
        team_a_name: Name of team A.
        team_b_name: Name of team B.

    Returns:
        Dict with prediction results including probabilities and key advantages.
    """
    stats_a = get_team_stats(team_a_name)
    stats_b = get_team_stats(team_b_name)

    if not stats_a:
        raise ValueError(f"Team not found: {team_a_name}")
    if not stats_b:
        raise ValueError(f"Team not found: {team_b_name}")

    actual_name_a = stats_a.get("school", team_a_name)
    actual_name_b = stats_b.get("school", team_b_name)

    # Determine which raw features were used
    # feature_columns contains delta_xxx, a_xxx, b_xxx format
    feature_vec = {}
    for col in feature_columns:
        if col.startswith("delta_"):
            base = col[6:]
            val_a = _safe_float(stats_a.get(base, 0))
            val_b = _safe_float(stats_b.get(base, 0))
            feature_vec[col] = val_a - val_b
        elif col.startswith("a_"):
            base = col[2:]
            feature_vec[col] = _safe_float(stats_a.get(base, 0))
        elif col.startswith("b_"):
            base = col[2:]
            feature_vec[col] = _safe_float(stats_b.get(base, 0))
        else:
            feature_vec[col] = 0

    X = pd.DataFrame([feature_vec])[feature_columns]
    X = X.fillna(0)
    X_scaled = scaler.transform(X)

    proba = model.predict_proba(X_scaled)[0]
    prob_a = float(proba[1])  # Probability team A wins
    prob_b = float(proba[0])  # Probability team B wins

    # Compute key advantages
    advantages_a = []
    advantages_b = []

    for col in feature_columns:
        if not col.startswith("delta_"):
            continue
        base = col[6:]
        val_a = _safe_float(stats_a.get(base, 0))
        val_b = _safe_float(stats_b.get(base, 0))
        diff = val_a - val_b

        label = get_label(base)

        # For defensive stats, lower is better
        invert = base in ("opp_pts_per_game", "tov_per_game", "def_rtg", "tov_pct")

        if invert:
            diff = -diff

        if diff > 0:
            advantages_a.append((abs(val_a - val_b), f"{label} ({'+' if (val_a - val_b) > 0 else ''}{val_a - val_b:.1f})"))
        elif diff < 0:
            advantages_b.append((abs(val_a - val_b), f"{label} ({'+' if (val_b - val_a) > 0 else ''}{val_b - val_a:.1f})"))

    # Sort by magnitude and take top 3
    advantages_a.sort(key=lambda x: x[0], reverse=True)
    advantages_b.sort(key=lambda x: x[0], reverse=True)

    # Check for upset
    seed_a = _safe_float(stats_a.get("seed", None))
    seed_b = _safe_float(stats_b.get("seed", None))
    is_upset = False
    if seed_a and seed_b and seed_a > 0 and seed_b > 0:
        # Lower seed = better team
        if prob_a > 0.5 and seed_a > seed_b:
            is_upset = True
        elif prob_b > 0.5 and seed_b > seed_a:
            is_upset = True

    return {
        "team_a": actual_name_a,
        "team_b": actual_name_b,
        "team_a_win_prob": round(prob_a, 4),
        "team_b_win_prob": round(prob_b, 4),
        "predicted_winner": actual_name_a if prob_a > 0.5 else actual_name_b,
        "key_advantages": {
            actual_name_a: [adv[1] for adv in advantages_a[:3]],
            actual_name_b: [adv[1] for adv in advantages_b[:3]],
        },
        "is_upset": is_upset,
        "seed_a": seed_a if seed_a and seed_a > 0 else None,
        "seed_b": seed_b if seed_b and seed_b > 0 else None,
    }


def _safe_float(val: Any) -> float:
    """Safely convert a value to float, returning 0 on failure.

    Args:
        val: Value to convert.

    Returns:
        Float value or 0.
    """
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return 0.0
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0.0


@app.route("/api/teams", methods=["GET"])
def api_teams() -> Any:
    """Return list of tournament teams with seed and region info."""
    teams_with_info = []
    for name in team_names:
        info = tournament_info.get(name, {})
        teams_with_info.append({
            "name": name,
            "seed": info.get("seed"),
            "region": info.get("region"),
        })
    return jsonify({"teams": teams_with_info})


@app.route("/api/team/<team_name>", methods=["GET"])
def api_team(team_name: str) -> Any:
    """Return full stat profile for a team.

    Args:
        team_name: Team name (URL-encoded).

    Returns:
        JSON with team stats or 404 error.
    """
    stats = get_team_stats(team_name)
    if not stats:
        return jsonify({"error": f"Team not found: {team_name}"}), 404

    # Convert any NaN to None for JSON serialization
    clean_stats = {}
    for k, v in stats.items():
        if isinstance(v, float) and np.isnan(v):
            clean_stats[k] = None
        else:
            clean_stats[k] = v

    return jsonify(clean_stats)


@app.route("/api/predict", methods=["POST"])
def api_predict() -> Any:
    """Predict head-to-head matchup outcome.

    Expects JSON body: {"team_a": "...", "team_b": "..."}

    Returns:
        JSON with win probabilities and key advantages.
    """
    data = request.get_json()
    if not data or "team_a" not in data or "team_b" not in data:
        return jsonify({"error": "Missing team_a or team_b in request body"}), 400

    try:
        result = compute_prediction(data["team_a"], data["team_b"])
        return jsonify(result)
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        logger.error(f"Prediction error: {e}", exc_info=True)
        return jsonify({"error": "Internal prediction error"}), 500


if __name__ == "__main__":
    load_artifacts()
    logger.info("Starting API server on http://localhost:5050")
    app.run(host="0.0.0.0", port=5050, debug=False)
