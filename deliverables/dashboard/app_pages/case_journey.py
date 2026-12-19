import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from dashboard_data import BLUE, GREY, GRID, INK, MUTED, RED, load

jg, ty = load("journey_groups"), load("journey_types")
AX = dict(gridColor=GRID, labelColor=MUTED, titleColor=MUTED, domain=False)
THEMES = ["Stock loss", "Store damage and break-ins", "Staff and customer safety", "Other offences", "All offences"]
THEME_WHAT = {"Stock loss": "theft, fraud and possession of stolen property", "Store damage and break-ins": "break and enter, and mischief", "Staff and customer safety": "robbery, threats, assault and weapons",
              "Other offences": "every other offence type", "All offences": "every offence type"}
OUTS = ["Guilty plea", "Withdrawn or stayed", "Other", "Trial"]
OUT_RANGE = [BLUE, GREY, "#d9d9d9", RED]
MIN_N = 50

st.title("What happens after a case reaches court?")
st.markdown("An offence reported to police matters to Canadian Tire only as far as the case goes. This page follows youth cases through court for the same retail groups used on the earlier pages. "
            "It covers all 54 courts, including Ottawa, because these figures need no demographics. A **case** is all charges against one young person on one information.")
theme = st.segmented_control("Risk type", THEMES, default="Stock loss", required=True, key="journey_theme")
row = lambda th, rg="All regions": jg[(jg.theme == th) & (jg.region == rg)].iloc[0]
a, allr = row(theme), row("All offences")
nm = theme.lower() if theme not in ("All offences", "Other offences") else theme.lower()

with st.container(horizontal=True):
    st.metric("Completed cases", f"{a.disposed:,.0f}", border=True)
    st.metric("Average length", f"{a.days:.0f} days", f"{a.days - allr.days:+.0f} against all offences", delta_color="off", border=True, help=f"About {a.days / 30.4:.1f} months, from the first scheduled appearance to the last. Cases with bench warrants are left out.")
    st.metric("Court appearances", f"{a.appearances:.1f}", f"{a.appearances - allr.appearances:+.1f} against all offences", delta_color="off", border=True)
    st.metric("Withdrawn or stayed", f"{a.withdrawn_share:.0%}", f"{(a.withdrawn_share - allr.withdrawn_share) * 100:+.0f} points against all offences", delta_color="off", border=True)
    st.metric("Guilty plea", f"{a.guilty_share:.0%}", f"{(a.guilty_share - allr.guilty_share) * 100:+.0f} points against all offences", delta_color="off", border=True)

# ---------- 1. how long ----------
with st.container(border=True):
    st.subheader(f"{theme} cases take about {a.days:.0f} days ({a.days / 30.4:.1f} months) and {a.appearances:.1f} court appearances" if theme != "All offences"
                 else f"A typical youth case takes about {a.days:.0f} days ({a.days / 30.4:.1f} months) and {a.appearances:.1f} court appearances")
    st.caption(f"Average days from the first scheduled appearance to the last, by offence type. Red marks {THEME_WHAT[theme]}. The line is the average for all offences. "
               "Offence types with fewer than 20 completed cases are not shown.")
    d = ty[ty.disp >= 20].copy()
    d["Group"] = np.where((d.theme == theme) | (theme == "All offences"), "Selected group", "Other offences")
    order = d.sort_values("days", ascending=False).offence_type.tolist()
    y = alt.Y("offence_type:N", sort=order, title=None, axis=alt.Axis(labelLimit=260, labelColor=INK, ticks=False, domain=False, labelOverlap=False))
    pts = alt.Chart(d).mark_circle(size=100, opacity=1, stroke="white", strokeWidth=1.5).encode(
        x=alt.X("days:Q", title="Average days to complete a case", axis=alt.Axis(**AX)), y=y,
        color=alt.Color("Group:N", scale=alt.Scale(domain=["Selected group", "Other offences"], range=[RED, GREY]), legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("offence_type", title="Offence"), alt.Tooltip("days", title="Average days", format=".0f"), alt.Tooltip("app", title="Appearances", format=".1f"), alt.Tooltip("disp", title="Completed cases", format=",")])
    rule = alt.Chart(pd.DataFrame({"x": [allr.days]})).mark_rule(strokeDash=[6, 4], strokeWidth=1.5, color=MUTED).encode(x="x:Q")
    st.altair_chart((rule + pts).properties(height=22 * len(d) + 20))
    reg = jg[(jg.theme == theme) & (jg.region != "All regions")].copy()
    reg["Enough"] = np.where(reg.disposed >= MIN_N, "Enough cases", f"Fewer than {MIN_N} cases")
    big = reg[reg.disposed >= MIN_N].sort_values("days")
    st.markdown(f"**By court region:** {theme.lower()} cases are quickest in {big.iloc[0].region} (about {big.iloc[0].days:.0f} days) and slowest in {big.iloc[-1].region} ({big.iloc[-1].days:.0f} days), counting regions with at least {MIN_N} completed cases. "
                "Averages for small groups swing with a few long cases, so read them as rough.")
    with st.expander("View the court regions as a table"):
        st.dataframe(reg.sort_values("days")[["region", "disposed", "days", "appearances"]], hide_index=True,
                     column_config={"region": "Court region", "disposed": st.column_config.NumberColumn("Completed cases", format="localized"), "days": st.column_config.NumberColumn("Average days", format="%.0f"), "appearances": st.column_config.NumberColumn("Appearances", format="%.1f")})

