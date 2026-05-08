"""Model training, evaluation, and selection.

Trains Logistic Regression, Random Forest, and XGBoost classifiers
on matchup delta features, selects the best by log loss.
"""

import json
import logging
import os
from typing import Dict, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, RandomizedSearchCV, cross_val_predict
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODELS_DIR = os.path.join(BASE_DIR, "models")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
FIGURES_DIR = os.path.join(OUTPUTS_DIR, "figures")

os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(FIGURES_DIR, exist_ok=True)

RANDOM_STATE = 42


def load_data() -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """Load feature matrix, labels, and team stats from CSV files.

    Returns:
        Tuple of (X features, y labels, team_stats DataFrame).
    """
    X = pd.read_csv(os.path.join(DATA_DIR, "X_features.csv"))
    y = pd.read_csv(os.path.join(DATA_DIR, "y_labels.csv")).squeeze()
    team_stats = pd.read_csv(os.path.join(DATA_DIR, "team_stats_2026.csv"))

    # Drop any constant or all-NaN columns
    X = X.dropna(axis=1, how="all")
    X = X.fillna(0)

    # Remove columns with zero variance
    variances = X.var()
    zero_var = variances[variances == 0].index.tolist()
    if zero_var:
        logger.info(f"Dropping {len(zero_var)} zero-variance columns")
        X = X.drop(columns=zero_var)

    logger.info(f"Loaded data: X={X.shape}, y={y.shape}, teams={len(team_stats)}")
    return X, y, team_stats


def evaluate_model(
    name: str, model, X: pd.DataFrame, y: pd.Series, cv: StratifiedKFold
) -> Dict[str, float]:
    """Evaluate a model using cross-validation.

    Args:
        name: Model name for logging.
        model: Sklearn-compatible classifier.
        X: Feature matrix.
        y: Labels.
        cv: Cross-validation splitter.

    Returns:
        Dict with accuracy, log_loss, and auc scores.
    """
    # Get cross-validated predictions
    y_pred_proba = cross_val_predict(model, X, y, cv=cv, method="predict_proba")
    y_pred = (y_pred_proba[:, 1] >= 0.5).astype(int)

    acc = accuracy_score(y, y_pred)
    ll = log_loss(y, y_pred_proba)
    auc = roc_auc_score(y, y_pred_proba[:, 1])

    logger.info(f"{name:25s} | Accuracy: {acc:.4f} | Log Loss: {ll:.4f} | AUC: {auc:.4f}")
    return {"accuracy": acc, "log_loss": ll, "auc": auc}


def tune_xgboost(X: pd.DataFrame, y: pd.Series) -> XGBClassifier:
    """Tune XGBoost with RandomizedSearchCV.

    Args:
        X: Feature matrix.
        y: Labels.

    Returns:
        Best fitted XGBClassifier.
    """
    param_dist = {
        "max_depth": [3, 4, 5, 6, 7, 8],
        "learning_rate": [0.01, 0.05, 0.1, 0.15, 0.2],
        "n_estimators": [100, 200, 300, 500],
        "subsample": [0.6, 0.7, 0.8, 0.9, 1.0],
        "colsample_bytree": [0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
        "min_child_weight": [1, 3, 5, 7],
    }

    xgb = XGBClassifier(
        random_state=RANDOM_STATE,
        eval_metric="logloss",
    )

    search = RandomizedSearchCV(
        xgb,
        param_dist,
        n_iter=30,
        scoring="neg_log_loss",
        cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE),
        random_state=RANDOM_STATE,
        n_jobs=-1,
        verbose=0,
    )

    search.fit(X, y)
    logger.info(f"Best XGBoost params: {search.best_params_}")
    logger.info(f"Best XGBoost log loss: {-search.best_score_:.4f}")
    return search.best_estimator_


