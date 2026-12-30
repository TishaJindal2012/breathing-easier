"""The clues given to the model. Same code as Notebook 4, section 1.

Rule: at the end of today we may only use what is known today. The calendar is the one exception.
"""
import numpy as np
import pandas as pd

EVENING = ["pm25_eve", "pm10_eve", "no2_eve", "ws_eve", "rh_eve"]
DIWALI = pd.to_datetime(["2019-10-27", "2020-11-14", "2021-11-04", "2022-10-24", "2023-11-12", "2024-10-31", "2025-10-20"])


def build(daily: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (sorted daily data, feature table) with matching rows."""
    df = daily.sort_values(["city", "date"]).reset_index(drop=True)
    g = df.groupby("city")
    X = pd.DataFrame(index=df.index)
    for c in ["pm25", "pm10", "no2", "so2", "co_8h", "o3_8h", "nh3", "aqi", "rh", "ws"]:
        X[c] = df[c + "_f"]
    for c in EVENING:
        X[c] = df[c].fillna(X[c.replace("_eve", "")])     # evening missing: use the day's average
    X["eve_vs_day"] = X.pm25_eve - X.pm25
    for k in [1, 2, 3, 7]:
        X[f"pm25_lag{k}"] = g.pm25_f.shift(k)
    for w in [3, 7, 14]:
        X[f"pm25_avg{w}"] = g.pm25_f.transform(lambda s: s.rolling(w, min_periods=max(2, w // 2)).mean())
    X["pm25_std7"] = g.pm25_f.transform(lambda s: s.rolling(7, min_periods=4).std())
    X["pm25_change"] = X.pm25 - X.pm25_lag1
    X["ws_change"] = X.ws - g.ws_f.shift(1)
    X["aqi_avg3"] = g.aqi_f.transform(lambda s: s.rolling(3, min_periods=2).mean())
    tomorrow = df.date + pd.Timedelta(days=1)
    angle = 2 * np.pi * tomorrow.dt.dayofyear / 365.25
    X["season_sin"], X["season_cos"] = np.sin(angle), np.cos(angle)
    X["weekend"] = (tomorrow.dt.dayofweek >= 5).astype(int)
    X["diwali"] = tomorrow.isin([d + pd.Timedelta(days=k) for d in DIWALI for k in (0, 1, 2)]).astype(int)
    X["city"] = df.city
    return df, X
