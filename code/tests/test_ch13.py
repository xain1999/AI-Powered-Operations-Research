"""Embedding, plan and profit tests (Chapter 13)."""
import numpy as np
import pyomo.environ as pyo
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pyomo.contrib.appsi.solvers import Highs
from sklearn.neural_network import MLPRegressor

from aior.models import forecast_plan as fp
from aior.models.embed import embed_relu_net, layer_bounds

rng = np.random.default_rng(0)
Xs = rng.uniform(-2, 2, (200, 2))
NET = MLPRegressor(hidden_layer_sizes=(8, 8), max_iter=3000,
                   random_state=0).fit(Xs, np.sin(Xs[:, 0]) + Xs[:, 1])
LO, HI = np.array([-2.0, -2.0]), np.array([2.0, 2.0])


@settings(max_examples=25)
@given(a=st.floats(-2, 2), b=st.floats(-2, 2))
def test_embedded_network_reproduces_predict(a, b):
    m = pyo.ConcreteModel()
    m.x = pyo.Var([0, 1], bounds=(-2, 2))
    m.x[0].fix(a)
    m.x[1].fix(b)
    m.out = pyo.Expression(expr=embed_relu_net(
        m, NET.coefs_, NET.intercepts_, [m.x[0], m.x[1]], LO, HI))
    m.obj = pyo.Objective(expr=m.out)       # any objective: x is fixed
    Highs().solve(m)
    assert pyo.value(m.out) == pytest.approx(
        NET.predict([[a, b]])[0], abs=1e-6)


@settings(max_examples=25)
@given(a=st.floats(-2, 2), b=st.floats(-2, 2))
def test_interval_bounds_contain_every_preactivation(a, b):
    z = np.array([a, b]) @ NET.coefs_[0] + NET.intercepts_[0]
    lo, hi = layer_bounds(NET.coefs_[0], NET.intercepts_[0], LO, HI)
    assert np.all(lo - 1e-9 <= z) and np.all(z <= hi + 1e-9)


@settings(max_examples=25)
@given(d=st.lists(st.floats(0, 150), min_size=4, max_size=4),
       f=st.lists(st.floats(0, 150), min_size=4, max_size=4))
def test_perfect_information_is_never_beaten(d, f):
    d, f = np.array(d), np.array(f)
    x = fp.plan(f)
    assert np.all(x <= f + 1e-7) and np.all(fp.A @ x <= fp.CAP + 1e-6)
    assert fp.profit(fp.plan(d), d) >= fp.profit(x, d) - 1e-6