# ---------- 2. how cases end ----------
with st.container(border=True):
    reg = jg[(jg.theme == theme) & (jg.region != "All regions")].copy()
    ok = reg[reg.disposed >= MIN_N].sort_values("withdrawn_share")
    st.subheader(f"{theme} cases end very differently by region: {ok.iloc[-1].withdrawn_share:.0%} are withdrawn or stayed in {ok.iloc[-1].region}, against {ok.iloc[0].withdrawn_share:.0%} in {ok.iloc[0].region}" if theme != "All offences"
                 else f"Cases end very differently by region: {ok.iloc[-1].withdrawn_share:.0%} are withdrawn or stayed in {ok.iloc[-1].region}, against {ok.iloc[0].withdrawn_share:.0%} in {ok.iloc[0].region}")
    st.caption("How completed cases ended, by court region. Regions with fewer than 50 completed cases are marked and should be read as rough. The file does not say why a case is withdrawn or stayed.")
    long = []
    for r in reg.itertuples():
        lab = f"{r.region} ({r.disposed:,.0f} cases)" + ("  †" if r.disposed < MIN_N else "")
        for o, v, n_ in zip(OUTS, (r.guilty_share, r.withdrawn_share, 1 - r.guilty_share - r.withdrawn_share - r.trial_share, r.trial_share), (r.guilty_plea, r.withdrawn, r.other, r.trial)):
            long.append(dict(label=lab, outcome=o, share=v, cases=int(n_), w=r.withdrawn_share))
    long = pd.DataFrame(long)
    order = long.drop_duplicates("label").sort_values("w", ascending=False).label.tolist()
    ch = alt.Chart(long).mark_bar(size=24, stroke="white", strokeWidth=2).encode(
        y=alt.Y("label:N", sort=order, title=None, axis=alt.Axis(labelLimit=300, labelColor=INK, ticks=False, domain=False, labelOverlap=False)),
        x=alt.X("share:Q", stack="normalize", title="Share of completed cases", axis=alt.Axis(format="%", **AX)),
        color=alt.Color("outcome:N", scale=alt.Scale(domain=OUTS, range=OUT_RANGE), legend=alt.Legend(orient="top", title=None)),
        order=alt.Order("order:Q"), tooltip=[alt.Tooltip("label", title="Court region"), alt.Tooltip("outcome", title="How it ended"), alt.Tooltip("share", title="Share", format=".1%"), alt.Tooltip("cases", title="Cases", format=",")]
    ).transform_calculate(order="indexof(['Guilty plea','Withdrawn or stayed','Other','Trial'], datum.outcome)")
    st.altair_chart(ch.properties(height=44 * len(order) + 40))
    st.caption("† fewer than 50 completed cases.")

