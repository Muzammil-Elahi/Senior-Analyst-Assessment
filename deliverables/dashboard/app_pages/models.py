import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from dashboard_data import BLUE, DARK, GREY, GRID, INK, MUTED, RED, load

cmp, coef, disp = load("model_comparison"), load("model_coefficients"), load("model_trial_dispersion")
ml, terms, corr = load("ml_performance"), load("ml_terms"), load("driver_correlations")
AX = dict(gridColor=GRID, labelColor=MUTED, titleColor=MUTED, domain=False)
VIEWS = {"Stock loss": "stock_loss", "Store damage and break-ins": "store_damage", "Staff and customer safety": "safety",
         "All youth cases": "all", "Youth act offences": "ycja", "All other offences": "other"}
PHRASE = {"stock_loss": "stock loss", "store_damage": "store damage and break-in", "safety": "staff and customer safety", "all": "all youth", "ycja": "youth act offence", "other": "other-offence"}
SPECS = {"M2": "Region + immigrant share", "M3": "Region + immigrant share + high school completion", "M4": "Region + immigrant share + male lone-parent share"}
MODEL_NAME = {"M0": "No characteristics", "M1": "Region only", **SPECS}
SHORT = {"north": "northern region", "immigrant_pct": "immigrant share", "hs_grad_pct_25_29": "high school completion", "lone_parent_male_pct": "male lone-parent share"}
EST_MAIN, EST_CHECK = "Main result", "Check: equal weight"

st.title("Do the links survive when characteristics are looked at together?")
st.markdown("The correlation pages compared **one characteristic at a time** with the case rate. Here, region and one or two characteristics go into a single regression. "
            "The question is whether each link still shows once the others are **accounted for**. The results are links between area averages, not causes, and the models are **not used to forecast**.")
with st.expander("What these models show, and what they do not", expanded=False):
    st.markdown("""
**Words used on this page**
- **Case rate:** cases received per 1,000 people aged 17 and under, for each of the 35 health units.
- **Link:** areas with more of a characteristic tend to have a higher or lower case rate. It does not mean the characteristic causes the rate.
- **Accounted for, or held the same:** the link of one characteristic is measured among areas that are alike on the other characteristics in the model.
- **Rate ratio:** 1 means no difference, 2 means twice the rate, 0.8 means 20% lower. For a characteristic it is per one standard deviation (the typical spread between areas, shown in points). For region it is northern areas against the rest of Ontario.
- **95% range:** found by resampling the areas 2,000 times. If it includes 1, we cannot tell the link from no link.
- **Main result and check:** the main result lets larger areas count more. The check gives every area equal weight. A link that appears in both does not rest on a few large areas.

**What the models are not**
- Not forecasts. They describe patterns in one undated period.
- Not causal effects. A characteristic may stand in for something that is not in the file, such as how urban an area is or how youth cases are handled locally.
- Not statements about individuals. Each number describes a health unit.
""")
view = st.segmented_control("Risk type", list(VIEWS), default="All youth cases", required=True, key="models_view")
spec_name = st.segmented_control("Characteristics held the same as region", list(SPECS.values()), default=SPECS["M3"], required=True, key="models_spec")
key, m = VIEWS[view], next(k for k, v in SPECS.items() if v == spec_name)
ph = PHRASE[key]
c = coef[(coef.outcome == key) & (coef.model == m)]
others = [t for t in c.term.unique() if t != "north"]


def pair(term, model=None, outcome=None):
    cc = c if model is None else coef[(coef.outcome == outcome) & (coef.model == model)]
    a = cc[(cc.term == term) & (cc.estimator == "Count model")].iloc[0]
    b = cc[(cc.term == term) & (cc.estimator == "Equal weight")].iloc[0]
    return a, b


def clear(r):
    return r.ci_high < 1 or r.ci_low > 1


def holds(term):
    a, b = pair(term)
    return clear(a) and clear(b) and (a.rate_ratio - 1) * (b.rate_ratio - 1) > 0


def label_terms(df):
    df = df.copy()
    df["name"] = np.where(df.term == "north", "Northern area (yes against no)",
                          df.label.str.replace(r" \(% of .*\)", "", regex=True) + ", per " + df.unit_size.round(1).astype(str) + " points")
    df["Estimate"] = df.estimator.map({"Count model": EST_MAIN, "Equal weight": EST_CHECK})
    return df


