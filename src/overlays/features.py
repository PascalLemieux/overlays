"""Regime features and forecast targets for running an overlay, every four hours, coin by coin.

At each stamp ``t`` (00:00, 04:00, ... UTC) every feature is computed from data up to
``t`` only, and each is standardised against the coin's own trailing year, so one
model can be estimated across coins. The two targets look forward from ``t``:

* **loss risk**: the worst one-minute fall over the next four hours, the move that
  decides whether the floor holds (it sets the multiplier);
* **trend**: the variance ratio of the next seven days, six-hour moves against
  fifteen-minute moves (above one, moves persist; below one, they reverse). It sets
  the window.

Both are modelled in logs, standardised with the coin's trailing statistics of the
same quantity measured backwards, so a forecast is turned back into the coin's own
units with information available at ``t``.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from . import clocks, data

STEP = "4h"
STEPS_PER_DAY = 6
TREND_DAYS = 7
Q = 24                     # six hours in fifteen-minute returns, as in post 4
STANDARDISE_DAYS = 365
MIN_DAYS = 30
CACHE = Path(__file__).resolve().parents[2] / "data" / "features"

FEATURES = {
    "rv_4h": "Volatility, last 4 hours",
    "rv_1d": "Volatility, last day",
    "rv_7d": "Volatility, last week",
    "worst_4h": "Worst minute, last 4 hours",
    "half_life": "Volatility half-life",
    "vr_30d": "Variance ratio, 30 days",
    "vr_7d": "Variance ratio, last week",
    "under_water": "Time under water",
    "dd_length": "Drawdown length",
    "jump_share": "Jump share of variance",
    "slide_share": "Largest minute's share",
    "funding": "Funding rate",
    "funding_change": "Funding, change over a week",
    "volume": "Dollar volume, last day",
    "trades": "Trade count, last 4 hours",
    "hour": "Time of day",
}
TARGETS = {"loss": "Worst minute, next 4 hours", "trend": "Variance ratio, next week"}
NAIVE = {"loss": "worst_4h", "trend": "vr_7d"}          # the latest realised value of each target


def _window_sum(x: pd.Series, stamps: pd.DatetimeIndex, length: str) -> pd.Series:
    """Sum of ``x`` (stamped at bar close) over ``(t - length, t]`` for each stamp ``t``."""
    c = x.fillna(0).cumsum()
    end = c.reindex(stamps, method="ffill")
    start = c.reindex(stamps - pd.Timedelta(length), method="ffill").fillna(0).to_numpy()
    return pd.Series(end.to_numpy() - start, index=stamps)


def _variance_ratio(logp15: pd.Series, stamps: pd.DatetimeIndex, days: int, forward: bool) -> pd.Series:
    """Variance ratio of ``Q``-period to one-period fifteen-minute returns over ``days``.

    Backward: returns ending in ``(t - days, t]``; forward: in ``(t, t + days]``. The
    ``Q``-period returns are those that start inside the window, so no move before
    ``t`` enters a forward value.
    """
    r1 = logp15.diff()
    rq = logp15.diff(Q)
    shift = pd.Timedelta(days=days)
    a, b = (stamps, stamps + shift) if forward else (stamps - shift, stamps)
    lag = pd.Timedelta(minutes=15 * Q)

    def between(x, lo, hi):
        c = x.fillna(0).cumsum()
        return c.reindex(hi, method="ffill").to_numpy() - c.reindex(lo, method="ffill").fillna(0).to_numpy()

    with np.errstate(invalid="ignore", divide="ignore"):
        v1 = between(r1 ** 2, a, b) / between(r1.notna().astype(float), a, b)
        vq = between(rq ** 2, a + lag, b) / between(rq.notna().astype(float), a + lag, b)
        vr = vq / (Q * v1)
    out = pd.Series(vr, index=stamps)
    if forward:
        out[stamps + shift > logp15.index[-1]] = np.nan
    return out


def raw_features(symbol: str, bars: pd.DataFrame, funding: pd.DataFrame) -> pd.DataFrame:
    """Every feature and target of one coin at each four-hour stamp, before standardisation."""
    close = data.minute_close(bars)
    shifted = bars.copy()
    shifted.index = shifted.index + pd.Timedelta(minutes=1)                  # stamped at the close, like ``close``
    first = close.index[0].ceil("D") + pd.Timedelta(days=1)
    stamps = pd.date_range(first, close.index[-1].floor(STEP), freq=STEP)

    r1 = np.log(close).diff()
    loss = (-r1).clip(lower=0)
    o, h, l, c = (np.log(shifted[k]) for k in ("open", "high", "low", "close"))
    rs = (h - c) * (h - o) + (l - c) * (l - o)

    f = pd.DataFrame(index=stamps)
    for name, length in (("rv_4h", "4h"), ("rv_1d", "1D"), ("rv_7d", "7D")):
        f[name] = np.log(_window_sum(rs, stamps, length).clip(lower=1e-12))
    worst = loss.resample(STEP, label="right", closed="right").max()
    f["worst_4h"] = np.log(worst.reindex(stamps).clip(lower=1e-5))
    f["loss"] = f["worst_4h"].shift(-1)                                        # the next four hours
    if stamps[-1] + pd.Timedelta(STEP) > close.index[-1]:
        f.iloc[-1, f.columns.get_loc("loss")] = np.nan

    # the slow clocks of post 4, computed once a day from the days before
    day = stamps.floor("D")
    hl = clocks.volatility_half_life(bars)
    f["half_life"] = np.log(hl.reindex(day).to_numpy())
    f["vr_30d"] = np.log(clocks.variance_ratio(close).reindex(day).to_numpy())
    dd = clocks.drawdown_durations(close)
    f["under_water"] = np.log1p(dd["under_water"].reindex(day).to_numpy())
    f["dd_length"] = np.log(dd["median_completed"].reindex(day).to_numpy())

    logp15 = np.log(close.resample("15min", label="right", closed="right").last().dropna())
    f["vr_7d"] = np.log(_variance_ratio(logp15, stamps, TREND_DAYS, forward=False))
    f["trend"] = np.log(_variance_ratio(logp15, stamps, TREND_DAYS, forward=True))

    # jumps or slides: bipower against realised variance of 5-minute returns over the last day
    r5 = np.log(close.resample("5min", label="right", closed="right").last()).diff()
    rv5 = _window_sum(r5 ** 2, stamps, "1D")
    bv5 = (np.pi / 2) * _window_sum(r5.abs() * r5.abs().shift(1), stamps, "1D")
    f["jump_share"] = (1 - bv5 / rv5).clip(lower=0, upper=1)
    # the share of the day's largest 15-minute move carried by its largest minute
    r15 = logp15.diff()
    big_minute = r1.abs().resample("15min", label="right", closed="right").max().reindex(r15.index)
    pos = r15.index.searchsorted(stamps, side="right") - 1
    ok = pos >= 96
    absr = r15.abs().fillna(0).to_numpy()
    win = sliding_window_view(absr, 96)                                        # row j covers bars j .. j + 95
    share = np.full(len(stamps), np.nan)
    rows = pos[ok] - 95
    k = rows + np.argmax(win[rows], axis=1)
    share[ok] = np.minimum(big_minute.to_numpy()[k] / np.maximum(absr[k], 1e-12), 1.0)
    f["slide_share"] = share

    # carry and activity
    fund = pd.Series(funding["rate"].to_numpy(), index=funding.index)
    f["funding"] = 365 * _window_sum(fund, stamps, "1D")
    f["funding_change"] = f["funding"] - f["funding"].shift(TREND_DAYS * STEPS_PER_DAY)
    f["volume"] = np.log(_window_sum(shifted["quote_volume"], stamps, "1D").clip(lower=1.0))
    f["trades"] = np.log(_window_sum(shifted["n_trades"], stamps, "4h").clip(lower=1.0))
    f["hour"] = stamps.hour
    f.index.name = "time"
    return f.replace([np.inf, -np.inf], np.nan)


def standardise(raw: pd.DataFrame) -> pd.DataFrame:
    """Each feature against the coin's own trailing year; each target against the trailing statistics of its naive value.

    Adds ``<target>_mean`` and ``<target>_std``, the trailing statistics known at ``t``
    that turn a standardised forecast back into the coin's own units.
    """
    window, min_periods = STANDARDISE_DAYS * STEPS_PER_DAY, MIN_DAYS * STEPS_PER_DAY
    out = pd.DataFrame(index=raw.index)
    for name in FEATURES:
        if name == "hour":
            out[name] = raw[name]
            continue
        x = raw[name]
        roll = x.rolling(window, min_periods=min_periods)
        out[name] = (x - roll.mean()) / roll.std()
    for target, naive in NAIVE.items():
        roll = raw[naive].rolling(window, min_periods=min_periods)
        mean, std = roll.mean(), roll.std()
        out[target] = (raw[target] - mean) / std
        out[f"{target}_mean"], out[f"{target}_std"] = mean, std
        out[f"{target}_raw"] = raw[target]
        out[f"{target}_naive_raw"] = raw[naive]
    return out


def load(symbol: str, refresh: bool = False, verbose: bool = False) -> pd.DataFrame:
    """The standardised features and targets of one coin, computed once and cached under ``data/features``."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{symbol}.parquet"
    if path.exists() and not refresh:
        return pd.read_parquet(path)
    bars = data.load_perp(symbol, verbose=verbose)
    raw = raw_features(symbol, bars, data.load_funding(symbol))
    out = standardise(raw)
    out.to_parquet(path)
    return out


def panel(symbols: list[str], refresh: bool = False) -> pd.DataFrame:
    """Features and targets of every coin, stacked, with a ``coin`` column."""
    frames = []
    for s in symbols:
        f = load(s, refresh=refresh)
        frames.append(f.assign(coin=s.replace("USDT", "")))
    return pd.concat(frames).reset_index().set_index(["time", "coin"]).sort_index()
