"""Walk-forward forecasts of the two targets of :mod:`overlays.features`, estimated across coins.

One gradient-boosted tree model per target, with small fixed settings chosen before
any run (no tuning). It is refitted every quarter on everything known at the start
of the quarter, and forecasts the quarter. A row enters training only once its
target has been fully observed: four hours after its stamp for the loss risk, seven
days after for the trend. Leave-one-coin-out runs the same walk-forward with one
coin left out of training, and forecasts that coin.

Forecasts are made in standardised units and turned back into the coin's own log
units with the trailing statistics known at the stamp.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from .features import FEATURES, NAIVE, STEP, TREND_DAYS

FEATURE_COLUMNS = list(FEATURES)
HORIZON = {"loss": pd.Timedelta(STEP), "trend": pd.Timedelta(days=TREND_DAYS)}
SETTINGS = dict(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=500,
                l2_regularization=1.0, early_stopping=False, random_state=0)
CALIBRATION = pd.DateOffset(months=6)        # the last months of each training set, used to measure forecast error
TOLERANCE = 0.001                            # share of four-hour periods in which the worst minute may exceed 1/m


def quarters(start: str = "2022-01-01", end: str = "2026-06-01") -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """The test blocks of the walk-forward: calendar quarters from ``start`` to ``end``."""
    edges = pd.date_range(start, end, freq="QS", tz="UTC")
    if edges[-1] < pd.Timestamp(end, tz="UTC"):
        edges = edges.append(pd.DatetimeIndex([pd.Timestamp(end, tz="UTC")]))
    return list(zip(edges[:-1], edges[1:]))


def model() -> HistGradientBoostingRegressor:
    return HistGradientBoostingRegressor(**SETTINGS)


def _times(panel: pd.DataFrame) -> pd.DatetimeIndex:
    return panel.index.get_level_values("time")


def _coins(panel: pd.DataFrame) -> pd.Index:
    return panel.index.get_level_values("coin")


def _fit(panel, target, mask):
    rows = panel[mask & panel[target].notna()]
    return model().fit(rows[FEATURE_COLUMNS].to_numpy(), rows[target].to_numpy())


def to_raw(panel: pd.DataFrame, target: str, z: np.ndarray) -> np.ndarray:
    """A standardised forecast in the coin's own log units."""
    return panel[f"{target}_mean"].to_numpy() + panel[f"{target}_std"].to_numpy() * z