def forest(df, xtitle, order=None, height=None):
    lo, hi = max(0.05, df.ci_low.min() * 0.8), df.ci_high.max() * 1.25
    ticks = [v for v in (0.1, 0.25, 0.5, 1, 2, 4, 8) if lo <= v <= hi]
    order = order or df.drop_duplicates("name").name.tolist()
    y = alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelLimit=330, labelColor=INK, ticks=False, domain=False, labelOverlap=False))
    off = alt.YOffset("Estimate:N", scale=alt.Scale(paddingInner=0.4))
    scale = alt.Scale(domain=[EST_MAIN, EST_CHECK], range=[RED, DARK])
    leg = alt.Legend(orient="top", title=None)
    tip = [alt.Tooltip("name", title="Term"), alt.Tooltip("Estimate"), alt.Tooltip("rate_ratio", title="Rate ratio", format=".2f"), alt.Tooltip("ci_low", title="95% range from", format=".2f"),
           alt.Tooltip("ci_high", title="to", format=".2f"), alt.Tooltip("share_same_sign", title="Resamples in the same direction", format=".0%")]
    xs = alt.X("rate_ratio:Q", title=xtitle, scale=alt.Scale(type="log", domain=[lo, hi]), axis=alt.Axis(values=ticks, format="~g", **AX))
    one = alt.Chart(pd.DataFrame({"x": [1]})).mark_rule(color="#b5b5b5").encode(x="x:Q")
    ci = alt.Chart(df).mark_rule(strokeWidth=3, color="#d4d4d4").encode(x=alt.X("ci_low:Q", title=None), x2="ci_high:Q", y=y, yOffset=off)
    dots = alt.Chart(df).mark_point(filled=True, size=120, opacity=1).encode(x=xs, y=y, yOffset=off, color=alt.Color("Estimate:N", scale=scale, legend=leg),
                                                                            shape=alt.Shape("Estimate:N", scale=alt.Scale(domain=[EST_MAIN, EST_CHECK], range=["circle", "diamond"]), legend=leg), tooltip=tip)
    return (one + ci + dots).properties(height=height or 70 * len(order) + 40)


def link_sentence(term):
    a, b = pair(term)
    cb = clear(b) and (a.rate_ratio - 1) * (b.rate_ratio - 1) > 0
    if term == "north":
        head = f"**Region:** northern areas run at **{a.rate_ratio:.1f} times** the rate of the rest of Ontario, with the other characteristics held the same (95% range {a.ci_low:.1f} to {a.ci_high:.1f})."
    else:
        pct = a.rate_ratio - 1
        head = (f"**{SHORT[term].capitalize()}:** each {a.unit_size:.1f}-point increase goes with a **{abs(pct):.0%} {'higher' if pct > 0 else 'lower'}** rate, with region and the other characteristic held the same "
                f"(95% range {a.ci_low:.2f} to {a.ci_high:.2f} times).")
    if clear(a) and cb:
        return head + " The link holds in the main result and in the equal-weight check."
    if clear(a):
        return head + " It does not hold when every area counts equally, so it leans on the larger areas."
    if clear(b):
        return head + " It shows only when every area counts equally."
    return head + " The range includes 1, so we cannot tell it from no link."


# ---------- 1. which links hold ----------
held = [t for t in others if holds(t)]
partial = [t for t in others if clear(pair(t)[0]) and not holds(t)]
with st.container(border=True):
    if held:
        st.subheader(f"{len(held)} of {len(others)} characteristics still link to {ph} case rates with region and the other characteristic held the same"
                     + (f", and {len(partial)} more only when larger areas count more" if partial else ""))
    elif partial:
        st.subheader(f"No characteristic links to {ph} case rates in both checks. {SHORT[partial[0]].capitalize()} links only when larger areas count more")
    else:
        st.subheader(f"No characteristic links to {ph} case rates once region and the other characteristic are held the same")
    st.caption(f"Model: {MODEL_NAME[m]}. Dots are the main result, where larger areas count more. Diamonds give every area equal weight. A bar that crosses 1 means we cannot tell the link from no link.")
    pts = label_terms(c)
    st.altair_chart(forest(pts, "Rate ratio (1 means no difference)"))
    for t in c.term.unique():
        st.markdown("- " + link_sentence(t))
    with st.expander("View as a table"):
        st.dataframe(pts[["name", "Estimate", "rate_ratio", "ci_low", "ci_high", "share_same_sign"]], hide_index=True,
                     column_config={"name": "Term", "rate_ratio": st.column_config.NumberColumn("Rate ratio", format="%.2f"), "ci_low": st.column_config.NumberColumn("95% low", format="%.2f"),
                                    "ci_high": st.column_config.NumberColumn("95% high", format="%.2f"), "share_same_sign": st.column_config.NumberColumn("Resamples, same direction", format="percent")})

