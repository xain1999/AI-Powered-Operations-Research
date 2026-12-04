"""Faulty Draft 13.1 -- the same network embedded with ReLU written as
two inequalities only, for a defect limit of 1.0%. The optimum is
checked against the network's own prediction."""
import numpy as np
import pyomo.environ as pyo
from pyomo.contrib.appsi.solvers import Highs
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

from aior.data.kestrelwood import finishing_runs, true_defect_rate

X, y = finishing_runs()
sc = StandardScaler().fit(X)
net = MLPRegressor(hidden_layer_sizes=(16, 16), max_iter=5000,
                   alpha=1e-3, random_state=0).fit(sc.transform(X), y)


def relu_draft(m, h_in, W, b, name):
    """[AI exhibit - constructed] h = max(0, z) as h >= z, h >= 0."""
    n = W.shape[1]
    h = pyo.Var(range(n), within=pyo.NonNegativeReals)
    m.add_component(name, h)
    m.add_component(name + "_c", pyo.Constraint(range(n), rule=lambda
        m, j: h[j] >= sum(W[i, j] * h_in[i] for i in range(len(h_in)))
        + b[j]))
    return [h[j] for j in range(n)]


m = pyo.ConcreteModel()
m.s, m.T = pyo.Var(bounds=(2, 8)), pyo.Var(bounds=(160, 220))
h = [(m.s - sc.mean_[0]) / sc.scale_[0],
     (m.T - sc.mean_[1]) / sc.scale_[1]]
for k in range(len(net.coefs_) - 1):
    h = relu_draft(m, h, net.coefs_[k], net.intercepts_[k], f"h{k}")
W, b = net.coefs_[-1], net.intercepts_[-1]
m.out = pyo.Expression(expr=sum(W[i, 0] * h[i] for i in range(len(h)))
                       + b[0])
m.cap = pyo.Constraint(expr=m.out <= 1.0)
m.obj = pyo.Objective(expr=m.s, sense=pyo.maximize)
Highs().solve(m)
s, T = m.s.value, m.T.value
pred = net.predict(sc.transform([[s, T]]))[0]
print(f"draft optimum: speed {s:.2f} m/min at {T:.1f} C")
print(f"defect rate: embedded {pyo.value(m.out):.3f}, network "
      f"{pred:.3f}, true {float(true_defect_rate(s, T)):.2f}%")
gap = max(abs(m.h0[j].value - max(0.0, float(
    np.r_[sc.transform([[s, T]])[0]] @ net.coefs_[0][:, j]
    + net.intercepts_[0][j]))) for j in range(16))
print(f"largest gap between a hidden unit and max(0, z): {gap:.3f}")
