"""Listing 9.2 -- a cumulative resource. Five inspections share two
inspectors; the audit (task E) needs both at once. Minimize the
time by which all are done; then check the peak usage directly."""
from ortools.sat.python import cp_model

tasks = {"A": (30, 1), "B": (20, 1), "C": (25, 1), "D": (15, 1),
         "E": (20, 2)}                      # minutes, inspectors
H = sum(d for d, _ in tasks.values())       # valid upper bound
m = cp_model.CpModel()
start, iv = {}, {}
for t, (d, _) in tasks.items():
    start[t] = m.new_int_var(0, H - d, t)
    iv[t] = m.new_fixed_size_interval_var(start[t], d, f"i{t}")
m.add_cumulative(list(iv.values()),
                 [need for _, need in tasks.values()], 2)
done = m.new_int_var(0, H, "done")
for t, (d, _) in tasks.items():
    m.add(done >= start[t] + d)
m.minimize(done)
solver = cp_model.CpSolver()
solver.parameters.num_workers = 1
print(solver.status_name(solver.solve(m)), solver.objective_value)
s = {t: solver.value(v) for t, v in start.items()}
print("starts:", s)
peak = max(sum(need for u, (d, need) in tasks.items()
               if s[u] <= minute < s[u] + d) for minute in range(H))
print("peak inspectors in use:", peak, " (capacity 2)")
