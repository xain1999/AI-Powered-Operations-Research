"""[AI exhibit - constructed] The assistant's first draft of Model
18.1, as returned, and the two corrections made after checking it.
version 1: the draft; version 2: lead time fixed; version 3: whole
trucks. Only the lines that differ from aior/models/supply.py are
kept here; the rest of the model is reused."""
import pyomo.environ as pyo

from aior.data.kestrelwood import SupplyData
from aior.models import supply


def draft(S: SupplyData, version: int) -> pyo.ConcreteModel:
    m = supply.build(S, integer_trucks=version >= 3)
    if version == 1:
        # draft: "stock = previous stock + shipments - deliveries"
        T, K, R = S.weeks, S.plants, S.regions
        for (f, j, t), con in m.bal.items():
            prev = S.init[f, j] if t == T[0] else m.I[f, j, t - 1]
            con.set_value(m.I[f, j, t] == prev
                          + sum(m.q[f, k, j, t] for k in K)
                          - sum(m.y[f, j, r, t] for r in R))
    return m
