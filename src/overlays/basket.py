"""Overlays on a basket of perps: the 1/N basket, the CPPI on the basket, the basket of CPPI coins.

* The **1/N basket** holds each coin at ``exposure / K`` of the account, each brought
  back to the edge of its own band when it drifts out (the band of a constant mix).
* The **CPPI on the basket** runs one floor on the value of the whole account. When the
  total exposure leaves its band, the trade back to the edge is spread so as to restore
  equal weights: a cut sells the heaviest coins first, an increase buys the lightest
  first. Within the band, a coin that drifts out of its own band is traded back to it.
* The **basket of CPPI coins** is one single-coin overlay per coin, each run as a
  unitised index from an equal start, with no capital moved between them. It needs no
  new engine: see ``cppi_coins``.

Each coin pays its own funding, fee and slippage, exactly as in ``engine``.
"""

from __future__ import annotations

import numba
import numpy as np
import pandas as pd

from . import engine
from .engine import COSTS, CostModel

MIX, CPPI = 0, 1


@numba.njit(cache=True)
def _waterfill(w, total):
    """Weights as close to equal as the trade allows: cut the largest down, or lift the smallest up, to reach ``total``."""
    K = w.shape[0]
    s = w.sum()
    out = w.copy()
    if total < s:                                   # sell: lower a ceiling tau until the sum is ``total``
        lo, hi = 0.0, w.max()
        for _ in range(60):
            tau = 0.5 * (lo + hi)
            if np.minimum(w, tau).sum() > total:
                hi = tau
            else:
                lo = tau
        out = np.minimum(w, 0.5 * (lo + hi))
    elif total > s:                                 # buy: raise a floor tau until the sum is ``total``
        lo, hi = w.min(), max(w.max(), total)
        for _ in range(60):
            tau = 0.5 * (lo + hi)
            if np.maximum(w, tau).sum() < total:
                lo = tau
            else:
                hi = tau
        out = np.maximum(w, 0.5 * (lo + hi))
    return out


@numba.njit(cache=True)
def _simulate_basket(prices, funding, kind, x_mix, alpha, m, window, cap, scale, fee, slip, v0):
    N, K = prices.shape
    value = np.empty(N)
    floor = np.empty(N)
    target = np.empty(N)
    exposure = np.empty(N)
    traded = np.zeros(N)
    costs = np.zeros(N)
    paid = np.zeros(N)
    peaks = np.empty(N)
    dq = np.empty(N, np.int64)
    head, tail = 0, 0
    n = np.zeros(K)
    V = v0
    k = fee + slip
    for i in range(N):
        p = prices[i]
        if i > 0:
            f = 0.0
            for j in range(K):
                f += n[j] * p[j] * funding[i, j]
                V += n[j] * (p[j] - prices[i - 1, j])
            V -= f
            paid[i] = f
        w = n * p / V if V > 0 else np.zeros(K)
        x = w.sum()
        F = 0.0
        if kind == CPPI:
            peaks[i] = V
            while tail > head and peaks[dq[tail - 1]] <= V:
                tail -= 1
            dq[tail] = i
            tail += 1
            while dq[head] < i - window:
                head += 1
            F = alpha * peaks[dq[head]]
            cushion = V - F
            X = min(m * max(cushion, 0.0), cap * V) / V if V > 0 else 0.0
            h = scale * ((m - 1.0) * X) ** (2.0 / 3.0)
            lo, hi = (max(X - h, 0.0), min(X + h, cap)) if cushion > 0 else (0.0, 0.0)
        else:
            X = x_mix
            lo, hi = X, X
        new = w.copy()
        if i == 0:
            new[:] = X / K
        else:
            if kind == CPPI and (x < lo or x > hi):
                new = _waterfill(w, lo if x < lo else hi)      # the overlay's trade also rebalances the basket
            # each coin within the band of its share: of the target for the 1/N basket, of the
            # risky part after the overlay's trade for the CPPI on the basket
            share = X / K if kind == MIX else new.sum() / K
            hc = scale * abs(share * (1.0 - share)) ** (2.0 / 3.0)
            for j in range(K):
                if new[j] < share - hc:
                    new[j] = share - hc
                elif new[j] > share + hc:
                    new[j] = share + hc
        dn_cost = 0.0
        for j in range(K):
            if abs(new[j] - w[j]) > 1e-9 and V > 0:
                dn = (new[j] - w[j]) * V / p[j]
                notional = abs(dn) * p[j]
                traded[i] += notional
                dn_cost += k * notional
                n[j] += dn
        V -= dn_cost
        costs[i] = dn_cost
        value[i] = V
        floor[i] = F
        target[i] = X
        exposure[i] = (n * p).sum() / V if V > 0 else 0.0
    return value, floor, target, exposure, traded, costs, paid


