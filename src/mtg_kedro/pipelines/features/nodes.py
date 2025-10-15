"""
This is a boilerplate pipeline 'features'
generated using Kedro 1.0.0
"""
from __future__ import annotations
import re
import numpy as np
import pandas as pd
from collections import Counter

COLORS = ["W","U","B","R","G"]
PIP_REGEX = re.compile(r"\{([WUBRGX0-9/]+)\}")

def count_color_pips(mana_cost: str) -> Counter:
    c = Counter({k:0.0 for k in COLORS})
    for m in PIP_REGEX.findall(str(mana_cost)):
        sym = m.upper()
        if "/" in sym:
            parts = [p for p in sym.split("/") if p in COLORS]
            if len(parts) == 2:
                c[parts[0]] += 0.5; c[parts[1]] += 0.5
            elif len(parts) == 1:
                c[parts[0]] += 1.0
        elif sym in COLORS:
            c[sym] += 1.0
    return c

def is_land(type_line: str, mana_cost: str, name: str) -> bool:
    if "land" in str(type_line).lower():
        return True
    if not str(mana_cost).strip():
        nm = str(name).lower()
        if any(tok in nm for tok in ["plains","island","swamp","mountain","forest","gate","pathway","desert","triome","arena"]):
            return True
    return False

def build_features(standard_decks_long: pd.DataFrame,
            cards_clean_by_name: pd.DataFrame) -> pd.DataFrame:
    main = standard_decks_long[standard_decks_long["board"]=="mainboard"].copy()

    cards = cards_clean_by_name.rename(columns={"_name_key": "card_key"})[
        ["card_key","name","mana_cost","cmc","type_line","color_identity"]
    ]
    main = main.merge(cards, on="card_key", how="left")
    main["cmc"] = pd.to_numeric(main["cmc"], errors="coerce").fillna(0)
    main["is_land"] = main.apply(lambda r: is_land(r.get("type_line",""), r.get("mana_cost",""), r.get("name","")), axis=1)

    # pips ponderados
    for c in COLORS:
        main[f"pip_{c}"] = 0.0
    for i, r in main.iterrows():
        cnt = r["count"]; p = count_color_pips(r.get("mana_cost",""))
        for c in COLORS:
            main.at[i, f"pip_{c}"] = p[c] * cnt

    # tamaño y tierras
    features = (main.assign(land_copies=main["is_land"].astype(int)*main["count"])
        .groupby("deck_id")
        .agg(deck_size=("count","sum"), n_lands=("land_copies","sum"))
        .reset_index())
    features["pct_lands_main"] = features["n_lands"] / features["deck_size"].replace(0,np.nan)
    features["n_lands_60"] = features["pct_lands_main"] * 60

    # curva
    def b(v): v=int(v) if np.isfinite(v) else 0; return v if v<=7 else 7
    main["cmc_bin"] = main["cmc"].apply(b)
    curve = (main.pivot_table(index="deck_id", columns="cmc_bin", values="count", aggfunc="sum", fill_value=0)
            .rename(columns={0:"cmc_0",1:"cmc_1",2:"cmc_2",3:"cmc_3",4:"cmc_4",5:"cmc_5",6:"cmc_6",7:"cmc_7p"})
            .reset_index())
    curve = curve.merge(features[["deck_id","deck_size"]], on="deck_id", how="left")
    for c in ["cmc_0","cmc_1","cmc_2","cmc_3","cmc_4","cmc_5","cmc_6","cmc_7p"]:
        curve[c+"_pct"] = (curve[c] / curve["deck_size"]).fillna(0.0)

    # stats
    def cmc_stats(g):
        arr = np.repeat(g["cmc"].values, g["count"].values)
        if arr.size == 0:
            return pd.Series({"cmc_mean":0,"cmc_median":0,"cmc_std":0,"cmc_skew":0,"cmc_kurt":0})
        s = pd.Series(arr)
        return pd.Series({
            "cmc_mean": float(np.mean(arr)),
            "cmc_median": float(np.median(arr)),
            "cmc_std": float(np.std(arr, ddof=0)),
            "cmc_skew": float(s.skew()),
            "cmc_kurt": float(s.kurt())
        })
    try:
        stats = (main[["deck_id","cmc","count"]].groupby("deck_id").apply(cmc_stats, include_groups=False).reset_index())
    except TypeError:
        stats = (main[["deck_id","cmc","count"]].groupby("deck_id").apply(cmc_stats).reset_index())

    # colores %
    pip_sum = main.groupby("deck_id")[[f"pip_{c}" for c in COLORS]].sum().reset_index()
    pip_total = pip_sum[[f"pip_{c}" for c in COLORS]].sum(axis=1).replace(0,np.nan)
    for c in COLORS:
        pip_sum[f"color_{c}_pct"] = (pip_sum[f"pip_{c}"] / pip_total).fillna(0.0)
    color_pct = pip_sum[["deck_id"] + [f"color_{c}_pct" for c in COLORS]]

    # meta (claves)
    meta = (standard_decks_long[["deck_id","author","deck_name","year","month","tier"]]
            .drop_duplicates("deck_id"))

    df = (meta
        .merge(features[["deck_id","pct_lands_main","n_lands_60"]], on="deck_id", how="left")
        .merge(curve[["deck_id"]+[f"{c}_pct" for c in ["cmc_0","cmc_1","cmc_2","cmc_3","cmc_4","cmc_5","cmc_6","cmc_7p"]]], on="deck_id", how="left")
        .merge(stats, on="deck_id", how="left")
        .merge(color_pct, on="deck_id", how="left"))

    feat_cols = [c for c in df.columns if c.endswith("_pct") or c.startswith(("cmc_","color_","pct_")) or c in ["n_lands_60","cmc_mean","cmc_median","cmc_std","cmc_skew","cmc_kurt"]]
    df[feat_cols] = df[feat_cols].fillna(0.0)
    return df
