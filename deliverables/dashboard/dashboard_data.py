"""Shared data loading, colours and chart builders for the dashboard."""
import json
from pathlib import Path
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

_HERE = Path(__file__).resolve().parent
# The dashboard reads the checked data written by scripts/02 to 06: a data/clean folder beside it if present, else the project's.
CLEAN = _HERE / "data" / "clean" if (_HERE / "data" / "clean").exists() else _HERE.parents[1] / "data" / "clean"
RED, GREY, INK, MUTED, GRID, DARK, BLUE = "#C8102E", "#8C8F92", "#191919", "#666666", "#e7e7e7", "#3d3d3d", "#257de0"
VIEWS = {"Stock loss": ("stock_loss", "Theft, fraud and possession of stolen property"),
         "Store damage and break-ins": ("store_damage", "Break and enter, and mischief"),
         "Staff and customer safety": ("safety", "Robbery, threats, assault and weapons"),
         "All youth cases": ("all", "Every offence type in the file")}
S_ALL, S_NORTH = "All areas", "North–south gap removed"


@st.cache_data(max_entries=20)
def load(name: str) -> pd.DataFrame:
    path = CLEAN / f"{name}.csv"
    if not path.exists():
        st.error(f"{path.name} is missing. Run the scripts in `scripts/` in order first (see EXECUTION_PLAN.md).")
        st.stop()
    return pd.read_csv(path)


@st.cache_data(max_entries=4)
def summary(name: str = "step2_summary") -> dict:
    path = CLEAN / f"{name}.json"
    if not path.exists():
        st.error(f"{path.name} is missing. Run the scripts in `scripts/` in order first (see EXECUTION_PLAN.md).")
        st.stop()
    return json.loads(path.read_text(encoding="utf8"))


def case_column(key: str) -> str:
    return "cases_received" if key == "all" else f"cases_{key}"


def strength(r: float) -> str:
    r = abs(r)
    return "little or no link" if r < 0.2 else "a weak link" if r < 0.4 else "a moderate link" if r < 0.6 else "a strong link"


def direction(r: float) -> str:
    return "higher" if r > 0 else "lower"


def axis(**kw):
    return alt.Axis(gridColor=GRID, labelColor=MUTED, titleColor=MUTED, domain=False, **kw)


def driver_chart(t: pd.DataFrame):
    """Correlation of each characteristic with one outcome. Filled marks are reliable after testing 15 characteristics at once."""
    t = t.sort_values("rho")
    order = t.label.tolist()
    a = t.assign(series=S_ALL, value=t.rho, qv=t.q)
    b = t.assign(series=S_NORTH, value=t.rho_north, qv=t.q_north, ci_low=np.nan, ci_high=np.nan)
    d = pd.concat([a, b])[["label", "series", "value", "qv", "ci_low", "ci_high"]]
    y = alt.Y("label:N", sort=order, title=None, axis=alt.Axis(labelLimit=330, labelColor=INK, ticks=False, domain=False, labelOverlap=False))
    x = alt.X("value:Q", title="Correlation with the case rate (−1 to 1)", scale=alt.Scale(domain=[-1, 1]), axis=axis(tickCount=9))
    legend = alt.Legend(orient="top", title=None)
    col = alt.Color("series:N", scale=alt.Scale(domain=[S_ALL, S_NORTH], range=[RED, DARK]), legend=legend)
    shp = alt.Shape("series:N", scale=alt.Scale(domain=[S_ALL, S_NORTH], range=["circle", "diamond"]), legend=legend)
    tip = [alt.Tooltip("label", title="Characteristic"), alt.Tooltip("series", title="View"), alt.Tooltip("value", title="Correlation", format=".2f"),
           alt.Tooltip("qv", title="Adjusted p-value", format=".3f"), alt.Tooltip("ci_low", title="95% range from", format=".2f"), alt.Tooltip("ci_high", title="to", format=".2f")]
    zero = alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color="#b5b5b5").encode(x="z:Q")
    ci = alt.Chart(a).mark_rule(strokeWidth=3, color="#d4d4d4").encode(x=alt.X("ci_low:Q", title=None), x2="ci_high:Q", y=y)
    pts = alt.Chart(d).encode(x=x, y=y, color=col, shape=shp, tooltip=tip)
    solid = pts.transform_filter("datum.qv < 0.05").mark_point(filled=True, size=120, opacity=1)
    hollow = pts.transform_filter("datum.qv >= 0.05").mark_point(filled=False, size=100, strokeWidth=2, opacity=1)
    return (zero + ci + hollow + solid).properties(height=27 * len(order) + 20)


def scatter_chart(hu: pd.DataFrame, xcol: str, ycol: str, xlabel: str, ylabel: str):
    d = hu[["unit", "court_region", "is_north", xcol, ycol, "cases_received"]].copy()
    d["Area"] = np.where(d.is_north, "Northern Ontario", "Rest of Ontario")
    x = alt.X(f"{xcol}:Q", title=xlabel, scale=alt.Scale(zero=False), axis=axis())
    y = alt.Y(f"{ycol}:Q", title=ylabel, axis=axis())
    col = alt.Color("Area:N", scale=alt.Scale(domain=["Northern Ontario", "Rest of Ontario"], range=[RED, GREY]), legend=alt.Legend(orient="top", title=None))
    tip = [alt.Tooltip("unit", title="Health unit"), alt.Tooltip("court_region", title="Court region"), alt.Tooltip(f"{xcol}:Q", title=xlabel[:40], format=",.1f"),
           alt.Tooltip(f"{ycol}:Q", title=ylabel[:40], format=",.1f"), alt.Tooltip("cases_received", title="All cases", format=",")]
    pts = alt.Chart(d).mark_circle(size=110, opacity=0.9, stroke="white", strokeWidth=1.5).encode(x=x, y=y, color=col, tooltip=tip)
    names = pd.concat([d.nlargest(4, ycol), d.nlargest(2, xcol), d.nsmallest(1, xcol)]).drop_duplicates("unit")
    names = names.sort_values(ycol).reset_index(drop=True)
    labs = [alt.Chart(names[names.index % 2 == k]).mark_text(align="left", dx=9, dy=dy, fontSize=11, color=INK).encode(x=f"{xcol}:Q", y=f"{ycol}:Q", text="unit:N") for k, dy in ((0, 9), (1, -9))]
    return (pts + labs[0] + labs[1]).properties(height=420)
