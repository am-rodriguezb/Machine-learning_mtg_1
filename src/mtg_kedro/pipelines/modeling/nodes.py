"""
This is a boilerplate pipeline 'modeling'
generated using Kedro 1.0.0
"""
from __future__ import annotations
import pandas as pd
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, f1_score
import json
import joblib

FEATURE_COLS = [
    "cmc_0_pct","cmc_1_pct","cmc_2_pct","cmc_3_pct","cmc_4_pct","cmc_5_pct","cmc_6_pct","cmc_7p_pct",
    "cmc_mean","cmc_median","cmc_std","cmc_skew","cmc_kurt",
    "pct_lands_main","n_lands_60","color_W_pct","color_U_pct","color_B_pct","color_R_pct","color_G_pct"
]

def split_train_test(df: pd.DataFrame, test_size: float, random_state: int, min_support: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    y = df["deck_archetype"].astype(str) if "deck_archetype" in df.columns else df.get("target").astype(str)
    counts = y.value_counts()
    keep = counts[counts >= min_support].index
    df = df[df["deck_archetype"].isin(keep)] if "deck_archetype" in df.columns else df[df["target"].isin(keep)]

    sss = StratifiedShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    idx_tr, idx_te = next(sss.split(df["deck_id"], df["deck_archetype"].astype(str)))
    return df.iloc[idx_tr].copy(), df.iloc[idx_te].copy()

def train_rf(train_df: pd.DataFrame, random_state: int) -> dict:
    X = train_df[FEATURE_COLS].astype(float)
    y = train_df["deck_archetype"].astype(str)
    rf = RandomForestClassifier(
        n_estimators=500, max_depth=None, min_samples_leaf=2,
        class_weight="balanced", random_state=random_state, n_jobs=-1
    ).fit(X, y)
    return {"model": rf, "feature_cols": FEATURE_COLS}

def evaluate_rf(model_artifact: dict, test_df: pd.DataFrame) -> dict:
    X = test_df[model_artifact["feature_cols"]].astype(float)
    y = test_df["deck_archetype"].astype(str)
    preds = model_artifact["model"].predict(X)
    f1m = f1_score(y, preds, average="macro")
    report = classification_report(y, preds, output_dict=True)
    return {"f1_macro": f1m, "report": report}

def save_model(model_artifact: dict, path: str, feature_cols_path: str) -> None:
    joblib.dump(model_artifact["model"], path)
    with open(feature_cols_path, "w", encoding="utf-8") as f:
        json.dump(model_artifact["feature_cols"], f, ensure_ascii=False, indent=2)
