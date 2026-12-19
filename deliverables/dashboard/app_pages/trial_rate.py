import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from dashboard_data import BLUE, GREY, GRID, INK, MUTED, RED, driver_chart, load, summary

corr, off, area, tt, hu = load("driver_correlations"), load("offences"), load("trial_area"), load("trial_offence"), load("health_units")
S = summary()
off = off[off.in_driver_analysis]
themes = off.drop_duplicates("offence_type").set_index("offence_type").retail_theme
tt = tt.assign(theme=tt.offence_type.map(themes))
area = area.assign(z=(area.trials - area.expected) / np.sqrt(area.expected))
CUT = 3.19  # two-sided 5% across 35 areas (Bonferroni)
high = area[area.z > CUT].sort_values("z", ascending=False)
low = area[area.z < -CUT]
names = ", ".join(high.unit)
t = corr[corr.outcome == "trial_rate"]
AX = dict(gridColor=GRID, labelColor=MUTED, titleColor=MUTED, domain=False)

st.title("What drives the trial rate?")
st.markdown(f"The trial rate is the share of completed cases that end in a trial. Across the {S['areas']} areas it is **{S['trials'] / S['disposed']:.1%}** ({S['trials']} trials in {S['disposed']:,} completed cases). "
            "Most cases end earlier, through a withdrawal, a stay or a guilty plea.")

with st.container(border=True):
    st.subheader("The type of offence matters most: sexual and violent offences go to trial more often, theft almost never does")
    st.caption("Share of completed cases that ended in a trial, with the 95% range. Offence types with fewer than 25 completed cases are not shown. Red marks the offences in our three retail groups.")
    d = tt[tt.cases_disposed >= 25].copy()
    d["Group"] = np.where(d.theme == "Other", "Other offences", "Retail group")
    order = d.sort_values("trial_rate", ascending=False).offence_type.tolist()
    y = alt.Y("offence_type:N", sort=order, title=None, axis=alt.Axis(labelLimit=260, labelColor=INK, ticks=False, domain=False, labelOverlap=False))
    ci = alt.Chart(d).mark_rule(strokeWidth=3, color="#d4d4d4").encode(x=alt.X("ci_low:Q", title=None), x2="ci_high:Q", y=y)
    pts = alt.Chart(d).mark_circle(size=100, opacity=1, stroke="white", strokeWidth=1.5).encode(
        x=alt.X("trial_rate:Q", title="Trial rate", axis=alt.Axis(format="%", **AX)), y=y,
        color=alt.Color("Group:N", scale=alt.Scale(domain=["Retail group", "Other offences"], range=[RED, GREY]), legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("offence_type", title="Offence"), alt.Tooltip("trial_rate", title="Trial rate", format=".1%"), alt.Tooltip("disposed_after_trial", title="Trials"), alt.Tooltip("cases_disposed", title="Completed cases", format=",")])
    st.altair_chart((ci + pts).properties(height=22 * len(d) + 20))
    with st.expander("View as a table"):
        st.dataframe(tt[["offence_type", "theme", "cases_disposed", "disposed_after_trial", "trial_rate", "ci_low", "ci_high"]], hide_index=True,
                     column_config={"offence_type": "Offence", "theme": "Retail group", "cases_disposed": st.column_config.NumberColumn("Completed cases", format="localized"), "disposed_after_trial": "Trials",
                                    "trial_rate": st.column_config.NumberColumn("Trial rate", format="percent"), "ci_low": st.column_config.NumberColumn("95% low", format="percent"), "ci_high": st.column_config.NumberColumn("95% high", format="percent")})

with st.container(border=True):
    st.subheader("Some areas have clearly more trials than their offence mix predicts. Demographics do not explain why")
    st.caption("Each dot is a health unit. The expected number of trials applies the Ontario trial rate for each offence type to that unit's own mix of offences. Dots above the line have more trials than expected.")
    a = area.assign(Flag=np.where(area.z > CUT, "Clearly more than expected", "Within the range of chance"))
    mx = float(max(a.expected.max(), a.trials.max())) * 1.05
    ref = alt.Chart(pd.DataFrame({"x": [0, mx], "y": [0, mx]})).mark_line(strokeDash=[6, 4], strokeWidth=1.5, color=MUTED).encode(x="x:Q", y="y:Q")
    pts = alt.Chart(a).mark_circle(size=110, opacity=0.9, stroke="white", strokeWidth=1.5).encode(
        x=alt.X("expected:Q", title="Trials expected from the offence mix", axis=alt.Axis(**AX), scale=alt.Scale(domain=[0, mx])),
        y=alt.Y("trials:Q", title="Trials seen", axis=alt.Axis(**AX), scale=alt.Scale(domain=[0, mx])),
        color=alt.Color("Flag:N", scale=alt.Scale(domain=["Clearly more than expected", "Within the range of chance"], range=[RED, GREY]), legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("unit", title="Health unit"), alt.Tooltip("trials", title="Trials seen"), alt.Tooltip("expected", title="Expected", format=".1f"), alt.Tooltip("disposed", title="Completed cases", format=","), alt.Tooltip("z", title="Distance from expected (z)", format=".1f")])
    flag = a[a.z > CUT].sort_values("trials").reset_index(drop=True)
    labs = [alt.Chart(flag[flag.index % 2 == k]).mark_text(align="left", dx=9, dy=dy, fontSize=11, color=INK).encode(x="expected:Q", y="trials:Q", text="unit:N") for k, dy in ((0, 10), (1, -10))]
    st.altair_chart((ref + pts + labs[0] + labs[1]).properties(height=420))
    st.markdown(f"**{len(high)} areas have clearly more trials than expected:** {names}. **{len(low) if len(low) else 'None'} have clearly fewer.** "
                f"Differences between areas are far larger than chance would produce (chi-square {S['chi_square']:.0f} on {S['chi_df']} degrees of freedom, p < 0.001), "
                f"yet the offence mix explains little of them (correlation {S['rho_trial_vs_mix']:.2f} between each area's trial rate and its expected rate).")
    with st.expander("View as a table"):
        st.dataframe(area.sort_values("z", ascending=False)[["unit", "disposed", "trials", "expected", "z"]], hide_index=True,
                     column_config={"unit": "Health unit", "disposed": "Completed cases", "trials": "Trials seen", "expected": st.column_config.NumberColumn("Expected", format="%.1f"), "z": st.column_config.NumberColumn("Distance from expected (z)", format="%.1f")})

