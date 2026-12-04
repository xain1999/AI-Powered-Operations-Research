"""Chapter 22: a week of short supply, allocated by four rules, and the
margin given up for a guaranteed fill rate."""
from aior.data.kestrelwood import shortage
from aior.models import allocate as al

C = shortage()
best, y0 = al.solve(C)
print(f"{len(C['dealers'])} dealers order {sum(C['order'].values())}"
      f" units; supply {C['supply']}")
rules = [("most margin", y0),
         ("equal fill rate (max-min)", al.equal_fill(C)),
         ("equal units (proportional)", al.equal_units(C)),
         ("pro rata to last year", al.by_history(C))]
with open("ch22/tab_fair.tex", "w") as fh:
    for name, y in rules:
        m = al.measures(C, y)
        pof = 100 * (1 - m["margin"] / best)
        lo, hi = 100 * m["min_fill"], 100 * m["max_fill"]
        fh.write(f"{name} & {m['margin']:,.0f} & {pof:.1f} & "
                 f"{lo:.0f} & {hi:.0f} & {m['zero']}\\\\\n")
        print(f"{name:27s} margin {m['margin']:9,.2f}  fill "
              f"{m['min_fill']:.0%}-{m['max_fill']:.0%}  cut off "
              f"{m['zero']}")
print("in whole housings (largest remainders):")
for name, y in rules:
    w = al.whole_units(C, y)
    m = al.measures(C, w)
    print(f"{name:27s} margin {m['margin']:9,.2f}  fill "
          f"{m['min_fill']:.1%}-{m['max_fill']:.1%}  shipped "
          f"{sum(w.values())}")
with open("ch22/tab_price.tex", "w") as fh:
    for f in (0.0, 0.2, 0.4, 0.5, 0.6, 0.7):
        v, _ = al.solve(C, f)
        fh.write(f"{100 * f:.0f} & {v:,.0f} & {best - v:,.0f} & "
                 f"{100 * (1 - v / best):.1f}\\\\\n")