# ---------- 3. trial dates ----------
with st.container(border=True):
    td = []
    for th in THEMES:
        r = row(th)
        td += [dict(group=th, outcome=o, share=v / r.trial_date if r.trial_date else 0, cases=int(v), n=int(r.trial_date)) for o, v in
               (("Trial held", r.trial), ("Guilty plea on the day", r.trial_date_guilty), ("Withdrawn on the day", r.trial_date_withdrawn), ("Other on the day", r.trial_date_other))]
    td = pd.DataFrame(td)
    st.subheader(f"Of {a.trial_date:,.0f} {nm} cases that reached a trial date, only {a.trial_share * a.disposed / a.trial_date:.0%} had a trial" if a.trial_date else "No cases reached a trial date")
    st.caption("A case 'reaches a trial date' when it is still open on its scheduled trial day. Most end that day with a guilty plea or a withdrawal, so no trial is held and no witness testifies.")
    TO = ["Trial held", "Guilty plea on the day", "Withdrawn on the day", "Other on the day"]
    c2 = alt.Chart(td).mark_bar(size=24, stroke="white", strokeWidth=2).encode(
        y=alt.Y("group:N", sort=THEMES, title=None, axis=alt.Axis(labelLimit=260, labelColor=INK, ticks=False, domain=False, labelOverlap=False)),
        x=alt.X("share:Q", stack="normalize", title="Share of cases that reached a trial date", axis=alt.Axis(format="%", **AX)),
        color=alt.Color("outcome:N", scale=alt.Scale(domain=TO, range=[RED, BLUE, GREY, "#d9d9d9"]), legend=alt.Legend(orient="top", title=None)),
        order=alt.Order("order:Q"), tooltip=[alt.Tooltip("group", title="Group"), alt.Tooltip("outcome", title="How it ended"), alt.Tooltip("share", title="Share", format=".1%"), alt.Tooltip("cases", title="Cases", format=","), alt.Tooltip("n", title="Reached a trial date", format=",")]
    ).transform_calculate(order="indexof(['Trial held','Guilty plea on the day','Withdrawn on the day','Other on the day'], datum.outcome)")
    st.altair_chart(c2.properties(height=240))
    if a.trial_date and a.trial_date < MIN_N:
        st.caption(f"Only {a.trial_date:,.0f} {nm} cases reached a trial date, so read the shares as rough.")
    with st.expander("View as a table"):
        st.dataframe(td, hide_index=True, column_config={"group": "Group", "outcome": "How it ended", "share": st.column_config.NumberColumn("Share", format="percent"), "cases": "Cases", "n": "Reached a trial date"})

# ---------- Canadian Tire ----------
with st.container(border=True):
    st.subheader("What this means for Canadian Tire")
    collapse = 1 - a.trial / a.trial_date if a.trial_date else np.nan
    st.markdown(f"""
- **Plan for a long wait.** A {nm if theme != 'All offences' else 'youth'} case stays open about {a.days / 30.4:.0f} months and {a.appearances:.1f} court appearances. Footage, receipts and records tied to a reported incident may need to be kept at least that long.
- **Most reported cases end without a trial or a verdict.** {a.withdrawn_share:.0%} are withdrawn or stayed and {a.guilty_share:.0%} end in a guilty plea. A guilty plea is the main way a case ends with a finding. For withdrawn cases, the company may want recovery routes outside court.
- **Where the case is heard changes the odds.** {ok.iloc[-1].region} shows {ok.iloc[-1].withdrawn_share:.0%} withdrawn or stayed and {ok.iloc[0].region} {ok.iloc[0].withdrawn_share:.0%}. The next page asks which courts stand out beyond what their offence mix predicts.
- **Trial dates rarely produce testimony.** {collapse:.0%} of {nm} cases that reached a trial date ended that day without a trial. If store staff are called as witnesses, it is worth asking the Crown about witness-on-call arrangements.
- **Youth court only.** These patterns describe youth cases. Adult cases for the same offences are not in the file and may look different.
""")
