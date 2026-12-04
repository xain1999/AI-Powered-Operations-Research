"""Listing 10.1 -- total unimodularity checked by brute force: the
determinant of every square submatrix must be -1, 0 or +1."""
from itertools import combinations

import numpy as np
from scipy.optimize import linprog


def worst_det(A: np.ndarray) -> tuple[int, int]:
    """Number of square submatrices and the largest |determinant|."""
    m, n = A.shape
    count, worst = 0, 0
    for k in range(1, min(m, n) + 1):
        for r in combinations(range(m), k):
            for c in combinations(range(n), k):
                d = round(abs(np.linalg.det(A[np.ix_(r, c)])))
                count, worst = count + 1, max(worst, d)
    return count, worst


arcs = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (2, 4), (3, 4)]
directed = np.zeros((5, len(arcs)))
for a, (u, v) in enumerate(arcs):
    directed[u, a], directed[v, a] = 1, -1
triangle = np.array([[1, 1, 0], [0, 1, 1], [1, 0, 1]])  # undirected

for name, A in (("directed network, 5 nodes x 7 arcs", directed),
                ("undirected triangle, 3 nodes x 3 edges", triangle)):
    count, worst = worst_det(A)
    print(f"{name}: {count} square submatrices, max |det| = {worst}")

# maximum matching on the triangle: max x1+x2+x3, each node <= 1
res = linprog(-np.ones(3), A_ub=triangle, b_ub=np.ones(3),
              bounds=(0, 1), method="highs")
print("matching LP on the triangle: x =", res.x.round(3),
      " value", round(-res.fun, 3), "(best integer value: 1)")
