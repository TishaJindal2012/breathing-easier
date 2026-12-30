import streamlit as st

from core import charts, data, ui
from core.config import BLUE, GREY


def page():
    R = data.results(); e = data.table("evening_test"); T = R["turn"]
    clf, naive = R["clf"][R["chosen_clf"]], R["clf"]["Naive: same as today"]
    ui.header("How we tackled it", "The problems we hit, the choices we made, and what made the model better.")

    st.header("Problems we found in the data")
    st.markdown("""
| What we found | What we decided |
|---|---|
| Hyderabad's station never goes above exactly 87 (PM2.5) and 188 (PM10) in seven years | Left the city out. Its data could never show a Poor day |
| Chennai's PM2.5 sensor repeated one value for 295 hours | Removed any value repeated for 12 hours or more |
| Mumbai's wind sensor showed about 26 m/s through most of 2019 | Removed wind above 15 m/s, and warn readers about Mumbai's wind results |
| PM2.5 sometimes higher than PM10, which is impossible | Removed both, because we cannot tell which one is wrong |
| Chennai has no temperature, Kolkata only from mid-2022 | Did not use temperature in the model |
| Many "outliers" are real smog and Diwali days | Kept them. They are what we want to predict |
""")

    st.header("Choices that kept us honest")
    st.markdown("""
- **Beat a simple guess, not zero.** "Tomorrow = today" is a strong rival, because bad days come in runs.
- **Split by time.** Train on the past, test on the future, never shuffle.
- **Fill gaps from the past only.** Otherwise the model peeks at the answer.
- **Test monthly or weekly averages, not single days.** Neighbouring days are alike, so 365 days are not 365 separate facts.
- **Choose the model before looking at the test years.**
""")

    st.header("What made the model better")
    s = e["Better than naive on test (%)"]; s.index = ["With evening readings", "Without evening readings"]
    ui.chart(charts.bars(s, "How much better than the simple guess? (%)", "% lower error on 2024–2025", ".1f", [BLUE, GREY], 220), "evening")
    ui.meaning(f"Our first version used daily averages only and was about {s.iloc[1]:.0f}% better than the simple guess. A daily average hides how the day ended. Adding the readings from 6 pm to midnight more than doubled the gain, to {s.iloc[0]:.0f}%.", "The turning point")
    v = e["RMSE (validation)"]
    st.markdown(f"**To be open about it:** we added the evening readings after seeing the first test result, so the test years were looked at twice. The same gain appears in the 2021–2023 checks "
                f"(error falls from {v.iloc[1]:.1f} to {v.iloc[0]:.1f} µg/m³), which supports it. A fresh test on 2026 data would be the cleanest proof.")

    st.header("How the solution answers the problem")
    st.markdown(f"""
The question was whether a reliable warning is possible one day earlier with free public data. For **Delhi and Kolkata, yes**:

- Across the five cities, {clf['Recall']:.0%} of bad days get a warning the night before, and {clf['Precision']:.0%} of warnings are right.
- Compared with the simple guess, there are {naive['Missed bad days'] - clf['Missed bad days']:.0f} fewer missed bad days and {naive['False alarms'] - clf['False alarms']:.0f} fewer false alarms in two years.
- When the air turned from fine to Poor, the model warned {T['caught']} times out of {T['turning_days']}. The simple guess can never do this.
""")
