"""Section 13.4 -- a neural network trained on historical runs of the
finishing line, embedded in a MILP that maximizes line speed subject
to a predicted defect rate of at most 1.5%. Every optimum is checked
three ways: embedded output, the network's own prediction, and the
true defect curve (known here because the data are synthetic)."""
import numpy as np
import pyomo.environ as pyo
from pyomo.contrib.appsi.solvers import Highs
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

from aior.data.kestrelwood import finishing_runs, true_defect_rate
from aior.models.embed import embed_relu_net

X, y = finishing_runs()
sc = StandardScaler().fit(X)
net = MLPRegressor(hidden_layer_sizes=(16, 16), max_iter=5000,
                   alpha=1e-3, random_state=0).fit(sc.transform(X), y)
rmse = np.sqrt(np.mean((net.predict(sc.transform(X)) - y) ** 2))
print(f"training RMSE {rmse:.3f} percentage points (noise sd 0.10)")


def best_speed(lo, hi, limit):
    m = pyo.ConcreteModel()
    m.s = pyo.Var(bounds=(lo[0], hi[0]))
    m.T = pyo.Var(bounds=(lo[1], hi[1]))
    u = [(m.s - sc.mean_[0]) / sc.scale_[0],        # the scaler is
         (m.T - sc.mean_[1]) / sc.scale_[1]]        # affine: embed it
    ulo, uhi = (lo - sc.mean_) / sc.scale_, (hi - sc.mean_) / sc.scale_
    m.out = pyo.Expression(expr=embed_relu_net(
        m, net.coefs_, net.intercepts_, u, ulo, uhi))
    m.cap = pyo.Constraint(expr=m.out <= limit)
    m.obj = pyo.Objective(expr=m.s, sense=pyo.maximize)
    Highs().solve(m)
    return m.s.value, m.T.value, pyo.value(m.out)


EQUIP, DATA = ([2, 160], [8, 220]), ([3, 175], [6, 205])
S, TT = np.meshgrid(np.linspace(2, 8, 601), np.linspace(160, 220, 601))
for limit, label, (lo, hi) in ((1.0, "equipment limits", EQUIP),
                               (1.5, "equipment limits", EQUIP),
                               (1.5, "range of the data", DATA)):
    s, T, out = best_speed(np.array(lo, float), np.array(hi, float),
                           limit)
    pred = net.predict(sc.transform([[s, T]]))[0]
    true = float(true_defect_rate(s, T))
    best = S[true_defect_rate(S, TT) <= limit].max()
    print(f"limit {limit}%, {label}: speed {s:.2f} m/min at {T:.1f} C"
          f" (true best {best:.2f})")
    print(f"   defect: embedded {out:.3f}, network {pred:.3f}, "
          f"true {true:.2f}%")
