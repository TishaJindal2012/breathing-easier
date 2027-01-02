import pandas as pd
import streamlit as st

from core import charts, data, ui
from core.config import AQI_EDGES, CITIES, NICE, STATIONS, band

STEPS = [("Collect", "35 hourly files from CPCB, 2019–2025"), ("Clean", "Remove sensor errors"), ("Make days", "Daily averages and AQI"), ("Explore", "Charts and tests"),
         ("Make clues", "31 features plus the city"), ("Train and choose", "On 2019–2023"), ("Test", "On 2024–2025, then once on 2026"), ("Use", "Forecast and warning")]


def page():
    d = data.daily()
    ui.header("Dataset and workflow", "Seven years of hourly readings from official government monitors, turned into one clean row per city per day.")
    ui.steps(STEPS)
    t1, t2, t3, t4 = st.tabs(["The dataset", "Cleaning", "Clues for the model", "First look at the data"])

    with t1:
        ui.kpis([("Source files", "35", "One file per station per year: 5 stations, 7 years."), ("Hourly rows", "306,840", "5 stations, every hour of 2019–2025."),
                 ("Daily rows", f"{len(d):,}", "One row per city per day, after dropping the last 200 rows."), ("Days with valid PM2.5", f"{d.pm25.notna().sum():,}", "At least 16 hours of readings.")])
        st.markdown("**Source:** Central Pollution Control Board (CPCB), Government of India, [CAAQMS Data Repository](https://airquality.cpcb.gov.in/ccr/). We chose one long-running automatic station per city.")
        ui.table(pd.DataFrame({"City": CITIES, "Station": [STATIONS[c] for c in CITIES], "Days with valid PM2.5": [int(d[d.city == c].pm25.notna().sum()) for c in CITIES]}), hide_index=True)
        st.subheader("What each reading means")
        ui.words([
            ("PM2.5", "µg/m³", "Fine dust and smoke. Our main target"), ("PM10", "µg/m³", "Coarser dust, includes road and construction dust"),
            ("NO2", "µg/m³", "Mostly from vehicles"), ("SO2", "µg/m³", "Mostly from burning coal and oil"), ("CO", "mg/m³", "From incomplete burning"),
            ("Ozone", "µg/m³", "Forms in sunlight from other gases"), ("NH3 (ammonia)", "µg/m³", "Farming, sewage and waste"),
            ("Humidity, wind speed, temperature", "%, m/s, °C", "Weather at the station")], ["Reading", "Unit", "In simple words"])
        st.subheader("How complete is it?")
        ui.chart(charts.heat(data.table("missing_by_year"), "PM2.5: % of hours with a reading", unit="% of hours", zmax=100, height=330), "missing")
        ui.meaning("The data is mostly complete. Mumbai has the biggest gaps: about half of 2019 is missing. Chennai has no temperature readings at all, so our model does not depend on temperature.")
        st.info("**Last 200 rows dropped.** Our professor asked us to drop the last 200 rows of the daily table (12,785 rows before, 12,585 now) and update every result. They were all Mumbai, 15 June to 31 December 2025. So Mumbai's data ends on 14 June 2025. The other four cities run to 31 December 2025.")
        with st.expander("Why Hyderabad is not here"):
            st.markdown("We also downloaded Zoo Park, Hyderabad. In all seven years its PM2.5 never goes above exactly 87 and its PM10 never above exactly 188. \"Poor\" air starts above 90 and 250, "
                        "so this station could never report a Poor day. That looks like a limit in the recorded data, not clean air, so we left it out.")

    with t2:
        st.markdown("We removed readings that **cannot be real**, and kept high readings that are real pollution.")
        log = data.table("cleaning_log"); log.index = [NICE.get(i, i) for i in log.index]
        ui.table(log, {c: "{:,.0f}" for c in log.columns if "%" not in c} | {"% removed": "{:.2f}%"})
        ui.source("Notebook 2. Number of hourly readings removed at each step.")
        st.markdown("""
| Step | Why |
|---|---|
| **Impossible values** go | A reading of 999.99 is the sensor's upper limit, not air |
| **Stuck sensors** go (same value for 12 hours or more) | Real air always changes a little. Chennai once showed the same PM2.5 for 295 hours |
| **One-hour spikes** go | Real pollution lasts for hours, electrical glitches do not |
| **Contradictions** go (PM2.5 above PM10) | PM10 already includes PM2.5, so it cannot be smaller |
| **Hours to days**, only with 16 or more valid hours | This is CPCB's own rule |
| **Last 200 daily rows** go (Mumbai, 15 June to 31 December 2025) | Our professor asked for this. We drop them before filling gaps, so nothing from those days leaks in |
| **Real peaks stay** | Diwali smoke is exactly what we want to predict |
""")
        st.subheader("Filling short gaps without peeking")
        m = data.table("missing_before_after"); m.index = [NICE.get(i, i) for i in m.index]
        ui.chart(charts.grouped(m.rename(columns={"missing before (%)": "Before filling", "missing after (%)": "After filling"}), "Missing days (%)", "% of days", ["#a9b1bb", "#257de0"], ".1f"), "gaps")
        ui.meaning("If a day is missing, we carry the last known value forward for at most 3 days. We never draw a line to the next known day, because that would use tomorrow's answer. "
                   "Filled values are used only as clues for the model. Charts, tests and targets use real measurements.")

    with t3:
        st.markdown("The model gets **31 numeric clues plus the city**, all known by the end of today. The calendar is the only thing we know in advance.")
        st.markdown("""
| Clue | Simple reason |
|---|---|
| Today's pollutants and AQI | Today's air is the best single hint about tomorrow's |
| This evening's readings (6 pm to midnight) | Fresher than the full-day average |
| PM2.5 of 1, 2, 3 and 7 days ago | Shows whether the air is getting better or worse |
| 3-, 7- and 14-day averages, 7-day variation | Shows the general level and how jumpy it is |
| Wind and humidity | Wind clears the air |
| Time of year (as a circle), weekend, Diwali | The circle makes December sit next to January |
| City | Each city has its own normal level |
""")
        e = data.table("evening_test")
        ui.meaning(f"The evening readings mattered most. Without them the forecast beats the simple guess by only {e.iloc[1, 2]:.0f}%. With them, by {e.iloc[0, 2]:.0f}%.", "The clue that changed the result")

    with t4:
        s = data.table("city_summary")
        s.columns = ["Days", "Average PM2.5", "Middle PM2.5", "Worst day", "Middle AQI", "Days above safe limit (%)", "Poor or worse (%)"]
        ui.table(s, "{:,.0f}", {"Average PM2.5": band, "Middle PM2.5": band, "Worst day": band, "Middle AQI": lambda v: band(v, AQI_EDGES)})
        ui.key()
        st.caption("The AQI column uses the AQI limits instead: Good up to 50, Satisfactory up to 100, Moderate up to 200, Poor up to 300, Very Poor up to 400.")
        ui.chart(charts.category_share(d), "share_eda")
        ui.chart(charts.month_heat(data.month_profile(d)), "month_eda")
        ui.meaning(f"Delhi's problem is of a different size: {s.loc['Delhi', 'Poor or worse (%)']:.0f}% of its days are Poor or worse, against {s.loc['Kolkata', 'Poor or worse (%)']:.0f}% in Kolkata "
                   f"and {s.loc['Mumbai', 'Poor or worse (%)']:.0f}% in Mumbai. In every city except Chennai, winter is clearly worse than the monsoon.")
        k = data.table("kruskal"); sea = k[k["difference between"] == "season"].set_index("data")["effect size"] * 100
        st.subheader("How much does the season explain?")
        ui.chart(charts.bars(sea, "Share of month-to-month PM2.5 variation explained by season (%)", "%", ".0f"), "season_effect")
        ui.source("Notebook 3, Kruskal–Wallis test on monthly averages (epsilon-squared). Chennai's result is not statistically significant after correction; the other four are.")
