"""Every Plotly chart in the app. Each function takes data and returns a figure.
Text and grid lines follow the light or dark theme by themselves. The colours set here must be readable on both.
Green to red always means how harmful the air is. Blue and grey are for everything else."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from core.config import AQI_CATS, AQI_COLOR, AQI_EDGES, AQI_INK, BAD, BLUE, CITIES, GOOD, GREY, MONTHS, NICE, PM25_EDGES, RED, SAFE_PM25, band

SEQ = [[0, "#eef5fd"], [0.5, "#6aabf1"], [1, "#0e3d7e"]]            # one hue, light to dark
DIV = [[0, AQI_COLOR[0]], [0.5, "#f0efec"], [1, AQI_COLOR[4]]]        # cleaner air - no link - dirtier air
PM25_STOPS = [0, 45, 75, 105, 185, 300]                             # where each colour is pure: the middle of each PM2.5 category
SHARE_STOPS = [0, 10, 25, 50, 75, 100]                              # the same colours for "% of days that are Poor"


def _style(fig, title="", height=380, **kw):
    fig.update_layout(title=dict(text=title, x=0, xanchor="left", y=0.98, yanchor="top", font=dict(size=16)), height=height,
                      margin=dict(l=10, r=10, t=78 if title else 40, b=10),
                      legend=dict(orientation="h", x=0, y=1.01, yanchor="bottom", traceorder="normal", title_text=""), hoverlabel=dict(font_size=13))
    fig.update_layout(**kw)
    return fig


def _legend_below(fig, y=-0.2):
    """Long legends go under the chart, so they never cover the title on a narrow screen."""
    fig.update_layout(legend=dict(y=y, yanchor="top"), margin_t=50)
    return fig


def aqi_strip(daily):
    """One stripe per week per city, coloured by the week's typical AQI."""
    d = daily.dropna(subset=["aqi"])
    wk = d.groupby(["city", pd.Grouper(key="date", freq="W-SUN")]).aqi.agg(["median", "count"])
    aqi = wk["median"].where(wk["count"] >= 3).unstack(0)
    aqi = aqi.reindex(pd.date_range(aqi.index.min(), aqi.index.max(), freq="W-SUN"))[CITIES]
    code = aqi.apply(lambda s: pd.cut(s, AQI_EDGES, labels=False, include_lowest=True))
    steps = [[(i + j) / 6, c] for i, c in enumerate(AQI_COLOR) for j in (0, 1)]
    fig = go.Figure(go.Heatmap(z=code.T.values, x=code.index, y=CITIES, customdata=aqi.T.values, colorscale=steps, zmin=-0.5, zmax=5.5, ygap=6,
                               hovertemplate="%{y}, week ending %{x|%d %b %Y}<br>Typical AQI %{customdata:.0f}<extra></extra>",
                               colorbar=dict(tickvals=list(range(6)), ticktext=AQI_CATS, thickness=12, outlinewidth=0)))
    fig.update_yaxes(autorange="reversed", showgrid=False); fig.update_xaxes(showgrid=False)
    return _style(fig, height=330, margin=dict(l=10, r=10, t=10, b=10))


def heat(t, title="", text=".0f", unit="", scale="seq", zmax=None, height=300, hover="%{y}, %{x}: "):
    v = t.values.astype(float)
    if scale == "div":
        zmin, zmax, cs = -0.8, 0.8, DIV
    else:
        zmin, zmax, cs = 0, zmax or np.nanmax(v), SEQ
    fig = go.Figure(go.Heatmap(z=v, x=list(t.columns), y=list(t.index), colorscale=cs, zmin=zmin, zmax=zmax, xgap=3, ygap=3, showscale=False,
                               texttemplate="%{z:" + text + "}", hovertemplate=hover + "%{z:" + text + "}" + unit + "<extra></extra>"))
    fig.update_yaxes(autorange="reversed", showgrid=False); fig.update_xaxes(showgrid=False, type="category")
    return _style(fig, title, height, margin=dict(l=10, r=10, t=50 if title else 10, b=10))