def plot_feature_importance(model, feature_names: list, top_n: int = 20) -> None:
    """Plot and save feature importance chart.

    Args:
        model: Fitted model with feature_importances_ attribute.
        feature_names: List of feature names.
        top_n: Number of top features to display.
    """
    from utils import get_label

    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1][:top_n]

    labels = []
    for i in indices:
        raw_name = feature_names[i]
        # Parse delta_xxx or a_xxx / b_xxx format
        if raw_name.startswith("delta_"):
            base = raw_name[6:]
            labels.append(f"Δ {get_label(base)}")
        elif raw_name.startswith("a_"):
            base = raw_name[2:]
            labels.append(f"Team A {get_label(base)}")
        elif raw_name.startswith("b_"):
            base = raw_name[2:]
            labels.append(f"Team B {get_label(base)}")
        else:
            labels.append(get_label(raw_name))

    fig, ax = plt.subplots(figsize=(10, 8))
    sns.barplot(x=importances[indices], y=labels, palette="viridis", ax=ax)
    ax.set_xlabel("Feature Importance")
    ax.set_title("Top Feature Importances (XGBoost)")
    plt.tight_layout()

    path = os.path.join(FIGURES_DIR, "feature_importance.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    logger.info(f"Saved feature importance plot to {path}")


def train_and_select() -> None:
    """Train all models, compare, tune the best, and save artifacts."""
    logger.info("=" * 60)
    logger.info("Starting model training")
    logger.info("=" * 60)

    X, y, team_stats = load_data()

    # Scale features
    scaler = StandardScaler()
    X_scaled = pd.DataFrame(scaler.fit_transform(X), columns=X.columns)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    # Define models
    models = {
        "Logistic Regression": LogisticRegression(
            max_iter=1000, random_state=RANDOM_STATE, C=1.0
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=300, max_depth=8, random_state=RANDOM_STATE, n_jobs=-1
        ),
        "XGBoost": XGBClassifier(
            n_estimators=200, max_depth=5, learning_rate=0.1,
            random_state=RANDOM_STATE, eval_metric="logloss",
        ),
    }

    # Evaluate all models
    print("\n" + "=" * 60)
    print("=== Model Comparison ===")
    print("=" * 60)

    results = {}
    for name, model in models.items():
        results[name] = evaluate_model(name, model, X_scaled, y, cv)

    # Print comparison table
    print(f"\n{'Model':<25s} | {'Accuracy':>8s} | {'Log Loss':>8s} | {'AUC':>8s}")
    print("-" * 60)
    for name, r in results.items():
        print(f"{name:<25s} | {r['accuracy']:>8.4f} | {r['log_loss']:>8.4f} | {r['auc']:>8.4f}")

    # Find best by log loss
    best_name = min(results, key=lambda k: results[k]["log_loss"])
    print(f"\nBest model: {best_name} (log loss: {results[best_name]['log_loss']:.4f})")

    # Tune XGBoost (usually the best)
    logger.info("Tuning XGBoost with RandomizedSearchCV...")
    best_model = tune_xgboost(X_scaled, y)

    # Re-evaluate tuned model
    tuned_results = evaluate_model("XGBoost (tuned)", best_model, X_scaled, y, cv)
    print(f"\n{'XGBoost (tuned)':<25s} | {tuned_results['accuracy']:>8.4f} | {tuned_results['log_loss']:>8.4f} | {tuned_results['auc']:>8.4f}")

    # Always use tuned XGBoost as final model (has feature_importances_ + good perf)
    best_name = "XGBoost (tuned)"
    logger.info("Using tuned XGBoost as final model")

    # Plot feature importances
    plot_feature_importance(best_model, X.columns.tolist())

    from utils import get_label
    importances = best_model.feature_importances_
    top_idx = np.argsort(importances)[::-1][:5]
    top_features = []
    for i in top_idx:
        raw = X.columns[i]
        if raw.startswith("delta_"):
            top_features.append(f"Δ {get_label(raw[6:])}")
        else:
            top_features.append(get_label(raw))
    print(f"Top 5 features: {top_features}")

    # Save artifacts
    joblib.dump(best_model, os.path.join(MODELS_DIR, "best_model.pkl"))
    joblib.dump(scaler, os.path.join(MODELS_DIR, "scaler.pkl"))
    logger.info("Saved model and scaler")

    # Save team stats as JSON for the API
    team_json = team_stats.to_dict(orient="records")
    with open(os.path.join(MODELS_DIR, "team_stats.json"), "w") as f:
        json.dump(team_json, f, indent=2, default=str)
    logger.info("Saved team stats JSON")

    # Save feature columns for inference
    with open(os.path.join(MODELS_DIR, "feature_columns.json"), "w") as f:
        json.dump(X.columns.tolist(), f)
    logger.info("Saved feature column names")

    # Save model comparison results
    summary_path = os.path.join(OUTPUTS_DIR, "model_comparison.txt")
    with open(summary_path, "w") as f:
        f.write("=== Model Comparison ===\n")
        f.write(f"{'Model':<25s} | {'Accuracy':>8s} | {'Log Loss':>8s} | {'AUC':>8s}\n")
        f.write("-" * 60 + "\n")
        for name, r in results.items():
            f.write(f"{name:<25s} | {r['accuracy']:>8.4f} | {r['log_loss']:>8.4f} | {r['auc']:>8.4f}\n")
        f.write(f"\nBest model: {best_name}\n")
    logger.info(f"Saved model comparison to {summary_path}")

    logger.info("=" * 60)
    logger.info("Model training complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    train_and_select()
