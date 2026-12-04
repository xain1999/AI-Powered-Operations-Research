"""Kestrelwood Industries, Plant 1: four-week production planning
data (Chapters 4 and 5). Fictional; generated with a fixed seed so
every reader gets the same numbers."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

PRODUCTS = ["B", "H", "F", "C"]  # bracket, housing, flange, coupling
RESOURCES = ["m", "a", "f"]          # machining, assembly, finishing

# (symbol, meaning, unit) -- printed as the data dictionary
DICTIONARY = [
    ("c[p]", "contribution per unit sold", "USD/unit"),
    ("h[p]", "holding cost", "USD/(unit*week)"),
    ("b[p]", "warehouse space per unit", "m2/unit"),
    ("a[r,p]", "hours of resource r per unit of p", "h/unit"),
    ("u[r,t]", "regular hours of r in week t", "h"),
    ("o[r]", "maximum overtime of r per week", "h"),
    ("k[r]", "overtime cost", "USD/h"),
    ("d[p,t]", "demand forecast (sales ceiling)", "unit"),
    ("l[p,t]", "contract minimum deliveries", "unit"),
    ("I0[p]", "inventory at the start of week 1", "unit"),
    ("W", "warehouse space", "m2"),
    ("delta", "length of one period", "week"),
]


@dataclass(frozen=True)
class PlantData:
    weeks: list[int]
    c: dict[str, float]
    h: dict[str, float]
    b: dict[str, float]
    a: dict[tuple[str, str], float]
    u: dict[tuple[str, int], float]
    o: dict[str, float]
    k: dict[str, float]
    d: dict[tuple[str, int], int]
    l: dict[tuple[str, int], int]
    I0: dict[str, int]
    W: float
    delta: float = 1.0


def plant_data(seed: int = 2026, n_weeks: int = 4) -> PlantData:
    rng = np.random.default_rng(seed)
    weeks = list(range(1, n_weeks + 1))
    hours = {("m", "B"): 1.0, ("m", "H"): 2.0, ("m", "F"): 0.8,
             ("m", "C"): 1.5, ("a", "B"): 1.0, ("a", "H"): 1.0,
             ("a", "F"): 0.5, ("a", "C"): 1.2, ("f", "B"): 0.3,
             ("f", "H"): 0.6, ("f", "F"): 0.4, ("f", "C"): 0.5}
    regular = {"m": 160.0, "a": 140.0, "f": 60.0}
    u = {(r, t): regular[r] for r in RESOURCES for t in weeks}
    if n_weeks >= 3:
        u[("m", 3)] = 120.0          # planned maintenance in week 3
    base = {"B": 60, "H": 35, "F": 50, "C": 30}
    season = np.linspace(0.9, 1.15, n_weeks)
    d = {(p, t): int(round(base[p] * season[t - 1]
                           * rng.uniform(0.9, 1.1)))
         for p in PRODUCTS for t in weeks}
    contract = {"B": 0, "H": 10, "F": 0, "C": 8}
    return PlantData(
        weeks=weeks,
        c={"B": 40.0, "H": 60.0, "F": 35.0, "C": 55.0},
        h={"B": 0.8, "H": 1.5, "F": 0.6, "C": 1.2},
        b={"B": 0.05, "H": 0.12, "F": 0.04, "C": 0.08},
        a=hours, u=u,
        o={"m": 24.0, "a": 24.0, "f": 16.0},
        k={"m": 45.0, "a": 38.0, "f": 30.0},
        d=d,
        l={(p, t): contract[p] for p in PRODUCTS for t in weeks},
        I0={"B": 20, "H": 10, "F": 15, "C": 5},
        W=12.0)


# ---------------------------------------------------------------------
# Distribution network: candidate warehouses and customers (Chapter 6)

@dataclass(frozen=True)
class FacilityData:
    sites: list[str]
    customers: list[str]
    fixed: dict[str, float]               # f[f]   USD/year
    capacity: dict[str, float]            # q[f]   unit/year
    demand: dict[str, float]              # d[c]   unit/year
    cost: dict[tuple[str, str], float]    # t[f,c] USD/unit
    xy: dict[str, tuple[float, float]]    # km, for plots


def facility_data(seed: int = 2026, n_sites: int = 8,
                  n_customers: int = 40,
                  rate: float = 0.08) -> FacilityData:
    """Candidate warehouse sites and customers on a 300 km square.
    Transport cost = rate [USD/(unit*km)] x straight-line distance."""
    rng = np.random.default_rng(seed)
    sites = [f"W{i + 1}" for i in range(n_sites)]
    custs = [f"K{j + 1:03d}" for j in range(n_customers)]
    xy = {s: tuple(rng.uniform(20, 280, 2).round(1)) for s in sites}
    xy |= {c: tuple(rng.uniform(0, 300, 2).round(1)) for c in custs}
    demand = {c: float(rng.integers(200, 1201)) for c in custs}
    total = sum(demand.values())
    share = 2.2 * total / n_sites                 # total capacity 2.2x
    capacity = {s: float(round(share * rng.uniform(0.7, 1.3), -2))
                for s in sites}
    fixed = {s: float(round(rng.uniform(150e3, 300e3), -3))
             for s in sites}
    dist = {(s, c): float(np.hypot(xy[s][0] - xy[c][0],
                                   xy[s][1] - xy[c][1]))
            for s in sites for c in custs}
    cost = {k: round(rate * v, 2) for k, v in dist.items()}
    return FacilityData(sites, custs, fixed, capacity, demand, cost,
                        xy)


# ---------------------------------------------------------------------
# Nonlinear models (Chapter 7). All cost and emission figures are
# illustrative values chosen for teaching, not industry data.

@dataclass(frozen=True)
class LotData:
    D: dict[str, float]      # annual demand        unit/year
    K: dict[str, float]      # cost per order/setup USD/order
    H: dict[str, float]      # holding cost         USD/(unit*year)
    b: dict[str, float]      # space per unit       m2/unit
    V: float                 # space for cycle stock (average) m2


def lot_data(weeks_per_year: int = 50) -> LotData:
    base = {"B": 60, "H": 35, "F": 50, "C": 30}      # unit/week
    h_week = {"B": 0.8, "H": 1.5, "F": 0.6, "C": 1.2}
    return LotData(
        D={p: float(base[p] * weeks_per_year) for p in base},
        K={"B": 120.0, "H": 300.0, "F": 90.0, "C": 200.0},
        H={p: round(h_week[p] * 52, 2) for p in base},
        b={"B": 0.05, "H": 0.12, "F": 0.04, "C": 0.08},
        V=10.0)


@dataclass(frozen=True)
class SupplierData:
    need: float                   # annual castings needed   unit/year
    a: dict[str, float]           # cost scale  USD/unit^0.8 per year
    cap: dict[str, float]         # supplier capacity        unit/year
    exponent: float = 0.8         # < 1: volume discounts (concave)


def supplier_data() -> SupplierData:
    return SupplierData(need=1750.0,
                        a={"S1": 95.0, "S2": 80.0, "S3": 120.0},
                        cap={"S1": 1000.0, "S2": 900.0, "S3": 1750.0})


def facility_emissions(F: FacilityData, seed: int = 2026,
                       factor: float = 5.0e-4):
    """Site operating emissions g[f] (t CO2/year) and transport
    emissions e[f,c] = factor (t CO2 per unit-km) x distance."""
    rng = np.random.default_rng(seed + 1)
    g = {f: float(round(rng.uniform(5, 25), 1)) for f in F.sites}
    e = {(f, c): factor * float(np.hypot(F.xy[f][0] - F.xy[c][0],
                                         F.xy[f][1] - F.xy[c][1]))
         for f in F.sites for c in F.customers}
    return g, e


# ---------------------------------------------------------------------
# Machine shop (Chapter 9). Each job visits every machine once, in its
# own order; durations are in minutes.

@dataclass(frozen=True)
class ShopData:
    name: str
    jobs: list[list[tuple[int, int]]]   # per job: (machine, minutes)

    @property
    def n_machines(self) -> int:
        return 1 + max(m for job in self.jobs for m, _ in job)


def machine_shop(seed: int = 2026, n_jobs: int = 10,
                 n_machines: int = 5, low: int = 10,
                 high: int = 90) -> ShopData:
    """Random job shop: machine orders are random permutations,
    durations uniform integers in [low, high] minutes."""
    rng = np.random.default_rng(seed)
    jobs = []
    for _ in range(n_jobs):
        order = rng.permutation(n_machines)
        jobs.append([(int(m), int(rng.integers(low, high + 1)))
                     for m in order])
    return ShopData(f"kw{n_jobs}x{n_machines}", jobs)


def ft06() -> ShopData:
    """Fisher and Thompson (1963) 6x6 instance, as published in
    OR-Library (file jobshop1.txt); optimal makespan 55."""
    rows = ["2 1 0 3 1 6 3 7 5 3 4 6",
            "1 8 2 5 4 10 5 10 0 10 3 4",
            "2 5 3 4 5 8 0 9 1 1 4 7",
            "1 5 0 5 2 5 3 3 4 8 5 9",
            "2 9 1 3 4 5 5 4 0 3 3 1",
            "1 3 3 3 5 9 0 10 4 4 2 1"]
    jobs = []
    for row in rows:
        v = [int(x) for x in row.split()]
        jobs.append(list(zip(v[0::2], v[1::2], strict=True)))
    return ShopData("ft06", jobs)


# ---------------------------------------------------------------------
# Regional road network (Chapter 10). Roads join nearby locations
# (a Delaunay triangulation) and can be used in both directions at the
# same cost and capacity. Supplies are positive, demands negative:
#     outflow - inflow = b[node].

@dataclass(frozen=True)
class RoadNetwork:
    nodes: list[str]
    b: dict[str, int]                        # units/year
    arcs: list[tuple[str, str]]              # both directions
    cost: dict[tuple[str, str], int]         # cents per unit
    cap: dict[tuple[str, str], int]          # units/year
    xy: dict[str, tuple[float, float]]


def road_network(seed: int = 2026, n_customers: int = 40,
                 sources: tuple[str, ...] = ("W1", "W2", "W5", "W6"),
                 rate: float = 0.08,
                 cap_scale: float = 1.0) -> RoadNetwork:
    """Customers of facility_data() supplied from the warehouses that
    Chapter 6 opened, over roads with limited annual capacity. Road
    length = straight line x a winding factor in [1.2, 1.6]."""
    from scipy.spatial import Delaunay

    F = facility_data(seed, n_customers=n_customers)
    rng = np.random.default_rng(seed + 10)
    nodes = list(sources) + F.customers
    total = int(sum(F.demand.values()))
    share = sum(F.capacity[s] for s in sources)
    b = {s: int(total * F.capacity[s] / share) for s in sources}
    b[sources[0]] += total - sum(b.values())     # balance exactly
    b |= {c: -int(F.demand[c]) for c in F.customers}
    pts = np.array([F.xy[n] for n in nodes])
    if len({tuple(p) for p in pts}) < len(pts):
        raise ValueError("two locations coincide; use another seed")
    roads = set()
    for tri in Delaunay(pts).simplices:
        for i in range(3):
            u, v = sorted((int(tri[i]), int(tri[(i + 1) % 3])))
            roads.add((u, v))
    arcs, cost, cap = [], {}, {}
    for u, v in sorted(roads):
        km = float(np.hypot(*(pts[u] - pts[v]))) * rng.uniform(1.2, 1.6)
        c = round(100 * rate * km)
        k = int(cap_scale * rng.integers(1000, 4001))
        for a in ((nodes[u], nodes[v]), (nodes[v], nodes[u])):
            arcs.append(a)
            cost[a], cap[a] = c, k
    return RoadNetwork(nodes, b, arcs, cost, cap,
                       {n: F.xy[n] for n in nodes})


def road_candidates(N: RoadNetwork, k: int = 8, seed: int = 2026
                    ) -> tuple[list[tuple[str, str]],
                               dict[tuple[str, str], float]]:
    """k candidate new roads, each from a supplying warehouse to a
    customer 40-120 km away that it has no road to; fixed cost in USD
    per year (annualized construction and upkeep, illustrative)."""
    rng = np.random.default_rng(seed + 20)
    srcs = [n for n in N.nodes if N.b[n] > 0]
    pool = [(s, c) for s in srcs for c in N.nodes if N.b[c] < 0
            and (s, c) not in N.cost
            and 40 <= np.hypot(N.xy[s][0] - N.xy[c][0],
                               N.xy[s][1] - N.xy[c][1]) <= 120]
    pick = rng.choice(len(pool), size=k, replace=False)
    cand = [pool[i] for i in sorted(pick)]
    fixed = {a: float(round(rng.uniform(1e3, 4e3), -2)) for a in cand}
    return cand, fixed


# ---------------------------------------------------------------------
# Delivery cluster (Chapter 11): one van leaves warehouse W2, visits
# every customer of the cluster once and returns.

@dataclass(frozen=True)
class Cluster:
    name: str
    xy: np.ndarray                     # row 0 = depot; km
    D: np.ndarray                      # road km, symmetric


def delivery_cluster(seed: int = 2026, n: int = 30,
                     radius: float = 40.0) -> Cluster:
    """n customers spread over a disc of the given radius around W2.
    Road distance = straight line x 1.3 (a typical winding factor)."""
    rng = np.random.default_rng(seed + 30)
    depot = np.array(facility_data(seed).xy["W2"])
    r = radius * np.sqrt(rng.uniform(0, 1, n))
    a = rng.uniform(0, 2 * np.pi, n)
    pts = depot + np.c_[r * np.cos(a), r * np.sin(a)]
    xy = np.vstack([depot, pts]).round(2)
    D = 1.3 * np.hypot(*(xy[:, None, :] - xy[None, :, :]).T).T
    return Cluster(f"kw-c{n}", xy, D.round(3))


# ---------------------------------------------------------------------
# Capacity planning under uncertain demand (Chapter 12). Capacity is
# bought for a year before demand is known. Costs are illustrative.

@dataclass(frozen=True)
class CapacityData:
    products: list[str]
    resources: list[str]
    c: dict[str, float]                  # contribution, USD/unit
    a: dict[tuple[str, str], float]      # hours per unit (resource, p)
    f: dict[str, float]                  # USD per hour of capacity/yr
    mu: dict[str, float]                 # mean annual demand, units
    cv: float                            # coefficient of variation
    rho: float                           # correlation of log-demands


def capacity_data() -> CapacityData:
    D = plant_data()
    P, R = list(D.c), ["m", "a", "f"]
    mu = {p: 50.0 * round(sum(D.d[p, t] for t in D.weeks)
                          / len(D.weeks)) for p in P}
    return CapacityData(P, R, dict(D.c), dict(D.a),
                        {"m": 12.0, "a": 8.0, "f": 6.0}, mu, 0.25, 0.5)


def demand_scenarios(C: CapacityData, n: int, seed: int
                     ) -> np.ndarray:
    """n x |P| annual demands: lognormal with the stated mean and CV,
    log-demands correlated through one common market factor."""
    rng = np.random.default_rng(seed)
    s = np.sqrt(np.log(1 + C.cv ** 2))
    k = len(C.products)
    z = (np.sqrt(C.rho) * rng.standard_normal((n, 1))
         + np.sqrt(1 - C.rho) * rng.standard_normal((n, k)))
    mu = np.array([C.mu[p] for p in C.products])
    return mu * np.exp(s * z - s ** 2 / 2)


# ---------------------------------------------------------------------
# Weekly demand history with explanatory features (Chapter 13). The
# true demand process is known here, which a real history never is.

def demand_history(seed: int = 2026, years: int = 5):
    """One row per product and week: week of year, promotion flag,
    a market index known one week ahead, last week's demand, and the
    demand itself. Returns a pandas DataFrame."""
    import pandas as pd

    rng = np.random.default_rng(seed + 40)
    base = {"B": 61.0, "H": 36.0, "F": 53.0, "C": 32.0}
    T = 52 * years
    market = np.zeros(T)
    for t in range(1, T):                       # AR(1) market index
        market[t] = 0.8 * market[t - 1] + rng.normal(0, 0.15)
    rows = []
    for p, b in base.items():
        prev = b
        for t in range(T):
            week = t % 52 + 1
            season = 1 + 0.25 * np.sin(2 * np.pi * week / 52)
            promo = int(rng.random() < 0.15)
            sigma = 0.30 if promo else 0.15     # promotions: noisier
            mean = (b * season * (1 + 0.4 * promo)
                    * np.exp(0.6 * market[t]))
            d = float(round(mean * rng.lognormal(-sigma ** 2 / 2,
                                                 sigma)))
            rows.append({"product": p, "t": t, "week": week,
                         "promo": promo, "market": market[t],
                         "last": prev, "demand": d})
            prev = d
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------
# Finishing-line settings (Chapter 13). The true defect curve is known
# here so that a learned model can be checked against it.

def true_defect_rate(speed, temp):
    """Defect rate [%] at line speed [m/min] and oven temperature
    [deg C]. Illustrative: rises with speed and away from 190 C."""
    s, t = np.asarray(speed, float), np.asarray(temp, float)
    return (0.3 + 0.04 * (s - 2) ** 2 + 0.002 * (t - 190) ** 2
            - 0.002 * (s - 2) * (t - 190))


def finishing_runs(seed: int = 2026, n: int = 300):
    """Historical runs: settings cluster where operators usually run
    the line (3-6 m/min, 175-205 C); measured rates are noisy."""
    rng = np.random.default_rng(seed + 50)
    X = np.c_[rng.uniform(3, 6, n), rng.uniform(175, 205, n)]
    y = true_defect_rate(X[:, 0], X[:, 1]) + rng.normal(0, 0.1, n)
    return X, y


# ---------------------------------------------------------------------
# Multi-echelon distribution network (Chapter 18). Two plants supply
# four distribution centres, which serve twelve sales regions. All
# costs are illustrative values chosen for teaching.

@dataclass(frozen=True)
class SupplyData:
    families: list[str]                 # S small parts, L large parts
    plants: list[str]
    dcs: list[str]
    regions: list[str]
    weeks: list[int]
    xy: dict[str, tuple[float, float]]  # [km]
    prod_cap: dict[str, float]          # [pallet/week], all families
    prod_cost: dict[tuple[str, str], float]   # [USD/pallet], (f, k)
    throughput: dict[str, float]        # DC outbound [pallet/week]
    storage: dict[str, float]           # DC space [pallet]
    hold: dict[str, float]              # [USD/(pallet*week)], by f
    truck_cap: float                    # [pallet/truck]
    truck_cost: dict[tuple[str, str], float]  # [USD/truck], (k, j)
    out_cost: dict[tuple[str, str], float]    # [USD/pallet], (j, r)
    demand: dict[tuple[str, str, int], int]   # [pallet], (f, r, t)
    safety: dict[tuple[str, str], float]      # [pallet], (f, j)
    init: dict[tuple[str, str], float]        # stock at start, (f, j)
    transit: dict[tuple[str, str], float]     # arriving in week 1


def supply_network(seed: int = 2026, n_weeks: int = 8,
                   n_regions: int = 12) -> SupplyData:
    rng = np.random.default_rng(seed + 60)
    fam, plants = ["S", "L"], ["K1", "K2"]
    dcs = [f"D{i + 1}" for i in range(4)]
    regions = [f"R{i + 1:02d}" for i in range(n_regions)]
    weeks = list(range(1, n_weeks + 1))
    xy = {"K1": (150.0, 320.0), "K2": (470.0, 240.0)}
    for j in dcs:
        a, b = rng.uniform(80, 520, 2).round(1)
        xy[j] = (float(a), float(b))
    for r in regions:
        a, b = rng.uniform(0, 600, 2).round(1)
        xy[r] = (float(a), float(b))

    def km(a: str, b: str) -> float:
        return float(np.hypot(xy[a][0] - xy[b][0], xy[a][1] - xy[b][1]))

    base = {("S", r): rng.integers(8, 21) for r in regions}
    base |= {("L", r): rng.integers(4, 13) for r in regions}
    season = [1 + 0.15 * np.sin(2 * np.pi * (t - 1) / n_weeks)
              for t in weeks]
    demand = {(f, r, t): int(round(base[f, r] * season[t - 1]
                                   * rng.uniform(0.85, 1.15)))
              for f in fam for r in regions for t in weeks}
    return SupplyData(
        fam, plants, dcs, regions, weeks, xy,
        prod_cap={"K1": 260.0, "K2": 200.0},
        prod_cost={("S", "K1"): 300.0, ("L", "K1"): 520.0,
                   ("S", "K2"): 280.0, ("L", "K2"): 560.0},
        throughput={j: float(round(rng.uniform(110, 170), -1))
                    for j in dcs},
        storage={j: float(round(rng.uniform(250, 350), -1))
                 for j in dcs},
        hold={"S": 6.0, "L": 9.0},
        truck_cap=24.0,
        truck_cost={(k, j): round(180 + 2.1 * km(k, j), 2)
                    for k in plants for j in dcs},
        out_cost={(j, r): round(6 + 0.35 * km(j, r), 2)
                  for j in dcs for r in regions},
        demand=demand,
        safety={(f, j): 15.0 if f == "S" else 8.0
                for f in fam for j in dcs},
        init={(f, j): 60.0 if f == "S" else 40.0
              for f in fam for j in dcs},
        transit={(f, j): 30.0 if f == "S" else 20.0
                 for f in fam for j in dcs})


# ---------------------------------------------------------------------
# Van deliveries from DC D4 with time windows (Chapter 19).
# Illustrative: 45 km/h average speed, 15 minutes per stop.

def delivery_tw(seed: int = 2026, n: int = 40):
    """Customers within 50 km of the DC; times in minutes after
    07:00; a morning, afternoon or all-day window for each."""
    from ..models.vrp import Instance
    rng = np.random.default_rng(seed + 70)
    ang = rng.uniform(0, 2 * np.pi, n)
    rad = 50 * np.sqrt(rng.uniform(0.02, 1, n))
    xy = [(0.0, 0.0)] + [(float(round(r * np.cos(a), 1)),
                          float(round(r * np.sin(a), 1)))
                         for r, a in zip(rad, ang, strict=True)]
    slot = rng.choice(3, n, p=[0.4, 0.4, 0.2])
    ready = [0.0] + [[0.0, 240.0, 0.0][s] for s in slot]
    due = [600.0] + [[240.0, 600.0, 600.0][s] for s in slot]
    demand = [0.0] + [float(v) for v in rng.integers(1, 5, n)]
    return Instance("Kestrelwood-D4", xy, demand, 12.0, 8, ready, due,
                    15.0, "exact", 60 / 45)


# ---------------------------------------------------------------------
# Workforce and production scheduling (Chapter 20). Finishing line,
# 14 days, three 8-hour shifts a day (D 06-14, E 14-22, N 22-06).
# All costs and rules are illustrative.

def hourly_requirements(seed: int = 2026) -> list[int]:
    """Operators needed in each hour of a day (hour 0 = 00:00) at
    the dispatch desk: a morning and an afternoon peak."""
    rng = np.random.default_rng(seed + 80)
    base = [2, 2, 2, 2, 2, 3, 5, 7, 9, 9, 8, 7, 8, 9, 9, 8, 7, 6, 5,
            4, 3, 3, 2, 2]
    return [int(b + rng.integers(0, 2)) for b in base]


@dataclass(frozen=True)
class FinishData:
    products: list[str]
    days: list[int]                    # 1..14; 6, 7, 13, 14 weekend
    shifts: list[str]                        # D, E, N
    demand: dict[tuple[str, int], int]       # [unit/day]
    hours: dict[str, float]                  # [h/unit] finishing time
    setup_h: dict[str, float]                # [h] per setup
    setup_cost: dict[str, float]             # [USD] per setup
    hold: dict[str, float]                   # [USD/(unit*day)]
    init: dict[str, float]                   # starting stock [unit]
    crew: int                                # operators per shift
    wage: dict[str, float]                   # [USD/operator-shift]
    weekend: float                           # wage factor at weekends
    shift_h: float                           # productive h per shift


def finishing(seed: int = 2026) -> FinishData:
    rng = np.random.default_rng(seed + 81)
    P, days = ["B", "H", "F", "C"], list(range(1, 15))
    mean = {"B": 60, "H": 35, "F": 50, "C": 30}
    demand = {(p, t): int(rng.poisson(mean[p] * (0.4 if t % 7 in (6, 0)
                                                 else 1.15)))
              for p in P for t in days}
    return FinishData(
        P, days, ["D", "E", "N"], demand,
        hours={"B": 0.07, "H": 0.12, "F": 0.06, "C": 0.10},
        setup_h={"B": 1.5, "H": 2.0, "F": 1.0, "C": 2.5},
        setup_cost={"B": 120.0, "H": 160.0, "F": 90.0, "C": 200.0},
        hold={"B": 0.20, "H": 0.45, "F": 0.15, "C": 0.40},
        init={"B": 60.0, "H": 35.0, "F": 50.0, "C": 30.0},
        crew=3, wage={"D": 240.0, "E": 265.0, "N": 310.0},
        weekend=1.5, shift_h=7.5)


@dataclass(frozen=True)
class Staff:
    names: list[str]
    lead: set[str]                           # may lead a crew
    no_nights: set[str]                      # prefer no night shifts
    off: dict[str, list[int]]                # requested days off


def operators(seed: int = 2026, n: int = 9) -> Staff:
    rng = np.random.default_rng(seed + 82)
    names = [f"op{i:02d}" for i in range(1, n + 1)]
    lead = set(names[:4])
    no_nights = {str(x) for x in rng.choice(names, 3, replace=False)}
    off = {e: sorted(int(d) for d in rng.choice(range(1, 15), 2,
                                                replace=False))
           for e in names}
    return Staff(names, lead, no_nights, off)


# ---- Chapter 21: casting procurement (the capstone) -----------------
CASTINGS = ["K1", "K2"]          # housing body, coupling body


def procurement_raw(seed: int = 2026, n_weeks: int = 13) -> dict:
    """The procurement data as it arrives, defects included: rows of
    the demand forecast and of the supplier quotes, and the site
    facts. Chapter 21 validates and cleans these."""
    rng = np.random.default_rng(seed + 91)
    weeks = range(1, n_weeks + 1)
    base = {"K1": 220.0, "K2": 140.0}
    demand = []
    for i in CASTINGS:
        for t in weeks:
            season = 1.0 + 0.15 * np.sin(2 * np.pi * (t - 3) / 13)
            d = base[i] * season * (1 + 0.12 * rng.standard_normal())
            demand.append({"week": t, "item": i, "units": round(d)})
    # defect 1: a decimal slip in the forecast for K1, week 11
    row = next(r for r in demand if r["item"] == "K1"
               and r["week"] == 11)
    row["units"] *= 10
    # defect 2: the forecast for K2, week 9 is missing
    demand = [r for r in demand
              if not (r["item"] == "K2" and r["week"] == 9)]
    list_price = {("S1", "K1"): 24.0, ("S2", "K1"): 22.5,
                  ("S3", "K1"): 19.8, ("S1", "K2"): 31.0,
                  ("S2", "K2"): 29.5, ("S3", "K2"): 26.4}
    breaks = {"S1": [0, 150, 400], "S2": [0, 250, 500],
              "S3": [0, 400, 800]}
    quotes: list[dict] = []
    for (s, i), p in list_price.items():
        for k, b in enumerate(breaks[s]):
            quotes.append({"supplier": s, "item": i, "min_qty": b,
                           "price": round(p * (1 - 0.04 * k), 2),
                           "unit": "USD/unit"})
    # defect 3: S3 quotes K2 per hundred units
    for q in quotes:
        if q["supplier"] == "S3" and q["item"] == "K2":
            q["price"] = round(q["price"] * 100, 2)
            q["unit"] = "USD/100"
    suppliers = [  # lead time [week], capacity [unit/week], order [USD]
        {"supplier": "S1", "lead": 1, "capacity": 450,
         "order_cost": 300},
        {"supplier": "S2", "lead": 2, "capacity": 700,
         "order_cost": 450},
        {"supplier": "S3", "lead": 4, "capacity": 1200,
         "order_cost": 900}]
    items = [  # holding [USD/(unit*week)], volume [m3/unit]
        {"item": "K1", "hold": 0.30, "volume": 0.020, "safety": 120,
         "start": 700},
        {"item": "K2", "hold": 0.40, "volume": 0.030, "safety": 80,
         "start": 450}]
    # orders placed before week 1, still in transit: (item, week due)
    transit = [{"item": "K1", "week": 3, "units": 500},
               {"item": "K2", "week": 3, "units": 300}]
    return {"weeks": n_weeks, "demand": demand, "quotes": quotes,
            "suppliers": suppliers, "items": items, "transit": transit,
            "storage_m3": 34.0}


# ---- Chapter 22: a week of short supply ----------------------------
def shortage(seed: int = 2026) -> dict:
    """Eight dealers order housings in a week when the plant can ship
    only 70% of the total. Orders [unit], margins [USD/unit] and the
    last year's purchases [unit]."""
    rng = np.random.default_rng(seed + 22)
    dealers = [f"D{j}" for j in range(1, 9)]
    order = {d: int(rng.integers(20, 90)) for d in dealers}
    margin = {d: round(float(rng.uniform(38, 62)), 2) for d in dealers}
    past = {d: int(order[d] * 48 * rng.uniform(0.6, 1.4))
            for d in dealers}
    supply = round(0.7 * sum(order.values()))
    return {"dealers": dealers, "order": order, "margin": margin,
            "past": past, "supply": supply}
