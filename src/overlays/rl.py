"""A reinforcement-learning agent that runs the rolling CPPI: the environment, training and evaluation.

Every four hours the agent sets the two dials of the overlay, the multiplier ``m``
and the window ``W`` of the decayed running maximum (its decay rate is
``lambda = ln(1/alpha) / W``). Between two decisions the overlay runs minute by minute
exactly as in :mod:`overlays.engine`: same floor, same no-trade band, same fees,
slippage and funding. Episodes are blocks of real history, drawn at random from the
training coins and period; nothing is simulated.

State: the standardised features of post 6 at the decision time, the cushion as a
share of its value at a peak, the exposure held, and the two dials in force.
Action: the target of each dial; a dial moves towards its target by at most a fixed
step per decision. Reward: the log return of the account over the four hours, net of
all costs, minus a penalty on any deepening of the drawdown.
"""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

import gymnasium as gym
import numba
import numpy as np
import pandas as pd

from . import data, engine, features
from .forecast import band_limit

ROOT = Path(__file__).resolve().parents[2]
ARRAYS = ROOT / "data" / "rl"
MODELS = ROOT / "data" / "models"
INPUTS = [f for f in features.FEATURES if f != "hour"]
ALPHA = 0.90
M_MIN, W_MIN, W_MAX = 1.0, 60.0, 43200.0          # multiplier from 1; window from one hour to thirty days, in minutes
M_START, W_START = 10.0, 360.0                     # the fixed overlay of posts 1 and 2


# --------------------------------------------------------------------------
# The overlay between two decisions
# --------------------------------------------------------------------------

@numba.njit(cache=True)
def _segment(price, funding, i0, i1, first, n, V, M, m, lam, alpha, cap, scale, fee, slip, record,
             o_value, o_floor, o_target, o_expo, o_traded, o_fee, o_slip, o_paid):
    """Run the CPPI with a decayed maximum over bars ``i0 .. i1 - 1`` with fixed ``m`` and ``lam``.

    The same steps as ``engine._simulate``: P&L and funding, floor, target, band, trade to
    the edge. With ``first`` the account starts at bar ``i0`` and is set up at the target.
    """
    tot_fee, tot_slip, tot_paid, tot_traded = 0.0, 0.0, 0.0, 0.0
    for i in range(i0, i1):
        p = price[i]
        start = first and i == i0
        if not start:
            f = n * p * funding[i]
            V = V + n * (p - price[i - 1]) - f
            tot_paid += f
            if record:
                o_paid[i] = f
        M = V if start else max(V, M * np.exp(-lam))
        F = alpha * M
        cushion = V - F
        tgt = min(m * max(cushion, 0.0), cap * V) / V if V > 0 else 0.0
        h = scale * ((m - 1.0) * tgt) ** (2.0 / 3.0)
        if cushion > 0:
            lo, hi = max(tgt - h, 0.0), min(tgt + h, cap)
        else:
            lo, hi = 0.0, 0.0
        x = n * p / V if V > 0 else 0.0
        if start:
            new = tgt
        elif x < lo:
            new = lo
        elif x > hi:
            new = hi
        else:
            new = x
        if abs(new - x) > 1e-9 and V > 0:
            k = fee + slip
            held = n * p
            if new > x:
                goal = new * (V + k * held) / (1.0 + new * k)
            else:
                goal = new * (V - k * held) / (1.0 - new * k)
            dn = goal / p - n
            notional = abs(dn) * p
            V -= (fee + slip) * notional
            n += dn
            tot_fee += fee * notional
            tot_slip += slip * notional
            tot_traded += notional
            if record:
                o_traded[i] = notional
                o_fee[i] = fee * notional
                o_slip[i] = slip * notional
        if record:
            o_value[i] = V
            o_floor[i] = F
            o_target[i] = tgt
            o_expo[i] = n * p / V if V > 0 else 0.0
    return n, V, M, tot_fee, tot_slip, tot_paid, tot_traded


def decay(window_minutes: float, alpha: float = ALPHA) -> float:
    """Decay rate per minute of a maximum that forgets a peak ``1/alpha`` above the value in one window."""
    return np.log(1.0 / alpha) / window_minutes


