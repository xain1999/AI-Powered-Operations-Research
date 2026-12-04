PY ?= python3

.PHONY: all outputs pdf clean check companion print

all: outputs pdf

# Regenerate every captured program output from its script
outputs:
	cd code/ch01 && $(PY) listing_1_1.py > listing_1_1.out
	cd code/ch02 && $(PY) temperature.py > temperature.out
	cd code/ch02 && $(PY) api_failures.py > api_failures.out 2>&1
	cd code && $(PY) -m pytest -q -p no:cacheprovider tests/test_llm.py \
	  | tail -1 > tests/test_llm.out
	cd code && PYTHONPATH=.:ch03 $(PY) ch03/refine_demo.py \
	  > ch03/refine_demo.out
	cd code && $(PY) -m pytest -q -p no:cacheprovider tests/test_spec.py \
	  | tail -1 > tests/test_spec.out
	cd code && PYTHONPATH=.:ch04 $(PY) ch04/check_plan.py > ch04/check_plan.out
	cd code && PYTHONPATH=.:ch04 $(PY) ch04/precheck.py > ch04/precheck.out
	cd code && $(PY) ch04/tiny_instance.py > ch04/tiny_instance.out
	cd code && PYTHONPATH=.:ch04 $(PY) ch04/make_tables.py
	cd code && $(PY) ch05/solve_plant.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" > ch05/solve_plant.out
	cd code && $(PY) ch05/faulty_balance.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" \
	  > ch05/faulty_balance.out
	cd code && $(PY) -m pytest -q -p no:cacheprovider tests/test_ch05.py \
	  | tail -1 > tests/test_ch05.out
	cd code && for s in solve_cfl strength bigm; do $(PY) ch06/$$s.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" > ch06/$$s.out; done
	cd code && $(PY) -m pytest -q -p no:cacheprovider tests/test_ch06.py \
	  | tail -1 > tests/test_ch06.out
	cd code && for s in lotsize sourcing pareto; do $(PY) ch07/$$s.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" > ch07/$$s.out; done
	cd code && $(PY) -m pytest -q -p no:cacheprovider tests/test_ch07.py \
	  | tail -1 > tests/test_ch07.out
	cd code && $(PY) ch08/check_refactor.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" \
	  > ch08/check_refactor.out
	cd code && $(PY) ch08/tolerance.py > ch08/tolerance.out
	cd code && PYTHONPATH=. $(PY) ch08/mutants.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" > ch08/mutants.out
	cd code && $(PY) ch08/version_drift.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" \
	  > ch08/version_drift.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch08.py | tail -1 > tests/test_ch08.out
	cd code && $(PY) ch08/silent_failure.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" \
	  > ch08/silent_failure.out
	cd code && $(PY) ch08/compare_runs.py > ch08/compare_runs.out
	cd code && $(PY) ch08/lock.py > ch08/lock.out
	cd code && $(PY) ch08/licenses.py > ch08/licenses.out
	cd code && $(PY) ch08/check_imports.py ch08/exhibit_generated.py \
	  > ch08/check_imports.out
	cd code && { $(PY) -m ruff check --select S --output-format concise \
	  --no-cache ch08/exhibit_generated.py || true; } \
	  | sed -E 's/^[^:]+:([0-9]+):[0-9]+: (S[0-9]+) (.*)$$/line \1: \2 \3/' \
	  | fold -s -w 68 | sed -E '/^line|^Found/!s/^/    /' \
	  > ch08/security_scan.out
	cd code && { echo '$$ ruff check aior'; $(PY) -m ruff check aior; \
	  echo; echo '$$ mypy aior'; $(PY) -m mypy aior; } > ch08/lint_after.out
	cd code && $(PY) ch09/cumulative.py > ch09/cumulative.out
	cd code && $(PY) ch09/faulty_cp.py > ch09/faulty_cp.out
	cd code && $(PY) ch09/gantt.py > ch09/gantt.out
	cd code && $(PY) ch09/compare.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" > ch09/compare.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch09.py | tail -1 > tests/test_ch09.out
	cd code && $(PY) ch10/unimodular.py > ch10/unimodular.out
	cd code && $(PY) ch10/compare.py > ch10/compare.out
	cd code && $(PY) ch10/float_weights.py > ch10/float_weights.out
	cd code && $(PY) ch10/maxflow.py > ch10/maxflow.out
	cd code && $(PY) ch10/design.py > ch10/design.out
	cd code && $(PY) ch10/faulty_signs.py > ch10/faulty_signs.out
	cd code && $(PY) ch10/certificate.py > ch10/certificate.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch10.py | tail -1 > tests/test_ch10.out
	cd code && $(PY) ch11/benchmark.py 2>&1 \
	  | grep -v -E "^(Running HiGHS|Includes|Copyright)" > ch11/benchmark.out
	cd code && $(PY) ch11/tune_with_ai.py > ch11/tune_with_ai.out
	cd code && $(PY) ch11/faulty_oropt.py > ch11/faulty_oropt.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch11.py | tail -1 > tests/test_ch11.out
	cd code && $(PY) ch12/policies.py > ch12/policies.out
	cd code && $(PY) ch12/saa_bias.py > ch12/saa_bias.out
	cd code && $(PY) ch12/ai_scenarios.py > ch12/ai_scenarios.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch12.py | tail -1 > tests/test_ch12.out
	cd code && $(PY) ch13/forecast_to_plan.py > ch13/forecast_to_plan.out
	cd code && $(PY) ch13/embed_network.py > ch13/embed_network.out
	cd code && $(PY) ch13/faulty_relu.py > ch13/faulty_relu.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch13.py | tail -1 > tests/test_ch13.out
	cd code && $(PY) ch14/clinic.py > ch14/clinic.out
	cd code && $(PY) ch14/faulty_fix.py > ch14/faulty_fix.out
	cd code && $(PY) ch14/tolerances.py > ch14/tolerances.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch14.py | tail -1 > tests/test_ch14.out
	cd code && $(PY) ch15/ranging.py > ch15/ranging.out
	cd code && $(PY) ch15/parametric.py > ch15/parametric.out
	cd code && $(PY) ch15/shift.py > ch15/shift.out
	cd code && $(PY) ch15/faulty_shift.py > ch15/faulty_shift.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch15.py | tail -1 > tests/test_ch15.out
	cd code && $(PY) ch16/compile_spec.py > ch16/compile_spec.out
	cd code && $(PY) ch16/agent_runs.py
	cd code && $(PY) ch16/sandbox_demo.py > ch16/sandbox_demo.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch16.py | tail -1 > tests/test_ch16.out
	cd code && $(PY) ch17/queries.py > ch17/queries.out
	cd code && $(PY) ch17/report.py > ch17/report.out
	cd code && $(PY) ch17/app_check.py 2>/dev/null > ch17/app_check.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch17.py | tail -1 > tests/test_ch17.out
	cd code && $(PY) ch18/data_table.py > ch18/data_table.out
	cd code && $(PY) ch18/workflow.py > ch18/workflow.out
	cd code && $(PY) ch18/scenarios.py > ch18/plan.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch18.py | tail -1 > tests/test_ch18.out
	cd code && $(PY) ch19/exact_cvrp.py > ch19/exact_cvrp.out
	cd code && $(PY) ch19/benchmark.py > ch19/benchmark.out
	cd code && $(PY) ch19/draft_ortools.py > ch19/draft_ortools.out
	cd code && $(PY) ch19/case.py > ch19/case.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch19.py | tail -1 > tests/test_ch19.out
	cd code && $(PY) ch20/cover.py > ch20/cover.out
	cd code && $(PY) ch20/plan.py > ch20/plan.out
	cd code && $(PY) ch20/roster_run.py > ch20/roster.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch20.py | tail -1 > tests/test_ch20.out
	cd code && $(PY) ch21/intake_run.py > ch21/intake.out
	cd code && $(PY) ch21/workflow.py > ch21/workflow.out
	cd code && $(PY) ch21/plan.py > ch21/plan.out
	cd code && $(PY) ch21/app_check.py 2>/dev/null > ch21/app_check.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch21.py | tail -1 > tests/test_ch21.out
	cd code && $(PY) ch22/catalog.py > ch22/catalog.out
	cd code && $(PY) ch22/share_demo.py > ch22/share_demo.out
	cd code && $(PY) ch22/fairness.py > ch22/fairness.out
	cd code && $(PY) ch22/release_demo.py > ch22/release_demo.out
	cd code && $(PY) ch22/provenance_run.py > ch22/provenance.out
	cd code && $(PY) ch22/register_run.py > ch22/register.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch22.py | tail -1 > tests/test_ch22.out
	cd code && $(PY) ch23/first_order.py > ch23/first_order.out
	cd code && $(PY) ch23/map_check.py > ch23/map_check.out
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider \
	  tests/test_ch23.py | tail -1 > tests/test_ch23.out
	-cd code && $(PY) appendix/build.py > appendix/build.out
	$(MAKE) -s check 2>&1 | grep -E "passed|failed|Success|All checks" \
	  > code/ch08/check.out

