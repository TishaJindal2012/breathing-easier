"""Run from the repository root:  python -m pytest -q
Checks that every page opens without errors and that the app's numbers equal the notebooks' numbers."""
import sys
import tomllib
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import data                                       # noqa: E402
from core.config import AQI_CATS, AQI_COLOR, AQI_INK, CITIES, band   # noqa: E402

PAGES = ["overview", "data_workflow", "model_method", "results", "dashboard", "journey", "conclusion"]


def open_page(name):
    return AppTest.from_string(f"import sys; sys.path.insert(0, {str(ROOT)!r})\nfrom app_pages import {name}\n{name}.page()", default_timeout=120).run()


def test_whole_app_starts():
    assert not AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=120).run().exception


@pytest.mark.parametrize("name", PAGES)
def test_page_opens(name):
    assert not open_page(name).exception


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_theme_text_is_readable(mode):
    """Both themes need text that stands out clearly from both backgrounds (contrast of 7 or more)."""
    theme = tomllib.loads((ROOT / ".streamlit/config.toml").read_text())["theme"][mode]

    def brightness(colour):
        rgb = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
        return .2126 * r + .7152 * g + .0722 * b

    for background in ("backgroundColor", "secondaryBackgroundColor"):
        low, high = sorted([brightness(theme["textColor"]), brightness(theme[background])])
        assert (high + .05) / (low + .05) >= 7


def test_harm_colours_follow_the_official_limits():
    """On days when PM2.5 sets the AQI, our PM2.5 colour must be the day's official category. Text must be readable on every colour."""
    d = data.daily(); d = d[(d.dominant == "pm25") & d.pm25.notna() & d.category.notna()]
    assert len(d) > 2500 and (d.pm25.map(band).map(dict(enumerate(AQI_CATS))) == d.category.astype(str)).mean() > .99   # the rest sit exactly on a limit and differ by rounding
    assert [band(v) for v in (0, 30, 31, 60, 90, 120, 250, 251)] == [0, 0, 1, 1, 2, 3, 4, 5] and band(float("nan")) is None

    def brightness(colour):
        rgb = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
        return .2126 * r + .7152 * g + .0722 * b

    for colour, ink in zip(AQI_COLOR, AQI_INK):
        low, high = sorted([brightness(colour), brightness(ink)])
        assert (high + .05) / (low + .05) >= 4.5, colour


def test_live_training_matches_notebook():
    at = open_page("model_method"); at.button[0].click().run()
    assert not at.exception and at.success and "exactly" in at.success[0].value


@pytest.mark.parametrize("city", CITIES)
def test_dashboard_filters(city):
    at = open_page("dashboard")
    at.multiselect(key="f_city").set_value([city]).run(); assert not at.exception
    at.slider(key="f_years").set_value((2020, 2020)).run(); assert not at.exception
    at.multiselect(key="f_season").set_value(["Monsoon"]).run(); assert not at.exception
    for kind in at.selectbox(key="rp_kind").options:
        at.selectbox(key="rp_city").set_value(city); at.selectbox(key="rp_kind").set_value(kind).run(); assert not at.exception


def test_dashboard_every_reading_and_empty_filters():
    at = open_page("dashboard")
    for x in ["pm10", "no2", "co", "o3", "so2", "nh3", "ws", "rh", "temp"]:
        at.selectbox(key="sc_x").set_value(x).run(); assert not at.exception, x
    at.toggle(key="deseason").set_value(True).run(); assert not at.exception
    at.toggle(key="only_poor").set_value(False).run(); assert not at.exception
    at.multiselect(key="f_city").set_value([]).run(); assert not at.exception and at.warning


@pytest.mark.parametrize("city", ["All five cities"] + CITIES)
def test_results_city_choices(city):
    at = open_page("results")
    at.selectbox(key="cm_city").set_value(city); at.selectbox(key="alarm_city").set_value(city)
    for level in (0.05, 0.5, 0.99):
        at.slider(key="alarm").set_value(level).run(); assert not at.exception


def test_warnings_match_notebook():
    p, r = data.predictions(), data.results()
    for flag, name in ((p.warning, r["chosen_clf"]), (p.naive_warning, "Naive: same as today"), (p.poor_probability >= round(r["alarm_level"], 3), r["chosen_clf"])):
        s, want = data.scores(p.poor_actual, flag), r["clf"][name]
        assert (s["fn"], s["fp"]) == (want["Missed bad days"], want["False alarms"])
        assert s["recall"] == pytest.approx(want["Recall"]) and s["precision"] == pytest.approx(want["Precision"])
    for c, want in r["city_clf"].items():
        s = data.scores(p[p.city == c].poor_actual, p[p.city == c].warning)
        assert (s["tp"], s["fp"]) == (want["caught by model"], want["false alarms"])