# ---------- 2. tie back to the correlations ----------
with st.container(border=True):
    rows = []
    cr = corr[corr.outcome == key].set_index("driver")
    for t in others:
        a, b = pair(t)
        r = cr.loc[t]
        verdict = ("Holds" if holds(t) else "Holds only when larger areas count more" if clear(a) else
                   "Did not survive: reliable alone, not once held with the others" if r.q < 0.05 else "No link either way")
        rows.append({"Characteristic": SHORT[t].capitalize(), "Correlation on its own": f"{r.rho:+.2f}" + (" *" if r.q < 0.05 else ""),
                     "Correlation, north–south gap removed": f"{r.rho_north:+.2f}" + (" *" if r.q_north < 0.05 else ""),
                     "Rate ratio, held with the others": f"{a.rate_ratio:.2f} ({a.ci_low:.2f} to {a.ci_high:.2f})", "Result": verdict})
    survived = sum(r["Result"] == "Holds" for r in rows)
    part = sum(r["Result"].startswith("Holds only") for r in rows)
    lost = sum(r["Result"].startswith("Did not") for r in rows)
    st.subheader(f"Of the {len(rows)} correlations on the earlier pages, {survived} survive being held with the others" + (f", {part} survive only when larger areas count more" if part else "") + (f", and {lost} do not" if lost else ""))
    st.caption("This ties the regression to the correlation pages. A star marks a correlation that is reliable after allowing for 15 tests at once. "
               "The first two columns are the earlier pages. The third is this page.")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

# ---------- 3. region ----------
with st.container(border=True):
    rg = label_terms(coef[(coef.outcome == key) & (coef.term == "north")])
    rg["name"] = rg.model.map(MODEL_NAME)
    r1 = rg[(rg.model == "M1") & (rg.estimator == "Count model")].iloc[0].rate_ratio
    rm = rg[(rg.model == m) & (rg.estimator == "Count model")].iloc[0].rate_ratio
    absorbed = 1 - np.log(rm) / np.log(r1)
    st.subheader(f"Northern areas run at {r1:.1f} times the rate of the rest of Ontario, and {rm:.1f} times with {spec_name.replace('Region + ', '').replace(' + ', ' and ')} held the same")
    st.caption("The northern region's rate ratio as characteristics are added to the model. If it falls toward 1, those characteristics account for part of the north–south gap. If it does not move, they do not.")
    st.altair_chart(forest(rg, "Rate ratio for northern areas (1 means no difference)", order=[MODEL_NAME[k] for k in ("M1", "M2", "M3", "M4")]))
    if abs(absorbed) < 0.1:
        verdict = "These characteristics do not account for the north–south gap: it is essentially unchanged."
    elif absorbed > 0:
        verdict = f"These characteristics account for about {absorbed:.0%} of the north–south gap, measured as the change in the log of the rate ratio. The rest remains."
    else:
        verdict = "The gap widens once these characteristics are held the same, so they do not account for it."
    st.markdown(f"{verdict} Region is a clear link in its own right.")

