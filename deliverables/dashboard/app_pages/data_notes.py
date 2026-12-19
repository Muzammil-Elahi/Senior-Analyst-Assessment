import altair as alt
import pandas as pd
import streamlit as st
from dashboard_data import GRID, INK, MUTED, RED, load

courts, hu, checks = load("courts").set_index("court"), load("health_units"), pd.concat([load("checks"), load("step2_checks"), load("step3_checks"), load("step4_checks")], ignore_index=True)
st.title("Data notes")

if courts.in_driver_analysis["Ottawa"]:
    st.success("Ottawa's demographics have been added, so Ottawa is part of the driver analysis.")
else:
    leeds = hu[hu.health_unit.str.startswith("Leeds")].iloc[0]
    supplied = courts[courts.health_unit_source.str.startswith("Leeds")].cases_received.sum() / leeds.children_17_under * 1000
    st.header("Why Ottawa is left out of the driver analysis")
    st.markdown(f"""
The source file counts Ottawa's {courts.cases_received['Ottawa']:,} cases under Leeds, Grenville and Lanark, a neighbouring and much smaller area.
Ottawa's own demographics are missing from the file. Ottawa stays in every Ontario total and is left out only where cases are compared with demographics.

Three checks support this:

1. **The area is missing.** The file has 35 of Ontario's 36 health units of the time. The population it lacks is 883,376, and Ottawa's 2011 census population was 883,391.
2. **Leaving Ottawa in Leeds gives a false result.** Leeds, Grenville and Lanark would show {supplied:.0f} cases per 1,000 people aged 17 and under. Its corrected rate is {leeds.rate_all:.0f}.
3. **The conclusions do not depend on it.** For each driver, we tested Ottawa at values across the whole range seen in the other 35 areas. No strong driver (correlation of 0.4 or more) changed direction.
""")
    with st.container(border=True):
        o = load("ottawa_check").copy()
        st.subheader("Adding Ottawa would not reverse any strong driver")
        st.caption("Rank correlation with the youth case rate. The dot is the result without Ottawa. The line is the full range of results if Ottawa were added at any value seen in the other areas.")
        y = alt.Y("label:N", sort=alt.EncodingSortField("excluded", order="ascending"), title=None, axis=alt.Axis(labelLimit=300, labelOverlap=False, labelColor=INK, ticks=False, domain=False))
        x = lambda f: alt.X(f, title="Correlation (-1 to 1)", scale=alt.Scale(domain=[-1, 1]), axis=alt.Axis(gridColor=GRID, labelColor=MUTED, titleColor=MUTED, domain=False, tickCount=5))
        tip = [alt.Tooltip("label", title="Driver"), alt.Tooltip("excluded", title="Without Ottawa", format=".2f"), alt.Tooltip("low", title="Lowest with Ottawa", format=".2f"),
               alt.Tooltip("high", title="Highest with Ottawa", format=".2f")]
        base = alt.Chart(o)
        zero = alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color="#c2c2c2").encode(x="z:Q")
        st.altair_chart((zero + base.mark_rule(strokeWidth=2, color=MUTED).encode(x=x("low:Q"), x2="high:Q", y=y, tooltip=tip)
                         + base.mark_circle(size=90, color=RED, opacity=1, stroke="white", strokeWidth=2).encode(x=x("excluded:Q"), y=y, tooltip=tip)).properties(height=400))
        with st.expander("View as a table"):
            st.dataframe(o[["label", "in_leeds", "excluded", "low", "high"]].round(2), hide_index=True,
                         column_config={"label": "Driver", "in_leeds": "Ottawa counted in Leeds", "excluded": "Without Ottawa", "low": "Lowest with Ottawa", "high": "Highest with Ottawa"})
    st.subheader("How to resolve it")
    st.markdown("""
1. Get the 2011 National Household Survey profile for the City of Ottawa Health Unit (code 3551) from Statistics Canada. Use 2011 figures, because later years would not match the other 35 areas.
2. Save it as one row in `data/external/ottawa_demographics.csv`, with the column names listed in `scripts/02_prepare_data.py`.
3. Run `scripts/02_prepare_data.py` again. Ottawa then joins the analysis and this note disappears.

Asking the data owner for a corrected extract would also work.
""")

st.header("Other corrections")
st.dataframe(pd.DataFrame([
    ["Perth court", "Moved from Perth District to Leeds, Grenville and Lanark", "The town of Perth is in Lanark County. The court service lists it in its East region."],
    ["Simcoe court", "Moved from Simcoe Muskoka to Haldimand-Norfolk", "The town of Simcoe is in Norfolk County. The court service lists it in its Central West region."],
    ["Counts of -1 (4 rows)", "Kept", "The court service adjusts for cases transferred between courts, so small negatives are valid."],
    ["Percentages", "Recalculated from counts", "The source mixes text such as '0.8%' with decimals such as 0.008."],
    ["Oxford census families", "Estimated at 30,940", "Blank in the source. Worked out from the lone-parent count and percentage."],
    ["Offence groups", "'Admin of Justice' merged into 'Administration of Justice'", "Two names for one group."],
], columns=["Item", "What we did", "Why"]), hide_index=True)

st.header("Limits for Canadian Tire decisions")
st.markdown("""
- **Youth court cases only.** The file follows the Ontario Court of Justice youth report. It says nothing about adult crime, which is likely to be most retail crime.
- **Court location, not store location.** A theft case is counted at the court that heard it. The file does not say where it happened or whether a shop was involved.
- **Our retail groupings are a judgement.** Stock loss, store damage and safety combine offence types that matter to retailers. They are not categories in the source.
- **Area averages, not people.** Links with immigration, visible minority or family type describe areas. They must not be used to profile customers, staff or neighbourhoods.
- **Only 35 areas.** Seven are northern. Results are patterns to investigate, not rules, and small differences cannot be detected.
- **One undated period.** It is closest to the published 2013 report. Pending cases match cases received times average days over 365 (within 5%, and 0.99 correlated across courts), which fits a 12-month period. Use it to learn about patterns, not current risk.
""")
with st.expander(f"Validation checks: {(checks.result == 'Pass').sum()} of {len(checks)} passed"):
    st.dataframe(checks, hide_index=True, column_config={"check": "Check", "result": "Result", "detail": "Detail"})
