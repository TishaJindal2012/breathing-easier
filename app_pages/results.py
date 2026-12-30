import pandas as pd
import streamlit as st

from core import charts, data, ui
from core.config import BLUE, CITIES, GREY


def page():
    R = data.results(); P = data.predictions()
    reg, clf, naive = R["reg"][R["chosen_reg"]], R["clf"][R["chosen_clf"]], R["clf"]["Naive: same as today"]
    ui.header("Results", "How the models did on 2024 and 2025, two years they never learned from.")
    lo, hi = R["ci_reg"]
    ui.words([
        ("PM2.5 error at least 15% below the simple guess", f"{reg['Better than naive (%)']:.1f}% lower", "Met, narrowly" if reg["Better than naive (%)"] >= 15 else "Not met"),
        ("Catch at least 80% of 'Poor or worse' days", f"{clf['Recall']:.1%} caught, {clf['Precision']:.1%} of warnings right", "Met" if clf["Recall"] >= .8 else "Not met")],
        ["Target set before modelling", "Result", "Outcome"])
    t1, t2, t3 = st.tabs(["PM2.5 forecast", "Poor-day warning", "Try the alarm level"])

    with t1:
        ui.kpis([("Typical error (RMSE)", f"{reg['RMSE (test)']:.1f} µg/m³", "Root mean squared error. Big misses count more."), ("Average miss (MAE)", f"{reg['MAE (test)']:.1f} µg/m³", "Mean absolute error."),
                 ("R²", f"{reg['R² (test)']:.2f}", "Share of the variation explained, across all five cities together."), ("Better than simple guess", f"{reg['Better than naive (%)']:.0f}%", f"Likely range {lo:.0f}% to {hi:.0f}%.")])
        t = pd.DataFrame(R["reg"]).T
        ui.table(t, {c: "{:.2f}" for c in t.columns} | {"Better than naive (%)": "{:.1f}%"})
        ui.meaning(f"{R['chosen_reg']} is about {reg['Better than naive (%)']:.0f}% better than guessing \"same as today\". Re-drawing the test weeks 2,000 times gives a likely range of {lo:.0f}% to {hi:.0f}%. "
                   "So we are confident the model is better, but not that it is 15% better every year.")
        c = st.segmented_control("City", CITIES, default="Delhi", key="res_city") or "Delhi"
        ui.chart(charts.forecast(P[P.city == c]), "forecast")
        st.caption("Drag the handles under the chart to zoom in. The daily charts leave out 6 of the 3,225 scored days, because no AQI was available for them.")
        a, b = st.columns(2)
        with a:
            ui.chart(charts.actual_vs_forecast(P), "avf")
        with b:
            cr = pd.DataFrame(R["city_reg"]).T
            ui.chart(charts.grouped(cr[["RMSE naive", "RMSE model"]].rename(columns={"RMSE naive": "Simple guess", "RMSE model": "Our model"}), "Error by city (lower is better)", "RMSE (µg/m³)", [GREY, BLUE], ".1f", 460), "city_rmse")
        ui.meaning("Most dots sit near the line, so forecasts follow reality well. On the very worst days the forecast is usually too low: the model sees that air is bad, but not how extreme it will get.")

    with t2:
        ui.kpis([("Bad days caught", ui.pct(clf["Recall"]), f"Recall. Simple guess: {naive['Recall']:.0%}"), ("Warnings that were right", ui.pct(clf["Precision"]), f"Precision. Simple guess: {naive['Precision']:.0%}"),
                 ("Accuracy", ui.pct(clf["Accuracy"]), f"Share of all days judged correctly. Simple guess: {naive['Accuracy']:.0%}"), ("ROC AUC", f"{clf['ROC AUC']:.3f}", "How well the model ranks bad days above fine days. 1 is perfect, 0.5 is a coin toss.")])
        pick = st.selectbox("City", ["All five cities"] + CITIES, key="cm_city")
        Q = P if pick == "All five cities" else P[P.city == pick]
        a, b = st.columns(2)
        with a:
            ui.chart(charts.confusion(data.scores(Q.poor_actual, Q.warning), f"Our model: {R['chosen_clf']}"), "cm_model")
        with b:
            ui.chart(charts.confusion(data.scores(Q.poor_actual, Q.naive_warning), "Simple guess: same as today"), "cm_naive")
        ui.meaning(f"Over two years our model misses {clf['Missed bad days']:.0f} bad days where the simple guess misses {naive['Missed bad days']:.0f}, and raises {clf['False alarms']:.0f} false alarms instead of {naive['False alarms']:.0f}. "
                   "Accuracy is high for both, because most days are fine. That is why we look at bad days caught first.")
        t = pd.DataFrame(R["clf"]).T
        ui.table(t, {c: "{:.1%}" for c in ["Recall", "Precision", "F1", "Accuracy"]} | {"ROC AUC": "{:.3f}", "Missed bad days": "{:.0f}", "False alarms": "{:.0f}"})
        st.subheader("Where it works, and where it is not proven")
        cc = pd.DataFrame(R["city_clf"]).T
        cc.columns = ["Test days", "Bad days", "Caught by model", "Caught by simple guess", "False alarms", "Recall", "Precision"]
        ui.table(cc, {c: "{:.0f}" for c in cc.columns[:5]} | {"Recall": "{:.0%}", "Precision": "{:.0%}"})
        south = cc.loc[["Chennai", "Bengaluru"]]
        T = R["turn"]
        ui.meaning(f"The warning works for Delhi and Kolkata. Chennai and Bengaluru had only {south['Bad days'].sum():.0f} bad days in two years and the model caught {south['Caught by model'].sum():.0f}. Mumbai had none. "
                   "So the warning is not proven in these three cities.")
        ui.meaning(f"The most useful warning is when today is fine but tomorrow is not. That happened {T['turning_days']} times. The model warned before {T['caught']} of them ({T['caught'] / T['turning_days']:.0%}). "
                   "The simple guess can never warn before any of them.", "The hardest test")

    with t3:
        st.markdown("The model gives each day a probability. **You** decide how sure it must be before it warns. Move the slider and watch the trade-off.")
        a, b = st.columns([2, 1])
        level = a.slider("Warn when the probability is at least", 0.05, 0.99, round(R["alarm_level"], 3), 0.005, format="%.3f", key="alarm")
        pick = b.selectbox("City", ["All five cities"] + CITIES, key="alarm_city")
        Q = P if pick == "All five cities" else P[P.city == pick]
        s = data.scores(Q.poor_actual, Q.poor_probability >= level)
        ui.kpis([("Bad days caught", ui.pct(s["recall"]), None), ("Warnings that were right", ui.pct(s["precision"]), None), ("Missed bad days", str(s["fn"]), None), ("False alarms", str(s["fp"]), None)])
        a, b, c = st.columns(3)
        with a:
            ui.chart(charts.confusion(s, "At this alarm level"), "cm_live")
        if Q.poor_actual.sum() >= 20:
            roc, pr = charts.curves(Q.poor_actual.values, Q.poor_probability.values, level)
            with b:
                ui.chart(roc, "roc")
            with c:
                ui.chart(pr, "pr")
        else:
            with b:
                st.info(f"{pick} had {int(Q.poor_actual.sum())} bad days in 2024–2025. That is too few to draw a reliable curve.")
        ui.meaning(f"A lower level catches more bad days but raises more false alarms. Our own level, {R['alarm_level']:.1%}, was fixed using 2021–2023 only. "
                   "Picking a \"better\" level here would be using hindsight, so treat this as a way to learn, not to tune.")
