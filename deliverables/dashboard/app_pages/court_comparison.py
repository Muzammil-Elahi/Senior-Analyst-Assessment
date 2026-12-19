import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from dashboard_data import BLUE, DARK, GREY, GRID, INK, MUTED, RED, driver_chart, load, summary

sc, mod, dis, oc = load("court_scorecard"), load("court_models"), load("court_models_dispersion"), load("ops_correlations")
S = summary("step4_summary")
AX = dict(gridColor=GRID, labelColor=MUTED, titleColor=MUTED, domain=False)
METRICS = {"Case length": "days", "Withdrawn or stayed": "wd", "Guilty plea": "gp", "Trial-date ending without a trial": "collapse"}
MODEL_KEY = {"days": "days", "wd": "withdrawn", "gp": "guilty", "collapse": "collapse"}
WHAT = {"days": "the average number of days a case takes", "wd": "the number of cases withdrawn or stayed", "gp": "the number of guilty pleas", "collapse": "the number of trial dates that end without a trial"}
MORE = {"days": "slower", "wd": "more withdrawals", "gp": "more guilty pleas", "collapse": "more trial-date endings without a trial"}
LESS = {"days": "faster", "wd": "fewer withdrawals", "gp": "fewer guilty pleas", "collapse": "fewer trial-date endings without a trial"}

st.title("Do some courts handle cases differently from what their offence mix predicts?")
st.markdown("Courts hear different mixes of offences, and some offences take longer or end differently. To compare courts fairly, each court's **expected** result applies the Ontario figure for each offence type to that court's own mix. "
            "A **ratio** of 1 means the court is where its mix predicts. A ratio of 1.3 means 30% more than expected. All 54 courts are included, Ottawa too.")
metric_name = st.segmented_control("Compare courts on", list(METRICS), default="Withdrawn or stayed", required=True, key="courts_metric")
m = METRICS[metric_name]

df = sc.copy()
if m == "days":
    df["ratio"], df["lo"], df["hi"] = df.days_ratio, np.nan, np.nan
    df["flag"] = df.days_flag.map({"At least 25% longer than expected": "hi", "At least 20% shorter than expected": "lo", "Close to expected": "mid"})
    labs = {"hi": "Slower by 25% or more", "lo": "Faster by 20% or more", "mid": "Close to expected"}
else:
    df["ratio"], df["lo"], df["hi"] = df[f"{m}_ratio"], df[f"{m}_lo"], df[f"{m}_hi"]
    df["flag"] = df[f"{m}_flag"].map({"More than expected": "hi", "Fewer than expected": "lo", "Within the range of chance": "mid"})
    labs = {"hi": "More than expected", "lo": "Fewer than expected", "mid": "Within the range of chance"}
df = df[df.ratio.notna()].copy()
df["Flag"] = df.flag.map(labs)
hi, lo = df[df.flag == "hi"].sort_values("ratio", ascending=False), df[df.flag == "lo"].sort_values("ratio")
nm = lambda d, k=3: ", ".join(f"{r.court} ({r.ratio:.2f}×)" for r in d.head(k).itertuples())

