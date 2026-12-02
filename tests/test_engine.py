"""Known answers for the backtest engine and the holdout guard."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from overlays import data, engine, metrics  # noqa: E402

FREE = engine.CostModel(fee=0.0, slippage=0.0)


def path(prices):
    return pd.Series(prices, index=pd.date_range("2024-01-01", periods=len(prices), freq="1min", tz="UTC"), dtype=float)


def test_buy_and_hold_tracks_the_price_and_pays_one_entry_cost():
    p = path([100, 110, 90, 120])
    bt = engine.buy_and_hold(p, costs=engine.COSTS)
    entry = engine.COSTS.total / (1 + engine.COSTS.total)
    assert np.allclose(bt["value"], (1 - entry) * p / 100)
    assert bt["traded"].iloc[1:].eq(0).all()                    # without funding the exposure stays at 100%


def test_buy_and_hold_keeps_its_leverage_at_one_when_funding_is_paid():
    p = path([100] * 50)
    funding = pd.DataFrame({"rate": [0.01] * 10}, index=p.index[1:50:5] - pd.Timedelta(seconds=30))
    bt = engine.buy_and_hold(p, funding, costs=FREE)
    assert bt["exposure"].max() <= 1.0 + 1e-12                    # no leverage: the band stops at the cap


def test_funding_is_charged_on_the_position_held_into_the_payment():
    p = path([100, 100, 100, 100])
    funding = pd.DataFrame({"rate": [0.001]}, index=[p.index[2] - pd.Timedelta(seconds=30)])
    bt = engine.buy_and_hold(p, funding, costs=FREE)
    assert np.isclose(bt["funding"].iloc[2], 0.001)            # one unit of notional, paid at the next close
    assert np.isclose(bt["value"].iloc[-1], 1 - 0.001)


def test_cppi_starts_fully_invested_and_trades_back_to_the_edge_of_the_band():
    p = path([100, 99])
    bt = engine.cppi(p, alpha=0.9, m=10, window=10, band=0.05, costs=FREE)
    assert np.isclose(bt["exposure"].iloc[0], 1.0)              # cushion 10%, times 10
    v = 0.99
    target = 10 * (v - 0.9) / v
    assert np.isclose(bt["target"].iloc[1], target)
    assert np.isclose(bt["exposure"].iloc[1], target + 0.05)    # the upper edge, not the target


def test_no_trade_inside_the_band():
    p = path([100, 99.8])                                        # exposure drifts by less than five points
    bt = engine.cppi(p, window=10, band=0.05, costs=FREE)
    assert bt["traded"].iloc[1] == 0


def test_whalley_wilmott_band_scale():
    assert np.isclose(engine.ww_scale(1.0), (1.5 * 6e-4) ** (1 / 3))
    assert np.isclose(engine.ww_scale(8.0), engine.ww_scale(1.0) / 2)           # cube root of risk aversion
    h = engine.band_half_width(0.5, 1.0, engine.CPPI, m=10)
    assert np.isclose(h, 4.5 ** (2 / 3))                                         # ((m - 1) x)^(2/3)
    assert np.isclose(engine.band_half_width(0.5, 1.0, engine.CONSTANT), 0.25 ** (2 / 3))


def test_cppi_trades_to_the_edge_of_the_band_that_moves_with_the_target():
    p = path([100, 96])                                                          # a 4% fall from the peak
    c = engine.ww_scale(1.0)
    bt = engine.cppi(p, alpha=0.9, m=10, window=10, band_scale=c, costs=FREE)
    target = 10 * (0.96 - 0.9) / 0.96
    edge = target + engine.band_half_width(target, c, engine.CPPI, m=10)
    assert edge < 1.0                                                            # so the position has to be cut
    assert np.isclose(bt["exposure"].iloc[1], edge)


def test_constant_mix_with_the_band_of_its_own_target():
    p = path([100, 130])
    c = engine.ww_scale(1.0)
    bt = engine.constant_mix(p, exposure=0.5, band_scale=c, costs=FREE)
    x = 0.5 * 1.3 / (0.5 * 1.3 + 0.5)                                            # drifted up
    edge = 0.5 + engine.band_half_width(0.5, c, engine.CONSTANT)
    assert x > edge
    assert np.isclose(bt["exposure"].iloc[1], edge)


def test_the_rolling_floor_forgets_an_old_peak():
    p = path([100] + [80] * 20)
    bt = engine.cppi(p, alpha=0.9, m=10, window=5, band=0.0, costs=FREE)
    assert np.isclose(bt["floor"].iloc[3], 0.9)                 # the peak is still in the window
    assert bt["floor"].iloc[-1] < 0.9 * bt["value"].iloc[0]       # it has dropped out
    assert np.isclose(bt["floor"].iloc[-1], 0.9 * bt["value"].iloc[-1])
    assert bt["exposure"].iloc[-1] > 0.99                        # back in the market: no cash-lock


def test_a_gap_larger_than_one_over_m_breaches_the_floor():
    p = path([100, 85, 85])                                      # 15% in one bar, against 1/m = 10%
    bt = engine.cppi(p, alpha=0.9, m=10, window=10, band=0.0, costs=FREE)
    assert bt["value"].iloc[1] < bt["floor"].iloc[1]
    assert metrics.breaches(bt)["Floor breaches"] == 1
    assert bt["exposure"].iloc[1] == 0


def test_the_decayed_maximum_matches_its_recursion():
    p = path([100, 100, 100])
    bt = engine.cppi(p, half_life=1.0, band=0.0, costs=FREE)
    assert np.isclose(bt["floor"].iloc[1], 0.9 * 1.0)            # max(V, M e^-lambda) is V when flat


def test_no_look_ahead():
    rng = np.random.default_rng(0)
    p = path(100 * np.exp(np.cumsum(rng.normal(0, 0.003, 2000))))
    q = p.copy()
    q.iloc[1500:] *= 0.5
    a, b = engine.cppi(p, window=60), engine.cppi(q, window=60)
    pd.testing.assert_frame_equal(a.iloc[:1500], b.iloc[:1500])


def test_costs_are_six_basis_points_of_notional():
    p = path([100, 100])
    bt = engine.constant_mix(p, exposure=0.5, costs=engine.COSTS)
    notional = bt["traded"].iloc[0]
    assert np.isclose(notional, 0.5 / (1 + 0.5 * 6e-4))         # sized so that exposure after costs is exactly 50%
    assert np.isclose(bt["fee"].iloc[0], 5e-4 * notional)
    assert np.isclose(bt["slippage"].iloc[0], 1e-4 * notional)
    assert np.isclose(bt["exposure"].iloc[0], 0.5)


def test_the_holdout_is_locked():
    with pytest.raises(PermissionError):
        data.load_perp("BTCUSDT", end="2026-06")
    with pytest.raises(PermissionError):
        data.load_funding("BTCUSDT", end="2026-11")
    with pytest.raises(PermissionError):
        next(data.iter_agg_trades("BTCUSDT", "2026-06-01", "2026-06-02"))


def test_basket_cppi_cut_sells_the_heaviest_coin_first():
    from overlays import basket
    w = np.array([0.2, 0.1, 0.1])
    out = basket._waterfill(w, 0.3)
    assert np.allclose(out, [0.1, 0.1, 0.1])
    out = basket._waterfill(np.array([0.05, 0.1, 0.1]), 0.3)
    assert np.allclose(out, [0.1, 0.1, 0.1])


def test_basket_of_cppi_coins_holds_the_portfolio_floor():
    from overlays import basket
    rng = np.random.default_rng(0)
    n = 3000
    idx = pd.date_range("2024-01-01", periods=n, freq="1min", tz="UTC")
    prices = pd.DataFrame(np.exp(np.cumsum(rng.normal(0, 0.003, (n, 3)), axis=0)) * 100, index=idx, columns=list("ABC"))
    b, sleeves = basket.cppi_coins(prices, {}, alpha=0.9, m=4, window=120, band=0.0, costs=FREE)
    peak = b["value"].rolling(121, min_periods=1).max()
    assert (b["value"] >= 0.9 * peak - 1e-9).all()            # 90% of the basket's own rolling high, whatever the correlations


def test_basket_mix_starts_at_equal_weights():
    from overlays import basket
    idx = pd.date_range("2024-01-01", periods=3, freq="1min", tz="UTC")
    prices = pd.DataFrame({"A": [100, 100, 100], "B": [10, 10, 10]}, index=idx, dtype=float)
    bt = basket.run(prices, np.zeros((3, 2)), kind=basket.MIX, exposure=0.6, band_scale=engine.ww_scale(1.0), costs=FREE)
    assert np.isclose(bt["exposure"].iloc[-1], 0.6) and bt["traded"].iloc[1:].eq(0).all()


def test_basket_mix_is_brought_back_to_its_target():
    from overlays import basket
    idx = pd.date_range("2024-01-01", periods=3, freq="1min", tz="UTC")
    prices = pd.DataFrame({"A": [100, 200, 200], "B": [10, 10, 10]}, index=idx, dtype=float)
    bt = basket.run(prices, np.zeros((3, 2)), kind=basket.MIX, exposure=1.0, band_scale=engine.ww_scale(1.0), costs=FREE)
    assert np.isclose(bt["exposure"].iloc[1], 1.0)              # A cut to the top of its band, B raised to the bottom
    h = engine.band_half_width(0.5, engine.ww_scale(1.0), engine.CONSTANT)
    assert np.isclose(bt["traded"].iloc[1], 2 * (2 / 3 - (0.5 + h)) * 1.5)


def test_agent_account_matches_engine_with_fixed_dials():
    """Run four hours at a time with the dials held, the agent's account is the engine's decayed-maximum CPPI."""
    from overlays import rl
    rng = np.random.default_rng(3)
    n = 240 * 40
    idx = pd.date_range("2024-01-01", periods=n, freq="1min", tz="UTC")
    close = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.002, n))), index=idx)
    funding = pd.DataFrame({"rate": 1e-4}, index=idx[::480][1:])
    window = 720.0
    bt = engine.cppi(close, funding, m=12.0, half_life=window * np.log(2) / np.log(1 / 0.9), band_scale=engine.ww_scale(1.0))
    arrays = {"price": close.to_numpy(), "funding": engine.funding_on_grid(idx, funding), "pos": np.arange(0, n, 240),
              "X": np.zeros((n // 240, len(rl.INPUTS) + 2), np.float32), "stamp": idx[::240].asi8, "minute0": np.int64(idx[0].value)}
    cfg = rl.Config(max_step_m=10.0, max_step_w=10.0)
    acct = rl.Account(arrays, 0, cfg, record=True)
    policy = rl.fixed_policy(12.0, window, cfg)
    while acct.k < len(arrays["pos"]):
        acct.step(policy(acct.observation()))
    assert np.allclose(acct.out["value"], bt["value"].to_numpy(), rtol=1e-9, atol=1e-12)
    assert np.allclose(acct.out["exposure"], bt["exposure"].to_numpy(), atol=1e-10)
    assert np.isclose(acct.out["fee"].sum(), bt["fee"].sum())
