"""Embedding a trained ReLU network in a MILP (Chapter 13). Each
hidden unit h = max(0, z) is written exactly with one binary and
big-M bounds derived from the input box by interval arithmetic."""
from __future__ import annotations

import numpy as np
import pyomo.environ as pyo


def layer_bounds(W: np.ndarray, b: np.ndarray, lo: np.ndarray,
                 hi: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Bounds on z = W'x + b for lo <= x <= hi (interval arithmetic)."""
    Wp, Wn = np.maximum(W, 0), np.minimum(W, 0)
    return lo @ Wp + hi @ Wn + b, hi @ Wp + lo @ Wn + b


def embed_relu_net(m: pyo.ConcreteModel, weights: list, biases: list,
                   x: list, lo: np.ndarray, hi: np.ndarray):
    """Add the network's constraints to model m for inputs x (Pyomo
    variables or expressions with bounds lo, hi); return the output
    expression. weights[k] has shape (inputs, units), as in
    scikit-learn's coefs_."""
    h, hlo, hhi = list(x), lo, hi
    for k, (W, b) in enumerate(zip(weights, biases, strict=True)):
        zlo, zhi = layer_bounds(W, b, hlo, hhi)
        z = [sum(W[i, j] * h[i] for i in range(len(h))) + b[j]
             for j in range(W.shape[1])]
        if k == len(weights) - 1:                  # linear output
            return z[0]
        n = W.shape[1]
        hk = pyo.Var(range(n), within=pyo.NonNegativeReals)
        yk = pyo.Var(range(n), within=pyo.Binary)
        m.add_component(f"h{k}", hk)
        m.add_component(f"y{k}", yk)
        cons = pyo.ConstraintList()
        m.add_component(f"relu{k}", cons)
        for j in range(n):
            if zhi[j] <= 0:                        # always off
                cons.add(hk[j] == 0)
            elif zlo[j] >= 0:                      # always on
                cons.add(hk[j] == z[j])
            else:                                  # h = max(0, z)
                cons.add(hk[j] >= z[j])
                cons.add(hk[j] <= z[j] - zlo[j] * (1 - yk[j]))
                cons.add(hk[j] <= zhi[j] * yk[j])
        h = [hk[j] for j in range(n)]
        hlo, hhi = np.maximum(zlo, 0), np.maximum(zhi, 0)
    raise ValueError("network has no layers")