# The same three gates as the CI workflow (Listing 8.11)
check:
	cd code && $(PY) -m ruff check aior
	cd code && $(PY) -m mypy aior
	cd code && HYPOTHESIS_PROFILE=ci $(PY) -m pytest -q -p no:cacheprovider

pdf:
	latexmk -pdf -interaction=nonstopmode main.tex

clean:
	latexmk -C
	rm -f build.log

# The public companion repository: the code, its build file, the
# bibliography the tests read, the licence and the errata. The book's
# text is not included.
companion:
	rm -rf dist/aior-book && mkdir -p dist/aior-book
	cp -r code Makefile LICENSE ERRATA.md references.bib dist/aior-book/
	cp tools/companion/README.md dist/aior-book/README.md
	find dist/aior-book \( -name '*.egg-info' -o -name '__pycache__' \
	  -o -name '.hypothesis' -o -name '.mypy_cache' -o -name '.ruff_cache' \
	  -o -name '.venv' -o -name '.pytest_cache' \) -prune -exec rm -rf {} +

# The paperback interior for KDP (no bookmarks, links or metadata);
# built in its own folder so that its auxiliary files do not mix with
# those of the electronic version.
print:
	mkdir -p print/chapters print/appendices print/frontmatter
	latexmk -pdf -interaction=nonstopmode -outdir=print main-print.tex
