"""Chapter 21: the cheapest plan, the options for management, the
cost of capping S3, the forecast-error check and the report."""
from pathlib import Path

from aior.models import procure
from aior.project import intake as ik
from aior.project import report as rp
from aior.verify import procure_checks as pc

D, _ = ik.clean(ik.read_raw(Path("ch21/raw")))
opts = rp.options(D)
base = opts[0]
v = pc.check(D, base.orders)
print(f"cheapest plan: {v.cost:,.2f} USD")
print(f"  purchases {v.buy:,.2f} + orders {v.fixed:,.2f} "
      f"+ holding {v.holding:,.2f}")
full = max(sum(D.volume[i] * v.stock[i, t] for i in D.items)
           for t in D.weeks)
print(f"storage: peak {full:.2f} of {D.storage:.0f} m3 in week(s) "
      + ", ".join(str(t) for t in D.weeks if sum(
          D.volume[i] * v.stock[i, t] for i in D.items)
          > D.storage - 0.05))
fe = rp.forecast_error(D, base.orders)
print(f"forecast error cv {fe['cv']:.0%}, {fe['n']} scenarios: "
      f"below safety stock {fe['dip']:.1%}, stock-out {fe['out']:.1%}")

with open("ch21/tab_options.tex", "w") as fh:
    for o in opts:
        change = "--" if o is base else f"{o.cost - base.cost:+,.0f}"
        units = " & ".join(f"{o.units[s]:,.0f}" for s in D.suppliers)
        name = o.name.replace("%", r"\%").replace(" m3", r" m$^3$")
        fh.write(f"{name} & {o.cost:,.0f} & {change} & {units} & "
                 f"{o.short:,.0f}\\\\\n")

with open("ch21/tab_share.tex", "w") as fh:
    for share in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0):
        rep, P = procure.solve(D, max_share={"S3": share})
        assert P is not None
        c = pc.check(D, P.orders).cost
        short, _ = pc.exposure(D, P.orders, "S3")
        n3 = len({t for (_i, s, t) in P.orders if s == "S3"})
        fh.write(f"{share:.0%} & {c:,.0f} & {c - base.cost:+,.0f} & "
                 f"{n3} & {short:,.0f}\\\\\n".replace("%", r"\%"))

with open("ch21/stock.dat", "w") as fh:
    fh.write("week K1 K2\n")
    for t in D.weeks:
        fh.write(f"{t} {D.volume['K1'] * v.stock['K1', t]:.3f} "
                 f"{D.volume['K2'] * v.stock['K2', t]:.3f}\n")

Path("ch21/report.md").write_text(rp.render(D, opts, fe))
