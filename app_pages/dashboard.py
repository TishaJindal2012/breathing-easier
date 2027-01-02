import pandas as pd
import streamlit as st

from core import charts, data, ui
from core.config import AQI_CATS, AQI_COLOR, AQI_EDGES, BAD, CITIES, GOOD, GREY, NICE, SAFE_PM25, SEASONS, WARN, band


def _share_tone(share):
    """Colour for a share of bad days. Green: under 5%. Orange: 5% to 20%. Red: above 20%."""
    return None if share != share else GOOD if share < .05 else WARN if share <= .2 else BAD


def _filters(d):
    with st.sidebar:
        st.subheader("Filters")
        cities = st.multiselect("Cities", CITIES, default=CITIES, key="f_city")
        years = st.slider("Years", 2019, 2025, (2019, 2025), key="f_years")
        seasons = st.multiselect("Seasons", SEASONS, default=SEASONS, key="f_season", help="Winter: Dec–Feb. Summer: Mar–May. Monsoon: Jun–Sep. Post-monsoon: Oct–Nov.")
        st.caption("Filters change the numbers at the top and the tabs marked 'filtered'.")
    return d[d.city.isin(cities) & d.year.between(*years) & d.season.isin(seasons)]


def _replay(P, level):
    st.markdown("Go back to any day in 2024 or 2025. See what the model knew that night, what it said, and what really happened.")
    a, b, c = st.columns([1, 1.4, 1.2])
    city = a.selectbox("City", CITIES, key="rp_city")
    q = P[P.city == city].sort_values("date")
    kinds = {"Any day": q, "Air turned bad and we warned": q[(q.aqi_f <= 200) & (q.poor_actual == 1) & (q.warning == 1)],
             "Air turned bad and we missed it": q[(q.aqi_f <= 200) & (q.poor_actual == 1) & (q.warning == 0)], "False alarms": q[(q.poor_actual == 0) & (q.warning == 1)]}
    kind = b.selectbox("Show me", list(kinds), key="rp_kind")
    days = kinds[kind]
    if days.empty:
        st.info(f"{city} had no days like this in 2024–2025. Pick another option.")
        return
    if kind == "Any day":
        lo, hi = days.date.min().date(), days.date.max().date()
        want = pd.Timestamp(c.date_input("Forecast made on the night of", pd.Timestamp("2024-11-12").date(), min_value=lo, max_value=hi, key="rp_date"))
        r = days.iloc[(days.date - want).abs().argmin()]
        if r.date != want:
            st.caption(f"No forecast for that day because readings were missing. Showing the nearest one, {r.date:%d %b %Y}.")
    else:
        r = days.iloc[c.selectbox("Forecast made on the night of", range(len(days)), format_func=lambda i: f"{days.date.iloc[i]:%d %b %Y}", key=f"rp_{city}_{kind}")]
    num = lambda v, u="": "–" if pd.isna(v) else f"{v:.0f}{u}"
    x, y, z = st.columns(3)
    with x, st.container(border=True):
        st.markdown(f"**What we knew on {r.date:%d %b %Y}**")
        ui.card("AQI that day", num(r.aqi_f), "rp1", tone=band(r.aqi_f, AQI_EDGES)); ui.card("PM2.5 that day", num(r.pm25_f, " µg/m³"), "rp2", tone=band(r.pm25_f)); ui.card("PM2.5 that evening", num(r.pm25_eve, " µg/m³"), "rp3", tone=band(r.pm25_eve))
    with y, st.container(border=True):
        st.markdown(f"**What the model said about {r.target_date:%d %b}**")
        say = BAD if r.warning else GOOD
        ui.card("Decision", "Warning" if r.warning else "No warning", "rp4", tone=say); ui.card("Chance of a Poor day", f"{r.poor_probability:.0%}", "rp5", tone=say); ui.card("PM2.5 forecast", num(r.pm25_forecast, " µg/m³"), "rp6", tone=band(r.pm25_forecast))
    with z, st.container(border=True):
        st.markdown(f"**What happened on {r.target_date:%d %b}**")
        ok = int(r.poor_actual) == int(r.warning)
        ui.card("Air", "Poor or worse" if r.poor_actual else "Not Poor", "rp7", tone=BAD if r.poor_actual else GOOD); ui.card("Was the model right?", "Yes" if ok else "No", "rp8", tone=GOOD if ok else BAD); ui.card("PM2.5 measured", num(r.pm25_actual, " µg/m³"), "rp9", tone=band(r.pm25_actual))
    ui.chart(charts.probability(r.poor_probability, level), "prob")