def test_forecast_error_matches_notebook():
    """Five test days have PM2.5 but no AQI. The notebook scored them, but its predictions file leaves them out."""
    r = data.results(); d = data.daily(); rmse = lambda a, b: ((a - b) ** 2).mean() ** .5
    tomorrow = (d.date + pd.Timedelta(days=1)).dt.year
    full = d[d.pm25_f.notna() & d.aqi_f.notna() & d.pm25_next.notna() & tomorrow.between(2024, 2025)]
    assert rmse(full.pm25_next, full.pm25_f) == pytest.approx(r["reg"]["Naive: tomorrow = today"]["RMSE (test)"], rel=1e-9)
    p = data.predictions().dropna(subset=["pm25_actual"])
    assert len(full) - len(p) == 5
    assert rmse(p.pm25_actual, p.pm25_forecast) == pytest.approx(r["reg"][r["chosen_reg"]]["RMSE (test)"], rel=2e-3)


def test_2026_matches_notebook():
    """The 2026 numbers, worked out again from the saved forecasts, must equal Notebook 6."""
    p, r = data.predictions_2026(), data.results_2026(); q = p.dropna(subset=["poor_actual"]); new = r["result_2026"]
    for col, name in (("warning", "warning model"), ("naive_warning", "warning simple guess")):
        s, want = data.scores(q.poor_actual, q[col]), new[name]
        assert (s["tp"], s["fn"], s["fp"]) == (want["caught"], want["missed"], want["false alarms"]) and s["recall"] == pytest.approx(want["recall"])
    for c, want in r["city_warning"].items():
        s = data.scores(q[q.city == c].poor_actual, q[q.city == c].warning)
        assert (s["tp"], s["fp"]) == (want["caught"], want["false alarms"])
    assert ((q.poor_probability >= data.results()["alarm_level"]) == (q.warning == 1)).all()
    f = p.dropna(subset=["pm25_actual"])
    assert len(f) == new["forecast"]["days"] == 1218 - 200 and ((f.pm25_actual - f.pm25_forecast) ** 2).mean() ** .5 == pytest.approx(new["forecast"]["RMSE model"])


def test_last_200_test_days_of_2026_are_dropped():
    """The clean test had 1,218 scored days. The last 200 (Kolkata from 29 November, and all of Mumbai) were dropped."""
    p, r = data.predictions_2026(), data.results_2026()
    assert r["result_2026_all_days"]["forecast"]["days"] - r["result_2026"]["forecast"]["days"] == r["dropped_test_days"]["count"] == sum(r["dropped_test_days"]["by_city"].values()) == 200
    assert "Mumbai" not in set(p.city) and p[p.city == "Kolkata"].target_date.max() < pd.Timestamp("2026-11-29")


@pytest.mark.parametrize("city", [c for c in CITIES if c != "Mumbai"])
def test_2026_city_choices(city):
    at = open_page("results"); at.segmented_control(key="new_city").set_value(city).run(); assert not at.exception


def test_last_200_rows_are_dropped():
    """The full table had 12,785 rows. The last 200 (Mumbai, 15 June to 31 December 2025) were dropped."""
    d = data.daily()
    assert len(d) == 12785 - 200 and d[d.city == "Mumbai"].date.max() == pd.Timestamp("2025-06-14")
    assert all(d[d.city == c].date.max() == pd.Timestamp("2025-12-31") for c in CITIES if c != "Mumbai")


def test_city_summary_matches_notebook():
    d, t = data.daily(), data.table("city_summary")
    for c in CITIES:
        g = d[d.city == c]
        assert g.pm25.count() == t.loc[c, "days"] and g.pm25.mean() == pytest.approx(t.loc[c, "mean_pm25"], abs=.051)
        assert g.poor.mean() * 100 == pytest.approx(t.loc[c, "poor_or_worse_pct"], abs=.051)


def test_weather_correlation_matches_notebook():
    d = data.daily(); raw, adj = data.weather_correlation(d, False), data.weather_correlation(d, True)
    assert raw.loc["Delhi", "Temperature"] == pytest.approx(-.55, abs=.006) and adj.loc["Delhi", "Temperature"] == pytest.approx(.01, abs=.006)
    assert raw.loc["Kolkata", "Wind speed"] == pytest.approx(-.54, abs=.006) and adj.loc["Bengaluru", "Humidity"] == pytest.approx(-.41, abs=.006)
