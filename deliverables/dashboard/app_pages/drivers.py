import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from dashboard_data import INK, MUTED, RED, VIEWS, case_column, direction, driver_chart, load, scatter_chart, strength, summary

hu, corr, mat, groups = load("health_units"), load("driver_correlations"), load("driver_matrix"), load("driver_clusters")
S = summary()

st.title("What goes with youth crime rates?")
st.markdown("We compared 15 census characteristics of Ontario's health units with their youth court case rates. "
            "A link between two things does not show that one causes the other.")
view = st.segmented_control("Risk type", list(VIEWS), default="All youth cases", required=True, key="drivers_view")
key, what = VIEWS[view]
t = corr[corr.outcome == key]
rate_col = "rate_all" if key == "all" else f"rate_{key}"

phrase = "youth case" if key == "all" else view.lower()
reliable = t[t.q < 0.05]
held = reliable[reliable.q_north < 0.05]
top = t.loc[t.rho.abs().idxmax()]
north, kids = hu.is_north, hu.children_17_under
ratio = (hu.loc[north, case_column(key)].sum() / kids[north].sum()) / (hu.loc[~north, case_column(key)].sum() / kids[~north].sum())

with st.container(border=True):
    if len(reliable) == 0:
        st.subheader(f"No characteristic has a reliable link to {phrase} rates")
    elif len(held) == 0:
        st.subheader(f"{len(reliable)} of 15 characteristics link to {phrase} rates, but none hold once the north–south gap is removed")
    else:
        st.subheader(f"{len(reliable)} of 15 characteristics link to {phrase} rates, and {len(held)} still hold once the north–south gap is removed")
    st.caption(f"{what}. Each dot compares one characteristic with the cases per 1,000 people aged 17 and under across {S['areas']} health units. "
               "A filled mark is reliable after allowing for 15 tests at once. A hollow mark could be chance. The grey line is the 95% range for the circle.")
    st.altair_chart(driver_chart(t))
    st.markdown(f"**Strongest link:** {top.label}, correlation {top.rho:+.2f} (95% range {top.ci_low:+.2f} to {top.ci_high:+.2f}). "
                f"Areas with more of it have {direction(top.rho)} {phrase} rates. "
                f"**North–south gap:** the seven northern units have {ratio:.1f} times the rate of the rest of Ontario, and they differ from the south on many characteristics, "
                "so the diamonds show what is left once that gap is taken out.")
    with st.expander("View as a table"):
        st.dataframe(t.sort_values("rho")[["label", "rho", "ci_low", "ci_high", "q", "rho_north", "q_north", "rho_rest", "q_rest", "loo_min", "loo_max"]], hide_index=True,
                     column_config={"label": "Characteristic", "rho": st.column_config.NumberColumn("Correlation", format="%.2f"), "ci_low": st.column_config.NumberColumn("95% low", format="%.2f"),
                                    "ci_high": st.column_config.NumberColumn("95% high", format="%.2f"), "q": st.column_config.NumberColumn("Adjusted p", format="%.3f"),
                                    "rho_north": st.column_config.NumberColumn("Gap removed", format="%.2f"), "q_north": st.column_config.NumberColumn("Adjusted p (gap removed)", format="%.3f"),
                                    "rho_rest": st.column_config.NumberColumn("Rest of Ontario only", format="%.2f"), "q_rest": st.column_config.NumberColumn("Adjusted p (rest only)", format="%.3f"),
                                    "loo_min": st.column_config.NumberColumn("Lowest leaving one area out", format="%.2f"), "loo_max": st.column_config.NumberColumn("Highest leaving one area out", format="%.2f")})

with st.container(border=True):
    st.subheader("Look at one characteristic")
    options = t.sort_values("rho", key=lambda s: -s.abs()).label.tolist()
    pick = st.selectbox("Characteristic", options, key="drivers_pick")
    r = t[t.label == pick].iloc[0]
    with st.container(horizontal=True):
        st.metric(f"Correlation, all {S['areas']} areas", f"{r.rho:+.2f}", border=True, help=f"95% range {r.ci_low:+.2f} to {r.ci_high:+.2f}")
        st.metric("North–south gap removed", f"{r.rho_north:+.2f}", border=True)
        st.metric(f"Rest of Ontario only ({S['areas'] - S['northern_areas']} areas)", f"{r.rho_rest:+.2f}", border=True)
        st.metric("Leaving one area out", f"{r.loo_min:+.2f} to {r.loo_max:+.2f}", border=True, help="Lowest and highest result when each area is dropped in turn.")
    driver_col = groups.loc[groups.label == pick, "driver"].iloc[0]
    st.altair_chart(scatter_chart(hu, driver_col, rate_col, pick, "Cases per 1,000 people aged 17 and under"))
    st.caption(f"This characteristic shows {strength(r.rho)} with {phrase} rates. "
               + ("The result holds up when any one area is left out." if np.sign(r.loo_min) == np.sign(r.loo_max) else "The sign changes when one area is left out, so treat this as unclear."))

