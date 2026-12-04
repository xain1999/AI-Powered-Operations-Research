"""Chapter 22: the Chapter 5 plan shared in disguise. The key stays
local; the disguised data are what an outside service would see."""
from aior.data.kestrelwood import plant_data
from aior.models import plant_pyomo as pp
from aior.risk import share as sh
from aior.verify import plant_checks as pc

D = plant_data()
K = sh.make_key(b"replace with a secret kept outside the repository",
                D)
O = sh.obfuscate(D, K)
secret = sh.secrets_of(D, ["Kestrelwood", "bracket", "housing",
                           "flange", "coupling"])
raw, sent = sh.payload(D), sh.payload(O)
print(f"secrets checked: {len(secret.words)} words, "
      f"{len(secret.values)} values")
print(f"raw data:       {len(sh.leaks(raw, secret))} found: "
      + ", ".join(sh.leaks(raw, secret)[:8]))
print(f"disguised data: {len(sh.leaks(sent, secret))} found")
print("disguised margins:",
      ", ".join(f"{p} {v:.2f}" for p, v in sorted(O.c.items())))

S0, S1 = pp.solve(D), sh.restore(pp.solve(O), K)
cert = pc.dual_certificate(D, S1)        # on the REAL data
print(f"objective: real {S0.objective:,.2f}, from disguised "
      f"{S1.objective:,.2f}")
gap = abs(cert["primal_objective"] - cert["dual_objective"])
print(f"restored plan, checked on the real data: "
      f"{len(pc.feasibility(D, S1))} violations")
print(f"  dual infeasibility {cert['max_dual_infeasibility']:.1e}, "
      f"duality gap {gap:.1e}")
ratio = [D.c["H"] / D.c["B"], O.c[K.names["H"]] / O.c[K.names["B"]]]
print(f"not hidden: margin ratio H/B real {ratio[0]:.4f}, "
      f"disguised {ratio[1]:.4f}")