def harm_heat(t, title, unit, stops):
    """City by month, on a smooth scale from green to red. The number is written in every cell."""
    t = t.copy(); t.columns = [MONTHS[int(m) - 1] for m in t.columns]; top = stops[-1]
    fig = go.Figure(go.Heatmap(z=t.values.astype(float), x=list(t.columns), y=list(t.index), colorscale=[[s / top, c] for s, c in zip(stops, AQI_COLOR)], zmin=0, zmax=top, xgap=3, ygap=3, showscale=False,
                               hovertemplate="%{y}, %{x}: %{z:.0f}" + unit + "<extra></extra>"))
    for y, row in t.iterrows():
        for x, v in row.dropna().items():
            fig.add_annotation(x=x, y=y, text=f"{v:.0f}", showarrow=False, font=dict(size=13, color=AQI_INK[int(np.abs(np.array(stops) - v).argmin())]))
    fig.update_yaxes(autorange="reversed", showgrid=False); fig.update_xaxes(showgrid=False, type="category")
    return _style(fig, title, 110 + 46 * len(t), margin=dict(l=10, r=10, t=50, b=10))


def month_heat(t):
    return harm_heat(t, "Average PM2.5 by month (µg/m³)", " µg/m³", PM25_STOPS)


def _bands(fig, top):
    """Pale green-to-red stripes behind a PM2.5 chart, one per official category."""
    for lo, hi, c in zip(PM25_EDGES, PM25_EDGES[1:], AQI_COLOR):
        if lo < top:
            fig.add_hrect(y0=lo, y1=min(hi, top), fillcolor=c, opacity=.16, line_width=0, layer="below")
    fig.update_yaxes(range=[0, top])


def _harm_dots(fig, g, x, y, level, hover):
    """One dot per day, coloured by that day's PM2.5 category."""
    b = g[level].map(band)
    for i, (cat, col) in enumerate(zip(AQI_CATS, AQI_COLOR)):
        q = g[b == i]
        if len(q):
            fig.add_scattergl(x=q[x], y=q[y], name=cat, mode="markers", marker=dict(color=col, size=6, opacity=.65), text=q.city + ", " + q.day.dt.strftime("%d %b %Y"), hovertemplate="%{text}<br>" + hover + "<extra>" + cat + "</extra>")


def category_share(d):
    s = (pd.crosstab(d.city, d.category, normalize="index") * 100).reindex(columns=AQI_CATS, fill_value=0).reindex([c for c in CITIES if c in set(d.city)])
    fig = go.Figure()
    for cat, col in zip(AQI_CATS, AQI_COLOR):
        fig.add_bar(y=s.index, x=s[cat], name=cat, orientation="h", marker=dict(color=col),
                    text=[f"{v:.0f}" if v >= 5 else "" for v in s[cat]], textposition="inside", insidetextanchor="middle", textangle=0,
                    textfont=dict(color=AQI_INK[AQI_CATS.index(cat)]),
                    hovertemplate="%{y}: " + cat + " on %{x:.1f}% of days<extra></extra>")
    fig.update_yaxes(autorange="reversed"); fig.update_xaxes(visible=False, range=[0, 100])
    return _legend_below(_style(fig, "Share of days in each AQI category (%)", 140 + 46 * len(s), barmode="stack"), -0.03)


def trend(d, step):
    """PM2.5 over time: one row per city, each bar coloured by how harmful that period was."""
    cities = [c for c in CITIES if d[d.city == c].pm25.notna().any()]
    fig = make_subplots(len(cities), 1, shared_xaxes=True, shared_yaxes="all", vertical_spacing=.2 / max(len(cities), 2), subplot_titles=[f"<b>{c}</b>" for c in cities])
    need, top = {"W": 4, "MS": 15, "YS": 240}[step], SAFE_PM25
    for i, c in enumerate(cities, 1):
        r = d[d.city == c].set_index("date").pm25.resample(step).agg(["mean", "count"]); r = r["mean"].where(r["count"] >= need).dropna(); top = max(top, r.max() if len(r) else 0)
        fig.add_bar(x=r.index, y=r, marker=dict(color=[AQI_COLOR[band(v)] for v in r], line_width=0, cornerradius=2), customdata=[AQI_CATS[band(v)] for v in r], row=i, col=1,
                    text=[f"{v:.0f}" for v in r] if step == "YS" else None, textposition="outside", cliponaxis=False, **({} if step == "W" else dict(xperiod="M1" if step == "MS" else "M12", xperiodalignment="middle")),
                    hovertemplate=c + ", " + {"W": "week ending %{x|%d %b %Y}", "MS": "%{x|%b %Y}", "YS": "%{x|%Y}"}[step] + "<br>%{y:.0f} µg/m³, %{customdata}<extra></extra>")
        fig.add_hline(y=SAFE_PM25, line=dict(color="#7d8794", width=1.5, dash="dot"), row=i, col=1)
    fig.update_annotations(x=0, xanchor="left", font_size=14)
    fig.update_yaxes(range=[0, top * (1.25 if step == "YS" else 1.05)], nticks=4)
    if step == "YS":
        fig.update_xaxes(dtick="M12", tickformat="%Y", ticklabelmode="period")
    return _style(fig, "PM2.5 over time (µg/m³)", 110 + 118 * len(cities), showlegend=False, bargap=.12, margin=dict(l=10, r=10, t=80, b=10))


