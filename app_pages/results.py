import pandas as pd
import streamlit as st

from core import charts, data, ui
from core.config import BAD, BLUE, CITIES, GOOD, GREY, WARN


def _recall_tone(v):
    """Green: met the 80% target. Orange: 50% to 80%. Red: under 50%."""
    return GOOD if v >= .8 else WARN if v >= .5 else BAD


def _clean_test(N):
    """The 2026 tab. N is the content of model_results_2026.json."""
    new, old = N["result_2026"], N["result_2024_2025"]
    f, m, g, T = new["forecast"], new["warning model"], new["warning simple guess"], new["turning days"]
    st.markdown("We looked at the 2024–2025 results twice while building the model. So we locked everything, then tested **once** on 2026, a year we had never looked at. "
                "The models still learned from 2019–2023 only. The data runs from 1 January to 29 December 2026.")
    lo, hi = f["likely range"]; a, b = new["fewer mistakes, likely range"]
    cut, full = N["dropped_test_days"], N["result_2026_all_days"]; tested = [c for c in CITIES if c in N["city_warning"]]
    st.info(f"**Last {cut['count']} test days dropped.** After the test had been run, we dropped the last {cut['count']} test days of 2026 ({full['forecast']['days']:,} before, {f['days']:,} now): all {cut['by_city']['Mumbai']} days of Mumbai, and the last {cut['by_city']['Kolkata']} of Kolkata, from 29 November. "
            f"So this test covers four cities. On all days the result was almost the same: PM2.5 error {full['forecast']['better (%)']:.1f}% lower and {full['warning model']['recall']:.1%} of bad days caught.")
    ui.kpis([("PM2.5 error cut", f"{f['better (%)']:.0f}%", f"Lower error (RMSE) than the simple guess. Likely range {lo:.0f}% to {hi:.0f}%.", GOOD if f["better (%)"] >= 15 else WARN), ("Bad days caught", ui.pct(m["recall"]), f"Recall. Simple guess: {g['recall']:.0%}", _recall_tone(m["recall"])),
             ("Warnings that were right", ui.pct(m["precision"]), f"Precision. Simple guess: {g['precision']:.0%}"), ("Turning days caught", f"{T['warned']} of {T['turning days']}", "Days when the air went from fine to Poor. The simple guess can never catch these.", _recall_tone(T["warned"] / T["turning days"]))])
    st.caption("Green: target met, or at least 80% caught. Orange: 50% to 80%. Red: under 50%. Blue: no target was set.")
    line = lambda x: [f"{x['forecast']['better (%)']:.1f}%", f"{x['warning model']['recall']:.1%}", f"{x['warning simple guess']['recall']:.1%}", f"{x['warning model']['precision']:.1%}",
                      f"{x['warning simple guess']['precision']:.1%}", f"{x['warning model']['missed']} + {x['warning model']['false alarms']}", f"{x['warning simple guess']['missed']} + {x['warning simple guess']['false alarms']}"]
    names = ["PM2.5 forecast better than the simple guess", "Bad days caught: our model", "Bad days caught: simple guess", "Warnings right: our model", "Warnings right: simple guess",
             "Missed days + false alarms: our model", "Missed days + false alarms: simple guess"]
    ui.words(list(zip(names, line(old), line(new))), ["Measure", "2024–2025", "2026 clean test"])
    ui.meaning(f"**The PM2.5 forecast held up.** It beat the simple guess by {f['better (%)']:.0f}%, and even the low end of the likely range is {lo:.0f}%. "
               f"**The Poor-day warning got weaker.** It made {new['fewer mistakes than simple guess']} fewer mistakes than the simple guess, but the likely range runs from {-a:.0f} more to {b:.0f} fewer. So we cannot be sure it is really better.")
    st.subheader("City by city")
    w = pd.DataFrame(N["city_warning"]).T.reindex(tested)
    w.insert(0, "PM2.5 better by", pd.DataFrame(N["city_forecast"]).T["better (%)"])
    w = w[["PM2.5 better by", "days", "bad days", "caught", "caught by simple guess", "false alarms", "false alarms, simple guess", "recall"]]
    w.columns = ["PM2.5 better by", "Days", "Bad days", "Caught", "Caught (guess)", "False alarms", "False alarms (guess)", "Recall"]
    ui.table(w, {c: "{:.0f}" for c in w.columns} | {"PM2.5 better by": "{:.1f}%", "Recall": "{:.0%}"}, {"Recall": _recall_tone})
    st.caption("(guess) means the simple guess: tomorrow is the same as today. Mumbai is missing because its test days were dropped.")
    D, K, B = (w.loc[c] for c in ("Delhi", "Kolkata", "Bengaluru"))
    ui.meaning(f"**Delhi:** the model caught {D['Recall']:.0%} of bad days, but the simple guess caught almost as many ({D['Caught (guess)']:.0f} against {D['Caught']:.0f}). "
               f"**Kolkata:** it caught {K['Caught']:.0f} of {K['Bad days']:.0f} ({K['Recall']:.0%}), below our 80% target, so we no longer call the warning proven there. "
               f"**Bengaluru:** only {B['Caught']:.0f} of {B['Bad days']:.0f}. Do not rely on it there.")
    c = st.segmented_control("City", tested, default="Delhi", key="new_city") or "Delhi"
    Q = data.predictions_2026()
    ui.chart(charts.forecast(Q[Q.city == c]), "forecast_2026")
    ui.key()
    st.markdown(f"""
**Sensor problems in 2026**

- **Chennai:** the PM2.5 sensor was stuck for most of the year. In April it gave only 14 different values in 691 hours. Only {w.loc['Chennai', 'Days']:.0f} days could be scored, so Chennai was not really tested.
- **Mumbai:** no PM2.5 readings from June to September. Its other test days are in the 200 we dropped, so it is not tested in 2026.
""")
    ui.source("Notebook 6. Gaps in the chart are days without enough valid readings.")


