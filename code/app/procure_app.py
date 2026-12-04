"""Streamlit dashboard for the casting orders (Chapter 21).
Run with:  streamlit run app/procure_app.py
All logic lives in aior.project; this file only lays out the page."""
import streamlit as st

from aior.data.kestrelwood import procurement_raw
from aior.models import procure
from aior.project import intake as ik
from aior.project import report as rp
from aior.verify import procure_checks as pc

st.set_page_config(page_title="Kestrelwood casting orders")
st.title("Casting orders, weeks 1-13")
D, changes = ik.clean(procurement_raw())

with st.sidebar:
    st.header("Options")
    share = st.slider("Most S3 may supply, % of units", 0, 100, 100,
                      step=10)
    safe = st.checkbox("No stock-out if one S3 delivery is lost")
    room = st.number_input("Storage [m3]", 20.0, 60.0, D.storage,
                           step=1.0)


@st.cache_data
def run(share: int, safe: bool, room: float):
    rep, P = procure.solve(
        D, max_share={"S3": share / 100} if share < 100 else None,
        protect=("S3",) if safe else (), storage=room)
    if P is None:
        return rep.status, None, None
    return rep.status, P.orders, pc.check(D, P.orders, storage=room)


status, orders, v = run(share, safe, room)
_, _, cheapest = run(100, False, D.storage)
if orders is None or v is None:
    st.error(f"No plan: {status}")
    st.stop()
short, week = pc.exposure(D, orders, "S3")
a, b, c = st.columns(3)
a.metric("Cost [USD/quarter]", f"{v.cost:,.0f}",
         f"{v.cost - cheapest.cost:+,.0f} against the cheapest",
         delta_color="inverse")            # a higher cost is worse
b.metric("Independent checker",
         "passed" if not v.violations else
         f"{len(v.violations)} violations")
c.metric("Stock-out, one S3 delivery lost [units]",
         f"{short:,.0f}")

st.subheader("Orders (week placed)")
lines = sorted({(s, i) for (i, s, _t) in orders})
st.table([{"week": t, **{f"{s} {i}": f"{orders.get((i, s, t), 0):,.0f}"
                          for s, i in lines}}
          for t in sorted({t for (_i, _s, t) in orders})])
st.subheader("Storage used [m3]")
st.bar_chart([{"week": t, **{i: D.volume[i] * v.stock[i, t]
                             for i in D.items}} for t in D.weeks],
             x="week", x_label="week (end)")
with st.expander("Data changes made in cleaning"):
    for line in changes:
        st.write(line)

if st.button("Write the decision report"):
    opts = rp.options(D)
    fe = rp.forecast_error(D, opts[0].orders)
    st.markdown(rp.render(D, opts, fe))