with st.container(border=True):
    if len(hi) + len(lo) == 0:
        st.subheader(f"No court stands out on {metric_name.lower()}: they are as alike as chance allows")
    else:
        st.subheader(f"{len(hi)} courts are slower than their offence mix predicts and {len(lo)} are faster" if m == "days" else f"{len(hi)} courts have {MORE[m]} than their offence mix predicts and {len(lo)} have {LESS[m]}")
    if m == "days":
        st.caption("Ratio of each court's average case length to the length its offence mix predicts. Only averages are in the file, so there is no test of chance: courts are flagged when 25% slower or 20% faster, with at least 100 completed cases. "
                   "Averages swing with a few very long cases.")
    else:
        st.caption(f"Ratio of {WHAT[m]} to the number expected from the court's offence mix, with a 95% range. A court is flagged only if it is beyond what chance allows across 54 courts. Bigger dots are courts with more completed cases.")
    order = df.sort_values("ratio", ascending=False).court.tolist()
    y = alt.Y("court:N", sort=order, title=None, axis=alt.Axis(labelLimit=200, labelColor=INK, ticks=False, domain=False, labelOverlap=False))
    xs = alt.X("ratio:Q", title="Ratio to expected (1 means as expected)", scale=alt.Scale(type="log", domain=[0.2, 5]), axis=alt.Axis(values=[0.25, 0.5, 1, 2, 4], format="~g", **AX))
    one = alt.Chart(pd.DataFrame({"x": [1]})).mark_rule(color="#b5b5b5").encode(x="x:Q")
    dom = [labs["hi"], labs["lo"], labs["mid"]]
    col = alt.Color("Flag:N", scale=alt.Scale(domain=dom, range=[RED, BLUE, GREY]), legend=alt.Legend(orient="top", title=None))
    tip = [alt.Tooltip("court", title="Court"), alt.Tooltip("court_region", title="Court region"), alt.Tooltip("ratio", title="Ratio", format=".2f"), alt.Tooltip("disp", title="Completed cases", format=",")]
    layers = [one]
    if m != "days":
        d2 = df.assign(lo=df.lo.clip(lower=0.2), hi=df.hi.clip(upper=5))
        layers.append(alt.Chart(d2).mark_rule(strokeWidth=2, color="#d4d4d4").encode(x=alt.X("lo:Q", title=None), x2="hi:Q", y=y))
        tip += [alt.Tooltip(f"{m}", title="Observed"), alt.Tooltip(f"e_{m}", title="Expected", format=".0f")]
    layers.append(alt.Chart(df).mark_circle(opacity=1, stroke="white", strokeWidth=1).encode(x=xs, y=y, color=col, size=alt.Size("disp:Q", scale=alt.Scale(range=[40, 260]), legend=None), tooltip=tip))
    st.altair_chart(alt.layer(*layers).properties(height=19 * len(order) + 30))
    lines = []
    if len(hi):
        lines.append(f"**Highest:** {nm(hi)}.")
    if len(lo):
        lines.append(f"**Lowest:** {nm(lo)}.")
    d_ = dis.set_index("outcome")
    if m != "days":
        sp = d_.loc[MODEL_KEY[m], "dispersion_none"]
        lines.append(f"Differences between courts are {'far larger than' if sp > 2 else 'about the size of' if sp > 0.6 else 'smaller than'} chance would produce (spread {sp:.1f}, where 1.0 is chance alone).")
    if m == "wd" and "Toronto" in hi.court.values:
        lines.append("Toronto is a single court and is described here, not modelled below.")
    st.markdown(" ".join(lines))
    with st.expander("View as a table"):
        t = df.sort_values("ratio", ascending=False)[["court", "court_region", "disp", "ratio", "Flag"] + ([m, f"e_{m}"] if m != "days" else ["days", "exp_days"])]
        st.dataframe(t, hide_index=True, column_config={"court": "Court", "court_region": "Court region", "disp": st.column_config.NumberColumn("Completed cases", format="localized"), "ratio": st.column_config.NumberColumn("Ratio", format="%.2f"),
                                                        m: st.column_config.NumberColumn("Observed", format="%.0f"), f"e_{m}": st.column_config.NumberColumn("Expected", format="%.0f"), "days": st.column_config.NumberColumn("Average days", format="%.0f"), "exp_days": st.column_config.NumberColumn("Expected days", format="%.0f")})

# ---------- courts that hear the most retail cases ----------
with st.container(border=True):
    top = sc.sort_values("cases_stock_loss", ascending=False).head(12).copy()
    share = top.cases_stock_loss.sum() / sc.cases_stock_loss.sum()
    st.subheader(f"The 12 courts that hear the most stock-loss cases hear {share:.0%} of them. Here is how each compares with expectation")
    st.caption("Courts ranked by stock-loss cases received. Ratios are to the result expected from each court's own offence mix. A mark appears only where a court stands out: beyond chance across 54 courts, or at least 25% slower or 20% faster.")
    def stands(r):
        out = []
        for lab, f, hi_t, lo_t in (("Withdrawals", r.wd_flag, "More than expected", "Fewer than expected"), ("Guilty pleas", r.gp_flag, "More than expected", "Fewer than expected"), ("Trial-date endings", r.collapse_flag, "More than expected", "Fewer than expected")):
            if f == hi_t: out.append(f"{lab} above expected")
            elif f == lo_t: out.append(f"{lab} below expected")
        if r.days_flag.startswith("At least 25%"): out.append("Slower than expected")
        if r.days_flag.startswith("At least 20%"): out.append("Faster than expected")
        return "; ".join(out) or "Nothing stands out"
    tab = pd.DataFrame({"Court": top.court, "Court region": top.court_region, "Stock-loss cases": top.cases_stock_loss, "All three retail groups": top.cases_retail,
                        "Case length": top.days_ratio, "Withdrawn or stayed": top.wd_ratio, "Guilty plea": top.gp_ratio, "Trial-date ending": top.collapse_ratio, "Stands out": top.apply(stands, axis=1)})
    st.dataframe(tab, hide_index=True, width="stretch", height=13 * 35 + 3, column_config={"Stands out": st.column_config.TextColumn(width="large"),"Stock-loss cases": st.column_config.NumberColumn(format="localized"), "All three retail groups": st.column_config.NumberColumn(format="localized"),
                                                                       "Case length": st.column_config.NumberColumn(format="%.2f×"), "Withdrawn or stayed": st.column_config.NumberColumn(format="%.2f×"),
                                                                       "Guilty plea": st.column_config.NumberColumn(format="%.2f×"), "Trial-date ending": st.column_config.NumberColumn(format="%.2f×")})
    wd_hi = top[top.wd_flag == "More than expected"].court.tolist()
    gp_hi = top[top.gp_flag == "More than expected"].court.tolist()
    st.markdown((f"**Withdrawals above expected:** {', '.join(wd_hi)}. " if wd_hi else "") + (f"**Guilty pleas above expected:** {', '.join(gp_hi)}." if gp_hi else ""))