def page():
    d, P, R = data.daily(), data.predictions(), data.results()
    ui.header("Insights dashboard", "Choose cities, years and seasons in the sidebar, then explore.")
    f = _filters(d)
    if f.pm25.notna().sum() == 0:
        st.warning("No readings match these filters. Choose at least one city and one season in the sidebar.")
        return
    worst = f.loc[f.pm25.idxmax()]; avg = f.pm25.mean(); over = (f.pm25.dropna() > SAFE_PM25).mean(); poor = f.poor.mean()
    rule = " Green: under 5% of days. Orange: 5% to 20%. Red: above 20%."
    ui.kpis([("Average PM2.5", f"{avg:.0f} µg/m³", "Average of all selected city-days.", band(avg), AQI_CATS[band(avg)]), ("Days above safe limit", ui.pct(over), "India's 24-hour limit for PM2.5 is 60 µg/m³." + rule, _share_tone(over), "Over 60 µg/m³"),
             ("'Poor or worse' days", ui.pct(poor), "Days with AQI above 200." + rule, _share_tone(poor), "AQI above 200"), ("Worst day", f"{worst.pm25:.0f} µg/m³", "The highest daily PM2.5 in this selection.", band(worst.pm25), f"{worst.city}, {worst.date:%d %b %Y}")])
    ui.city_cards(f)
    st.caption("Big number: average PM2.5. Thin strip: how the city's days split between the six AQI categories.")
    ui.key()

    tabs = st.tabs(["Trends (filtered)", "Seasons (filtered)", "Causes (filtered)", "Correlations (filtered)", "Lockdown and Diwali", "Risk groups", "Replay a forecast"])
    with tabs[0]:
        step = {"Weekly": "W", "Monthly": "MS", "Yearly": "YS"}[st.segmented_control("Average by", ["Weekly", "Monthly", "Yearly"], default="Monthly", key="step") or "Monthly"]
        ui.chart(charts.trend(f, step), "trend")
        st.caption("Dotted line: the safe daily limit, 60 µg/m³. Periods with too few readings are left blank. With a season filter on, yearly bars need 240 valid days and may disappear.")
        k = data.table("kruskal").query("data == 'Delhi'").set_index("difference between")
        ui.meaning(f"The same winter peaks return every year. In Delhi, seven years of data show no statistically significant change once the season is removed (p = {k.loc['year (season removed)', 'p (Holm-corrected)']:.2f}). "
                   "Mumbai's average fell by about a third between 2023 and 2024, but that station has large gaps, so we would not call it a policy success without checking other stations. Mumbai's data ends on 14 June 2025.")
    with tabs[1]:
        ui.chart(charts.month_heat(data.month_profile(f)), "month")
        ui.chart(charts.poor_by_month(f), "poor_month"); ui.chart(charts.category_share(f), "share")
        ui.meaning("Bad air is on the calendar. Delhi should be ready from October to May, Kolkata from November to February. Hospitals can plan staff and oxygen months ahead, at no cost.", "Practical use")
    with tabs[2]:
        only = st.toggle("Only 'Poor or worse' days", value=True, key="only_poor")
        if only and f.poor.sum() == 0:
            st.info("There are no 'Poor or worse' days in this selection.")
        else:
            ui.chart(charts.dominant(f, only), "dominant")
        bad = d[d.poor == 1]
        ui.meaning(f"On {bad.dominant.isin(['pm25', 'pm10']).mean():.0%} of bad days in 2019–2025, tiny particles set the AQI, so forecasting PM2.5 is the right target. Delhi is split evenly between fine smoke (PM2.5) and coarse dust (PM10). "
                   "It needs dust control and smoke control. In the other four cities, PM2.5 rules the bad days.", "Practical use")
        st.subheader("What the forecast relies on")
        ui.chart(charts.bars(pd.Series(R["imp_r"]), "Feature importance: extra error when each group of clues is shuffled", "µg/m³", height=300), "imp_dash")
    with tabs[3]:
        a, b = st.columns(2)
        opts = ["pm10", "no2", "co", "o3", "so2", "nh3", "ws", "rh", "temp"]
        x = a.selectbox("Compare PM2.5 with", opts, index=6, format_func=NICE.get, key="sc_x")
        sub = f[[x, "pm25"]].dropna()
        b.metric("Rank correlation in this selection", f"{sub.corr('spearman').iloc[0, 1]:+.2f}" if len(sub) > 30 else "–", help="Spearman. +1: rise together. −1: one rises, the other falls. 0: no link.")
        ui.chart(charts.scatter(f, x, "pm25"), "scatter")
        st.caption("Each dot is one day, coloured by its PM2.5 category. Point at a dot to see the city. Up to 700 random days per city are drawn. The correlation uses all days in the selection. Mixing cities can change a correlation, so try one city at a time.")
        st.subheader("Weather and PM2.5, by city")
        season_out = st.toggle("Remove the season effect", value=False, key="deseason", help="Compares each day with the usual value for the same city and month.")
        t = data.weather_correlation(f, season_out).dropna(how="all")
        st.caption("Green: PM2.5 is lower when this is higher. Red: PM2.5 is higher when this is higher.")
        if t.empty:
            st.info("Too few days in this selection. Each city needs at least 300.")
        else:
            ui.chart(charts.heat(t, text="+.2f", scale="div", height=60 + 46 * len(t)), "wcorr")
        w = data.table("weather_effect").set_index("change in weather")["PM2.5 changes by (%)"]
        ui.meaning(f"Windier days are cleaner: a typical rise in wind goes with about {-w.iloc[0]:.0f}% less PM2.5, and a typical rise in humidity with about {-w.iloc[1]:.0f}% less, holding city, month and year fixed. "
                   "Turn on the switch above and the strong temperature link in Delhi and Kolkata vanishes. Cold itself is not the cause; winter conditions are. Mumbai's wind sensor was faulty in 2019, so ignore its wind result.")
    with tabs[4]:
        st.caption("These results use fixed dates from Notebook 3, so the sidebar filters do not change them.")
        L = data.table("lockdown"); L = L[L.pollutant == "PM2.5"]
        piv = L.pivot(index="city", columns="window", values="change %").reindex(CITIES); piv.columns = ["Before lockdown (1 Jan–20 Mar)" if "before" in c else "During lockdown (25 Mar–31 May)" for c in piv.columns]
        ui.chart(charts.grouped(piv, "PM2.5 in 2020 compared with other years (%)", "% change", [GREY, AQI_COLOR[GOOD]], "+.0f"), "lock")
        dur = L[L.window.str.contains("lockdown")]; sig = dur[dur["p (Holm-corrected)"] < .05].city.tolist()
        ui.meaning(f"When most activity stopped, PM2.5 was {-dur['change %'].max():.0f}–{-dur['change %'].min():.0f}% lower than on the same dates in other years. The drop is statistically significant in {', '.join(sig[:-1])} and {sig[-1]}. "
                   "Delhi was already about 20% lower before the lockdown, so the lockdown may not deserve all the credit. Still, local action can work.")
        dw = data.table("diwali")
        st.subheader("Does Diwali show up?")
        ui.chart(charts.diwali(dw), "diwali")
        ui.source("Notebook 3. Middle change across seven Diwalis (six in Mumbai), compared with the week before. Day 0 is Diwali. Red bars: Diwali and the day after.")
        ui.meaning(f"Chennai jumps to about {1 + dw.loc['Chennai', '0'] / 100:.0f} times its normal level for one day, then recovers. In Delhi the rise stays for days, because Diwali falls at the start of winter smog and crop burning. The two effects cannot be separated here.")
    with tabs[5]:
        st.caption("From Notebook 5. The sidebar filters do not change these results.")
        pr = data.table("profiles"); hi, lo = pr.loc["High risk"], pr.loc["Lower risk"]
        st.markdown("We grouped every city-month by its pollution levels, without telling the computer what the groups are (K-Means clustering). Two clear groups appeared.")
        ui.kpis([("High-risk months", f"{hi.months:.0f}", None, BAD), ("Their average PM2.5", f"{hi.pm25:.0f} µg/m³", None, band(hi.pm25)), ("Lower-risk months", f"{lo.months:.0f}", None, GOOD), ("Their average PM2.5", f"{lo.pm25:.0f} µg/m³", None, band(lo.pm25))])
        ui.chart(charts.grouped(data.table("profile_counts").reindex(CITIES)[["High risk", "Lower risk"]], "Months in each group, 2019–2025", "Months", [AQI_COLOR[BAD], AQI_COLOR[GOOD]]), "profiles")
        ui.meaning(f"High-risk months have Poor air on {hi.poor:.0f}% of days, lower-risk months on {lo.poor:.0f}%. Almost all high-risk months are in Delhi and Kolkata. Chennai and Bengaluru have none.")
    with tabs[6]:
        _replay(P, R["alarm_level"])
