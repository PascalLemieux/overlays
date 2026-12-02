"""Performance, cost and protection statistics of a backtest from :mod:`overlays.engine`.

Returns are measured on daily values (00:00 UTC) and annualised over 365 days, since
crypto trades every day. Drawdowns and floor breaches are measured on every bar.
Costs are reported separately and as drags: the share of value each one takes, per year.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

DAYS_PER_YEAR = 365.0


def daily_returns(bt: pd.DataFrame) -> pd.Series:
    """Simple returns of the account from one 00:00 UTC to the next."""
    v = bt["value"]
    daily = v.resample("1D").last()
    daily = pd.concat([pd.Series([v.iloc[0]], index=[v.index[0]]), daily])
    return daily.pct_change().dropna()


def drawdown(value: pd.Series) -> pd.Series:
    """Fall from the highest value so far, as a positive share."""
    return 1.0 - value / value.cummax()


def breaches(bt: pd.DataFrame, tolerance: float = 1e-9) -> dict:
    """Episodes in which the account closed a bar below its floor: how many, and the worst shortfall."""
    below = (bt["value"] < bt["floor"] * (1 - tolerance)).to_numpy()
    starts = int(np.sum(below[1:] & ~below[:-1]) + below[0])
    worst = float((1 - bt["value"] / bt["floor"])[below].max()) if below.any() else 0.0
    return {"Floor breaches": starts, "Worst breach (% of floor)": 100 * worst}


def summary(bt: pd.DataFrame) -> dict:
    """The series' standard line of statistics for one backtest."""
    r = daily_returns(bt)
    v = bt["value"]
    years = (v.index[-1] - v.index[0]) / pd.Timedelta(days=DAYS_PER_YEAR)
    cagr = (v.iloc[-1] / v.iloc[0]) ** (1 / years) - 1
    vol = r.std() * np.sqrt(DAYS_PER_YEAR)
    downside = np.sqrt(np.mean(np.minimum(r, 0.0) ** 2)) * np.sqrt(DAYS_PER_YEAR)
    mdd = drawdown(v).max()
    tail = np.sort(r.to_numpy())[: max(1, int(round(0.025 * len(r))))]
    prev = v.shift(1).fillna(v.iloc[0])                       # each cost as a share of the value it came out of
    drag = {k: 100 * (bt[k] / prev).sum() / years for k in ("fee", "slippage", "funding")}
    out = {
        "Annual return (%)": 100 * cagr,
        "Volatility (%)": 100 * vol,
        "Sharpe": r.mean() * DAYS_PER_YEAR / vol,
        "Sortino": r.mean() * DAYS_PER_YEAR / downside,
        "Max drawdown (%)": 100 * mdd,
        "Calmar": cagr / mdd,
        "Daily loss, worst 2.5% (%)": -100 * tail.mean(),
        "Average exposure (%)": 100 * bt["exposure"].mean(),
        "Trades": int((bt["traded"] > 0).sum()),
        "Traded per year (% of value)": 100 * (bt["traded"] / prev).sum() / years,
        "Fees (% a year)": drag["fee"],
        "Slippage (% a year)": drag["slippage"],
        "Funding (% a year)": drag["funding"],
        "Cost drag (% a year)": sum(drag.values()),
    }
    if bt.attrs.get("kind") in ("CPPI", "CPPI coins"):
        out.update(breaches(bt))
    return out


def table(backtests: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per backtest."""
    return pd.DataFrame({name: summary(bt) for name, bt in backtests.items()}).T