def poor_by_month(d):
    t = d.dropna(subset=["poor"]).pivot_table(index="city", columns="month", values="poor") * 100
    return harm_heat(t.reindex([c for c in CITIES if c in t.index]), "How often is the air 'Poor or worse'? (% of days)", "% of days", SHARE_STOPS)


def dominant(d, only_poor):
    d = d[d.poor == 1] if only_poor else d
    t = pd.crosstab(d.city, d.dominant.map(NICE), normalize="index") * 100
    t = t.reindex(index=[c for c in CITIES if c in t.index], columns=["PM2.5", "PM10", "CO", "Ozone", "NO2", "SO2", "NH3"], fill_value=0)
    return heat(t, "Which pollutant sets the AQI? (% of days)", unit="% of days", zmax=100, height=110 + 46 * max(len(t), 1))


def scatter(d, x, y):
    fig = go.Figure(); g = d.dropna(subset=[x, y])
    g = pd.concat([q.sample(min(len(q), 700), random_state=1) for _, q in g.groupby("city")]) if len(g) else g
    _harm_dots(fig, g.assign(day=g.date), x, y, y, NICE[x] + " %{x:.1f}<br>" + NICE[y] + " %{y:.1f}")
    fig.update_xaxes(title=NICE[x]); fig.update_yaxes(title=NICE[y])
    return _legend_below(_style(fig, f"{NICE[y]} against {NICE[x]}", 440))


def bars(s, title, xlab, fmt=".2f", color=BLUE, height=None):
    """Horizontal bars, largest on top. color may be a list."""
    fig = go.Figure(go.Bar(x=s.values, y=list(s.index), orientation="h", marker=dict(color=color, cornerradius=4), width=.6, text=[f"{v:{fmt}}" for v in s.values],
                           textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{x:" + fmt + "}<extra></extra>"))
    fig.update_yaxes(autorange="reversed"); fig.update_xaxes(title=xlab, range=[min(0, s.min() * 1.15), s.max() * 1.15])
    return _style(fig, title, height or 130 + 38 * len(s), margin=dict(l=10, r=30, t=50, b=10))


def forecast(p):
    """Measured against forecast for one city."""
    q = p.set_index("target_date").asfreq("D")
    fig = go.Figure()
    fig.add_scatter(x=q.index, y=q.pm25_actual, name="Measured", line=dict(color="#7d8794", width=2), hovertemplate="%{y:.0f} µg/m³")
    fig.add_scatter(x=q.index, y=q.pm25_forecast, name="Forecast made a day earlier", line=dict(color=BLUE, width=2), hovertemplate="%{y:.0f} µg/m³")
    _bands(fig, float(q[["pm25_actual", "pm25_forecast"]].max().max()) * 1.06)
    fig.update_yaxes(title="PM2.5 (µg/m³)"); fig.update_xaxes(rangeslider_visible=True, rangeslider_thickness=.08, showgrid=False)
    return _style(fig, "Forecast against reality", 430, hovermode="x unified")


def actual_vs_forecast(p):
    q = p.dropna(subset=["pm25_actual"]); m = float(max(q.pm25_actual.max(), q.pm25_forecast.max()))
    fig = go.Figure()
    fig.add_scatter(x=[0, m], y=[0, m], mode="lines", line=dict(color=GREY, dash="dot", width=1.5), name="Perfect forecast", hoverinfo="skip")
    _harm_dots(fig, q.assign(day=q.target_date), "pm25_actual", "pm25_forecast", "pm25_actual", "Measured %{x:.0f}<br>Forecast %{y:.0f}")
    fig.update_xaxes(title="Measured (µg/m³)"); fig.update_yaxes(title="Forecast (µg/m³)")
    return _legend_below(_style(fig, "Each dot is one day, coloured by the real air", 460))


def confusion(s, title):
    z = [[s["tn"], s["fp"]], [s["fn"], s["tp"]]]
    words = [["Correctly quiet", "False alarm"], ["Missed bad day", "Caught"]]
    # Colour shows the kind of result: green is right, orange is a false alarm, red is a missed bad day.
    fig = go.Figure(go.Heatmap(z=[[0, 1], [2, 3]], x=["No warning", "Warning"], y=["Air was<br>fine", "Air was<br>Poor<br>or worse"], colorscale=[[0, "#d5efdd"], [1 / 3, "#f9c796"], [2 / 3, "#f4a09f"], [1, "#86d3a2"]], zmin=0, zmax=3, showscale=False, xgap=4, ygap=4,
                               text=[[f"<b>{v:,}</b><br>{w}" for v, w in zip(a, b)] for a, b in zip(z, words)], texttemplate="%{text}", textfont=dict(size=14, color="#1b2430"),
                               hovertemplate="%{text}<extra></extra>"))
    fig.update_yaxes(autorange="reversed", showgrid=False); fig.update_xaxes(showgrid=False, side="bottom")
    return _style(fig, title, 330, margin=dict(l=10, r=10, t=50, b=10))


def curves(y, p, level):
    """The ROC curve and the precision-recall curve, each with the chosen alarm level marked."""
    o = np.argsort(-p, kind="stable"); y, p = np.asarray(y)[o], np.asarray(p)[o]
    tp, fp = np.cumsum(y), np.cumsum(1 - y); rec, fpr, prec = tp / tp[-1], fp / fp[-1], tp / (tp + fp)
    k = max(int((p >= level).sum()) - 1, 0)

    def one(x, v, dot, title, xlab, ylab, base=False):
        fig = go.Figure()
        if base:
            fig.add_scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=GREY, dash="dot", width=1.5), hoverinfo="skip")
        fig.add_scatter(x=x, y=v, mode="lines", line=dict(color=BLUE, width=2), hovertemplate=xlab + " %{x:.1%}<br>" + ylab + " %{y:.1%}<extra></extra>")
        fig.add_scatter(x=[dot[0]], y=[dot[1]], mode="markers", marker=dict(size=13, color=RED, line=dict(color="white", width=2)), hovertemplate="Current alarm level<extra></extra>")
        fig.update_xaxes(title=xlab, tickformat=".0%", range=[-.03, 1.03], dtick=.25); fig.update_yaxes(title=ylab, tickformat=".0%", range=[0, 1.05])
        return _style(fig, title, 330, showlegend=False, margin=dict(l=10, r=10, t=50, b=10))

    return (one(np.r_[0, fpr], np.r_[0, rec], (fpr[k], rec[k]), "ROC curve", "False alarm rate on fine days", "Bad days caught", True),
            one(rec, prec, (rec[k], prec[k]), "Precision and recall", "Bad days caught", "Warnings that were right"))