# --------------------------------------------------------------------------
# Data for the agent: prices, funding and features of each coin, as arrays
# --------------------------------------------------------------------------

_LOADED: dict[str, dict] = {}


def coin_arrays(symbol: str, refresh: bool = False) -> dict:
    """Minute prices and funding, and the four-hour stamps with their features, of one coin, cached as ``.npz``."""
    if symbol in _LOADED and not refresh:
        return _LOADED[symbol]
    ARRAYS.mkdir(parents=True, exist_ok=True)
    path = ARRAYS / f"{symbol}.npz"
    if path.exists() and not refresh:
        z = np.load(path)
        _LOADED[symbol] = {k: z[k] for k in z.files}
        return _LOADED[symbol]
    close = data.minute_close(data.load_perp(symbol, verbose=False))
    fund = engine.funding_on_grid(close.index, data.load_funding(symbol))
    f = features.load(symbol)
    f = f[f.index.isin(close.index)]
    pos = close.index.get_indexer(f.index)
    X = f[INPUTS].to_numpy(dtype=float)
    X = np.clip(np.nan_to_num(X, nan=0.0), -5, 5)
    angle = 2 * np.pi * f.index.hour.to_numpy() / 24
    X = np.column_stack([X, np.sin(angle), np.cos(angle)]).astype(np.float32)
    out = {"price": close.to_numpy(dtype=float), "funding": fund, "pos": pos.astype(np.int64), "X": X,
           "stamp": f.index.as_unit("ns").asi8, "minute0": np.int64(close.index[0].as_unit("ns").value)}
    np.savez(path, **out)
    _LOADED[symbol] = out
    return out


# --------------------------------------------------------------------------
# The environment
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Config:
    """Everything that defines the agent's problem. Changes are made on training and validation data only."""
    episode_steps: int = 180                  # thirty days of four-hour decisions
    drawdown_penalty: float = 1.0             # reward = log return - penalty * deepening of the drawdown
    reward_scale: float = 100.0               # rewards in percent
    max_step_m: float = float(np.log(1.5))    # a dial moves by at most this much in logs per decision
    max_step_w: float = float(np.log(2.0))
    m_max: float = float(band_limit(engine.ww_scale(1.0)))
    warmup_days: int = 90                     # first days of each coin left out: features still filling in
    timesteps: int = 150_000
    learning_rate: float = 3e-4
    net: tuple = (64, 64)
    gamma: float = 0.99
    batch_size: int = 256
    buffer_size: int = 200_000
    learning_starts: int = 5_000


def _dials(action, m_prev, w_prev, cfg: Config):
    """The multiplier and window after a decision: towards the target the action names, by at most one step."""
    u = (np.clip(action, -1, 1) + 1) / 2
    lm_target = np.log(M_MIN) + u[0] * (np.log(cfg.m_max) - np.log(M_MIN))
    lw_target = np.log(W_MIN) + u[1] * (np.log(W_MAX) - np.log(W_MIN))
    lm = np.log(m_prev) + np.clip(lm_target - np.log(m_prev), -cfg.max_step_m, cfg.max_step_m)
    lw = np.log(w_prev) + np.clip(lw_target - np.log(w_prev), -cfg.max_step_w, cfg.max_step_w)
    return float(np.exp(lm)), float(np.exp(lw))


