"""The HiGHS tolerances that decide what 'feasible', 'integer' and
'optimal' mean, read from the installed version's defaults."""
import highspy

opt = highspy.HighsOptions()
for name in ("primal_feasibility_tolerance",
             "dual_feasibility_tolerance",
             "mip_feasibility_tolerance", "mip_rel_gap", "mip_abs_gap"):
    print(f"{name:30s} {getattr(opt, name):g}")
