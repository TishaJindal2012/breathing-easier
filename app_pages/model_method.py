import re

import pandas as pd
import streamlit as st

from core import charts, data, ui
from core.config import BLUE, GREY


def _validation():
    """Read the validation scores the notebook printed."""
    reg = {m[0].strip(): [float(x) for x in m[1].split(",")] for m in re.findall(r"^(.+?)\s+validation RMSE of each setting: \[(.+?)\]", data.log("regression"), re.M)}
    clf = {m[0].strip(): (float(m[1]), float(m[2])) for m in re.findall(r"^(.+?)\s+average precision on validation: ([\d.]+)\s+alarm level: ([\d.]+)", data.log("classification"), re.M)}
    return reg, clf


@st.cache_data(show_spinner="Training on 2019–2023 and testing on 2024–2025")
def _train():
    from core.model import train
    return train(data.daily())


def page():
    R = data.results(); reg, clf = _validation()
    ui.header("Model and method", "Two jobs, three types of model for each, and one strict rule: never let the model see the future.")

    st.header("Two jobs")
    a, b = st.columns(2)
    with a, st.container(border=True):
        st.markdown(f"**How much PM2.5 tomorrow?** (regression)\n\nThe answer is a number. Chosen model: **{R['chosen_reg']}**.")
    with b, st.container(border=True):
        st.markdown(f"**Will tomorrow be 'Poor or worse'?** (classification)\n\nThe answer is yes or no. Chosen model: **{R['chosen_clf']}**.")

    st.header("The models we compared")
    st.markdown("""
| Model | In simple words | Why we tried it |
|---|---|---|
| **Simple guess** (baseline) | Tomorrow will be the same as today | Any useful model must beat this |
| **Linear: Ridge / Logistic Regression** | Adds up the clues, each with its own weight | Simple, fast, easy to explain |
| **Random Forest** | 200 decision trees vote together | Finds patterns that are not straight lines |
| **Gradient Boosting** | Many small trees, each fixing the last one's mistakes | Often the strongest on tables of data |
""")

    st.header("Training, validation and testing")
    st.markdown("Shuffling the days would put Tuesday in training and Wednesday in testing. Neighbouring days are alike, so that would be cheating. We split by **time** instead.")
    rows = [("Check 1", "2019–2020", "2021"), ("Check 2", "2019–2021", "2022"), ("Check 3", "2019–2022", "2023"), ("First test", "2019–2023", "2024–2025"), ("Clean test, run once", "2019–2023 (same models)", "2026")]
    ui.words(rows, ["Stage", "Learn from", "Predict"])
    st.markdown("Every choice (model, settings, alarm level) was made on **checks 1 to 3**. The test years only measure the result.")

    st.header("How we chose")
    a, b = st.columns(2)
    with a:
        s = pd.Series({n: min(v) for n, v in reg.items()}).sort_values()
        ui.chart(charts.bars(s, "PM2.5 forecast: error on 2021–2023", "RMSE in µg/m³ (lower is better)", ".2f", [BLUE if n == R["chosen_reg"] else GREY for n in s.index], 260), "val_reg")
    with b:
        s = pd.Series({n: v[0] for n, v in clf.items()}).sort_values(ascending=False)
        ui.chart(charts.bars(s, "Poor-day warning: score on 2021–2023", "Average precision (higher is better)", ".3f", [BLUE if n == R["chosen_clf"] else GREY for n in s.index], 260), "val_clf")
    ui.meaning("The three models are close. For warnings, plain Logistic Regression did as well as the complex models, so the simplest one won. It is also the easiest to explain to a city official.")

    with st.expander("Settings we tried (model parameters)"):
        ui.words([
            ("PM2.5 forecast", "Ridge", "alpha: 1, 30, 300", str(reg["Linear (Ridge)"])),
            ("PM2.5 forecast", "Random Forest", "200 trees, 40% of clues per split, smallest leaf: 3, 8, 15 days", str(reg["Random Forest"])),
            ("PM2.5 forecast", "Gradient Boosting", "learning rate 0.03; (trees, leaves): (150, 8), (300, 8), (200, 16)", str(reg["Gradient Boosting"])),
            ("Poor-day warning", "Logistic Regression", "C: 0.01, 0.1, 1; bad days weighted up", f"best {clf['Logistic Regression'][0]:.3f}"),
            ("Poor-day warning", "Random Forest", "200 trees, smallest leaf: 3, 8, 15 days; bad days weighted up", f"best {clf['Random Forest'][0]:.3f}"),
            ("Poor-day warning", "Gradient Boosting", "learning rate 0.03; (trees, leaves): (100, 8), (200, 8), (150, 16)", f"best {clf['Gradient Boosting'][0]:.3f}"),
        ], ["Job", "Model", "Settings tried", "Validation result"])
        st.caption("Regression results are RMSE for each setting in order. Classification results are average precision.")
    st.markdown(f"""
**The alarm level.** The model gives a probability, and we must decide when to warn. Missing a bad day is worse than a false alarm. So we took the highest level that still caught at least 85% of bad days in the validation years: **{R['alarm_level']:.0%}**.
""")

    st.header("What the models rely on")
    st.markdown("We shuffle one group of clues at a time and see how much worse the model gets. A big drop means the model needed that group.")
    a, b = st.columns(2)
    with a:
        ui.chart(charts.bars(pd.Series(R["imp_r"]), "PM2.5 forecast", "Extra error (µg/m³) when shuffled", height=310), "imp_r")
    with b:
        ui.chart(charts.bars(pd.Series(R["imp_c"]), "Poor-day warning", "Loss of average precision when shuffled", height=310), "imp_c")
    ui.meaning("Recent air carries almost all the information. Today's wind and season add very little once we know today's pollution. What is missing is tomorrow's weather, which this dataset does not contain.")

    st.header("Train it yourself")
    st.markdown("This button trains the warning model from the daily data, right here, with the same steps as our notebook. It should give the same result.")
    if st.button("Train the warning model", type="primary", icon=":material/play_arrow:"):
        m = _train(); saved = R["clf"][R["chosen_clf"]]
        ui.kpis([("Bad days caught", ui.pct(m["recall"], 1), f"Notebook: {saved['Recall']:.1%}"), ("Warnings that were right", ui.pct(m["precision"], 1), f"Notebook: {saved['Precision']:.1%}"),
                 ("Missed bad days", str(m["fn"]), f"Notebook: {saved['Missed bad days']:.0f}"), ("False alarms", str(m["fp"]), f"Notebook: {saved['False alarms']:.0f}")])
        same = (m["fn"], m["fp"]) == (int(saved["Missed bad days"]), int(saved["False alarms"]))
        st.markdown(f"Learned from {m['n_train']:,} days, tested on {m['n_test']:,}. Best setting: C = {m['C']}. Alarm level: {m['alarm_level']:.1%}.")
        (st.success if same else st.warning)("Matches the notebook exactly." if same else "Slightly different from the notebook. A different library version can cause this.")
