"""
This is a boilerplate pipeline 'data_engineering'
generated using Kedro 1.0.0
"""
from __future__ import annotations
import re
import unicodedata
import pandas as pd
import numpy as np

def _sanitize_cols(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = (df.columns.str.strip()
                .str.replace(r"\s+", "_", regex=True)
                .str.replace(r"[^0-9a-zA-Z_]", "", regex=True)
                .str.lower())
    return df

def normalize_key(s: str) -> str:
    s = str(s).split("//")[0]
    s = unicodedata.normalize("NFKD", s).encode("ascii","ignore").decode("ascii")
    s = s.lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

SIDEBOARD_MARKERS = re.compile(r"^(?:side\s*board|sideboard|sb:?|side:)\b", re.I)
COMPANION_MARKERS = re.compile(r"^(?:companion)\b", re.I)

def parse_decklist_text(text: str):
    sections = {"mainboard": [], "sideboard": [], "companion": []}
    current = "mainboard"
    for line in str(text).splitlines():
        raw = line.strip()
        if not raw:
            continue
        if SIDEBOARD_MARKERS.match(raw):
            current = "sideboard"; continue
        if COMPANION_MARKERS.match(raw):
            current = "companion"; continue
        m = re.match(r"^\s*(\d+)\s+(.+?)\s*$", raw)
        if m:
            cnt = int(m.group(1)); name = m.group(2).strip()
            sections[current].append({"card_name": name, "count": cnt})
    return sections

def clean_cards(df_cards_raw: pd.DataFrame) -> pd.DataFrame:
    import json

    cards = _sanitize_cols(df_cards_raw)
    for col in ["name","mana_cost","cmc","type_line","released_at","colors","color_identity"]:
        if col not in cards.columns:
            cards[col] = np.nan

    # Tipos base
    cards["name"] = cards["name"].astype(str)
    cards["mana_cost"] = cards["mana_cost"].fillna("").astype(str)
    cards["cmc"] = pd.to_numeric(cards["cmc"], errors="coerce")
    cards["type_line"] = cards["type_line"].astype(str)
    cards["_released_at"] = pd.to_datetime(cards.get("released_at"), errors="coerce")
    cards["_name_key"] = cards["name"].apply(normalize_key)

    # Priorizar fila más completa/reciente por _name_key
    useful = ["mana_cost","cmc","type_line","colors","color_identity"]
    cards["_nonnull_score"] = cards[useful].notna().sum(axis=1) + (cards[useful]!="").sum(axis=1)
    cards_sorted = cards.sort_values(
        by=["_name_key","_released_at","_nonnull_score"],
        ascending=[True, False, False]
    )
    cards_clean = (
        cards_sorted.drop_duplicates(subset=["_name_key"], keep="first")
        .drop(columns=["_nonnull_score"])
        .reset_index(drop=True)
    )

    # CMC robusto
    MAX_CMC = 20  # ajusta si quieres 15, 20, etc.
    cards["cmc_raw"] = pd.to_numeric(cards["cmc"], errors="coerce")
    cards["cmc"] = cards["cmc_raw"].clip(lower=0, upper=MAX_CMC).fillna(0)
    cards["cmc_clipped"] = cards["cmc_raw"] > MAX_CMC

    # (opcional) hard-fix para cartas meme
    cards.loc[cards["name"].eq("Gleemax"), ["cmc","cmc_clipped"]] = [MAX_CMC, True]


    # Normalizaciones numéricas
    cards_clean["mana_cost"] = cards_clean["mana_cost"].fillna("").astype(str)
    cards_clean["cmc"] = pd.to_numeric(cards_clean["cmc"], errors="coerce").fillna(0)
    cards_clean["type_line"] = cards_clean["type_line"].replace({"nan": ""}).fillna("").astype(str)

    # === FIX Parquet/Arrow: columnas object deben ser homogéneas ===
    def _normalize_obj_col(s: pd.Series) -> pd.Series:
        # bytes -> str ; list/dict -> JSON str ; otros se dejan igual
        return s.map(
            lambda v:
                v.decode("utf-8", "ignore") if isinstance(v, (bytes, bytearray)) else
                json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else
                v
        )

    obj_cols = cards_clean.select_dtypes(include="object").columns.tolist()
    for c in obj_cols:
        cards_clean[c] = _normalize_obj_col(cards_clean[c])

    # En particular 'loyalty' viene muy mezclada; fuerzo string consistente
    if "loyalty" in cards_clean.columns:
        # tras normalizar objetos, convertir a dtype string (mantiene NA de forma segura)
        cards_clean["loyalty"] = cards_clean["loyalty"].astype("string")

    return cards_clean

def decks_to_long(df_decks_raw: pd.DataFrame) -> pd.DataFrame:
    decks = _sanitize_cols(df_decks_raw).rename(columns={
        "author_name":"author", "name":"deck_name", "deck_list":"deck_list"
    })
    for col in ["author","deck_name","deck_link"]:
        if col in decks.columns:
            decks[col] = decks[col].fillna("").astype(str).str.strip()
    for col in ["year","month","tier"]:
        if col in decks.columns:
            decks[col] = pd.to_numeric(decks[col], errors="coerce").astype("Int64")

    def make_deck_id(row):
        a = normalize_key(row.get("author",""))
        n = normalize_key(row.get("deck_name",""))
        y = str(row.get("year")) if pd.notna(row.get("year")) else "NA"
        m = str(row.get("month")) if pd.notna(row.get("month")) else "NA"
        return f"{a}__{n}__{y}{m}"

    decks["deck_id"] = decks.apply(make_deck_id, axis=1)

    rows = []
    for _, r in decks.iterrows():
        sections = parse_decklist_text(r.get("deck_list",""))
        for board in ["mainboard","sideboard","companion"]:
            for item in sections[board]:
                rows.append({
                    "deck_id": r["deck_id"], "author": r.get("author",""),
                    "deck_name": r.get("deck_name",""), "year": r.get("year"),
                    "month": r.get("month"), "tier": r.get("tier"),
                    "board": board, "card_name": item["card_name"].strip(),
                    "count": int(item["count"]),
                })
    df_long = pd.DataFrame(rows)
    if not df_long.empty:
        df_long["card_key"] = df_long["card_name"].apply(normalize_key)
    return df_long
