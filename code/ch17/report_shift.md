# Recommendation: second machining shift in weeks 2 and 3

**Recommendation.** Run the second machining shift in weeks 2 and 3, if its cost of 1,200 USD a week is confirmed. Decision owner: the production manager.

**Expected effect.** Net contribution for the month changes by
+339.61 USD in the planning case. With demand uncertain (each
product-week independently, coefficient of variation 10%), the change
lies between +224 and +367 USD in 90% of 200 scenarios. It was
negative in 0% of them.

**What would change it.** The shift pays as long as it costs less
than 1,370 USD a week (planning case). In 90% of the demand
scenarios the break-even cost lies between 1,312 and 1,384 USD a
week.

**Assumptions.**
- The shift adds 40 machining hours in each week it runs.
- Its cost of 1,200 USD a week is an estimate that has not been confirmed.
- Demand varies around the forecast. Weeks and products vary independently.
- The plan is re-optimized each month for the demand that occurs.

**Machining hours used / available without overtime (with the
shift where it runs), by week.**
| | used / available |
|---|---|
| week 1 | 160 / 160 h |
| week 2 | 200 / 200 h |
| week 3 | 160 / 160 h |
| week 4 | 160 / 160 h |

*Measure: contribution margin (sales minus variable, holding and
overtime costs), not profit. Plan verified by the independent
checker: yes. Data ecf768b1ca1f, model 4.1 with shift option, HiGHS 1.16.0,
Pyomo 6.11.0, 200 scenarios with seed 2026.*