def page():
    R = data.results(); P = data.predictions(); N = data.results_2026(); new = N["result_2026"]
    reg, clf, naive = R["reg"][R["chosen_reg"]], R["clf"][R["chosen_clf"]], R["clf"]["Naive: same as today"]
    ui.header("Results", "How the models did on years they never learned from: first 2024 and 2025, then a clean test on 2026.")
    lo, hi = R["ci_reg"]
    f, m = new["forecast"], new["warning model"]
    met = lambda ok, how="": f":green-badge[Met{how}]" if ok else ":red-badge[Not met]"
    ui.words([
        ("PM2.5 error at least 15% below the simple guess", f"{reg['Better than naive (%)']:.1f}% lower {met(reg['Better than naive (%)'] >= 15, ', narrowly')}", f"{f['better (%)']:.1f}% lower {met(f['better (%)'] >= 15)}"),
        ("Catch at least 80% of 'Poor or worse' days", f"{clf['Recall']:.1%} caught {met(clf['Recall'] >= .8)}", f"{m['recall']:.1%} caught {met(m['recall'] >= .8, ', narrowly')}")],
        ["Target set before modelling", "2024–2025", "2026 clean test"])
    t0, t1, t2, t3 = st.tabs(["2026 clean test", "PM2.5 forecast", "Poor-day warning", "Try the alarm level"])

    with t0:
        _clean_test(N)

    with t1:
        st.caption("This tab shows 2024–2025.")
        ui.kpis([("Typical error (RMSE)", f"{reg['RMSE (test)']:.1f} µg/m³", "Root mean squared error. Big misses count more."), ("Average miss (MAE)", f"{reg['MAE (test)']:.1f} µg/m³", "Mean absolute error."),
                 ("R²", f"{reg['R² (test)']:.2f}", "Share of the variation explained, across all five cities together."), ("PM2.5 error cut", f"{reg['Better than naive (%)']:.0f}%", f"Compared with the simple guess. Target: 15%. Likely range {lo:.0f}% to {hi:.0f}%.", GOOD if reg["Better than naive (%)"] >= 15 else WARN)])
        t = pd.DataFrame(R["reg"]).T
        ui.table(t, {c: "{:.2f}" for c in t.columns} | {"Better than naive (%)": "{:.1f}%"})
        ui.meaning(f"{R['chosen_reg']} is about {reg['Better than naive (%)']:.0f}% better than guessing \"same as today\". Re-drawing the test weeks 2,000 times gives a likely range of {lo:.0f}% to {hi:.0f}%. "
                   "So we are confident the model is better, but not that it is 15% better every year.")
        c = st.segmented_control("City", CITIES, default="Delhi", key="res_city") or "Delhi"
        ui.chart(charts.forecast(P[P.city == c]), "forecast")
        ui.key()
        scored = data.results_2026()["result_2024_2025"]["forecast"]["days"]
        st.caption(f"Drag the handles under the chart to zoom in. The daily charts leave out {scored - int(P.pm25_actual.notna().sum())} of the {scored:,} scored days, because no AQI was available for them."
                   + (" Mumbai's line ends on 14 June 2025, because we dropped the last 200 rows of the data." if c == "Mumbai" else ""))
        a, b = st.columns(2)
        with a:
            ui.chart(charts.actual_vs_forecast(P), "avf")
        with b:
            cr = pd.DataFrame(R["city_reg"]).T
            ui.chart(charts.grouped(cr[["RMSE naive", "RMSE model"]].rename(columns={"RMSE naive": "Simple guess", "RMSE model": "Our model"}), "Error by city (lower is better)", "RMSE (µg/m³)", [GREY, BLUE], ".1f", 460), "city_rmse")
        ui.meaning("Most dots sit near the line, so forecasts follow reality well. On the very worst days the forecast is usually too low: the model sees that air is bad, but not how extreme it will get.")

    with t2:
        st.caption("This tab shows 2024–2025.")
        ui.kpis([("Bad days caught", ui.pct(clf["Recall"]), f"Recall. Simple guess: {naive['Recall']:.0%}", _recall_tone(clf["Recall"])), ("Warnings that were right", ui.pct(clf["Precision"]), f"Precision. Simple guess: {naive['Precision']:.0%}"),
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
        st.subheader("City by city, 2024–2025")
        cc = pd.DataFrame(R["city_clf"]).T
        cc.columns = ["Test days", "Bad days", "Caught by model", "Caught by simple guess", "False alarms", "Recall", "Precision"]
        ui.table(cc, {c: "{:.0f}" for c in cc.columns[:5]} | {"Recall": "{:.0%}", "Precision": "{:.0%}"}, {"Recall": _recall_tone})
        south = cc.loc[["Chennai", "Bengaluru"]]
        T = R["turn"]
        ui.meaning(f"In these two years the warning worked for Delhi and Kolkata. **Kolkata did not hold up in 2026** (see the first tab). Chennai and Bengaluru had only {south['Bad days'].sum():.0f} bad days in two years and the model caught {south['Caught by model'].sum():.0f}. Mumbai had none. "
                   "So the warning is not proven in these three cities either.")
        ui.meaning(f"The most useful warning is when today is fine but tomorrow is not. That happened {T['turning_days']} times. The model warned before {T['caught']} of them ({T['caught'] / T['turning_days']:.0%}). "
                   "The simple guess can never warn before any of them.", "The hardest test")

    with t3:
        st.markdown("This tab uses 2024–2025. The model gives each day a probability. **You** decide how sure it must be before it warns. Move the slider and watch the trade-off.")
        a, b = st.columns([2, 1])
        level = a.slider("Warn when the probability is at least", 0.05, 0.99, round(R["alarm_level"], 3), 0.005, format="%.3f", key="alarm")
        pick = b.selectbox("City", ["All five cities"] + CITIES, key="alarm_city")
        Q = P if pick == "All five cities" else P[P.city == pick]
        s = data.scores(Q.poor_actual, Q.poor_probability >= level)
        ui.kpis([("Bad days caught", ui.pct(s["recall"]), None, _recall_tone(s["recall"]) if s["recall"] == s["recall"] else None), ("Warnings that were right", ui.pct(s["precision"]), None), ("Missed bad days", str(s["fn"]), None, BAD), ("False alarms", str(s["fp"]), None, WARN)])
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
