"""[AI exhibit - constructed] The assistant's draft of Model 21.1
(prompts implement_pyomo.v1 and repair.v1), as returned and after
one correction. Only the two places where the draft differs from
aior/models/procure.py are kept; they are replayed through its
options.
version 1: the draft; version 2: corrected from the checker report.
"""
import pyomo.environ as pyo

from aior.models import procure
from aior.project.intake import ProcureData

DRAFT_LINES = '''\
m.top = Constraint(K, rule=lambda m, i, s, t, k:
    m.q[i, s, t, k] <= upper(s, i, k) * m.z[i, s, t, k])
# tier k applies when z = 1; its price is used for the quantity

def arrivals(i, t):   # an order arrives in the last week of
    return sum(m.q[x] for x in K   # its lead time
               if x[0] == i and x[2] + D.lead[x[1]] - 1 == t)
'''


def draft(D: ProcureData, version: int) -> pyo.ConcreteModel:
    if version == 1:
        return procure.build(D, tier_floor=False, arrive_after=1)
    return procure.build(D)