# ---------- explanatory models ----------
with st.container(border=True):
    mm = mod[mod.outcome == MODEL_KEY[m]].copy()
    mm["name"] = np.where(mm.term == "north", "Northern court region (yes against no)", "Cases received, per doubling")
    st.subheader("Do court region or court size account for the differences?")
    st.caption("A regression across 53 courts (Toronto is one court, so it is left out) with the offence mix already accounted for. Dots are the main result, where larger courts count more. Diamonds give every court equal weight. "
               "A ratio of 1 means no difference. A bar that crosses 1 means we cannot tell the link from no link.")
    lo_, hi_ = max(0.4, mm.ci_low.min() * 0.9), min(2.5, mm.ci_high.max() * 1.1)
    ticks = [v for v in (0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.1, 1.25, 1.5, 2) if lo_ <= v <= hi_]
    ys = alt.Y("name:N", sort=["Northern court region (yes against no)", "Cases received, per doubling"], title=None, axis=alt.Axis(labelLimit=300, labelColor=INK, ticks=False, domain=False))
    off = alt.YOffset("estimator:N", scale=alt.Scale(paddingInner=0.4))
    scale = alt.Scale(domain=["Main result", "Check: equal weight"], range=[RED, DARK])
    one = alt.Chart(pd.DataFrame({"x": [1]})).mark_rule(color="#b5b5b5").encode(x="x:Q")
    ci = alt.Chart(mm).mark_rule(strokeWidth=3, color="#d4d4d4").encode(x=alt.X("ci_low:Q", title=None), x2="ci_high:Q", y=ys, yOffset=off)
    dots = alt.Chart(mm).mark_point(filled=True, size=120, opacity=1).encode(
        x=alt.X("ratio:Q", title=f"Ratio for {metric_name.lower()} (1 means no difference)", scale=alt.Scale(type="log", domain=[lo_, hi_]), axis=alt.Axis(values=ticks, format="~g", **AX)), y=ys, yOffset=off,
        color=alt.Color("estimator:N", scale=scale, legend=alt.Legend(orient="top", title=None)), shape=alt.Shape("estimator:N", scale=alt.Scale(domain=["Main result", "Check: equal weight"], range=["circle", "diamond"]), legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("name", title="Term"), alt.Tooltip("estimator", title="Estimate"), alt.Tooltip("ratio", title="Ratio", format=".2f"), alt.Tooltip("ci_low", title="95% range from", format=".2f"), alt.Tooltip("ci_high", title="to", format=".2f")])
    st.altair_chart((one + ci + dots).properties(height=190))
    for t in ("north", "log2_size"):
        a = mm[(mm.term == t) & (mm.estimator == "Main result")].iloc[0]
        b = mm[(mm.term == t) & (mm.estimator != "Main result")].iloc[0]
        ca, cb = (a.ci_high < 1 or a.ci_low > 1), (b.ci_high < 1 or b.ci_low > 1)
        what = "Northern courts" if t == "north" else "Each doubling in cases received"
        if ca and cb and (a.ratio - 1) * (b.ratio - 1) > 0:
            st.markdown(f"- **{what}** goes with a ratio of {a.ratio:.2f} (95% range {a.ci_low:.2f} to {a.ci_high:.2f}). This holds when every court counts equally.")
        elif ca:
            st.markdown(f"- **{what}** goes with a ratio of {a.ratio:.2f} (95% range {a.ci_low:.2f} to {a.ci_high:.2f}), but not when every court counts equally, so it leans on the larger courts.")
        else:
            st.markdown(f"- **{what}:** ratio {a.ratio:.2f} (95% range {a.ci_low:.2f} to {a.ci_high:.2f}). We cannot tell it from no link.")
    if m != "days":
        r_ = dis.set_index("outcome").loc[MODEL_KEY[m]]
        st.markdown(f"The spread between courts is **{r_.dispersion_none:.1f}** without these two factors and **{r_.dispersion_model:.1f}** with them (1.0 is chance alone). "
                    + ("They account for little of it. The differences most likely come from something not in the file, such as local practice or the details of cases within an offence type." if r_.dispersion_model > 2 else "Courts are close to what chance alone would give, so there is little to explain."))
    else:
        st.markdown("There is no measure of spread for case length, because only averages are in the file.")