with st.container(border=True):
    st.subheader("No area characteristic has a reliable link to the trial rate")
    st.caption(f"Each dot compares one characteristic with the area's trial rate. The smallest adjusted p-value is {t.q.min():.2f}, so every mark is hollow. "
               f"Trials are rare ({S['areas_five_trials_or_fewer']} of {S['areas']} areas had five or fewer), so small links would be hard to detect even if they existed.")
    st.altair_chart(driver_chart(t))
    hi_imm = high.merge(hu[["unit", "immigrant_pct"]], on="unit").immigrant_pct
    st.markdown(f"The {len(high)} areas above expectation have immigrant shares from {hi_imm.min():.0f}% to {hi_imm.max():.0f}%, so they are not alike demographically. "
                "The cause is probably something this file lacks, such as local court practice, trial capacity, or how serious cases are within an offence type.")

mix = off.assign(w=off.pre_trial_withdrawn + off.at_trial_withdrawn, g=off.pre_trial_guilty_plea + off.at_trial_guilty_plea)
mix["other"] = mix.cases_disposed - mix.w - mix.g - mix.disposed_after_trial
OUTS = ["Guilty plea", "Withdrawn or stayed", "Other", "Trial"]
rows = []
for name, sub in [(k, mix[mix.retail_theme == k]) for k in ["Stock loss", "Store damage and break-ins", "Staff and customer safety", "Other"]] + [("All offences", mix)]:
    n = sub.cases_disposed.sum()
    rows += [dict(group="Other offences" if name == "Other" else name, outcome=o, share=sub[c].sum() / n, cases=int(sub[c].sum())) for o, c in zip(OUTS, ["g", "w", "other", "disposed_after_trial"])]
mx_ = pd.DataFrame(rows)
with st.container(border=True):
    sl = mx_[mx_.group == "Stock loss"].set_index("outcome").share
    st.subheader(f"Stock-loss cases rarely reach trial: {sl['Trial']:.1%} do, while {sl['Withdrawn or stayed']:.0%} are withdrawn or stayed and {sl['Guilty plea']:.0%} end in a guilty plea")
    st.caption("How completed cases ended, by retail group.")
    gorder = ["Stock loss", "Store damage and break-ins", "Staff and customer safety", "Other offences", "All offences"]
    chart = alt.Chart(mx_).mark_bar(size=24, stroke="white", strokeWidth=2).encode(
        y=alt.Y("group:N", sort=gorder, title=None, axis=alt.Axis(labelLimit=260, labelColor=INK, ticks=False, domain=False, labelOverlap=False)),
        x=alt.X("share:Q", stack="normalize", title="Share of completed cases", axis=alt.Axis(format="%", **AX)),
        color=alt.Color("outcome:N", scale=alt.Scale(domain=OUTS, range=[BLUE, GREY, "#d9d9d9", RED]), legend=alt.Legend(orient="top", title=None)),
        order=alt.Order("order:Q"), tooltip=[alt.Tooltip("group", title="Group"), alt.Tooltip("outcome", title="How it ended"), alt.Tooltip("share", title="Share", format=".1%"), alt.Tooltip("cases", title="Cases", format=",")]
    ).transform_calculate(order="indexof(['Guilty plea','Withdrawn or stayed','Other','Trial'], datum.outcome)").properties(height=230)
    st.altair_chart(chart)
    safe = tt.set_index("offence_type").trial_rate
    st.markdown(f"""
**What this means for Canadian Tire**
- **Theft cases seldom need a witness at trial.** Theft ends in trial {safe['Theft']:.1%} of the time, fraud {safe['Fraud']:.1%} and possession of stolen property {safe['Possess Stolen Property']:.1%}.
- **Safety incidents carry more court time.** Robbery goes to trial {safe['Robbery']:.1%} of the time, major assault {safe['Major Assault']:.1%} and sexual assault {safe['Sexual Assault']:.1%}, which matters if store staff are witnesses.
- **Location matters more than community makeup.** If store staff may be called as witnesses, expect more trials in {names}.
""")
    with st.expander("View as a table"):
        st.dataframe(mx_, hide_index=True, column_config={"group": "Group", "outcome": "How it ended", "share": st.column_config.NumberColumn("Share", format="percent"), "cases": st.column_config.NumberColumn("Cases", format="localized")})
