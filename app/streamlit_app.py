"""Developer Landscape 2023–2026 — interactive dashboard.

Run locally with:  streamlit run app/streamlit_app.py
"""
import streamlit as st

import charts as C
import palette as P
from data import MIN_N, apply_filters, load_data, salaries, share

st.set_page_config(page_title="Developer Landscape 2023–2026", page_icon=":bar_chart:",
                   layout="wide")

df = load_data()

# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Filters")
    professionals_only = st.toggle("Professional developers only", value=True,
                                   help="Excludes students and people who code as a hobby.")
    countries = st.multiselect("Country", sorted(df["country"].dropna().unique()),
                               placeholder="All countries")
    roles = st.multiselect("Role", sorted(df["role_group"].dropna().unique()),
                           placeholder="All roles")
    exp_bands = st.multiselect("Years of coding", P.EXP_ORDER, placeholder="All levels")
    st.divider()
    st.caption(
        f"**Colour language** · "
        f"<span style='color:{P.BLUE}'>■ blue</span> positive or highlighted · "
        f"<span style='color:{P.CHERRY}'>■ cherry</span> negative · "
        f"<span style='color:{P.ORANGE}'>■ orange</span> neutral comparison · "
        f"<span style='color:#999999'>■ grey</span> context",
        unsafe_allow_html=True)
    st.caption("Data: [Stack Overflow Developer Survey](https://survey.stackoverflow.co/) "
               "2023–2026 (ODbL).")

d = apply_filters(df, countries, roles, exp_bands, professionals_only)

# ----------------------------------------------------------------------------- header
st.title("Developer Landscape 2023–2026")
st.markdown("How the developer profession changed as AI tools went from novelty to daily routine. "
            "Use the filters on the left; every chart and number updates.")

if len(d) < MIN_N:
    st.warning("Fewer than 30 respondents match these filters. Please widen your selection.")
    st.stop()

# ----------------------------------------------------------------------------- KPI row
first, last = 2023, 2026
ai = share(d, "ai_use", "Uses AI")
unfav = (d.dropna(subset=["ai_sentiment"]).groupby("year")["ai_sentiment"]
           .apply(lambda s: s.isin(["Unfavorable", "Very unfavorable"]).mean() * 100))
pay = salaries(d).groupby("year")["comp_usd"].median()
remote = share(d, "work_mode", "Remote")


def kpi(col, label, series, fmt, delta_fmt, delta_color, help_text):
    if last in series and first in series:
        col.metric(label, fmt(series[last]), delta_fmt(series[last] - series[first]),
                   delta_color=delta_color, border=True, help=help_text)
    else:
        col.metric(label, "–", border=True, help=help_text)


k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Respondents", f"{len(d):,}", border=True, help="All four survey years, after filters.")
kpi(k2, "Use AI tools (2026)", ai, lambda v: f"{v:.0f}%", lambda v: f"{v:+.0f} pts vs 2023",
    "blue", "Share of respondents who use AI tools in their work.")
kpi(k3, "Negative on AI (2026)", unfav, lambda v: f"{v:.0f}%",
    lambda v: f"{v:+.0f} pts vs 2023", "red", "Unfavourable or very unfavourable.")
kpi(k4, "Median salary (2026)", pay, lambda v: f"${v:,.0f}", lambda v: f"{v:+,.0f} USD vs 2023",
    "blue", "Yearly compensation in USD, values below $1k or above $1M removed.")
kpi(k5, "Fully remote (2026)", remote, lambda v: f"{v:.0f}%", lambda v: f"{v:+.0f} pts vs 2023",
    "orange", "Share working fully remote.")


def show(fig, note=None):
    """Draw a chart, or a friendly message if the selection has too little data for it."""
    if fig is None:
        st.info("Not enough data for this chart with the current filters.")
        return
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
    if note:
        st.caption(note)


# ----------------------------------------------------------------------------- tabs
tab_ai, tab_pay, tab_work, tab_de = st.tabs(["AI in the workflow", "Pay", "Work & skills", "Germany"])

with tab_ai:
    left, right = st.columns(2)
    with left:
        show(C.ai_use_by_experience(d))
    with right:
        show(C.sentiment(d))
    show(C.trust_by_role(d),
         "The trust question used the same scale only in 2024 and 2025. "
         f"Roles with fewer than {MIN_N} answers are hidden.")

with tab_pay:
    year = st.select_slider("Map year", options=P.YEARS, value=2026)
    show(C.salary_map(d, year),
         f"Countries with fewer than {MIN_N} salary answers stay grey. Salaries in USD.")
    left, right = st.columns(2)
    with left:
        show(C.pay_by_experience(d),
             "Each salary is divided by the median of its own country and year, "
             "so roles can be compared fairly across countries.")
    with right:
        show(C.remote_premium(d),
             f"Largest markets in the selection with at least {MIN_N} answers per work mode.")

with tab_work:
    left, right = st.columns(2)
    with left:
        show(C.work_mode(d))
    with right:
        show(C.role_shares(d), "Full-stack and back-end are left out so smaller roles stay readable.")
    skill_year = st.select_slider("Year for skills", options=P.YEARS, value=2026)
    left, right = st.columns(2)
    with left:
        show(C.top_items(d, "languages", skill_year, "languages"))
    with right:
        show(C.top_items(d, "databases", skill_year, "databases"))
    st.caption("From 2025 respondents tick more options on average, so shares rise for most items; "
               "compare ranks rather than absolute shares across years.")

with tab_de:
    st.markdown("Germany is the second-largest group in the survey. "
                "This tab ignores the country filter and compares Germany with all other countries; "
                "the role, experience and professional filters still apply.")
    d_de = apply_filters(df, [], roles, exp_bands, professionals_only)
    c1, c2, c3 = st.columns(3)
    with c1:
        show(C.germany_vs_rest(d_de, "ai"))
    with c2:
        show(C.germany_vs_rest(d_de, "unfav"))
    with c3:
        show(C.germany_vs_rest(d_de, "remote"))
    show(C.germany_salary_by_role(d_de), f"Roles with fewer than {MIN_N} salary answers are hidden.")
