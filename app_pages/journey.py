import streamlit as st

from core import charts, data, ui
from core.config import BLUE, GREY


def page():
    R = data.results(); e = data.table("evening_test"); clf = R["clf"][R["chosen_clf"]]
    N = data.results_2026(); new, city = N["result_2026"], N["city_warning"]; m, T = new["warning model"], new["turning days"]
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
                f"(error falls from {v.iloc[1]:.1f} to {v.iloc[0]:.1f} µg/m³), which supports it.")
    ui.meaning(f"To settle the doubt, we locked the models and tested them once on 2026. The PM2.5 forecast beat the simple guess by {new['forecast']['better (%)']:.0f}%, so that gain held up. "
               f"The bad-day warning got weaker: it caught {m['recall']:.0%} of bad days, against {clf['Recall']:.0%} before.", "The clean test")

    st.header("How the solution answers the problem")
    st.markdown(f"""
The question was whether a reliable warning is possible one day earlier with free public data. The honest answer is **partly**. In the 2026 clean test:

- **Tomorrow's PM2.5: yes.** The error is {new['forecast']['better (%)']:.0f}% lower than the simple guess.
- **Delhi's bad days: mostly.** The model caught {city['Delhi']['caught']:.0f} of {city['Delhi']['bad days']:.0f}. But the simple guess caught {city['Delhi']['caught by simple guess']:.0f}, because Delhi's bad days come in long runs.
- **Other cities: not yet.** In Kolkata it caught {city['Kolkata']['caught']:.0f} of {city['Kolkata']['bad days']:.0f}, below our target. Elsewhere it is weak or untested.
- **When the air turned from fine to Poor,** it warned {T['warned']} times out of {T['turning days']}. The simple guess can never do this, but it is still too few.
""")
