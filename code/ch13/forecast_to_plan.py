"""Sections 13.2 and 13.5 -- four demand models trained on four years
of weekly history and judged on the next 20 years twice: by forecast
error, and by the profit of the production plans built from them.
Writes tab_forecasts.tex."""
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LinearRegression

from aior.data.kestrelwood import demand_history
from aior.models import forecast_plan as fp

H = demand_history(years=24)
train, test = H[H.t < 208], H[H.t >= 208]
Xtr, ytr, Xte = fp.features(train), train.demand, fp.features(test)
alpha = float(fp.CRITICAL[0])

models = {
    "seasonal naive": None,
    "linear regression": LinearRegression(),
    "boosting, squared loss": GradientBoostingRegressor(
        random_state=0),
    f"boosting, quantile {alpha:.2f}": GradientBoostingRegressor(
        loss="quantile", alpha=alpha, random_state=0),
}
weeks = sorted(test.t.unique())
actual = np.array([test[test.t == t].set_index("product")
                   .loc[fp.PRODUCTS, "demand"] for t in weeks])
perfect = np.mean([fp.profit(fp.plan(d), d) for d in actual])

rows, weekly = [], {}
for name, model in models.items():
    if model is None:                            # same week last year
        by = H.set_index(["product", "t"]).demand
        pred = by.loc[list(zip(test["product"], test.t - 52,
                               strict=True))].to_numpy()
    else:
        pred = model.fit(Xtr, ytr).predict(Xte)
    test = test.assign(pred=pred)
    err = pred - test.demand.to_numpy()
    F = np.array([test[test.t == t].set_index("product")
                  .loc[fp.PRODUCTS, "pred"] for t in weeks])
    weekly[name] = np.array([fp.profit(fp.plan(f), d)
                             for f, d in zip(F, actual, strict=True)])
    gain = weekly[name].mean()
    rmse, mae, bias = np.sqrt(np.mean(err ** 2)), np.mean(
        np.abs(err)), np.mean(err)
    print(f"{name:23} RMSE {rmse:5.2f} MAE {mae:5.2f} bias {bias:+5.2f}"
          f"  profit/wk {gain:7.0f}  regret {perfect - gain:4.0f}")
    rows.append(f"{name} & {rmse:.2f} & {mae:.2f} & {bias:+.2f} & "
                f"{gain:,.0f} & {perfect - gain:,.0f}\\\\\n")
print(f"perfect information: profit/week {perfect:7.0f}")
base = weekly["linear regression"]
for name in models:
    if name == "linear regression":
        continue
    d = weekly[name] - base
    half = 1.96 * d.std(ddof=1) / np.sqrt(len(d))
    print(f"{name:23} minus linear: {d.mean():+5.0f} +/- {half:3.0f}"
          f" USD/week over 20 years", end="")
    if "quantile" in name:
        h1 = 1.96 * d[:52].std(ddof=1) / np.sqrt(52)
        print(f"; first year alone {d[:52].mean():+.0f} +/- {h1:.0f}")
    else:
        print()
(Path(__file__).parent / "tab_forecasts.tex").write_text("".join(rows))