# ---------- 4. ridge and lasso ----------
with st.container(border=True):
    tt = terms[terms.outcome == key].copy()
    tt["name"] = tt.label.str.replace(r" \(% of .*\)", "", regex=True).replace({"Northern area (against the rest of Ontario)": "Northern area"})
    tt["Direction"] = np.where(tt.ridge_effect > 0, "Goes with higher rates", "Goes with lower rates")
    picked = tt.set_index("term")
    agree, differ = [], []
    for t in others:
        if holds(t):
            a, _ = pair(t)
            ok = picked.loc[t, "lasso_picked"] >= 0.5 and np.sign(picked.loc[t, "ridge_effect"]) == np.sign(a.rate_ratio - 1)
            (agree if ok else differ).append(t)
    extra = tt[(tt.term != "north") & (tt.lasso_picked >= 0.5) & ~tt.term.isin(others)]
    st.subheader("Do ridge and lasso point to the same characteristics?")
    st.caption("A cross-check on which characteristics matter. Ridge and lasso regression let all 15 characteristics and region compete at once, so a characteristic cannot look important only because the model left out a rival. "
               "Left: how often lasso keeps each one across 500 resamples of the areas. Right: ridge's change in rate with all in together.")
    order2 = tt.sort_values("lasso_picked", ascending=False).name.tolist()
    dcol = alt.Color("Direction:N", scale=alt.Scale(domain=["Goes with higher rates", "Goes with lower rates"], range=[RED, BLUE]), legend=alt.Legend(orient="top", title=None))
    left, right = st.columns(2)
    with left:
        st.altair_chart(alt.Chart(tt).mark_bar(size=14, cornerRadiusEnd=3).encode(
            y=alt.Y("name:N", sort=order2, title=None, axis=alt.Axis(labelLimit=250, labelColor=INK, ticks=False, domain=False, labelOverlap=False)),
            x=alt.X("lasso_picked:Q", title="Share of resamples that keep it", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%", **AX)), color=dcol,
            tooltip=[alt.Tooltip("name", title="Characteristic"), alt.Tooltip("lasso_picked", title="Kept in", format=".0%")]).properties(height=24 * len(tt) + 40))
    with right:
        zero = alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color="#b5b5b5").encode(x="z:Q")
        rci = alt.Chart(tt).mark_rule(strokeWidth=3, color="#d4d4d4").encode(x=alt.X("ridge_low:Q", title=None), x2="ridge_high:Q", y=alt.Y("name:N", sort=order2, axis=None))
        rpt = alt.Chart(tt).mark_circle(size=90, opacity=1).encode(
            x=alt.X("ridge_effect:Q", title="Change in rate (ridge)", axis=alt.Axis(format="%", **AX)), y=alt.Y("name:N", sort=order2, axis=None),
            color=alt.Color("Direction:N", scale=alt.Scale(domain=["Goes with higher rates", "Goes with lower rates"], range=[RED, BLUE]), legend=None),
            tooltip=[alt.Tooltip("name", title="Characteristic"), alt.Tooltip("ridge_effect", title="Change in rate", format="+.0%"), alt.Tooltip("ridge_low", title="95% from", format="+.0%"), alt.Tooltip("ridge_high", title="to", format="+.0%")])
        st.altair_chart((zero + rci + rpt).properties(height=24 * len(tt) + 40))
    st.caption("Effects are per standard deviation of each characteristic, except region, which is northern against the rest. Characteristics that move together share an effect in ridge, so its effects are smaller than the regression's.")
    lines = []
    if held:
        lines.append(f"- **Agreement:** of the {len(held)} {'link that holds' if len(held) == 1 else 'links that hold'} in the regression, {len(agree)} {'is' if len(agree) == 1 else 'are'} also kept in at least half the lasso resamples with the same direction in ridge" + (f" ({', '.join(SHORT[t] for t in agree)})." if agree else "."))
        if differ:
            lines.append(f"- **Weaker in ridge and lasso:** {', '.join(SHORT[t] for t in differ)}. These characteristics move together with others, so the data cannot cleanly separate them.")
    else:
        lines.append("- **Agreement:** the regression finds no characteristic that holds besides region" + (", and ridge and lasso find none either." if extra.empty else f", but lasso keeps {', '.join(extra.name.str.lower())} in at least half the resamples, so check this with the other model choices above."))
    if held and not extra.empty:
        lines.append(f"- **Kept by lasso but not in this regression:** {', '.join(f'{r.name.lower()} ({r.lasso_picked:.0%})' for r in extra.itertuples())}.")
    mlp = terms[terms.term == "lone_parent_male_pct"]
    if (mlp.ridge_effect > 0).all():
        lines.append(f"- **A lead the regression underuses:** male lone-parent share is kept in {mlp.lasso_picked.min():.0%} to {mlp.lasso_picked.max():.0%} of lasso resamples across the six risk types, and ridge gives it a higher-rate direction in every one. "
                     "Switch the model above to the one with male lone-parent share to see it. It is a lead to test, not a finding.")
    st.markdown("\n".join(lines))

