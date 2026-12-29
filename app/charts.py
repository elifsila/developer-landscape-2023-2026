"""Plotly figures for the dashboard. Every chart uses the shared palette in palette.py,
so colours mean the same thing here as in the analysis notebook."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import palette as P
from data import MAP_NAME_FIX, MIN_N, item_shares, salaries, share

YEAR_AXIS = dict(title=None, tickmode="array", tickvals=P.YEARS)


def _end_labels(values, min_gap):
    """Positions for line-end labels, pushed apart so they do not overlap."""
    positions, prev = {}, -1e12
    for key, v in values.sort_values().items():
        positions[key] = max(v, prev + min_gap)
        prev = positions[key]
    return positions


# --------------------------------------------------------------------------- AI tab
def ai_use_by_experience(d):
    """Share using AI per year for each experience band; the two extremes are highlighted."""
    data = (d.dropna(subset=["ai_use", "exp_band"])
              .groupby(["year", "exp_band"])["ai_use"]
              .apply(lambda s: (s == "Uses AI").mean() * 100)
              .rename("pct").reset_index())
    focus = {"0-2 yrs": P.BLUE, "20+ yrs": P.ORANGE}
    fig = go.Figure()
    for band in P.EXP_ORDER:
        b = data[data["exp_band"] == band]
        if b.empty:
            continue
        color = focus.get(band, P.GREY_LIGHT)
        wide = band in focus
        fig.add_trace(go.Scatter(
            x=b["year"], y=b["pct"], mode="lines+markers", name=band,
            line=dict(color=color, width=3 if wide else 1.5),
            marker=dict(size=8 if wide else 5, color=color),
            hovertemplate=f"{band} coding<br>%{{x}}: %{{y:.0f}}% use AI<extra></extra>"))
        if wide:
            last = b.iloc[-1]
            fig.add_annotation(x=last["year"], y=last["pct"], text=f"{band} {last['pct']:.0f}%",
                               xanchor="left", xshift=10, showarrow=False,
                               yshift=8 if band == "0-2 yrs" else -8,
                               font=dict(color=color, size=13))
    fig.update_layout(
        title=(f"Share using AI tools: {P.colored('0–2 years of coding', P.BLUE)} vs "
               f"{P.colored('20+ years', P.ORANGE)}"),
        xaxis=dict(**YEAR_AXIS, range=[2022.7, 2026.8]),
        yaxis=dict(title="Using AI tools", ticksuffix="%", range=[0, 100]),
        showlegend=False, margin=dict(r=110))
    return fig


def sentiment(d):
    """Diverging bar: unfavourable answers left of zero, favourable answers right."""
    s = d.dropna(subset=["ai_sentiment"])
    tab = (pd.crosstab(s["year"], s["ai_sentiment"], normalize="index") * 100)
    tab = tab.reindex(columns=P.SENTIMENT_ORDER, fill_value=0)
    fig = go.Figure()
    for rank, cat in [(2, "Unfavorable"), (1, "Very unfavorable")]:
        fig.add_trace(go.Bar(y=tab.index, x=-tab[cat], name=cat, orientation="h", legendrank=rank,
                             marker_color=P.SENTIMENT_COLORS[cat], customdata=tab[cat],
                             hovertemplate=f"{cat}: %{{customdata:.1f}}%<extra></extra>"))
    for rank, cat in [(3, "Favorable"), (4, "Very favorable")]:
        fig.add_trace(go.Bar(y=tab.index, x=tab[cat], name=cat, orientation="h", legendrank=rank,
                             marker_color=P.SENTIMENT_COLORS[cat], customdata=tab[cat],
                             hovertemplate=f"{cat}: %{{customdata:.1f}}%<extra></extra>"))
    for y in tab.index:
        neg = tab.loc[y, ["Unfavorable", "Very unfavorable"]].sum()
        pos = tab.loc[y, ["Favorable", "Very favorable"]].sum()
        fig.add_annotation(y=y, x=-neg, text=f"{neg:.0f}%", xanchor="right", xshift=-6,
                           showarrow=False, font=dict(color=P.CHERRY, size=13))
        fig.add_annotation(y=y, x=pos, text=f"{pos:.0f}%", xanchor="left", xshift=6,
                           showarrow=False, font=dict(color=P.BLUE, size=13))
    fig.add_vline(x=0, line=dict(color=P.GREY_DARK, width=1))
    fig.update_layout(
        barmode="relative",
        title=(f"Sentiment towards AI: {P.colored('unfavourable', P.CHERRY)} vs "
               f"{P.colored('favourable', P.BLUE)}"),
        xaxis=dict(title="Share of respondents (neutral and unsure not shown)",
                   tickvals=[-40, -20, 0, 20, 40, 60, 80, 100],
                   ticktext=["40%", "20%", "0", "20%", "40%", "60%", "80%", "100%"],
                   range=[-50, 105], showgrid=True, gridcolor="#EEEEEE"),
        yaxis=dict(title=None, tickmode="array", tickvals=P.YEARS, autorange="reversed",
                   showgrid=False),
        bargap=0.35)
    return fig


def trust_by_role(d):
    """Dumbbell of net trust in AI accuracy, 2024 (grey) -> 2025 (blue or cherry)."""
    t = d.dropna(subset=["ai_trust", "role_group"])
    t = t[~t["role_group"].isin(["Student", "Other"])]
    t = t.assign(trust=t["ai_trust"].isin(["Highly trust", "Somewhat trust"]),
                 distrust=t["ai_trust"].isin(["Highly distrust", "Somewhat distrust"]))
    g = t.groupby(["role_group", "year"]).agg(trust=("trust", "mean"),
                                              distrust=("distrust", "mean"), n=("trust", "size"))
    g = g[g["n"] >= MIN_N]
    net = ((g["trust"] - g["distrust"]) * 100).unstack()
    if not {2024, 2025}.issubset(net.columns):
        return None
    net = net[[2024, 2025]].dropna().sort_values(2025)
    if net.empty:
        return None
    fig = go.Figure()
    for role, r in net.iterrows():
        fig.add_trace(go.Scatter(x=[r[2024], r[2025]], y=[role, role], mode="lines",
                                 line=dict(color=P.GREY_LIGHT, width=3),
                                 showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=net[2024], y=net.index, mode="markers", name="2024",
                             marker=dict(color=P.GREY, size=11),
                             hovertemplate="%{y}, 2024: net %{x:+.0f}<extra></extra>"))
    colors = [P.BLUE if v >= 0 else P.CHERRY for v in net[2025]]
    fig.add_trace(go.Scatter(x=net[2025], y=net.index, mode="markers+text", name="2025",
                             marker=dict(color=colors, size=13),
                             text=[f"{v:+.0f}" for v in net[2025]], textfont=dict(color=colors),
                             textposition=["middle left" if v < net.loc[i, 2024] else "middle right"
                                           for i, v in net[2025].items()],
                             hovertemplate="%{y}, 2025: net %{x:+.0f}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=P.GREY_DARK, width=1))
    fig.update_layout(
        title=(f"Net trust in AI accuracy by role: {P.colored('positive', P.BLUE)} or "
               f"{P.colored('negative', P.CHERRY)} in 2025"),
        xaxis=dict(title="Net trust = % trust − % distrust (grey dot 2024, coloured dot 2025)",
                   zeroline=False, showgrid=True, gridcolor="#EEEEEE", ticksuffix=" pts"),
        yaxis=dict(title=None, showgrid=False), showlegend=False)
    return fig


# --------------------------------------------------------------------------- Pay tab
def salary_map(d, year):
    """Choropleth of median salary per country for one year (countries below MIN_N stay grey)."""
    s = salaries(d[d["year"] == year])
    m = s.groupby("country")["comp_usd"].agg(median="median", n="size").reset_index()
    m = m[m["n"] >= MIN_N]
    if m.empty:
        return None
    m["map_name"] = m["country"].replace(MAP_NAME_FIX)
    fig = px.choropleth(m, locations="map_name", locationmode="country names", color="median",
                        color_continuous_scale=P.SEQUENTIAL, range_color=[0, 150_000],
                        custom_data=["country", "n"])
    fig.update_traces(marker_line_color="white", marker_line_width=0.5,
                      hovertemplate="<b>%{customdata[0]}</b><br>Median salary: $%{z:,.0f}<br>"
                                    "Respondents: %{customdata[1]:,}<extra></extra>")
    fig.update_geos(showframe=False, showcoastlines=False, showland=True, landcolor="#EEEEEE",
                    projection_type="natural earth", lataxis_range=[-58, 85])
    fig.update_layout(
        title=f"Median yearly salary by country, {P.colored(str(year), P.BLUE)}",
        coloraxis_colorbar=dict(title="Median salary<br>(USD)", tickprefix="&#36;", tickformat=","),
        margin=dict(l=10, r=10, t=70, b=10), height=520)
    return fig


def pay_by_experience(d):
    """Median salary as % of the country median, by experience, per role."""
    s = salaries(d).copy()
    s["country_median"] = s.groupby(["country", "year"])["comp_usd"].transform("median")
    s["country_n"] = s.groupby(["country", "year"])["comp_usd"].transform("size")
    s = s[(s["country_n"] >= MIN_N) & ~s["role_group"].isin(["Student", "Other"])]
    s = s.dropna(subset=["role_group", "exp_band"])
    if s.empty:
        return None
    s = s.assign(rel=s["comp_usd"] / s["country_median"] * 100)
    g = s.groupby(["role_group", "exp_band"])["rel"].agg(median="median", n="size").reset_index()
    g = g[g["n"] >= MIN_N]
    focus = {"Data & AI": P.BLUE, "Full-stack": P.ORANGE}
    fig = go.Figure()
    for role in sorted(g["role_group"].unique(), key=lambda r: r in focus):
        r = g[g["role_group"] == role].set_index("exp_band").reindex(P.EXP_ORDER).dropna().reset_index()
        if r.empty:
            continue
        color = focus.get(role, P.GREY_LIGHT)
        wide = role in focus
        fig.add_trace(go.Scatter(x=r["exp_band"], y=r["median"], mode="lines+markers", name=role,
                                 line=dict(color=color, width=3 if wide else 1.5),
                                 marker=dict(size=8 if wide else 5, color=color),
                                 hovertemplate=f"{role}<br>%{{x}}: %{{y:.0f}}% of country median<extra></extra>"))
        if wide:
            fig.add_annotation(x=r["exp_band"].iloc[-1], y=r["median"].iloc[-1], text=role,
                               xanchor="left", xshift=10, showarrow=False,
                               font=dict(color=color, size=13))
    fig.add_hline(y=100, line=dict(color=P.GREY_DARK, dash="dot", width=1))
    fig.update_layout(
        title=(f"Pay relative to the country median: {P.colored('Data & AI', P.BLUE)} vs "
               f"{P.colored('full-stack', P.ORANGE)}, other roles in grey"),
        xaxis=dict(title="Years of coding", type="category", categoryorder="array",
                   categoryarray=P.EXP_ORDER),
        yaxis=dict(title="% of country median (dotted line = 100%)", ticksuffix="%",
                   rangemode="tozero"),
        showlegend=False, margin=dict(r=110))
    return fig


def remote_premium(d, top_n=8):
    """Median salary by work mode inside the largest markets of the selection (2025–26)."""
    s = salaries(d[d["year"] >= 2025]).dropna(subset=["work_mode"])
    counts = s.groupby(["country", "work_mode"]).size().unstack()
    ok = counts[(counts.reindex(columns=P.WORK_MODE_ORDER) >= MIN_N).all(axis=1)].index
    s = s[s["country"].isin(ok)]
    if s.empty:
        return None
    top = s["country"].value_counts().head(top_n).index
    tab = (s[s["country"].isin(top)].groupby(["country", "work_mode"])["comp_usd"]
             .median().unstack()[P.WORK_MODE_ORDER].sort_values("Remote"))
    fig = go.Figure()
    for c, r in tab.iterrows():
        fig.add_trace(go.Scatter(x=[r.min(), r.max()], y=[c, c], mode="lines",
                                 line=dict(color=P.GREY_LIGHT, width=3),
                                 showlegend=False, hoverinfo="skip"))
    for mode in ["In-person", "Hybrid", "Remote"]:
        fig.add_trace(go.Scatter(x=tab[mode], y=tab.index, mode="markers", name=mode,
                                 marker=dict(color=P.WORK_MODE_COLORS[mode], size=12,
                                             line=dict(color="white", width=1)),
                                 hovertemplate=f"%{{y}} · {mode}: $%{{x:,.0f}}<extra></extra>"))
    premium = (tab["Remote"] / tab["In-person"] - 1) * 100
    for c in tab.index:
        fig.add_annotation(x=tab.loc[c].max(), y=c, text=f"{premium[c]:+.0f}%", xanchor="left",
                           xshift=12, showarrow=False,
                           font=dict(color=P.BLUE if premium[c] >= 0 else P.ORANGE, size=12))
    fig.update_layout(
        title=(f"Median salary by work mode: {P.colored('remote', P.BLUE)}, hybrid and "
               f"{P.colored('in-person', P.ORANGE)} (2025–26)"),
        xaxis=dict(title="Median yearly salary (USD) · label = remote vs in-person",
                   tickprefix="$", tickformat=",", showgrid=True, gridcolor="#EEEEEE",
                   rangemode="tozero"),
        yaxis=dict(title=None, showgrid=False), margin=dict(r=70))
    return fig


# --------------------------------------------------------------------------- Work & skills tab
def work_mode(d):
    w = d.dropna(subset=["work_mode"])
    tab = (pd.crosstab(w["year"], w["work_mode"], normalize="index") * 100)
    tab = tab.reindex(columns=P.WORK_MODE_ORDER, fill_value=0)
    fig = go.Figure()
    for mode in P.WORK_MODE_ORDER:
        fig.add_trace(go.Bar(x=tab.index, y=tab[mode], name=mode, marker_color=P.WORK_MODE_COLORS[mode],
                             text=[f"{v:.0f}%" for v in tab[mode]], textposition="inside",
                             insidetextanchor="middle",
                             textfont=dict(color="white" if mode != "Hybrid" else P.GREY_DARK, size=13),
                             hovertemplate=f"{mode} %{{x}}: %{{y:.1f}}%<extra></extra>"))
    fig.update_layout(
        barmode="stack",
        title=(f"Work arrangement: {P.colored('remote', P.BLUE)}, hybrid or "
               f"{P.colored('in-person', P.ORANGE)}"),
        xaxis=YEAR_AXIS,
        yaxis=dict(title="Share of respondents", ticksuffix="%", range=[0, 100], showgrid=False),
        legend=dict(traceorder="normal"), bargap=0.35)
    return fig


def top_items(d, col, year, label, n=12):
    """Horizontal bar of the most used items in one year; change vs 2023 in the hover."""
    shares_ = item_shares(d, col)
    if shares_.empty or year not in shares_.columns:
        return None
    top = shares_[year].dropna().sort_values(ascending=False).head(n).sort_values()
    first = shares_.get(2023)
    change = (top - first.reindex(top.index)) if first is not None else top * np.nan
    fig = go.Figure(go.Bar(
        x=top.values, y=top.index, orientation="h",
        marker_color=[P.BLUE if i == top.index[-1] else P.GREY for i in top.index],
        text=[f"{v:.0f}%" for v in top.values], textposition="outside", cliponaxis=False,
        customdata=change.values,
        hovertemplate="%{y}: %{x:.1f}%<br>change since 2023: %{customdata:+.1f} pts<extra></extra>"))
    fig.update_layout(
        title=f"Most used {label} in {year}: {P.colored(top.index[-1], P.BLUE)} leads",
        xaxis=dict(visible=False, range=[0, top.max() * 1.15]),
        yaxis=dict(title=None, showgrid=False), height=460)
    return fig


def role_shares(d):
    rg = d.dropna(subset=["role_group"])
    tab = pd.crosstab(rg["year"], rg["role_group"], normalize="index") * 100
    roles = [r for r in ["Data & AI", "Front-end", "Mobile", "DevOps & Cloud", "Embedded",
                         "Desktop / enterprise"] if r in tab.columns]
    if not roles:
        return None
    focus = {"Data & AI": P.BLUE, "Front-end": P.ORANGE}
    labels = _end_labels(tab.loc[tab.index.max(), roles], tab[roles].max().max() * 0.05)
    fig = go.Figure()
    for role in sorted(roles, key=lambda r: r in focus):
        color = focus.get(role, P.GREY_LIGHT)
        wide = role in focus
        fig.add_trace(go.Scatter(x=tab.index, y=tab[role], mode="lines+markers", name=role,
                                 line=dict(color=color, width=3 if wide else 1.5),
                                 marker=dict(size=8 if wide else 5, color=color),
                                 hovertemplate=f"{role} %{{x}}: %{{y:.1f}}%<extra></extra>"))
        fig.add_annotation(x=tab.index.max(), y=labels[role],
                           text=f"{role} {tab.loc[tab.index.max(), role]:.1f}%",
                           xanchor="left", xshift=10, showarrow=False,
                           font=dict(color=color if wide else P.GREY_DARK, size=12))
    fig.update_layout(
        title=(f"Share of respondents by role: {P.colored('Data & AI', P.BLUE)} vs "
               f"{P.colored('front-end', P.ORANGE)}"),
        xaxis=dict(**YEAR_AXIS, range=[2022.8, 2026.9]),
        yaxis=dict(title="Share of respondents", ticksuffix="%", rangemode="tozero"),
        showlegend=False, margin=dict(r=190))
    return fig


# --------------------------------------------------------------------------- Germany tab
def germany_vs_rest(df, metric):
    """Line chart: Germany (blue) vs all other countries (grey) for one yearly metric."""
    groups = {"Germany": df[df["country"] == "Germany"],
              "All other countries": df[df["country"] != "Germany"]}
    fig = go.Figure()
    for name, g in groups.items():
        if metric == "ai":
            y = share(g, "ai_use", "Uses AI")
        elif metric == "unfav":
            s = g.dropna(subset=["ai_sentiment"])
            y = s.groupby("year")["ai_sentiment"].apply(
                lambda v: v.isin(["Unfavorable", "Very unfavorable"]).mean() * 100)
        else:
            y = share(g, "work_mode", "Remote")
        is_de = name == "Germany"
        color = P.BLUE if is_de else P.GREY
        fig.add_trace(go.Scatter(x=y.index, y=y.values, name=name,
                                 mode="lines+markers+text" if is_de else "lines+markers",
                                 line=dict(color=color, width=3.5 if is_de else 2),
                                 marker=dict(size=8, color=color),
                                 text=[f"{v:.0f}%" for v in y.values] if is_de else None,
                                 textposition="top center", textfont=dict(color=color),
                                 hovertemplate=f"{name} %{{x}}: %{{y:.1f}}%<extra></extra>"))
    titles = {"ai": "Using AI tools", "unfav": "Unfavourable towards AI",
              "remote": "Working fully remote"}
    fig.update_layout(
        title=f"{titles[metric]}: {P.colored('Germany', P.BLUE)} vs others",
        xaxis=YEAR_AXIS,
        yaxis=dict(title=None, ticksuffix="%", rangemode="tozero", showgrid=True),
        height=360, margin=dict(t=70))
    return fig


def germany_salary_by_role(df):
    s = salaries(df[(df["country"] == "Germany") & (df["year"] >= 2025)])
    s = s[~s["role_group"].isin(["Student", "Other"])].dropna(subset=["role_group"])
    g = s.groupby("role_group")["comp_usd"].agg(median="median", n="size")
    g = g[g["n"] >= MIN_N].sort_values("median")
    if g.empty:
        return None
    fig = go.Figure(go.Bar(
        x=g["median"], y=g.index, orientation="h",
        marker_color=[P.BLUE if r == "Data & AI" else P.GREY_LIGHT for r in g.index],
        text=[f"${v/1000:.0f}k" for v in g["median"]], textposition="outside", cliponaxis=False,
        customdata=g["n"],
        hovertemplate="%{y}: $%{x:,.0f}<br>respondents: %{customdata}<extra></extra>"))
    fig.update_layout(
        title=f"Median salary by role in Germany, 2025–26 ({P.colored('Data & AI', P.BLUE)} highlighted)",
        xaxis=dict(visible=False, range=[0, g["median"].max() * 1.15]),
        yaxis=dict(title=None, showgrid=False), height=460)
    return fig