with st.container(border=True):
    st.subheader("What this means for Canadian Tire")
    med = hu.groupby("is_north").immigrant_pct.median()
    if len(held) == 0:
        first = (f"- **Start with geography, not demographics.** For {view.lower()}, northern health units run at {ratio:.1f} times the rate of the rest of Ontario. "
                 "Once that gap is removed, no characteristic stands out, so where an area is explains more than who lives there.")
    else:
        first = (f"- **Geography and area makeup both matter.** For {view.lower()}, northern health units run at {ratio:.1f} times the rate of the rest of Ontario, "
                 f"but {len(held)} characteristics still link to the rate once that gap is removed, led by {held.loc[held.rho.abs().idxmax(), 'label'].lower()}. The north–south split does not explain it all.")
    st.markdown(first + f"""
- **Use the links as regional context only.** They describe area averages. They say nothing about any customer, employee or young person, and must not be used to profile people or neighbourhoods.
- **The immigration measures move together.** {len(S['big_cluster'])} measures (immigrants, recent immigrants, recent arrivals and visible minority share) are closely linked to each other, so the data cannot say which one matters. They also track the north–south split: the median northern area is {med[True]:.0f}% immigrants against {med[False]:.0f}% elsewhere.
- **To make this usable,** join Canadian Tire's store locations, incidents and shrink by health unit to this file, then test whether the court pattern matches what stores see.
""")

with st.expander("How to read these results"):
    st.markdown(f"""
- **Correlation** runs from −1 to 1. A value of −0.7 means areas with more of a characteristic tend to have lower rates. It uses ranks, so one extreme area cannot dominate.
- **95% range:** the range of values we would expect if we could repeat the study, found by resampling the {S['areas']} areas 2,000 times.
- **Reliable** means the adjusted p-value is below 0.05. Testing 15 characteristics at once will throw up some false alarms, so p-values are adjusted (Benjamini–Hochberg) to keep false alarms at about 5% of what is flagged.
- **North–south gap removed:** the {S['northern_areas']} northern units (Northeast and Northwest court regions) are shifted to the same average as the rest before comparing. The remaining {S['areas'] - S['northern_areas']} units are also tested on their own.
- **Small sample:** {S['areas']} areas is few. A result that is not flagged may still be real, and a flagged one can fail in a new year or province.
""")
    m = mat.set_index(mat.columns[0])
    names = m.columns.tolist()
    num = {n: k + 1 for k, n in enumerate(names)}
    long = m.stack().rename("r").reset_index()
    long.columns = ["row", "col", "r"]
    long["j"] = long.col.map(num)
    long["row_label"] = long.row.map(lambda n: f"{num[n]}. {n}")
    base = alt.Chart(long).encode(x=alt.X("j:O", title="Characteristic number", axis=alt.Axis(labelAngle=0, labelColor=MUTED, titleColor=MUTED)),
                                   y=alt.Y("row_label:N", title=None, sort=[f"{k}. {n}" for n, k in num.items()], axis=alt.Axis(labelLimit=330, labelColor=INK, ticks=False, labelOverlap=False)))
    heat = base.mark_rect(stroke="white", strokeWidth=2).encode(color=alt.Color("r:Q", scale=alt.Scale(domain=[-1, 0, 1], range=["#2370cd", "#efefef", RED]), legend=alt.Legend(title="Correlation", orient="top")),
                                                                 tooltip=[alt.Tooltip("row", title="Characteristic"), alt.Tooltip("col", title="Compared with"), alt.Tooltip("r", title="Correlation", format=".2f")])
    txt = base.mark_text(fontSize=10).encode(text=alt.Text("r:Q", format=".2f"), color=alt.condition("abs(datum.r) > 0.55", alt.value("white"), alt.value(INK)))
    st.markdown("**How the characteristics relate to each other.** Strong red or blue blocks show measures that carry much the same information.")
    st.altair_chart((heat + txt).properties(height=480))
