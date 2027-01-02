"""Loads the project's saved data and results. Everything shown in the app starts here."""
import json

import numpy as np
import pandas as pd
import streamlit as st

from core.config import AQI_CATS, CITIES, DATA, SEASON, SEASONS


@st.cache_data(show_spinner="Loading daily data")
def daily() -> pd.DataFrame:
    """One row per city per day, 2019-2025, without the last 200 rows (output of Notebook 2)."""
    d = pd.read_csv(DATA / "aq_daily_clean.csv.gz", parse_dates=["date"])
    d["year"], d["month"] = d.date.dt.year, d.date.dt.month
    d["season"] = pd.Categorical(d.month.map(SEASON), SEASONS, ordered=True)
    d["category"] = pd.Categorical(d.category, AQI_CATS, ordered=True)
    return d


@st.cache_data
def predictions() -> pd.DataFrame:
    """The model's real forecasts for 2024-2025 (output of Notebook 4), plus what was known on the day itself."""
    p = pd.read_csv(DATA / "predictions_2024_2025.csv", parse_dates=["date", "target_date"])
    today = daily()[["city", "date", "pm25", "pm25_f", "pm25_eve", "aqi", "aqi_f", "category", "dominant", "ws", "rh"]]
    p = p.merge(today, on=["city", "date"], how="left")
    p["naive_warning"] = (p.aqi_f > 200).astype(int)      # "tomorrow will be like today"
    return p


@st.cache_data
def results() -> dict:
    return json.loads((DATA / "model_results.json").read_text(encoding="utf-8"))


@st.cache_data
def results_2026() -> dict:
    """The clean test (Notebook 6): the same locked models, run once on 2026."""
    return json.loads((DATA / "model_results_2026.json").read_text(encoding="utf-8"))


@st.cache_data
def predictions_2026() -> pd.DataFrame:
    p = pd.read_csv(DATA / "predictions_2026.csv", parse_dates=["target_date"])
    return p.rename(columns={"actual": "poor_actual", "probability": "poor_probability", "naive": "naive_warning"})


@st.cache_data
def _tables() -> dict:
    return json.loads((DATA / "notebook_tables.json").read_text(encoding="utf-8"))


def table(key: str) -> pd.DataFrame:
    """A results table exactly as printed in a notebook."""
    t = _tables()[key]
    d = pd.DataFrame(t["rows"], columns=t["columns"])
    first = d.columns[0]
    if pd.api.types.is_numeric_dtype(d[first]):           # a plain 0, 1, 2 row number
        return d.drop(columns=first)
    return d.set_index(first).rename_axis(None)


def log(key: str) -> str:
    return _tables()["validation_log"][key]


def scores(y, flag) -> dict:
    """Counts and rates for a yes/no warning."""
    y, flag = np.asarray(y).astype(int), np.asarray(flag).astype(int)
    tp, fp = int(((y == 1) & (flag == 1)).sum()), int(((y == 0) & (flag == 1)).sum())
    fn, tn = int(((y == 1) & (flag == 0)).sum()), int(((y == 0) & (flag == 0)).sum())
    div = lambda a, b: a / b if b else np.nan
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, recall=div(tp, tp + fn), precision=div(tp, tp + fp), accuracy=div(tp + tn, len(y)))


def weather_correlation(d: pd.DataFrame, remove_season: bool) -> pd.DataFrame:
    """Spearman correlation of PM2.5 with weather, same method as Notebook 3."""
    cols = {"ws": "Wind speed", "rh": "Humidity", "temp": "Temperature"}
    out = pd.DataFrame(index=CITIES, columns=list(cols.values()), dtype=float)
    for c, g in d.groupby("city"):
        for w, name in cols.items():
            pair = g[["pm25", w]]
            if len(pair.dropna()) < 300:
                continue
            if remove_season:
                pair = pd.DataFrame({v: g[v] - g.groupby(["year", "month"])[v].transform("median") for v in ["pm25", w]})
            out.loc[c, name] = pair.dropna().corr("spearman").iloc[0, 1]
    return out


def month_profile(d: pd.DataFrame) -> pd.DataFrame:
    t = d.pivot_table(index="city", columns="month", values="pm25")
    return t.reindex([c for c in CITIES if c in t.index])
