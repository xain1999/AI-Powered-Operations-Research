# Casting orders, weeks 1-13: decision report

**Recommendation.** Order as in the cheapest plan below, which buys
all castings from S3 and costs 68,357 USD over the quarter, unless
management decides that the loss of one S3 delivery is not
acceptable. Do not rent the extra bay. Decision owner: the plant
manager. The plan rests on two forecast values corrected during data
cleaning and not yet confirmed by planning (K1 week 11, K2 week 9).
If either changes, solve again before ordering.

**Options** (cost over 13 weeks [USD], change against the cheapest
plan, units from S3, largest stock-out [units] if one S3 delivery
never arrives and nothing is done about it).

| Option | Cost | Change | From S3 | Stock-out |
|---|---|---|---|---|
| cheapest: S3 unrestricted | 68,357 | -- | 2,967 | 953 |
| S3 at most 60% of units | 70,617 | +2,259 | 1,780 | 792 |
| safe if one S3 delivery is lost | 74,253 | +5,896 | 0 | 0 |
| cheapest, 10 m3 more storage | 68,221 | -136 | 2,967 | 959 |

**What it costs not to depend on S3.** A plan that never runs out
even if one S3 delivery is lost costs 5,896 USD more (8.6%),
and buys nothing from S3. Capping S3 at 60% of units costs 2,259 USD
more but still leaves a stock-out of 792 units if the wrong
delivery is lost, against 953 units for the cheapest plan: a cap
on share is not protection.

**The extra bay.** 10 m3 more storage saves 136 USD over the
quarter, and renting it costs about 780 USD. It does not pay.

**How sure are the numbers.** If weekly demand differs from the
forecast by a coefficient of variation of 10% (each item and week
independently), the cheapest plan, followed unchanged, dips into
safety stock in 81% of 500 scenarios and runs out in 14%. It should
be solved again each week with the new forecast. Costs assume the
price lists hold for the quarter.

**Assumptions to confirm.** Planning should confirm two forecast
values corrected during data cleaning (K1 week 11, K2 week 9). Orders
are placed at the start of a week and arrive at the start of the week
one lead time later. No reaction to a lost delivery is modelled.

**Orders in the cheapest plan** (week placed, supplier, casting,
units).

| Week | Supplier | Casting | Units |
|---|---|---|---|
| 1 | S3 | K1 | 917 |
| 1 | S3 | K2 | 236 |
| 3 | S3 | K2 | 848 |
| 6 | S3 | K1 | 868 |
| 6 | S3 | K2 | 98 |

*Plan checked by the independent checker (prices from the price
lists, stock simulated week by week). Data bf3524062c26, HiGHS 1.16.0,
Pyomo 6.11.0, demand scenarios with seed 2026.*