# ---------- 5. trial rate ----------
with st.container(border=True):
    ct = coef[(coef.outcome == "trial") & (coef.model == m)]
    tr_hold = [t for t in ct.term.unique() if t != "north" and (lambda a, b: clear(a) and clear(b))(*pair(t, m, "trial"))]
    d0 = disp.set_index("model").dispersion["M0"]
    dm = disp.set_index("model").dispersion[m]
    st.subheader("Trial rate: no link holds once each area's offence mix is accounted for" if not tr_hold and not clear(pair("north", m, "trial")[0]) else "Trial rate: some links hold once each area's offence mix is accounted for")
    st.caption("The same regression on the number of trials, with the number expected from each area's mix of offence types as the baseline. A ratio of 1 means as many trials as the mix predicts.")
    tp = label_terms(ct)
    st.altair_chart(forest(tp, "Ratio to the trials expected from the offence mix (1 means as expected)"))
    st.markdown(f"Between-area differences in trials stay far larger than chance. Their spread (dispersion) is **{d0:.1f}** with no characteristics and **{dm:.1f}** with {spec_name.lower()} held the same, where 1.0 would mean chance alone. "
                "So these characteristics do not account for why some areas, such as Northwestern and Peel, have many more trials than their offence mix predicts.")

# ---------- 6. Canadian Tire ----------
with st.container(border=True):
    st.subheader("What this means for Canadian Tire")
    a_n, b_n = pair("north")
    bullets = [f"- **Region is a clear link for {ph} cases.** Northern health units run at about {a_n.rate_ratio:.1f} times the rate of southern ones, with the other characteristics held the same. Regional attention to loss prevention should start with the north–south gap."]
    if held:
        for t in held:
            a, _ = pair(t)
            bullets.append(f"- **{SHORT[t].capitalize()} holds up as a link.** Rates are about {abs(a.rate_ratio - 1):.0%} {'higher' if a.rate_ratio > 1 else 'lower'} per {a.unit_size:.1f} points, with region held the same. "
                           "Read it as context: it may stand in for things this file does not have, such as how urban an area is or how local programs handle youth cases.")
    for t in partial:
        a, _ = pair(t)
        bullets.append(f"- **{SHORT[t].capitalize()} holds up only partly.** The link shows when larger areas count more but not when every area counts equally, so treat it as unproven.")
    if not held:
        bullets.append(f"- **No other characteristic holds up in both checks for {ph} cases.** Once region is accounted for, none of the characteristics tested links to the rate in both checks, so there is no demographic factor to plan around with confidence for these offences.")
    bullets += ["- **Use the results for context, not for forecasting or profiling.** They describe health units in one undated period. They say nothing about any customer, employee or young person.",
                "- **Next test:** join Canadian Tire's store locations, incidents and shrink by health unit and see whether the same links appear in the company's own data."]
    st.markdown("\n".join(bullets))

# ---------- 7. method and the left-out check ----------
with st.expander("How the models were built and checked"):
    st.markdown("""
- **Regression:** Poisson regression of case counts on the characteristics, with the population aged 17 and under as the exposure. Coefficients are rate ratios. This is the main result. Larger areas carry more weight.
- **Check:** least squares on the log of each area's rate, so every area counts equally.
- **Characteristics:** three combinations were set in advance from the correlation pages. The immigration measures move together, so immigrant share stands in for the group. Nothing was searched across all combinations.
- **Intervals:** 2,000 resamples of the areas.
- **Ridge and lasso:** all 15 characteristics and region, on the log of the rate. Lasso was re-run on 500 resamples with its penalty set so that about four characteristics are kept.
- **Limits:** 35 areas is small. Results describe one undated period and do not show cause.
""")
    st.markdown("**Left-out check.** Each area is left out in turn, the model is fitted to the other 34, and the left-out area's rate is compared with what the model gives for it. "
                "This is used only to confirm the models are not fitting noise, and to see which combination is the simplest adequate one. It is not a forecast.")
    g = cmp[cmp.outcome == key].assign(Model=lambda d: d.model.map(MODEL_NAME))
    st.dataframe(g[["Model", "loo_dev_explained", "selected"]], hide_index=True,
                 column_config={"loo_dev_explained": st.column_config.NumberColumn("Share of differences between areas reproduced for left-out areas", format="percent"), "selected": "Simplest adequate model"})
    p = ml[ml.outcome == key].rename(columns={"method": "Method", "loo_r2": "R-squared on left-out areas"})
    st.dataframe(p[["Method", "R-squared on left-out areas"]], hide_index=True, column_config={"R-squared on left-out areas": st.column_config.NumberColumn(format="%.2f")})
    st.caption("Ridge and lasso reproduce left-out areas about as well as, or somewhat better than, the small regression. This is the reason to use them as a cross-check on which characteristics matter, not as a replacement for the regression's rate ratios.")
