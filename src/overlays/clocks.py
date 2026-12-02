"""The two clocks of the overlay: how fast it must react, and how long it should remember.

* The **fast clock** is the worst loss between two trades. It bounds the multiplier:
  the floor holds as long as no move between trades exceeds ``1/m``.
* The **slow clock** is how long market regimes last: how long volatility stays high
  after a shock, how long drawdowns last, whether moves persist or reverse. It sets
  the memory of the floor.

Every estimate here that feeds a strategy uses trailing data only: the value stamped
on a day is computed from data before that day.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import data


# --------------------------------------------------------------------------
# The fast clock
# --------------------------------------------------------------------------

def worst_loss(close: pd.Series, minutes: int) -> float:
    """The worst fall of ``close`` from any minute to the minute ``minutes`` later, as a fraction."""
    logp = np.log(close.to_numpy())
    return float(-np.expm1(np.min(logp[minutes:] - logp[:-minutes])))


def worst_loss_seconds(trades: pd.DataFrame, seconds: list[int]) -> dict[int, float]:
    """The worst fall over each horizon in ``seconds``, from one day of trades on a 1-second grid."""
    price = data.trades_to_bars(trades, "1s")["close"]
    grid = price.reindex(pd.date_range(price.index[0], price.index[-1], freq="1s")).ffill()
    logp = np.log(grid.to_numpy())
    return {s: float(-np.expm1(np.min(logp[s:] - logp[:-s]))) for s in seconds}


def two_minute_bound(bars: pd.DataFrame) -> pd.Series:
    """For each pair of adjacent minutes, the largest fall that fits inside them: ``1 - low / high``.

    Any fall over a horizon of a minute or less starts and ends within two adjacent
    minutes, so it cannot exceed this bound. Days are searched in order of it.
    """
    high = np.maximum(bars["high"], bars["high"].shift(-1))
    low = np.minimum(bars["low"], bars["low"].shift(-1))
    return (1 - low / high).dropna()


def sub_minute_worst(symbol: str, bars: pd.DataFrame, seconds: list[int], max_days: int = 60,
                     verbose: bool = True) -> tuple[pd.DataFrame, float, int]:
    """The worst fall over each horizon below a minute, from tick data on the days that can hold it.

    Days are taken in decreasing order of their largest two-minute bound and searched
    with their trades. The search stops when the next day's bound is below the worst
    fall found at the shortest horizon, which makes every maximum exact, or after
    ``max_days``. Returns a table of the worst fall and its day for each horizon, the
    bound of the first day not searched (no unsearched day can hold a larger fall), and
    the number of days searched.
    """
    bound = two_minute_bound(bars)
    by_day = bound.groupby(bound.index.floor("D")).max().sort_values(ascending=False)
    worst, when = dict.fromkeys(seconds, 0.0), dict.fromkeys(seconds, None)
    searched, next_bound = 0, 0.0
    for day, b in by_day.items():
        if b < worst[min(seconds)] or searched >= max_days:
            next_bound = float(b)
            break
        trades = data.load_agg_trades_day(symbol, f"{day:%Y-%m-%d}")
        for s, v in worst_loss_seconds(trades, seconds).items():
            if v > worst[s]:
                worst[s], when[s] = v, day
        searched += 1
        if verbose and searched % 5 == 0:
            print(f"{searched} days of ticks searched, next bound {b:.2%}, worst 1s fall so far {worst[min(seconds)]:.2%}")
    best = pd.DataFrame({"worst": pd.Series(worst), "day": pd.Series(when)}).rename_axis("seconds")
    return best, next_bound, searched


def multiplier_from_fast_clock(close: pd.Series, m0: float = 10.0, burn_in_days: int = 30, cap: float | None = None) -> np.ndarray:
    """The multiplier at each bar: one over the worst one-minute loss seen before that bar.

    The overlay trades at the close of every minute, so the loss between two trades
    is a one-minute move. Until ``burn_in_days`` of history exist the multiplier is ``m0``.
    """
    r = np.log(close).diff()
    worst = (-np.expm1(r.clip(upper=0).fillna(0))).cummax().shift(1).fillna(0).to_numpy()
    m = np.where(worst > 0, 1 / np.maximum(worst, 1e-12), m0)
    start = close.index[0] + pd.Timedelta(days=burn_in_days)
    m[close.index < start] = m0
    return np.minimum(m, cap) if cap else m


# --------------------------------------------------------------------------
# The slow clock
# --------------------------------------------------------------------------

def rogers_satchell(bars: pd.DataFrame, every: str = "1h") -> pd.Series:
    """Rogers-Satchell variance over each period, summed from the open, high, low and close of its bars.

    Per bar: ``ln(H/C) ln(H/O) + ln(L/C) ln(L/O)``. Unlike the range of Parkinson or
    Garman-Klass, it stays unbiased when the price drifts. ``bars`` is indexed by bar
    open time; the result is stamped at the end of each period.
    """
    o, h, l, c = (np.log(bars[k]) for k in ("open", "high", "low", "close"))
    rs = (h - c) * (h - o) + (l - c) * (l - o)
    out = rs.resample(every, label="right", closed="left").sum(min_count=1)
    return out


def acf_half_life(x: np.ndarray, max_lag: int) -> float:
    """Smallest lag at which the autocorrelation of ``x`` falls to half its first-lag value.

    How long a shock to ``x`` stays visible, without assuming one exponential rate:
    log volatility has a fast and a slow component, and this reads the decay directly.
    Returns ``max_lag`` when it never falls that far.
    """
    x = x[np.isfinite(x)]
    x = x - x.mean()
    denom = np.dot(x, x)
    if denom <= 0:
        return np.nan
    first = None
    for k in range(1, max_lag + 1):
        rho = np.dot(x[k:], x[:-k]) / denom
        if first is None:
            first = rho
            if first <= 0:
                return 1.0
        elif rho <= first / 2:
            return float(k)
    return float(max_lag)


def volatility_half_life(bars: pd.DataFrame, days: int = 60, max_hours: int = 720) -> pd.Series:
    """Daily estimate of the half-life of volatility shocks, in hours, from the previous ``days``.

    Hourly Rogers-Satchell variance, in logs, with the average of each hour of the day
    over the same window removed (volatility has a daily rhythm that is not a shock).
    The value for a day uses only hours that ended before it began.
    """
    rv = np.log(rogers_satchell(bars, "1h").clip(lower=1e-12))
    days_index = pd.date_range(rv.index[0].ceil("D") + pd.Timedelta(days=days), rv.index[-1].floor("D"), freq="D")
    out = {}
    for d in days_index:
        win = rv[(rv.index > d - pd.Timedelta(days=days)) & (rv.index <= d)]
        x = win - win.groupby(win.index.hour).transform("mean")
        out[d] = acf_half_life(x.to_numpy(), max_hours)
    return pd.Series(out, name="volatility half-life (hours)")


def variance_ratio(close: pd.Series, base: str = "15min", q: int = 24, days: int = 30) -> pd.Series:
    """Daily Lo-MacKinlay variance ratio of ``q``-period returns to base returns, trailing ``days``.

    Above one, moves persist (trending); below one, they reverse. Built from 15-minute
    returns, since bid-ask bounce pulls it below one at 1-minute sampling. ``q = 24``
    compares six-hour moves with fifteen-minute ones. Overlapping ``q``-period returns.
    """
    logp = np.log(close.resample(base, label="right", closed="right").last().dropna())
    r1 = logp.diff()
    rq = logp.diff(q)
    v1 = (r1 ** 2).rolling(f"{days}D").mean()
    vq = (rq ** 2).rolling(f"{days}D").mean()
    vr = (vq / (q * v1)).resample("1D").last().shift(1)        # stamped on the day it is first known
    return vr.rename("variance ratio")


def drawdown_durations(close: pd.Series, days: int = 60, min_depth: float = 0.02) -> pd.DataFrame:
    """Daily drawdown clocks from hourly closes over the previous ``days``.

    ``under_water``: hours since the highest close of the window. ``median_completed``:
    median length, in hours, of the drawdowns of at least ``min_depth`` that started and
    recovered inside the window. Using completed drawdowns alone is biased short, so both
    are kept.
    """
    hourly = close.resample("1h", label="right", closed="right").last().dropna()
    out = {}
    start = hourly.index[0].ceil("D") + pd.Timedelta(days=days)
    for d in pd.date_range(start, hourly.index[-1].floor("D"), freq="D"):
        win = hourly[(hourly.index > d - pd.Timedelta(days=days)) & (hourly.index <= d)].to_numpy()
        peak_at = int(np.argmax(win))
        under = float(len(win) - 1 - peak_at)
        lengths, peak, i0, depth = [], win[0], 0, 0.0
        for i in range(1, len(win)):
            if win[i] >= peak:
                if depth >= min_depth and i - i0 > 1:
                    lengths.append(i - i0)
                peak, i0, depth = win[i], i, 0.0
            else:
                depth = max(depth, 1 - win[i] / peak)
        out[d] = (under, float(np.median(lengths)) if lengths else np.nan)
    return pd.DataFrame.from_dict(out, orient="index", columns=["under_water", "median_completed"])


def window_from_half_life(half_life_hours: pd.Series, index: pd.DatetimeIndex, smooth_days: int = 7,
                          floor_hours: float = 1.0, cap_hours: float = 720.0) -> pd.Series:
    """The window of the floor at each bar, in minutes: the volatility half-life, smoothed and capped.

    The daily estimate is averaged over ``smooth_days`` (exponentially) so the window moves
    gradually, held within ``[floor_hours, cap_hours]``, and carried to every minute of the day.
    """
    smooth = half_life_hours.ewm(halflife=smooth_days).mean().clip(floor_hours, cap_hours)
    return (smooth.reindex(index, method="ffill") * 60).rename("window (minutes)")


def decay_for_window(window_minutes, alpha: float = 0.90):
    """The half-life, in bars, of a decayed running maximum that forgets like a window.

    The decayed maximum falls by ``1 - alpha`` (a peak the floor no longer protects)
    in ``window`` bars when ``lambda = ln(1/alpha) / window``, so its half-life is
    ``window * ln 2 / ln(1/alpha)``: 6.6 windows at ``alpha = 0.9``.
    """
    return np.asarray(window_minutes, dtype=float) * np.log(2) / np.log(1 / alpha)
