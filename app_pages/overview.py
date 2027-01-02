import streamlit as st

from core import charts, data, ui
from core.config import GOOD, WARN


def page():
    R = data.results(); d = data.daily()
    clf, reg = R["clf"][R["chosen_clf"]], R["reg"][R["chosen_reg"]]
    new = data.results_2026()["result_2026"]; f, m, g = new["forecast"], new["warning model"], new["warning simple guess"]
    ui.header("Will tomorrow's air be bad? A one‑day warning for Indian cities",
              "Breathing Easier uses free government data to forecast tomorrow's air in five metros, so that people can act before a bad day instead of after it.")
    ui.chart(charts.aqi_strip(d), "strip")
    ui.source("CPCB hourly data, 2019–2025. Each stripe is one week, coloured by that week's typical Air Quality Index (AQI). Blank gaps mean the station had too few readings.")

    ui.key("aqi")

    st.subheader("How bad is the air in each city?")
    ui.city_cards(d)
    st.caption("Average PM2.5 over 2019–2025 (Mumbai: until 14 June 2025), coloured by CPCB's daily limits. The thin strip shows how the city's days split between the six AQI categories. An average hides bad winters: Kolkata looks fine on average, but almost one day in five is Poor or worse.")

    st.subheader("Results on 2026, our clean test")
    ui.kpis([
        ("Forecast error cut", f"{f['better (%)']:.0f}%", f"Lower PM2.5 error (RMSE) than simply saying 'tomorrow will be like today'. In 2024–2025: {reg['Better than naive (%)']:.0f}%.", GOOD if f["better (%)"] >= 15 else WARN, "Target: 15%"),
        ("Bad days caught early", ui.pct(m["recall"]), f"Share of 'Poor or worse' days in 2026 that got a warning the day before (recall). In 2024–2025: {clf['Recall']:.0%}.", GOOD if m["recall"] >= .8 else WARN, "Target: 80%"),
        ("Warnings that were right", ui.pct(m["precision"]), f"Of all warnings given in 2026, the share followed by a 'Poor or worse' day (precision). In 2024–2025: {clf['Precision']:.0%}.", None, "No target set"),
        ("City-days tested", f"{f['days']:,}", f"PM2.5 forecasts we checked in 2026, in four cities. We dropped the last 200 test days, which included all of Mumbai. The study itself uses {d.pm25.notna().sum():,} city-days from 2019–2025.", None, "Four cities, 2026"),
    ])
    st.caption(f"Green means the target was met. We locked the models, then tested them once on 2026, a year we had never looked at. Afterwards we dropped the last 200 test days, so Mumbai is not in this test. For fairness: just repeating today's status already catches {g['recall']:.0%} of bad days, "
               f"because bad days come in runs. The PM2.5 forecast is clearly better than that simple guess. The warning is only slightly better ({m['missed'] + m['false alarms']} mistakes against {g['missed'] + g['false alarms']}), "
               "and we cannot be sure that gap is real. The Results page has the details, city by city.")

    st.header("The problem")
    st.markdown("""
Fine dust called **PM2.5** is so small that it passes through the lungs into the blood. India reports air quality as one number, the **AQI**. Above 200 it is called "Poor", and most people feel discomfort after long exposure.

Most action today is **reactive**. By the time a bad day is confirmed, people have already breathed it. So we asked:

> Can a city, hospital, school, construction firm or delivery company get a reliable warning **one day earlier**, using data the government already publishes?
""")
    ui.words([("City or pollution board", "Water sprinkling, traffic and construction curbs"), ("Hospitals", "Extra respiratory staff, nebulisers and oxygen"),
              ("Schools", "Move sports indoors, share mask advice"), ("Construction firms", "Move dusty work to another day"), ("Logistics and delivery", "Change shifts and routes, give riders masks")],
             ["Who", "What they could decide a day earlier"])

    st.header("Our objectives")
    a, b = st.columns(2)
    with a, st.container(border=True):
        st.markdown("**Forecast tomorrow's PM2.5**\n\nTarget: error at least 15% lower than saying \"tomorrow = today\".")
    with b, st.container(border=True):
        st.markdown("**Warn before 'Poor or worse' days**\n\nTarget: catch at least 80% of them, without too many false alarms.")
    st.markdown("We also wanted to know **why** the air turns bad: which city, season, pollutant and weather matter most.")

    st.header("What made it hard, and what we did")
    for problem, fix in [
        ("Sensors make mistakes", "Some got stuck on one number for days, others hit their upper limit. We removed readings that cannot be real, and kept real pollution peaks."),
        ("Bad days come in runs", "A lazy guess looks clever. So we always compare our model with that lazy guess, never with zero."),
        ("It is easy to cheat by accident", "We trained on 2019–2023, tested on 2024–2025, then locked everything and tested once on 2026. The model only uses what is known by the end of today."),
        ("Bad days are rare in the south", "We judge the model by bad days caught and false alarms, not by accuracy alone, and we say where it is not proven."),
    ]:
        st.markdown(f"- **{problem}.** {fix}")

    st.header("Read the full story")
    st.markdown("Use the menu on the left: **Dataset and workflow**, then **Model and method**, then **Results**. Go to the **Insights dashboard** to explore the data yourself.")