class Account:
    """The overlay's account on one coin, advanced one decision at a time."""

    def __init__(self, arrays: dict, k0: int, cfg: Config, record: bool = False, i_end: int | None = None):
        self.a, self.cfg, self.k = arrays, cfg, k0
        self.n, self.V, self.M = 0.0, 1.0, 1.0
        self.m, self.w = M_START, W_START
        self.first, self.peak, self.dd = True, 1.0, 0.0
        self.scale = engine.ww_scale(1.0)
        size = len(arrays["price"]) if record else 1
        self.record = record
        self.out = {k: np.zeros(size) for k in ("value", "floor", "target", "exposure", "traded", "fee", "slippage", "funding")}
        self.i_end = i_end

    def observation(self) -> np.ndarray:
        a, cfg = self.a, self.cfg
        F = ALPHA * self.M
        cushion = (self.V - F) / ((1 - ALPHA) * self.V) if self.V > 0 else 0.0
        p = a["price"][a["pos"][self.k] - 1] if not self.first else a["price"][a["pos"][self.k]]
        x = self.n * p / self.V if self.V > 0 else 0.0
        lm = 2 * np.log(self.m) / np.log(cfg.m_max) - 1
        lw = 2 * (np.log(self.w) - np.log(W_MIN)) / (np.log(W_MAX) - np.log(W_MIN)) - 1
        state = np.array([np.clip(cushion, -1, 1.5), x, lm, lw], dtype=np.float32)
        return np.concatenate([a["X"][self.k], state])

    def step(self, action) -> float:
        """Apply a decision at stamp ``k`` and run the overlay to the next stamp. Returns the reward."""
        a, cfg = self.a, self.cfg
        self.m, self.w = _dials(action, self.m, self.w, cfg)
        i0 = int(a["pos"][self.k])
        i1 = int(a["pos"][self.k + 1]) if self.k + 1 < len(a["pos"]) else len(a["price"])
        if self.i_end is not None:
            i1 = min(i1, self.i_end)
        V0 = self.V
        o = self.out
        self.n, self.V, self.M, *_ = _segment(a["price"], a["funding"], i0, i1, self.first, self.n, self.V, self.M,
                                              self.m, decay(self.w), ALPHA, 1.0, self.scale, engine.COSTS.fee,
                                              engine.COSTS.slippage, self.record, o["value"], o["floor"], o["target"],
                                              o["exposure"], o["traded"], o["fee"], o["slippage"], o["funding"])
        self.first = False
        self.k += 1
        self.peak = max(self.peak, self.V)
        dd = 1 - self.V / self.peak
        r = np.log(max(self.V, 1e-12) / V0) - cfg.drawdown_penalty * max(dd - self.dd, 0.0)
        self.dd = dd
        return cfg.reward_scale * r


