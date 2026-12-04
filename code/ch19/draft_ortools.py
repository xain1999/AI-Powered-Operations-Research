"""Faulty Draft 19.1 [AI exhibit - constructed]: the assistant's
time callback returns driving time only, without the service time at
the stop the vehicle leaves; and its report compares a result in
exact distances with a reference in truncated distances."""
from aior.models import vrp
from aior.verify import route_checks as rc

I = vrp.read("data/benchmarks/RC208.vrp", rounding="exact")
# stopped after 1,000 solutions, not 30 s, so the exhibit reproduces
o = vrp.ortools_vrptw(I, seconds=120, solutions=1000,
                      travel=lambda i, j: I.dist(i, j))  # draft
L = rc.length(I, o["routes"])
bad = rc.check(I, o["routes"])
print(f"draft: {len(o['routes'])} routes, length {L:.2f}; "
      f"'{100 * (L - 776.1) / 776.1:+.2f}% against the best known "
      "776.1'")
print(f"checker: {len(bad)} time-window violations, e.g.")
for b in bad[:3]:
    print(f"  {b}")
