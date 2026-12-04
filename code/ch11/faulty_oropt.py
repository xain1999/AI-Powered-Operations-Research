"""Faulty Draft 11.1 -- an Or-opt step (move a chain of one to three
customers to the best other place in the tour), applied after 2-opt.
The draft returns the new tour and its length, updated by the gain."""
from aior.data.kestrelwood import delivery_cluster
from aior.models import tsp
from aior.verify.tour_checks import check


def or_opt_step(D, t, cur):
    """[AI exhibit - constructed] Best Or-opt move, or None."""
    best = None
    for k in (1, 2, 3):                        # chain length
        for i in range(1, len(t) - k):
            seg = t[i:i + k]
            p, q = t[i - 1], t[(i + k) % len(t)]
            rest = t[:i] + t[i + k + 1:]       # tour without seg
            cut = D[p, seg[0]] + D[seg[-1], q] - D[p, q]
            for j in range(1, len(rest)):
                a, b = rest[j - 1], rest[j]
                gain = cut - (D[a, seg[0]] + D[seg[-1], b] - D[a, b])
                if gain > 1e-9 and (best is None or gain > best[0]):
                    best = (gain, rest[:j] + seg + rest[j:])
    if best is None:
        return None
    return best[1], cur - best[0]


C = delivery_cluster(n=60)
N, opt = len(C.D), tsp.exact(C.D)[0]
t = tsp.two_opt(C.D, tsp.nearest_neighbor(C.D))
cur = tsp.length(C.D, t)
print(f"after 2-opt: {cur:.2f} km ({100 * (cur / opt - 1):.2f}% "
      f"above the optimum {opt:.2f})")
steps = 0
while (step := or_opt_step(C.D, t, cur)) is not None:
    t, cur = step
    steps += 1
    if steps == 1:
        print(f"step 1: reported {cur:.2f} km, recomputed "
              f"{tsp.length(C.D, t):.2f} km, {len(t)} stops; "
              f"checker: {check(t, N)}")
print(f"after {steps} steps: reported {cur:.2f} km "
      f"({100 * (cur / opt - 1):.2f}%), {len(t)} of {N} stops")