def grouped(df, title, ylab, colors, fmt=".0f", height=380):
    fig = go.Figure()
    for col, color in zip(df.columns, colors):
        fig.add_bar(x=list(df.index), y=df[col], name=col, marker=dict(color=color, cornerradius=4), text=[f"{v:{fmt}}" for v in df[col]], textposition="outside", cliponaxis=False,
                    hovertemplate="%{x}, " + col + ": %{y:" + fmt + "}<extra></extra>")
    fig.update_yaxes(title=ylab)
    return _style(fig, title, height, barmode="group", bargap=.3, bargroupgap=.08)


def diwali(t):
    fig = make_subplots(1, len(t), shared_yaxes=True, subplot_titles=list(t.index), horizontal_spacing=.02)
    for i, c in enumerate(t.index, 1):
        days = [int(k) for k in t.columns]
        fig.add_bar(x=days, y=t.loc[c].values.astype(float), marker_color=[AQI_COLOR[BAD] if k in (0, 1) else GREY for k in days], row=1, col=i,
                    hovertemplate=c + ", day %{x:+d}: %{y:+.0f}%<extra></extra>")
    fig.update_yaxes(title="% change", row=1, col=1); fig.update_xaxes(tickvals=[-3, 0, 3])
    return _style(fig, height=320, showlegend=False, margin=dict(l=10, r=10, t=40, b=10))


def probability(prob, level):
    """One bar: how sure the model was, and where the alarm level sits."""
    fig = go.Figure(go.Bar(x=[prob], y=[""], orientation="h", width=.5, marker=dict(color=AQI_COLOR[BAD if prob >= level else GOOD], cornerradius=4), hovertemplate="%{x:.1%}<extra></extra>"))
    fig.add_vline(x=level, line=dict(color="#7d8794", width=2, dash="dot"), annotation_text=f"Alarm level {level:.0%}", annotation_position="top")
    fig.update_xaxes(range=[0, 1], tickformat=".0%"); fig.update_yaxes(visible=False)
    return _style(fig, height=140, margin=dict(l=10, r=30, t=36, b=10), showlegend=False)
