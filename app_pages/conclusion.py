import streamlit as st

from core import data, ui


def page():
    R = data.results(); clf, reg = R["clf"][R["chosen_clf"]], R["reg"][R["chosen_reg"]]; T = R["turn"]
    s = data.table("city_summary")["poor_or_worse_pct"]; k = data.table("kruskal")
    sea = k[(k["difference between"] == "season") & (k["p (Holm-corrected)"] < .05)]["effect size"] * 100
    L = data.table("lockdown"); L = L[(L.pollutant == "PM2.5") & L.window.str.contains("lockdown")]["change %"]
    ui.header("Conclusion and future scope", "Using only free, official data and light models, we can warn Delhi and Kolkata of most bad-air days one day ahead.")

    st.header("Key findings")
    ui.words([
        ("Delhi's problem is of a different size", f"{s['Delhi']:.0f}% of days were Poor or worse, against {s['Kolkata']:.0f}% in Kolkata, {s['Mumbai']:.0f}% in Mumbai and about 1% in Chennai and Bengaluru"),
        ("Bad air follows the calendar", f"Season explains {sea.min():.0f}–{sea.max():.0f}% of monthly variation everywhere except Chennai"),
        ("Less activity means cleaner air", f"PM2.5 was {-L.max():.0f}–{-L.min():.0f}% lower during the 2020 lockdown"),
        ("A one-day warning is possible for Delhi and Kolkata", f"Overall, {clf['Recall']:.0%} of bad days caught and {clf['Precision']:.0%} of warnings right in 2024–2025"),
        ("Sudden bad days are still hard", f"{T['caught'] / T['turning_days']:.0%} of 'fine today, Poor tomorrow' days were caught")], ["Finding", "Evidence"])

    st.header("What each user can do")
    st.markdown("""
| Who | What to do |
|---|---|
| **Pollution boards** (Delhi, Kolkata) | Issue the warning every night. Start dust and construction curbs before the bad day |
| **Delhi government** | Budget for dust control *and* smoke control. Each causes about half of the bad days |
| **Hospitals** | Plan staff and oxygen by season: Delhi October–May, Kolkata November–February |
| **Schools** | Decide outdoor sports from the daily alert |
| **Construction** | Move dusty work to the monsoon months, or to days without a warning |
| **Logistics** | Hand out masks and shorten rider shifts on alert days |
| **CPCB and state boards** | Automatically flag stuck or capped sensors |
""")
    ui.meaning("In Delhi more than half of all days are Poor, so this alert suits cheap steps such as masks and indoor sports. Costly steps such as shutting construction should wait for a stricter alert, which would be the next model to build.", "Match the action to the cost")

    a, b = st.columns(2)
    with a:
        st.header("What this project adds")
        st.markdown(f"""
- A clean seven-year daily dataset for five metros, built from official hourly files
- An open, repeatable method: five notebooks and this app
- A fair comparison with a simple guess, not just a high accuracy score
- A forecast with {reg['Better than naive (%)']:.0f}% lower error, and a tested warning for two cities
""")
        st.header("Future scope")
        st.markdown("""
- Add the weather department's next-day wind and rain forecast
- Test on 2026 data without changing anything
- Use several stations per city
- Build a "Very Poor" alert and a 2–3 day forecast
- Add satellite fire counts to capture crop burning
- Run it every night and send the alert by SMS or WhatsApp
""")
    with b:
        st.header("Limitations")
        st.markdown("""
- **One station per city.** Anand Vihar is a pollution hotspot and Colaba is by the sea. Results describe those places, not whole cities
- **No weather forecast.** This is probably why sudden changes are missed
- **The warning comes at the end of the day,** because it uses readings up to midnight
- **Not proven for Mumbai, Chennai and Bengaluru.** They had too few bad days in the test years
- **The PM2.5 target was met narrowly,** and the warning target turned out to be easy because bad days come in runs
- **The test years were looked at twice**
- **Our AQI is close to the official one but not identical,** because lead is not in the files
- **Patterns are not proof of cause**
""")
