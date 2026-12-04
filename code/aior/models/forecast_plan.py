"""Forecast-then-optimize (Chapter 13): features for the demand
models, the weekly production LP that turns a forecast into a plan,
and the profit the plan earns against actual demand."""
from __future__ import annotations

import numpy as np
from scipy.optimize import linprog

from ..data.kestrelwood import plant_data

PRODUCTS = ["B", "H", "F", "C"]
RESOURCES = ["m", "a", "f"]
_D = plant_data()
C = np.array([_D.c[p] for p in PRODUCTS])           # USD/unit
A = np.array([[_D.a[r, p] for p in PRODUCTS] for r in RESOURCES])
OVER = 0.35 * C       # USD per unit made, not sold (illustrative)
MEAN = np.array([61.0, 36.0, 53.0, 32.0])           # units/week
CAP = (1.2 * A @ MEAN).round()                      # h/week
CRITICAL = C / (C + OVER)                           # = 0.74 for all


def features(df):
    """Same feature matrix for every model."""
    w = 2 * np.pi * df["week"].to_numpy() / 52
    onehot = np.stack([(df["product"] == p).to_numpy(float)
                       for p in PRODUCTS], axis=1)
    return np.column_stack([onehot, np.sin(w), np.cos(w),
                            df["promo"], df["market"], df["last"]])


def plan(forecast: np.ndarray) -> np.ndarray:
    """max c'x  s.t.  x <= forecast,  A x <= CAP,  x >= 0."""
    res = linprog(-C, A_ub=A, b_ub=CAP,
                  bounds=[(0, max(f, 0.0)) for f in forecast],
                  method="highs")
    if res.status != 0:
        raise RuntimeError(res.message)
    return res.x


def profit(x: np.ndarray, demand: np.ndarray) -> float:
    """Contribution of what sells, minus the cost of what does not."""
    sold = np.minimum(x, demand)
    return float(C @ sold - OVER @ (x - sold))
