"""Backtest engine for overlays on a perpetual future: the rolling CPPI and its benchmarks.

One loop, compiled with numba, runs every strategy of the series bar by bar:

* the **rolling CPPI**: floor at ``alpha`` times the highest value of the last
  ``window`` bars, or of an exponentially decayed running maximum;
* the **constant mix**: a fixed share of value in the perp, the rest in cash;
* **buy-and-hold**: the constant mix at 100% that never rebalances.

The position is a perp, so the account is collateral plus the perp's P&L. At the
close of bar ``i``:

1. the position held since the last close earns ``n * (S_i - S_{i-1})``, pays the
   funding due in between, and the cash earns ``cash_rate``;
2. the floor and the target exposure are computed from information up to that close;
3. if the exposure has left the no-trade band (fixed, or the Whalley-Wilmott band that
   moves with the target), it is traded back to the **edge** of
   the band (Leland), not to the target, paying fee and slippage on the notional traded.

Nothing in step 2 uses a price after bar ``i``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numba
import numpy as np
import pandas as pd

CPPI, CONSTANT = 0, 1


@dataclass(frozen=True)
class CostModel:
    """Trading costs as fractions of the notional traded.

    The base case is Binance's taker fee for a regular (VIP 0) account on USDT-margined
    futures, 5 basis points, plus 1 basis point of slippage: 6 basis points on every trade.
    Funding is not a parameter: it is the rate the exchange actually charged.
    """

    fee: float = 5e-4
    slippage: float = 1e-4

    @property
    def total(self) -> float:
        return self.fee + self.slippage


COSTS = CostModel()


@numba.njit(cache=True)
def _simulate(price, funding, cash_rate, kind, alpha, m, window, lam, cap, band, scale, const, fee, slip, v0):
    N = price.shape[0]
    value = np.empty(N)
    floor = np.empty(N)
    target = np.empty(N)
    exposure = np.empty(N)
    traded = np.zeros(N)
    fees = np.zeros(N)
    slips = np.zeros(N)
    paid = np.zeros(N)
    carry = np.zeros(N)
    peaks = np.empty(N)                 # the value each bar offers to the running maximum
    dq = np.empty(N, np.int64)          # indices of a decreasing run of values: the rolling maximum in O(1)
    head, tail = 0, 0
    n, V, M = 0.0, v0, v0
    for i in range(N):
        p = price[i]
        if i > 0:
            f = n * p * funding[i]                          # longs pay a positive rate
            c = V * cash_rate[i]
            V = V + n * (p - price[i - 1]) - f + c
            paid[i] = f
            carry[i] = c
        peaks[i] = V
        if kind == CPPI:
            if window > 0:
                while tail > head and peaks[dq[tail - 1]] <= V:
                    tail -= 1
                dq[tail] = i
                tail += 1
                while dq[head] < i - window:
                    head += 1
                M = peaks[dq[head]]
            else:
                M = max(V, M * np.exp(-lam[i]))
            F = alpha * M
            cushion = V - F
            tgt = min(m[i] * max(cushion, 0.0), cap * V) / V if V > 0 else 0.0
            h = band if scale <= 0 else scale * ((m[i] - 1.0) * tgt) ** (2.0 / 3.0)
            if cushion > 0:
                lo, hi = max(tgt - h, 0.0), min(tgt + h, cap)
            else:
                lo, hi = 0.0, 0.0                           # at or below the floor: nothing at risk
        else:
            F = 0.0
            tgt = const
            h = band if scale <= 0 else scale * abs(tgt * (1.0 - tgt)) ** (2.0 / 3.0)
            lo, hi = max(tgt - h, 0.0), min(tgt + h, max(cap, tgt))
        x = n * p / V if V > 0 else 0.0
        if i == 0:
            new = tgt                                       # the position is set up at the target
        elif x < lo:
            new = lo
        elif x > hi:
            new = hi
        else:
            new = x
        if abs(new - x) > 1e-9 and V > 0:
            k = fee + slip                                  # size the trade so the exposure after costs is ``new``
            held = n * p
            if new > x:
                goal = new * (V + k * held) / (1.0 + new * k)
            else:
                goal = new * (V - k * held) / (1.0 - new * k)
            dn = goal / p - n
            notional = abs(dn) * p
            traded[i] = notional
            fees[i] = fee * notional
            slips[i] = slip * notional
            V -= fees[i] + slips[i]
            n += dn
        value[i] = V
        floor[i] = F
        target[i] = tgt
        exposure[i] = n * p / V if V > 0 else 0.0
    return value, floor, target, exposure, traded, fees, slips, paid, carry


def ww_scale(risk_aversion: float, costs: CostModel = COSTS) -> float:
    """The constant ``(3k / 2a)^(1/3)`` of the Whalley-Wilmott band, for cost rate ``k`` and relative risk aversion ``a``.

    Whalley and Wilmott (1997) show that, for small proportional costs ``k`` and an investor
    with absolute risk aversion ``g``, the optimal hedge stays within
    ``(3 k S Gamma^2 / 2g)^(1/3)`` shares of the frictionless one, and trades back to the
    edge. In shares of value, with ``a = g V``, the half-width is
    ``(3k / 2a)^(1/3) * s^(2/3)``, where ``s`` is how fast the gap between the target and the
    exposure held opens per unit of log return. See ``band_half_width``.
    """
    return (1.5 * costs.total / risk_aversion) ** (1.0 / 3.0)


def band_half_width(target, scale: float, kind: int = CPPI, m: float = 10.0):
    """Half-width of the band, in points of exposure, around ``target``.

    For the CPPI the target moves ``m x`` per unit of log return while a position left
    alone moves ``x (1 - x)``, so the gap opens at ``(m - 1) x`` near the target (the
    sensitivity of the units held, ``n (m - 1) / S``, in shares of value). For a constant
    mix the target does not move and the gap opens at ``x (1 - x)``.
    """
    x = np.asarray(target, dtype=float)
    s = (m - 1.0) * x if kind == CPPI else np.abs(x * (1.0 - x))
    return scale * s ** (2.0 / 3.0)


def funding_on_grid(index: pd.DatetimeIndex, funding: pd.DataFrame | None) -> np.ndarray:
    """The funding rate due at each bar of ``index`` (bars stamped at their close), zero elsewhere.

    A payment at time ``t`` is charged at the first close at or after ``t``, on the
    position held into it, that is, set at the previous close.
    """
    out = np.zeros(len(index))
    if funding is None or funding.empty:
        return out
    pos = index.searchsorted(funding.index, side="left")
    ok = (pos > 0) & (pos < len(index))
    np.add.at(out, pos[ok], funding["rate"].to_numpy()[ok])
    return out


def _as_array(x, n: int) -> np.ndarray:
    return np.full(n, float(x)) if np.ndim(x) == 0 else np.asarray(x, dtype=float)


def run(
    close: pd.Series,
    funding: pd.DataFrame | None = None,
    *,
    kind: int = CPPI,
    alpha: float = 0.90,
    m: float | np.ndarray = 10.0,
    window: int | None = 360,
    half_life: float | np.ndarray | None = None,
    cap: float = 1.0,
    band: float = 0.05,
    band_scale: float | None = None,
    exposure: float = 1.0,
    costs: CostModel = COSTS,
    cash_rate: np.ndarray | None = None,
    v0: float = 1.0,
) -> pd.DataFrame:
    """Run one strategy on ``close`` (1-minute closes on a full grid, stamped at the close).

    CPPI parameters: ``alpha`` the protection level, ``m`` the multiplier (a number or
    one value per bar), ``window`` the look-back of the rolling maximum in bars, or
    ``half_life`` in bars (a number or one per bar) for the decayed running maximum,
    ``cap`` the largest exposure as a share of value. ``band`` is the half-width of the
    no-trade band, in points of exposure (0.05 is five points). With ``band_scale``
    the band is instead the Whalley-Wilmott band of ``band_half_width`` (``band_scale`` from ``ww_scale``), which moves
    with the target, and ``band`` is ignored. ``exposure`` is the
    target of the constant mix. ``cash_rate`` is the yield of the cash per bar.

    Returns one row per bar: ``value``, ``floor``, ``target`` and ``exposure`` (shares
    of value, after any trade), ``traded`` (notional), ``fee``, ``slippage``,
    ``funding`` (paid, negative when received) and ``carry`` (cash yield earned).
    """
    n = len(close)
    use_window = kind == CPPI and half_life is None
    if kind == CPPI and not use_window:
        lam = np.log(2.0) / _as_array(half_life, n)
    else:
        lam = np.zeros(n)
    out = _simulate(
        close.to_numpy(dtype=float), funding_on_grid(close.index, funding),
        np.zeros(n) if cash_rate is None else np.asarray(cash_rate, dtype=float),
        kind, alpha, _as_array(m, n), int(window) if use_window else 0, lam, cap, band,
        0.0 if band_scale is None else float(band_scale), exposure,
        costs.fee, costs.slippage, v0,
    )
    cols = ["value", "floor", "target", "exposure", "traded", "fee", "slippage", "funding", "carry"]
    df = pd.DataFrame(dict(zip(cols, out)), index=close.index)
    df.attrs = {"kind": "CPPI" if kind == CPPI else "constant", "alpha": alpha, "window": window if use_window else None,
                "half_life": None if use_window else half_life, "cap": cap, "band": band, "band_scale": band_scale,
                "exposure": exposure,
                "fee": costs.fee, "slippage": costs.slippage}
    return df


def cppi(close, funding=None, **kwargs) -> pd.DataFrame:
    """The rolling CPPI. Base case: ``alpha=0.90``, ``m=10``, ``window=360`` (six hours), cap 100%, band 5 points."""
    return run(close, funding, kind=CPPI, **kwargs)


def constant_mix(close, funding=None, exposure: float = 1.0, band: float = 0.05, **kwargs) -> pd.DataFrame:
    """A fixed share of value in the perp, brought back to the edge of the band when it drifts out."""
    return run(close, funding, kind=CONSTANT, exposure=exposure, band=band, **kwargs)


def buy_and_hold(close, funding=None, band: float = 0.05, **kwargs) -> pd.DataFrame:
    """Holding the perp: notional kept equal to the account value, paying funding.

    A perp held at a fixed number of contracts is not a buy-and-hold: funding paid
    out of the collateral raises the leverage year after year. Here the notional is
    brought back to the value of the account, with the same band and costs as every
    other strategy. Only funding and the fees on it move the exposure, so it trades rarely.
    """
    return run(close, funding, kind=CONSTANT, exposure=1.0, band=band, **kwargs)
