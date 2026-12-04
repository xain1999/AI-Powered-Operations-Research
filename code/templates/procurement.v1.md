# Casting orders, weeks 1-13: decision report

**Recommendation.** Order as in the cheapest plan below, which buys
all castings from S3 and costs $base USD over the quarter, unless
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
$options

**What it costs not to depend on S3.** A plan that never runs out
even if one S3 delivery is lost costs $protect USD more ($protect_pct%),
and buys nothing from S3. Capping S3 at 60% of units costs $share USD
more but still leaves a stock-out of $short60 units if the wrong
delivery is lost, against $short units for the cheapest plan: a cap
on share is not protection.

**The extra bay.** 10 m3 more storage saves $gain USD over the
quarter, and renting it costs about $rent USD. It does not pay.

**How sure are the numbers.** If weekly demand differs from the
forecast by a coefficient of variation of $cv (each item and week
independently), the cheapest plan, followed unchanged, dips into
safety stock in $dip of $n scenarios and runs out in $out. It should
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
$orders

*Plan checked by the independent checker (prices from the price
lists, stock simulated week by week). Data $data, HiGHS $highs,
Pyomo $pyomo, demand scenarios with seed $seed.*
