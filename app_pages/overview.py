import streamlit as st

from core import charts, data, ui


def page():
    R = data.results(); d = data.daily()
    clf, reg, naive = R["clf"][R["chosen_clf"]], R["reg"][R["chosen_reg"]], R["clf"]["Naive: same as today"]
    ui.header("Will tomorrow's air be bad? A one‑day warning for Indian cities",
              "Breathing Easier uses free government data to forecast tomorrow's air in five metros, so that people can act before a bad day instead of after it.")
    ui.chart(charts.aqi_strip(d), "strip")
    ui.source("CPCB hourly data, 2019–2025. Each stripe is one week, coloured by that week's typical Air Quality Index (AQI). White gaps mean the station had too few readings.")

    ui.kpis([
        ("Bad days caught early", ui.pct(clf["Recall"]), "Share of 'Poor or worse' days in 2024–2025 that got a warning the day before (recall)."),
        ("Warnings that were right", ui.pct(clf["Precision"]), "Of all warnings given in 2024–2025, the share followed by a 'Poor or worse' day (precision)."),
        ("Forecast error cut", f"{reg['Better than naive (%)']:.0f}%", "Lower PM2.5 error (RMSE) than simply saying 'tomorrow will be like today'."),
        ("City-days studied", f"{d.pm25.notna().sum():,}", "Days with a valid daily PM2.5 average across the five cities."),
    ])
    st.caption(f"Tested on 2024–2025, which the model never learned from. For fairness: just repeating today's status already catches {naive['Recall']:.0%} of bad days, "
               f"because bad days come in runs. The model's gain is fewer missed days ({clf['Missed bad days']:.0f} against {naive['Missed bad days']:.0f}) "
               f"and fewer false alarms ({clf['False alarms']:.0f} against {naive['False alarms']:.0f}).")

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
        ("It is easy to cheat by accident", "We trained on 2019–2023 and tested on 2024–2025, and only used what is known by the end of today."),
        ("Bad days are rare in the south", "We judge the model by bad days caught and false alarms, not by accuracy alone, and we say where it is not proven."),
    ]:
        st.markdown(f"- **{problem}.** {fix}")

    st.header("Read the full story")
    st.markdown("Use the menu on the left: **Dataset and workflow**, then **Model and method**, then **Results**. Go to the **Insights dashboard** to explore the data yourself.")