class CPPIEnv(gym.Env):
    """Episodes of ``episode_steps`` decisions on a random training coin, starting at a random stamp of the training period."""

    def __init__(self, coins: dict[str, dict], start: str, end: str, cfg: Config, seed: int = 0):
        super().__init__()
        self.coins, self.cfg = coins, cfg
        self.rng = np.random.default_rng(seed)
        lo, hi = pd.Timestamp(start, tz="UTC").value, pd.Timestamp(end, tz="UTC").value
        self.starts = {}
        for c, a in coins.items():
            stamps = a["stamp"]
            first_ok = stamps[0] + int(cfg.warmup_days * 86400e9)
            last = np.searchsorted(stamps, hi, side="left") - 1         # last stamp before the end of the period
            ks = np.flatnonzero((stamps >= max(lo, first_ok)) & (np.arange(len(stamps)) + cfg.episode_steps <= last))
            if len(ks):
                self.starts[c] = ks
        self.names = list(self.starts)
        weights = np.array([len(self.starts[c]) for c in self.names], float)
        self.weights = weights / weights.sum()
        dim = len(INPUTS) + 2 + 4
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (dim,), np.float32)
        self.action_space = gym.spaces.Box(-1.0, 1.0, (2,), np.float32)

    def reset(self, *, seed=None, options=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        c = self.names[self.rng.choice(len(self.names), p=self.weights)]
        k0 = int(self.rng.choice(self.starts[c]))
        self.acct = Account(self.coins[c], k0, self.cfg)
        self.steps = 0
        return self.acct.observation(), {}

    def step(self, action):
        r = self.acct.step(action)
        self.steps += 1
        done = self.steps >= self.cfg.episode_steps
        return self.acct.observation(), float(r), False, done, {}


# --------------------------------------------------------------------------
# Training, many seeds in parallel
# --------------------------------------------------------------------------

def model_path(name: str, seed: int) -> Path:
    return MODELS / name / f"seed{seed:02d}.zip"


def _train_one(args):
    name, seed, coins, start, end, cfg = args
    import torch
    from stable_baselines3 import SAC
    torch.set_num_threads(1)
    arrays = {c: coin_arrays(c) for c in coins}
    env = CPPIEnv(arrays, start, end, cfg, seed=seed)
    model = SAC("MlpPolicy", env, learning_rate=cfg.learning_rate, buffer_size=cfg.buffer_size, batch_size=cfg.batch_size,
                gamma=cfg.gamma, learning_starts=cfg.learning_starts, policy_kwargs={"net_arch": list(cfg.net)},
                seed=seed, device="cpu", verbose=0)
    model.learn(total_timesteps=cfg.timesteps)
    path = model_path(name, seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    model.save(path)
    return str(path)


def train(name: str, coins: list[str], start: str, end: str, cfg: Config, seeds: list[int], workers: int | None = None) -> list[Path]:
    """Train one SAC agent per seed on ``coins`` between ``start`` and ``end``, unless already saved under ``data/models/<name>``."""
    todo = [s for s in seeds if not model_path(name, s).exists()]
    for c in coins:
        coin_arrays(c)                                   # build the caches once, before the workers read them
    if todo:
        import multiprocessing as mp
        ctx = mp.get_context("spawn")
        with ctx.Pool(workers or min(len(todo), max(1, os.cpu_count() // 2))) as pool:
            pool.map(_train_one, [(name, s, coins, start, end, cfg) for s in todo])
    return [model_path(name, s) for s in seeds]


def load(name: str, seed: int):
    from stable_baselines3 import SAC
    return SAC.load(model_path(name, seed), device="cpu")


# --------------------------------------------------------------------------
# Evaluation over a whole period
# --------------------------------------------------------------------------

def run_policy(policy, symbol: str, start: str, end: str, cfg: Config) -> pd.DataFrame:
    """Run ``policy`` (a function from observation to action) on ``symbol`` from ``start`` to ``end``, minute by minute.

    Returns a backtest frame like :func:`engine.run`, with the dials in force at each
    minute in ``m`` and ``window``.
    """
    a = coin_arrays(symbol)
    stamps = pd.to_datetime(a["stamp"], utc=True)
    k0 = int(np.searchsorted(a["stamp"], pd.Timestamp(start, tz="UTC").value))
    minute0 = pd.Timestamp(int(a["minute0"]), tz="UTC")
    i_end = int((pd.Timestamp(end, tz="UTC") - minute0) / pd.Timedelta(minutes=1)) + 1
    i_end = min(i_end, len(a["price"]))
    acct = Account(a, k0, cfg, record=True, i_end=i_end)
    i_start = int(a["pos"][k0])
    m_path, w_path = np.full(len(a["price"]), np.nan), np.full(len(a["price"]), np.nan)
    while acct.k < len(a["pos"]) and a["pos"][acct.k] < i_end:
        k, obs = acct.k, acct.observation()
        acct.step(policy(obs))
        i1 = a["pos"][k + 1] if k + 1 < len(a["pos"]) else len(a["price"])
        m_path[a["pos"][k]: min(i1, i_end)] = acct.m
        w_path[a["pos"][k]: min(i1, i_end)] = acct.w
    idx = pd.date_range(minute0, periods=len(a["price"]), freq="1min")[i_start:i_end]
    df = pd.DataFrame({k: v[i_start:i_end] for k, v in acct.out.items()}, index=idx)
    df["carry"] = 0.0
    df["m"], df["window"] = m_path[i_start:i_end], w_path[i_start:i_end]
    df.attrs = {"kind": "CPPI"}
    del stamps
    return df


def agent_policy(model):
    return lambda obs: model.predict(obs, deterministic=True)[0]


def fixed_policy(m: float, window: float, cfg: Config):
    """The action that holds the dials at ``m`` and ``window`` (minutes)."""
    u0 = (np.log(m) - np.log(M_MIN)) / (np.log(cfg.m_max) - np.log(M_MIN))
    u1 = (np.log(window) - np.log(W_MIN)) / (np.log(W_MAX) - np.log(W_MIN))
    act = np.array([2 * u0 - 1, 2 * u1 - 1], dtype=float)
    return lambda obs: act
