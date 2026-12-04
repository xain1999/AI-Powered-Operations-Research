"""Single-vehicle routing (a traveling salesman tour) for Chapter 11:
construction, local search, simulated annealing, and an exact MILP
(Dantzig-Fulkerson-Johnson with subtour cuts added as needed)."""
from __future__ import annotations

import math
import time
from itertools import combinations

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse.csgraph import connected_components

Tour = list[int]                        # starts at the depot, node 0


def length(D: np.ndarray, tour: Tour) -> float:
    t = np.asarray(tour)
    return float(D[t, np.roll(t, -1)].sum())


def nearest_neighbor(D: np.ndarray, start: int = 0) -> Tour:
    """Always drive to the closest customer not yet visited."""
    n, tour = len(D), [start]
    left = set(range(n)) - {start}
    while left:
        here = tour[-1]
        nxt = min(left, key=lambda j: D[here, j])
        tour.append(nxt)
        left.remove(nxt)
    return tour


def two_opt(D: np.ndarray, tour: Tour) -> Tour:
    """Reverse a segment whenever that shortens the tour; stop when no
    reversal helps (a 2-opt local optimum). Best improvement per i.
    Tours of fewer than four stops have no 2-opt move."""
    if len(tour) < 4:
        return list(tour)
    t = np.array(tour)
    n, improved = len(t), True
    while improved:
        improved = False
        for i in range(n - 2):
            a, b = t[i], t[i + 1]
            j = np.arange(i + 2, n if i > 0 else n - 1)
            c, d = t[j], t[(j + 1) % n]
            gain = D[a, b] + D[c, d] - D[a, c] - D[b, d]
            k = int(np.argmax(gain))
            if gain[k] > 1e-9:
                t[i + 1:j[k] + 1] = t[i + 1:j[k] + 1][::-1].copy()
                improved = True
    return t.tolist()


def anneal(D: np.ndarray, tour: Tour, rng: np.random.Generator,
           moves: int = 200_000, t0: float = 10.0,
           t_end: float = 0.01) -> Tour:
    """Simulated annealing with random 2-opt moves and geometric
    cooling from t0 to t_end [km]. Returns the best tour seen."""
    if moves < 1 or not 0 < t_end <= t0:
        raise ValueError("need moves >= 1 and 0 < t_end <= t0")
    if len(tour) < 4:                 # no 2-opt move exists
        return list(tour)
    t, n = np.array(tour), len(tour)
    cur = best = length(D, tour)
    best_t = t.copy()
    cool = (t_end / t0) ** (1 / moves)
    temp = t0
    for _ in range(moves):
        i, j = sorted(rng.choice(np.arange(1, n), 2, replace=False))
        a, b, c, d = t[i - 1], t[i], t[j], t[(j + 1) % n]
        delta = D[a, c] + D[b, d] - D[a, b] - D[c, d]
        if delta < 0 or rng.random() < math.exp(-delta / temp):
            t[i:j + 1] = t[i:j + 1][::-1].copy()
            cur += delta
            if cur < best - 1e-9:
                best, best_t = cur, t.copy()
        temp *= cool
    return best_t.tolist()


def multistart(D: np.ndarray, rng: np.random.Generator,
               seconds: float) -> Tour:
    """2-opt from random tours until the time budget is spent (at
    least one start)."""
    stop = time.perf_counter() + seconds
    best: Tour = []
    while not best or time.perf_counter() < stop:
        start = [0, *rng.permutation(np.arange(1, len(D))).tolist()]
        t = two_opt(D, start)
        if not best or length(D, t) < length(D, best):
            best = t
    return best


def exact(D: np.ndarray, time_limit: float = 300
          ) -> tuple[float, Tour, int]:
    """Minimum tour by MILP: x_e = 1 if edge e is used, degree 2 at
    every node, and a cut sum(x_e, e inside S) <= |S|-1 for each
    subtour S found in a solution, re-solved until none remains.
    Returns (length, tour, number of cuts added)."""
    n = len(D)
    E = list(combinations(range(n), 2))
    c = np.array([D[i, j] for i, j in E])
    deg = np.zeros((n, len(E)))
    for e, (i, j) in enumerate(E):
        deg[i, e] = deg[j, e] = 1
    rows = [LinearConstraint(deg, 2, 2)]
    cuts = 0
    while True:
        res = milp(c, constraints=rows, bounds=Bounds(0, 1),
                   integrality=np.ones(len(E)),
                   options={"time_limit": time_limit})
        if res.x is None:
            raise RuntimeError(res.message)
        used = [E[e] for e in np.flatnonzero(res.x > 0.5)]
        adj = np.zeros((n, n))
        for i, j in used:
            adj[i, j] = adj[j, i] = 1
        k, label = connected_components(adj, directed=False)
        if k == 1:
            return float(res.fun), _walk(used, n), cuts
        for s in range(k):                    # one cut per subtour
            S = set(np.flatnonzero(label == s))
            row = np.array([1.0 if i in S and j in S else 0.0
                            for i, j in E])
            rows.append(LinearConstraint(row, -np.inf, len(S) - 1))
            cuts += 1


def _walk(edges: list[tuple[int, int]], n: int) -> Tour:
    nb: dict[int, list[int]] = {i: [] for i in range(n)}
    for i, j in edges:
        nb[i].append(j)
        nb[j].append(i)
    tour, prev = [0], -1
    while len(tour) < n:
        here = tour[-1]
        nxt = nb[here][0] if nb[here][0] != prev else nb[here][1]
        prev = here
        tour.append(nxt)
    return tour


def held_karp(D: np.ndarray) -> float:
    """Exact dynamic program, O(2^n n^2): an independent check for
    small instances (n <= 13)."""
    n = len(D)
    best = {(1 << j, j): D[0, j] for j in range(1, n)}
    for size in range(2, n):
        for S in combinations(range(1, n), size):
            mask = sum(1 << j for j in S)
            for j in S:
                prev = mask & ~(1 << j)
                best[mask, j] = min(best[prev, k] + D[k, j]
                                    for k in S if k != j)
    full = (1 << n) - 2
    return float(min(best[full, j] + D[j, 0] for j in range(1, n)))
