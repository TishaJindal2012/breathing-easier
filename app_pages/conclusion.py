import streamlit as st

from core import data, ui


def page():
    R = data.results(); clf, reg = R["clf"][R["chosen_clf"]], R["reg"][R["chosen_reg"]]
    N = data.results_2026(); new, city = N["result_2026"], N["city_warning"]; f, m, T = new["forecast"], new["warning model"], new["turning days"]
    s = data.table("city_summary")["poor_or_worse_pct"]; k = data.table("kruskal")
    sea = k[(k["difference between"] == "season") & (k["p (Holm-corrected)"] < .05)]["effect size"] * 100
    L = data.table("lockdown"); L = L[(L.pollutant == "PM2.5") & L.window.str.contains("lockdown")]["change %"]
    ui.header("Conclusion and future scope", "With free, official data we can forecast tomorrow's PM2.5 better than a simple guess. The bad-day warning catches most bad days in Delhi, but it is not yet reliable in other cities.")

    st.header("Key findings")
    ui.words([
        ("Delhi's problem is of a different size", f"{s['Delhi']:.0f}% of days were Poor or worse, against {s['Kolkata']:.0f}% in Kolkata, {s['Mumbai']:.0f}% in Mumbai and about 1% in Chennai and Bengaluru"),
        ("Bad air follows the calendar", f"Season explains {sea.min():.0f}–{sea.max():.0f}% of monthly variation everywhere except Chennai"),
        ("Less activity means cleaner air", f"PM2.5 was {-L.max():.0f}–{-L.min():.0f}% lower during the 2020 lockdown"),
        ("Tomorrow's PM2.5 can be forecast", f"Error {reg['Better than naive (%)']:.0f}% lower than the simple guess in 2024–2025, and {f['better (%)']:.0f}% lower in the 2026 clean test"),
        ("The bad-day warning is useful in Delhi, not proven elsewhere", f"In 2026 it caught {city['Delhi']['recall']:.0%} of bad days in Delhi but only {city['Kolkata']['recall']:.0%} in Kolkata. Overall {m['recall']:.0%}, down from {clf['Recall']:.0%} in 2024–2025"),
        ("Sudden bad days are still hard", f"{T['warned'] / T['turning days']:.0%} of 'fine today, Poor tomorrow' days were caught in 2026")], ["Finding", "Evidence"])

    st.header("What each user can do")
    st.markdown("""
| Who | What to do |
|---|---|
| **Pollution board, Delhi** | Use the nightly warning as an extra signal, next to today's AQI. Start low-cost dust control before the bad day |
| **Pollution boards, other cities** | Run the warning as a trial only, until it catches more bad days |
| **Delhi government** | Budget for dust control *and* smoke control. Each causes about half of the bad days |
| **Hospitals** | Plan staff and oxygen by season: Delhi October–May, Kolkata November–February |
| **Schools** | Decide outdoor sports from the daily alert |
| **Construction** | Move dusty work to the monsoon months, or to days without a warning |
| **Logistics** | Hand out masks and shorten rider shifts on alert days |
| **CPCB and state boards** | Automatically flag stuck or capped sensors |
""")
    ui.meaning("Use the alert for decisions in Delhi only. Elsewhere it is still a trial. In Delhi more than half of all days are Poor, so this alert suits cheap steps such as masks and indoor sports. Costly steps such as shutting construction should wait for a stricter alert, which would be the next model to build.", "Match the action to the cost")

    a, b = st.columns(2)
    with a:
        st.header("What this project adds")
        st.markdown(f"""
- A clean seven-year daily dataset for five metros, built from official hourly files
- An open, repeatable method: six notebooks and this app
- A fair comparison with a simple guess, not just a high accuracy score
- A forecast with {f['better (%)']:.0f}% lower error on a year nobody had looked at
- An open account of where the warning falls short
""")
        st.header("Future scope")
        st.markdown("""
- Add the weather department's next-day wind and rain forecast, to catch sudden bad days
- Test every new version on live forecasts, because 2026 has now been seen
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
- **The warning is not proven outside Delhi.** Kolkata fell below our target in 2026, Bengaluru and Chennai had few bad days and caught few, and Mumbai was not tested
- **In 2026 the warning may be no better than the simple guess.** Its lead is small and could be chance
- **The 2024–2025 results were looked at twice.** The 2026 test was run once
- **Sensors failed in 2026.** Chennai's was stuck most of the year, and Mumbai's was silent from June to September
- **Mumbai's 2025 data is short.** It ends on 14 June, because we dropped the last 200 rows as our professor asked
- **Mumbai is not in the 2026 test.** After the test we also dropped its last 200 days: all of Mumbai, and Kolkata from 29 November. The result hardly changed
- **Our AQI is close to the official one but not identical,** because lead is not in the files
- **Patterns are not proof of cause**
""")
