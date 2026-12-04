"""Streamlit front end for the Kestrelwood plan (Chapter 17).
Run with:  streamlit run app/plan_app.py
All logic lives in aior.dss; this file only lays out the page."""
import streamlit as st

from aior.agent.planning import DemandChange, Scenario
from aior.data.kestrelwood import plant_data
from aior.dss import solve_view
from aior.dss.core import apply
from aior.dss.report import analyze, render

st.set_page_config(page_title="Kestrelwood monthly plan")
st.title("Monthly production plan")
D = plant_data()

with st.sidebar:
    st.header("Scenario")
    pct = st.slider("Demand, % of forecast", 50, 150, 100, step=5)
    weeks = st.multiselect("Second machining shift in weeks",
                           [1, 2, 3, 4])
    cost = st.number_input("Shift cost [USD per week]", 0, 5000, 1200,
                           step=100)

demand = Scenario(demand_changes=[
    DemandChange(product=p, week=t, factor=pct / 100)
    for p in ("B", "H", "F", "C") for t in D.weeks] if pct != 100
    else [])
Df = apply(D, demand)            # the data with this demand level
view = solve_view(Df, Scenario(shift_weeks=weeks,
                               shift_cost=float(cost)))
base = solve_view(Df, Scenario())

left, right = st.columns(2)
left.metric("Net contribution [USD/month]", f"{view.net:,.2f}",
            f"{view.net - base.net:+,.2f} against no shift")
right.metric("Checked by the independent checker",
             "passed" if view.verified else "FAILED")

names = {"m": "Machining", "a": "Assembly", "f": "Finishing"}
st.subheader("Hours used / available without overtime")
st.table({names[r]: {f"week {t}": f"{view.use[r, t][0]:.0f} / "
                     f"{view.use[r, t][1]:.0f}" for t in D.weeks}
          for r in names})

if weeks and st.button("Analyze uncertainty and write the report"):
    a = analyze(Df, Scenario(shift_weeks=weeks, shift_cost=float(cost)),
                "second machining shift in weeks "
                + ", ".join(map(str, weeks)))
    text = render(a, Df)
    st.markdown(text)
    st.download_button("Download report", text, "recommendation.md")

st.caption("Contribution margin, not profit. Shift: 40 machining "
           "hours per week. Demand scaled uniformly, and the plan is "
           "re-optimized for every scenario.")
