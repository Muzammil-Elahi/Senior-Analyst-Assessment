import altair as alt
import pandas as pd
import streamlit as st
from dashboard_data import GREY, GRID, INK, MUTED, RED, load, summary

yv, hu = load("ycja_vs_other"), load("health_units")
S = summary()
share = hu.cases_ycja.sum() / hu.cases_received.sum()

st.title("Do youth act offences have different drivers?")
st.markdown(f"Youth Criminal Justice Act offences are charges under the youth justice law itself, for example failing to comply with a youth sentence. They are {share:.1%} of cases in the {S['areas']} areas. "
            "We compare them with **all other offences**, not with all cases, because all cases already include them.")
basis = st.segmented_control("Compare", ["As reported", "North–south gap removed"], default="As reported", required=True, key="ya_basis")
sfx = "" if basis == "As reported" else "_north"
d = yv.assign(a=yv["rho_ycja" + sfx], b=yv["rho_other" + sfx], diff_=yv["diff" + sfx], lo=yv["ci_low" + sfx], hi=yv["ci_high" + sfx], qq=yv["q" + sfx])
d["differs"] = d.qq < 0.05
d["name"] = d.label + d.differs.map({True: "  *", False: ""})
order = d.sort_values("diff_", ascending=False).name.tolist()
n_diff = int(d.differs.sum())
shared = d[(d.a.abs() >= 0.4) & (d.b.abs() >= 0.4) & (d.a * d.b > 0)]

with st.container(border=True):
    if n_diff == 0:
        st.subheader("The drivers are mostly the same, and no difference is reliable")
    elif d[d.differs].theme.eq("Income and work").all():
        st.subheader(f"The drivers are mostly the same. {n_diff} differ reliably, and all are about work")
    else:
        st.subheader(f"The drivers are mostly the same. {n_diff} differ reliably")
    st.caption("Each row compares one characteristic with the case rate. Red is youth act offences, grey is all other offences. A star marks a difference that is reliable after allowing for 15 tests at once.")
    long = pd.concat([d.assign(series="Youth act offences", value=d.a), d.assign(series="All other offences", value=d.b)])
    y = alt.Y("name:N", sort=order, title=None, axis=alt.Axis(labelLimit=330, labelColor=INK, ticks=False, domain=False, labelOverlap=False))
    line = alt.Chart(d).mark_rule(strokeWidth=3, color="#d4d4d4").encode(x="a:Q", x2="b:Q", y=y)
    dots = alt.Chart(long).mark_circle(size=130, opacity=1, stroke="white", strokeWidth=1.5).encode(
        x=alt.X("value:Q", title="Correlation with the case rate (−1 to 1)", scale=alt.Scale(domain=[-1, 1]), axis=alt.Axis(gridColor=GRID, labelColor=MUTED, titleColor=MUTED, domain=False, tickCount=9)), y=y,
        color=alt.Color("series:N", scale=alt.Scale(domain=["Youth act offences", "All other offences"], range=[RED, GREY]), legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("label", title="Characteristic"), alt.Tooltip("series", title="Offences"), alt.Tooltip("value", title="Correlation", format=".2f"),
                 alt.Tooltip("diff_", title="Difference (youth act minus other)", format=".2f"), alt.Tooltip("qq", title="Adjusted p-value for the difference", format=".3f")])
    zero = alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color="#b5b5b5").encode(x="z:Q")
    st.altair_chart((zero + line + dots).properties(height=27 * len(d) + 20))
    if n_diff:
        flagged = d[d.differs].sort_values("diff_")
        st.markdown("**Where they differ:** " + "; ".join(f"{r.label} (youth act {r.a:+.2f}, other {r.b:+.2f})" for r in flagged.itertuples()) + ".")
    lead = shared.assign(m=shared.a.abs()).nlargest(1, "m").label.iloc[0].lower() if len(shared) else "none"
    st.markdown(f"**Where they agree:** {len(shared)} characteristics have a moderate or strong link of the same sign for both, led by {lead}. "
                f"Areas with high youth act rates also tend to have high rates for other offences (correlation {S['rho_ycja_vs_other_rates']:.2f}).")
    with st.expander("View as a table"):
        st.dataframe(d.sort_values("diff_")[["label", "a", "b", "diff_", "lo", "hi", "qq"]], hide_index=True,
                     column_config={"label": "Characteristic", "a": st.column_config.NumberColumn("Youth act", format="%.2f"), "b": st.column_config.NumberColumn("Other offences", format="%.2f"),
                                    "diff_": st.column_config.NumberColumn("Difference", format="%.2f"), "lo": st.column_config.NumberColumn("95% low", format="%.2f"),
                                    "hi": st.column_config.NumberColumn("95% high", format="%.2f"), "qq": st.column_config.NumberColumn("Adjusted p", format="%.3f")})

u = yv.set_index("driver").loc["unemployment_rate"]
with st.container(border=True):
    st.subheader("What this means for Canadian Tire")
    st.markdown(f"""
- **One regional view is enough.** Youth act offences and other offences are driven by much the same area characteristics, so Canadian Tire does not need a separate view for them.
- **Youth act offences are not shop crime.** They are charges such as breaking a youth order, so the retail-risk pages (stock loss, store damage, safety) are the relevant ones for stores.
- **Unemployment is the one place they split.** Other offences rise with unemployment (correlation {u.rho_other:+.2f}) but youth act offences do not ({u.rho_ycja:+.2f}).
  That difference is less certain once the north–south gap is removed (switch the view above), so it may reflect northern areas rather than jobs.
""")