def panel(closes: dict[str, pd.Series], fundings: dict[str, pd.DataFrame], start: pd.Timestamp | None = None):
    """Prices and funding of every coin on one minute grid, from the first minute all of them trade."""
    first = max(s.dropna().index[0] for s in closes.values())
    start = max(first, start) if start is not None else first
    idx = next(iter(closes.values())).index
    idx = idx[idx >= start]
    prices = pd.DataFrame({c: s.reindex(idx).ffill() for c, s in closes.items()})
    fund = np.column_stack([engine.funding_on_grid(idx, fundings.get(c)) for c in prices.columns])
    return prices, fund


def run(prices: pd.DataFrame, funding: np.ndarray, *, kind: int, exposure: float = 1.0, alpha: float = 0.90,
        m: float = 10.0, window: int = 360, cap: float = 1.0, band_scale: float, costs: CostModel = COSTS,
        v0: float = 1.0) -> pd.DataFrame:
    """One basket strategy over ``prices`` (one column per coin). Fees and slippage are reported together as ``fee``
    and ``slippage`` in proportion to their rates, so ``metrics.summary`` reads the result like a single-coin run."""
    out = _simulate_basket(prices.to_numpy(dtype=float), np.asarray(funding, dtype=float), kind, exposure, alpha, m,
                           int(window), cap, band_scale, costs.fee, costs.slippage, v0)
    value, floor, target, expo, traded, cost, paid = out
    fee_share = costs.fee / costs.total if costs.total > 0 else 0.0
    df = pd.DataFrame({"value": value, "floor": floor, "target": target, "exposure": expo, "traded": traded,
                       "fee": cost * fee_share, "slippage": cost * (1 - fee_share) if costs.total > 0 else 0.0 * cost,
                       "funding": paid, "carry": 0.0}, index=prices.index)
    df.attrs = {"kind": "CPPI" if kind == CPPI else "constant", "coins": list(prices.columns)}
    return df


def cppi_coins(prices: pd.DataFrame, fundings: dict[str, pd.DataFrame], **kwargs) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """One rolling CPPI per coin, each a unitised index started at ``1/K``, summed with no transfers between them.

    Returns the basket, read like a single run (``value``, ``exposure`` as the value-weighted
    exposure, costs and funding summed, ``floor`` the sum of the sleeves' floors), and each sleeve.
    """
    K = prices.shape[1]
    sleeves = {c: engine.cppi(prices[c], fundings.get(c), v0=1.0 / K, **kwargs) for c in prices.columns}
    value = sum(s["value"] for s in sleeves.values())
    df = pd.DataFrame({
        "value": value,
        "floor": sum(s["floor"] for s in sleeves.values()),
        "target": sum(s["target"] * s["value"] for s in sleeves.values()) / value,
        "exposure": sum(s["exposure"] * s["value"] for s in sleeves.values()) / value,
        **{col: sum(s[col] for s in sleeves.values()) for col in ("traded", "fee", "slippage", "funding", "carry")},
    })
    df.attrs = {"kind": "CPPI coins", "coins": list(prices.columns)}
    return df, sleeves