# ---------- communities ----------
with st.container(border=True):
    o = oc[oc.outcome == MODEL_KEY[m]]
    rel = o[o.q < 0.05]
    surv = rel[rel.q_no_gta < 0.05]
    if len(rel) == 0:
        st.subheader(f"No community characteristic links to {metric_name.lower()}")
    else:
        st.subheader(f"{len(rel)} community characteristics link to {metric_name.lower()}, and {len(surv)} still do without Toronto, Peel and York")
    st.caption("Each health unit's ratio to expected (for the courts that serve it) compared with the 15 census characteristics, as on the earlier correlation pages. A filled mark is reliable after allowing for 15 tests at once. "
               "The table adds a check without the three areas whose courts stand out most on withdrawals.")
    st.altair_chart(driver_chart(o))
    chk = o.assign(a=o.rho.abs()).sort_values("a", ascending=False).head(6)
    st.dataframe(chk[["label", "rho", "q", "rho_no_gta", "q_no_gta"]], hide_index=True,
                 column_config={"label": "Characteristic", "rho": st.column_config.NumberColumn("Correlation", format="%.2f"), "q": st.column_config.NumberColumn("Adjusted p", format="%.3f"),
                                "rho_no_gta": st.column_config.NumberColumn("Without Toronto, Peel and York", format="%.2f"), "q_no_gta": st.column_config.NumberColumn("Adjusted p without them", format="%.3f")})
    if len(rel) and not len(surv):
        st.markdown("The links disappear without those three areas. They are the biggest, most urban, most diverse areas, so these links mostly show those three courts, not a general pattern across communities.")
    elif len(surv):
        st.markdown(f"These hold without the three areas: {', '.join(surv.label.str.lower())}. They are leads to test, not findings.")

# ---------- Canadian Tire ----------
with st.container(border=True):
    st.subheader("What this means for Canadian Tire")
    w = sc[sc.wd_flag == "More than expected"].sort_values("wd_ratio", ascending=False)
    wl = sc[sc.wd_flag == "Fewer than expected"].sort_values("wd_ratio")
    g = sc[sc.gp_flag == "More than expected"].sort_values("gp_ratio", ascending=False)
    sl = sc[sc.days_flag.str.startswith("At least 25%")].sort_values("days_ratio", ascending=False)
    c_n = int((sc.collapse_flag != "Within the range of chance").sum())
    holds = oc[(oc.q < 0.05) & (oc.q_no_gta < 0.05)]
    comm = ("**Communities do not change the picture.** No community characteristic reliably goes with case length, withdrawals, guilty pleas or trial-date endings once the three courts that stand out are set aside, so there is no demographic lever for these outcomes."
            if holds.empty else f"**Communities add little.** Most community links with how cases end come from the three courts that stand out. Only {', '.join(sorted(set(holds.label.str.lower())))} still link to {', '.join(sorted(set(holds.outcome.map({'days': 'case length', 'withdrawn': 'withdrawals', 'guilty': 'guilty pleas', 'collapse': 'trial-date endings'}))))} without them, which is a lead to test, not a finding.")
    st.markdown(f"""
- **The court matters as much as the offence.** After accounting for offence mix, {len(w)} courts withdraw or stay more than expected (most: {', '.join(w.court.head(3))}) and {len(wl)} fewer. A reported theft is far more likely to be withdrawn or stayed in some courts and to end in a guilty plea in others ({len(g)} courts have more guilty pleas than expected, led by {', '.join(g.court.head(3))}). The file does not say why. Local diversion programs or Crown practice are possible, so it is worth asking before drawing conclusions.
- **Where it matters most.** The twelve courts that hear the most stock-loss cases hear {share:.0%} of them, so the first questions about local practice are worth asking there.
- **Some courts are slow.** {', '.join(sl.court.head(5))} run at least 25% slower than their offence mix predicts. Averages for small courts swing with a few long cases, so check against the company's own incident timelines.
- **Trial-date endings are the same everywhere.** {'No court stands out beyond chance' if c_n == 0 else f'{c_n} courts stand out'} on trial-date endings without a trial, so plan for most trial dates ending without testimony in every court.
- {comm}
- **Next test:** join Canadian Tire's store locations, incidents and shrink by court area, then check whether the company's own reported cases follow the same court patterns.
""")
