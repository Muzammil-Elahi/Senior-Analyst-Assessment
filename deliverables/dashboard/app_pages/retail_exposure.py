import altair as alt
import streamlit as st
from dashboard_data import GREY, GRID, INK, MUTED, RED, VIEWS, case_column, load

hu, courts = load("health_units"), load("courts")
ottawa_in = bool(courts.set_index("court").in_driver_analysis["Ottawa"])

st.title("Where is retail-related youth crime highest?")
st.markdown("Youth court cases in Ontario, grouped by the risks they pose to a retailer such as Canadian Tire.")
view = st.segmented_control("Risk type", list(VIEWS), default="Stock loss", required=True)
key, what = VIEWS[view]
cases, rate = case_column(key), f"rate_{key}"

kids = hu.children_17_under
avg = hu[cases].sum() / kids.sum() * 1000
north = hu.is_north
north_rate = hu.loc[north, cases].sum() / kids[north].sum() * 1000
rest_rate = hu.loc[~north, cases].sum() / kids[~north].sum() * 1000
with st.container(horizontal=True):
    st.metric("Cases in Ontario", f"{courts[cases].sum():,}", border=True, help="All 54 courts, including Ottawa.")
    st.metric("Share of all youth cases", f"{courts[cases].sum() / courts.cases_received.sum():.0%}", border=True)
    st.metric("Northern rate per 1,000 children", f"{north_rate:.1f}", border=True)
    st.metric("Rate in the rest of Ontario", f"{rest_rate:.1f}", border=True)

with st.container(border=True):
    st.subheader(f"{view}: northern areas run at {north_rate / rest_rate:.1f} times the rate of the rest of Ontario")
    st.caption(f"{what}. Cases received per 1,000 people aged 17 and under, by health unit. The dashed line is the average, {avg:.1f}.")
    d = hu[["unit", "court_region", cases, rate, "is_north"]].rename(columns={cases: "cases", rate: "rate"})
    d["Area"] = d.is_north.map({True: "Northern Ontario", False: "Rest of Ontario"})
    y = alt.Y("unit:N", sort="-x", title=None, axis=alt.Axis(labelLimit=300, labelOverlap=False, labelColor=INK, ticks=False, domain=False))
    bars = alt.Chart(d).mark_bar(cornerRadiusEnd=4, size=13).encode(
        x=alt.X("rate:Q", title="Cases per 1,000 people aged 17 and under", axis=alt.Axis(gridColor=GRID, labelColor=MUTED, titleColor=MUTED, domain=False, tickCount=6)),
        y=y,
        color=alt.Color("Area:N", scale=alt.Scale(domain=["Northern Ontario", "Rest of Ontario"], range=[RED, GREY]), legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("unit", title="Health unit"), alt.Tooltip("court_region", title="Court region"),
                 alt.Tooltip("rate", title="Rate per 1,000", format=".1f"), alt.Tooltip("cases", title="Cases", format=",")])
    line = alt.Chart(d.head(1)).transform_calculate(avg=str(avg))
    rule = line.mark_rule(strokeDash=[6, 4], strokeWidth=1.5, color=MUTED).encode(x="avg:Q")
    st.altair_chart((bars + rule).properties(height=805))
    if not ottawa_in:
        st.info("**Ottawa is not on this chart.** The file has Ottawa's court cases but no Ottawa demographics, so no rate can be worked out. "
                f"Its {courts.set_index('court').loc['Ottawa', cases]:,} cases are in the Ontario totals above. The Data notes page explains why and how to fix it.", icon=":material/info:")
    with st.expander("View as a table"):
        st.dataframe(d.sort_values("rate", ascending=False)[["unit", "court_region", "cases", "rate"]], hide_index=True,
                     column_config={"unit": "Health unit", "court_region": "Court region", "cases": st.column_config.NumberColumn("Cases", format="localized"),
                                    "rate": st.column_config.NumberColumn("Rate per 1,000", format="%.1f")})
st.caption("These are cases that reached youth court, not incidents in stores. Rates in small areas rest on few cases, so check the case count before acting on a rank.")
