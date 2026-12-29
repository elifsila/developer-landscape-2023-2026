"""Data loading, filtering and small helpers shared by every tab of the dashboard."""
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "survey_2023_2026.parquet"

SALARY_LOW, SALARY_HIGH = 1_000, 1_000_000   # same cleaning rule as the analysis notebook
MIN_N = 30                                    # smallest group we report a number for

# Survey country names that differ from the names Plotly's world map expects
MAP_NAME_FIX = {"Iran, Islamic Republic of...": "Iran",
                "Venezuela, Bolivarian Republic of...": "Venezuela",
                "Viet Nam": "Vietnam", "Hong Kong (S.A.R.)": "Hong Kong"}


@st.cache_data
def load_data() -> pd.DataFrame:
    """Read the harmonised survey file once and keep it in memory."""
    return pd.read_parquet(DATA_PATH)


def apply_filters(df, countries, roles, exp_bands, professionals_only):
    """Return the rows that match the sidebar filters (an empty list means 'all')."""
    out = df
    if professionals_only:
        out = out[out["is_professional"]]
    if countries:
        out = out[out["country"].isin(countries)]
    if roles:
        out = out[out["role_group"].isin(roles)]
    if exp_bands:
        out = out[out["exp_band"].isin(exp_bands)]
    return out


def salaries(df):
    """Rows with a plausible yearly salary."""
    return df[df["comp_usd"].between(SALARY_LOW, SALARY_HIGH)]


def share(df, col, value, by="year"):
    """Percentage of answered rows where `col == value`, per group."""
    d = df.dropna(subset=[col])
    return d.groupby(by)[col].apply(lambda s: (s == value).mean() * 100)


def item_shares(df, col):
    """Share of respondents (%) who ticked each item of a multi-select column, per year."""
    d = df.dropna(subset=[col])
    if d.empty:
        return pd.DataFrame()
    items = d[["year", col]].assign(item=d[col].str.split(";")).explode("item")
    return (items.groupby(["year", "item"]).size() / d.groupby("year").size() * 100).unstack(0)
