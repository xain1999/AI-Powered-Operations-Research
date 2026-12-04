"""[AI exhibit - constructed] A 'behaviour-preserving' refactor of
facility_data() proposed in answer to: "Make this function shorter
and compute each site's attributes in a single loop."""
import numpy as np

from aior.data.kestrelwood import FacilityData


def facility_data(seed: int = 2026, n_sites: int = 8,
                  n_customers: int = 40,
                  rate: float = 0.08) -> FacilityData:
    rng = np.random.default_rng(seed)
    sites = [f"W{i + 1}" for i in range(n_sites)]
    custs = [f"K{j + 1:03d}" for j in range(n_customers)]
    xy = {s: tuple(rng.uniform(20, 280, 2).round(1)) for s in sites}
    xy |= {c: tuple(rng.uniform(0, 300, 2).round(1)) for c in custs}
    demand = {c: float(rng.integers(200, 1201)) for c in custs}
    share = 2.2 * sum(demand.values()) / n_sites
    capacity, fixed = {}, {}
    for s in sites:                       # one pass over the sites
        capacity[s] = float(round(share * rng.uniform(0.7, 1.3), -2))
        fixed[s] = float(round(rng.uniform(150e3, 300e3), -3))
    cost = {(s, c): round(rate * float(np.hypot(
        xy[s][0] - xy[c][0], xy[s][1] - xy[c][1])), 2)
        for s in sites for c in custs}
    return FacilityData(sites, custs, fixed, capacity, demand, cost,
                        xy)