def walk_forward(panel: pd.DataFrame, target: str, train_coins=None, test_coins=None, start: str = "2022-01-01",
                 end: str = "2026-06-01", calibrate: bool = False, importance: bool = False, seed: int = 0) -> dict:
    """Quarterly walk-forward forecasts of ``target`` for ``test_coins`` from a model fitted on ``train_coins``.

    Returns ``forecast``: a frame with the forecast, the naive forecast (latest
    realised value), the coin's trailing-year average and the realised value, in log
    units, one row per test stamp;
    with ``calibrate``, ``margin``: per quarter, the amount by which the realised value
    exceeded the forecast in a share ``TOLERANCE`` of the last six months of the
    training set, forecast by a model fitted on the data before them; with ``importance``, the rise in out-of-sample error
    when each feature is shuffled, averaged over quarters.
    """
    t, c = _times(panel), _coins(panel)
    train_ok = np.ones(len(panel), bool) if train_coins is None else c.isin(train_coins)
    test_ok = np.ones(len(panel), bool) if test_coins is None else c.isin(test_coins)
    h = HORIZON[target]
    rng = np.random.default_rng(seed)
    parts, margins, imps = [], {}, []
    for q0, q1 in quarters(start, end):
        fitted = _fit(panel, target, train_ok & (t + h <= q0))
        test = panel[test_ok & (t >= q0) & (t < q1)]
        if test.empty:
            continue
        z = fitted.predict(test[FEATURE_COLUMNS].to_numpy())
        parts.append(pd.DataFrame({"forecast": to_raw(test, target, z), "naive": test[f"{target}_naive_raw"].to_numpy(),
                                   "average": test[f"{target}_mean"].to_numpy(), "realised": test[f"{target}_raw"].to_numpy(), "quarter": q0}, index=test.index))
        if calibrate:
            cut = q0 - CALIBRATION
            inner = _fit(panel, target, train_ok & (t + h <= cut))
            held = panel[test_ok & (t >= cut) & (t + h <= q0) & panel[target].notna()]
            err = held[f"{target}_raw"].to_numpy() - to_raw(held, target, inner.predict(held[FEATURE_COLUMNS].to_numpy()))
            margins[q0] = float(np.quantile(err, 1 - TOLERANCE))
        if importance:
            ok = test[target].notna().to_numpy()
            X, y = test[FEATURE_COLUMNS].to_numpy()[ok], test[target].to_numpy()[ok]
            base = np.sqrt(np.mean((fitted.predict(X) - y) ** 2))
            row = {}
            for j, name in enumerate(FEATURE_COLUMNS):
                Xp = X.copy()
                Xp[:, j] = rng.permutation(Xp[:, j])
                row[name] = 100 * (np.sqrt(np.mean((fitted.predict(Xp) - y) ** 2)) / base - 1)
            imps.append(pd.Series(row, name=q0) * ok.sum())
            imps[-1].attrs["n"] = ok.sum()
    out = {"forecast": pd.concat(parts).sort_index()}
    if calibrate:
        out["margin"] = pd.Series(margins)
    if importance:
        total = sum(s.attrs["n"] for s in imps)
        out["importance"] = (sum(imps) / total).sort_values(ascending=False)
    return out


def errors(forecast: pd.DataFrame) -> pd.Series:
    """Root mean squared error, in log units, of the model and of the two benchmarks, on rows with a realised value.

    ``Error cut`` compares the model with the better of the two benchmarks.
    """
    f = forecast.dropna(subset=["realised", "forecast", "naive", "average"])
    rmse = {col: float(np.sqrt(np.mean((f[col] - f["realised"]) ** 2))) for col in ("forecast", "naive", "average")}
    best = min(rmse["naive"], rmse["average"])
    return pd.Series({"Model": rmse["forecast"], "Latest value": rmse["naive"], "Trailing average": rmse["average"],
                      "Error cut (%)": 100 * (1 - rmse["forecast"] / best), "Forecasts": len(f)})


def band_limit(band_scale: float) -> float:
    """The largest multiplier the no-trade band of post 2 allows: ``1 + band_scale^(-3/2)``.

    The band's half-width is ``c ((m - 1) x)^(2/3)``. An overlay holding nothing buys
    only when the target clears the band, ``x > c^3 (m - 1)^2``. Above this multiplier
    that needs ``x > 1``: an overlay that has sold out never buys back, even at a new high.
    """
    return 1.0 + band_scale ** -1.5


def multiplier(forecast_loss: pd.Series, margin: pd.Series, quarter: pd.Series, cap: float) -> pd.Series:
    """The multiplier from the loss forecast: one over the worst minute the forecast allows.

    The forecast is of the log of the worst one-minute fall over the next four hours.
    Adding the margin by which past forecasts were exceeded in a share ``TOLERANCE`` of
    periods gives the fall the floor must survive; ``cap`` is :func:`band_limit`.
    """
    upper = np.exp(forecast_loss + quarter.map(margin).to_numpy())
    return np.minimum(1.0 / upper, cap).rename("multiplier")


def window(forecast_trend: pd.Series, half_life_window: pd.Series, floor: float = 60.0, cap: float = 43200.0) -> pd.Series:
    """The window of the floor, in minutes: the window of post 4 times the forecast variance ratio, within ``[1 hour, 30 days]``."""
    return (half_life_window * np.exp(forecast_trend)).clip(floor, cap).rename("window (minutes)")


__all__ = ["FEATURE_COLUMNS", "NAIVE", "quarters", "walk_forward", "errors", "band_limit", "multiplier", "window", "to_raw"]
