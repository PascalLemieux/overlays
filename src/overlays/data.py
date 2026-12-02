"""Download Binance USDT-margined perpetual futures data from the public archive. No API key or account.

* 1-minute klines, funding rates and aggregated trades come from
  https://data.binance.vision/data/futures/um.
* Every archive is checked against the ``.CHECKSUM`` file published next to it.
* Everything is cached locally as parquet under ``data/futures/``, so a second call
  reads from disk and only new periods are downloaded.

The series holdout
------------------
The last six months, 1 June to 30 November 2026, are kept for one final test. The
loaders stop at 31 May 2026 and refuse to go further unless they are called with
``holdout=True``, which only the last section of the last post does.

Example
-------
>>> from overlays.data import load_perp, load_funding
>>> bars = load_perp("BTCUSDT")                 # 1-minute OHLCV, January 2020 to May 2026
>>> funding = load_funding("BTCUSDT")           # one row per funding payment
"""

from __future__ import annotations

import hashlib
import io
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ARCHIVE = "https://data.binance.vision/data/futures/um"
LISTING_URL = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DEFAULT_CACHE = Path(__file__).resolve().parents[2] / "data" / "futures"

COINS = ["BTC", "ETH", "XRP", "SOL"]                 # the coins of the jumps series, as perps
FIRST_MONTH = "2020-01"                              # the archive's first month of USDT-margined perps
SERIES_END = "2026-05"                               # last month any notebook may use, until the scoreboard
HOLDOUT_START = pd.Timestamp("2026-06-01", tz="UTC")
HOLDOUT_END = pd.Timestamp("2026-12-01", tz="UTC")   # exclusive: the holdout runs to 30 November 2026

KLINE_COLUMNS = [
    "open_time", "open", "high", "low", "close", "volume", "close_time",
    "quote_volume", "n_trades", "taker_buy_base", "taker_buy_quote", "ignore",
]
PRICE_COLUMNS = ["open", "high", "low", "close", "volume", "quote_volume", "n_trades"]
AGG_COLUMNS = ["agg_id", "price", "qty", "first_id", "last_id", "time", "is_buyer_maker"]


# --------------------------------------------------------------------------
# The holdout guard
# --------------------------------------------------------------------------

def _cutoff(holdout: bool) -> pd.Timestamp:
    return HOLDOUT_END if holdout else HOLDOUT_START


def _guard(end: str | pd.Timestamp, holdout: bool) -> None:
    """Refuse a request that reaches into the holdout unless it is asked for by name."""
    last = pd.Period(str(end)[:7], freq="M").end_time.tz_localize("UTC")
    if last >= HOLDOUT_START and not holdout:
        raise PermissionError(
            f"{end} is inside the series holdout (1 June to 30 November 2026). The notebooks stop at "
            f"{SERIES_END}; only the final scoreboard reads the holdout, with holdout=True."
        )
    if last >= HOLDOUT_END:
        raise ValueError(f"{end} is after the end of the holdout, 30 November 2026.")


# --------------------------------------------------------------------------
# Downloads, checked against the archive's checksums
# --------------------------------------------------------------------------

def _fetch(url: str, timeout: int = 120) -> bytes:
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            raise FileNotFoundError(f"No archive at {url} (HTTP {exc.code}).") from exc
        except (TimeoutError, urllib.error.URLError, ConnectionError):       # a slow or dropped connection: try again
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("unreachable")


def _fetch_checked(url: str, timeout: int = 120) -> bytes:
    """Download ``url`` and compare its SHA-256 with the ``.CHECKSUM`` file next to it."""
    payload = _fetch(url, timeout)
    expected = _fetch(url + ".CHECKSUM", timeout).decode().split()[0].lower()
    actual = hashlib.sha256(payload).hexdigest()
    if actual != expected:
        raise OSError(f"Checksum mismatch for {url}: expected {expected}, got {actual}.")
    return payload


def _read_csv(payload: bytes, names: list[str]) -> pd.DataFrame:
    """The CSV inside an archive, with or without a header row."""
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        with zf.open(zf.namelist()[0]) as fh:
            df = pd.read_csv(fh, header=None, names=names, low_memory=False)
    if not str(df.iloc[0, 0]).lstrip("-").isdigit():       # a header row: newer archives carry one
        df = df.iloc[1:]
    return df


def _to_datetime(raw: pd.Series) -> pd.DatetimeIndex:
    """Binance epoch stamps to UTC. The unit, milliseconds or microseconds, is read from the magnitude."""
    raw = raw.astype("int64")
    unit = "us" if raw.iloc[0] > 10**14 else "ms"
    return pd.DatetimeIndex(pd.to_datetime(raw, unit=unit, utc=True))


# --------------------------------------------------------------------------
# 1-minute klines
# --------------------------------------------------------------------------

def _parse_klines(payload: bytes) -> pd.DataFrame:
    df = _read_csv(payload, KLINE_COLUMNS)
    df.index = _to_datetime(df["open_time"])
    df.index.name = "time"
    df = df[PRICE_COLUMNS].astype("float64")
    return df[~df.index.duplicated()].sort_index()


def download_month(symbol: str, month: str, interval: str = "1m", cache_dir: Path | str = DEFAULT_CACHE) -> pd.DataFrame:
    """One calendar month of perp klines, e.g. ``download_month("BTCUSDT", "2024-01")``.

    The monthly archive is used when it exists. A month that has ended but is not yet
    published as one file is assembled from the daily files.
    """
    cache = Path(cache_dir) / f"klines-{interval}"
    cache.mkdir(parents=True, exist_ok=True)
    cached = cache / f"{symbol}-{interval}-{month}.parquet"
    if cached.exists():
        return pd.read_parquet(cached)
    try:
        df = _parse_klines(_fetch_checked(f"{ARCHIVE}/monthly/klines/{symbol}/{interval}/{symbol}-{interval}-{month}.zip"))
    except FileNotFoundError:
        period = pd.Period(month, freq="M")
        if period.end_time.tz_localize("UTC") >= pd.Timestamp.now(tz="UTC").floor("D"):
            raise FileNotFoundError(f"{symbol} {month}: the month has not ended yet.") from None
        days = pd.date_range(period.start_time, period.end_time.floor("D"), freq="D").strftime("%Y-%m-%d")
        url = f"{ARCHIVE}/daily/klines/{symbol}/{interval}/{symbol}-{interval}-{{}}.zip"
        df = pd.concat([_parse_klines(_fetch_checked(url.format(d))) for d in days])   # FileNotFoundError if the symbol has none
    df.to_parquet(cached)
    return df


def load_perp(
    symbol: str = "BTCUSDT",
    start: str = FIRST_MONTH,
    end: str = SERIES_END,
    interval: str = "1m",
    holdout: bool = False,
    cache_dir: Path | str = DEFAULT_CACHE,
    verbose: bool = True,
    skip_listing_days: int = 7,
) -> pd.DataFrame:
    """Perp klines for every month from ``start`` to ``end`` inclusive (``YYYY-MM``), indexed by bar open time.

    Months before the listing are skipped, so ``start`` can be set earlier than the
    listing. A missing month after the first available one is an error. When the
    range reaches back to the listing, the first ``skip_listing_days`` full days are
    dropped, as in the jumps series: the days around a listing are not a market.

    Nothing from 1 June 2026 on is returned unless ``holdout=True``.
    """
    _guard(end, holdout)
    months = pd.period_range(start, end, freq="M").strftime("%Y-%m")
    progress = verbose and sys.stdout.isatty()           # keep executed notebooks free of progress lines
    frames, skipped = [], 0
    for month in months:
        if progress:
            print(f"{symbol} {interval} {month}", end="\r")
        try:
            frames.append(download_month(symbol, month, interval, cache_dir))
        except FileNotFoundError:
            if frames:
                raise
            skipped += 1
    if not frames:
        raise FileNotFoundError(f"No {symbol} perp {interval} archive between {start} and {end}.")
    df = pd.concat(frames).sort_index()
    df = df[df.index < _cutoff(holdout)]
    first = df.index[0]
    at_listing = skipped > 0 or first > first.floor("D").replace(day=1) + pd.Timedelta(hours=1)
    if at_listing and skip_listing_days:
        df = df[df.index >= first.ceil("D") + pd.Timedelta(days=skip_listing_days)]
    if verbose:
        note = f", the first {skip_listing_days} days after listing left out" if at_listing and skip_listing_days else ""
        print(f"{symbol} perp {interval}: {len(frames)} months loaded, {df.index[0]:%Y-%m-%d} to {df.index[-1]:%Y-%m-%d}{note}")
    return df


def minute_close(bars: pd.DataFrame) -> pd.Series:
    """Closing prices on a complete 1-minute grid, stamped at the close of each bar.

    Minutes with no bar (exchange maintenance) carry the last price forward, so the
    move over a gap lands in one step, as it would for a position held through it.
    """
    close = bars["close"].copy()
    close.index = close.index + pd.Timedelta(minutes=1)
    grid = pd.date_range(close.index[0], close.index[-1], freq="1min")
    return close.reindex(grid).ffill().rename("close")


# --------------------------------------------------------------------------
# Funding rates
# --------------------------------------------------------------------------

def download_funding_month(symbol: str, month: str, cache_dir: Path | str = DEFAULT_CACHE) -> pd.DataFrame:
    """One month of funding payments: ``rate`` (per interval, positive when longs pay) and ``interval_hours``."""
    cache = Path(cache_dir) / "fundingRate"
    cache.mkdir(parents=True, exist_ok=True)
    cached = cache / f"{symbol}-fundingRate-{month}.parquet"
    if cached.exists():
        return pd.read_parquet(cached)
    raw = _read_csv(_fetch_checked(f"{ARCHIVE}/monthly/fundingRate/{symbol}/{symbol}-fundingRate-{month}.zip"),
                    ["calc_time", "funding_interval_hours", "last_funding_rate"])
    df = pd.DataFrame({"rate": raw["last_funding_rate"].astype("float64").to_numpy(),
                       "interval_hours": raw["funding_interval_hours"].astype("float64").to_numpy()},
                      index=_to_datetime(raw["calc_time"]).floor("s").rename("time"))
    df = df[~df.index.duplicated()].sort_index()
    df.to_parquet(cached)
    return df


def load_funding(
    symbol: str = "BTCUSDT",
    start: str = FIRST_MONTH,
    end: str = SERIES_END,
    holdout: bool = False,
    cache_dir: Path | str = DEFAULT_CACHE,
) -> pd.DataFrame:
    """Every funding payment from ``start`` to ``end`` inclusive, indexed by payment time (UTC).

    ``rate`` is the rate of one payment, as a fraction of notional: a long position of
    notional ``N`` pays ``N * rate`` at that time (receives it when the rate is negative).
    The interval between payments is in ``interval_hours`` and is not always eight hours.
    """
    _guard(end, holdout)
    frames = []
    for month in pd.period_range(start, end, freq="M").strftime("%Y-%m"):
        try:
            frames.append(download_funding_month(symbol, month, cache_dir))
        except FileNotFoundError:
            if frames:
                raise
    if not frames:
        raise FileNotFoundError(f"No {symbol} funding archive between {start} and {end}.")
    df = pd.concat(frames).sort_index()
    return df[df.index < _cutoff(holdout)]


# --------------------------------------------------------------------------
# Aggregated trades (tick data)
# --------------------------------------------------------------------------

def _listing(prefix: str, timeout: int = 60) -> list[tuple[str, int]]:
    """``(key, size in bytes)`` of every file in the archive under ``prefix``."""
    out, marker = [], ""
    while True:
        page = _fetch(f"{LISTING_URL}?prefix={prefix}" + (f"&marker={marker}" if marker else ""), timeout).decode()
        out += [(k, int(s)) for k, s in re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", page)]
        if "<IsTruncated>true</IsTruncated>" not in page:
            return out
        marker = re.findall(r"<Key>([^<]+)</Key>", page)[-1]


def tick_archive_size(symbols: list[str], start: str = FIRST_MONTH, end: str = SERIES_END) -> pd.DataFrame:
    """Size of the monthly aggTrades archives, zipped, before anything is downloaded."""
    rows = {}
    for symbol in symbols:
        files = [(k, s) for k, s in _listing(f"data/futures/um/monthly/aggTrades/{symbol}/")
                 if k.endswith(".zip") and re.search(r"-(\d{4}-\d{2})\.zip$", k)]
        months = {re.search(r"-(\d{4}-\d{2})\.zip$", k).group(1): s for k, s in files}
        kept = {m: s for m, s in months.items() if start <= m <= end}
        rows[symbol] = {"months": len(kept), "first": min(kept) if kept else None,
                        "zipped (GB)": sum(kept.values()) / 1e9}
    return pd.DataFrame(rows).T


def download_agg_trades_month(symbol: str, month: str, cache_dir: Path | str = DEFAULT_CACHE) -> list[Path]:
    """Download one month of aggregated trades and store it as one parquet file per UTC day.

    A month of BTC trades is about a gigabyte zipped, so the archive is read in chunks
    and never held in memory as one table. Returns the paths of the daily files.
    """
    folder = Path(cache_dir) / "aggTrades" / symbol
    folder.mkdir(parents=True, exist_ok=True)
    done = folder / f".{symbol}-aggTrades-{month}.done"
    period = pd.Period(month, freq="M")
    paths = [folder / f"{symbol}-aggTrades-{d:%Y-%m-%d}.parquet"
             for d in pd.date_range(period.start_time, period.end_time.floor("D"), freq="D")]
    if done.exists():
        return [p for p in paths if p.exists()]
    payload = _fetch_checked(f"{ARCHIVE}/monthly/aggTrades/{symbol}/{symbol}-aggTrades-{month}.zip", timeout=900)
    pending: dict[str, list[pd.DataFrame]] = {}
    with zipfile.ZipFile(io.BytesIO(payload)) as zf, zf.open(zf.namelist()[0]) as fh:
        for k, raw in enumerate(pd.read_csv(fh, header=None, names=AGG_COLUMNS, chunksize=5_000_000, low_memory=False)):
            if k == 0 and not str(raw.iloc[0, 0]).isdigit():
                raw = raw.iloc[1:]
            stamp = raw["time"].astype("int64").to_numpy()
            if stamp[0] < 10**14:                                # milliseconds: store microseconds, as the jumps series does
                stamp = stamp * 1000
            chunk = pd.DataFrame({
                "time_us": stamp,
                "price": raw["price"].astype("float64").to_numpy(),
                "qty": raw["qty"].astype("float64").to_numpy(),
                "buyer_maker": raw["is_buyer_maker"].astype(str).str.lower().eq("true").to_numpy(),
            })
            day = pd.to_datetime(chunk["time_us"], unit="us").dt.strftime("%Y-%m-%d")
            for label, part in chunk.groupby(day.to_numpy(), sort=True):
                pending.setdefault(label, []).append(part)
            for label in sorted(pending)[:-1]:                   # every day but the last is complete
                pd.concat(pending.pop(label)).to_parquet(folder / f"{symbol}-aggTrades-{label}.parquet", index=False)
    for label, parts in pending.items():
        pd.concat(parts).to_parquet(folder / f"{symbol}-aggTrades-{label}.parquet", index=False)
    done.touch()
    return [p for p in paths if p.exists()]


def _agg_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Aggregated trades in the stored layout: microsecond stamps, price, quantity, taker side."""
    stamp = raw["time"].astype("int64").to_numpy()
    if stamp[0] < 10**14:                                        # milliseconds: store microseconds
        stamp = stamp * 1000
    return pd.DataFrame({
        "time_us": stamp,
        "price": raw["price"].astype("float64").to_numpy(),
        "qty": raw["qty"].astype("float64").to_numpy(),
        "buyer_maker": raw["is_buyer_maker"].astype(str).str.lower().eq("true").to_numpy(),
    })


def load_agg_trades_day(symbol: str, day: str, holdout: bool = False, cache_dir: Path | str = DEFAULT_CACHE) -> pd.DataFrame:
    """One UTC day of aggregated trades (``YYYY-MM-DD``), from the daily archive.

    For work that needs a few days of ticks, not whole months: the daily file is a
    fraction of the monthly one. Stored in the same place and layout as the monthly
    download, so either one serves the other.
    """
    _guard(day[:7], holdout)
    folder = Path(cache_dir) / "aggTrades" / symbol
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{symbol}-aggTrades-{day}.parquet"
    if not path.exists():
        payload = _fetch_checked(f"{ARCHIVE}/daily/aggTrades/{symbol}/{symbol}-aggTrades-{day}.zip", timeout=900)
        _agg_frame(_read_csv(payload, AGG_COLUMNS)).to_parquet(path, index=False)
    return pd.read_parquet(path)


def iter_agg_trades(
    symbol: str,
    start: str,
    end: str,
    holdout: bool = False,
    cache_dir: Path | str = DEFAULT_CACHE,
    workers: int = 2,
) -> Iterator[tuple[pd.Timestamp, pd.DataFrame]]:
    """Yield ``(day, trades)`` for every UTC day from ``start`` to ``end`` inclusive (``YYYY-MM-DD``).

    Missing months are downloaded first. Trades have columns ``time_us``
    (microseconds since the epoch, UTC), ``price``, ``qty`` and ``buyer_maker``
    (True when the taker sold), in exchange order. Trades show prices and sizes,
    not the order book: depth is not observable from them.
    """
    _guard(end, holdout)
    days = pd.date_range(start, end, freq="D")
    months = sorted({d.strftime("%Y-%m") for d in days})
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(lambda m: download_agg_trades_month(symbol, m, cache_dir), months))
    folder = Path(cache_dir) / "aggTrades" / symbol
    for day in days:
        path = folder / f"{symbol}-aggTrades-{day:%Y-%m-%d}.parquet"
        if path.exists():
            yield day.tz_localize("UTC"), pd.read_parquet(path)


def trades_to_bars(trades: pd.DataFrame, every: str = "1s") -> pd.DataFrame:
    """Open, high, low, close and volume at a sub-minute horizon (``"1s"``, ``"5s"``, ``"10s"``, ``"30s"``).

    Bars are stamped at their open. Intervals with no trade are left out; take
    ``close.ffill()`` on a full grid to hold the last price through them.
    """
    time_index = pd.DatetimeIndex(pd.to_datetime(trades["time_us"].to_numpy(), unit="us", utc=True))
    px = pd.Series(trades["price"].to_numpy(), index=time_index)
    grouped = px.resample(every)
    bars = pd.DataFrame({"open": grouped.first(), "high": grouped.max(), "low": grouped.min(), "close": grouped.last(),
                         "volume": pd.Series(trades["qty"].to_numpy(), index=time_index).resample(every).sum(),
                         "n_trades": grouped.count()})
    return bars[bars["n_trades"] > 0]


# --------------------------------------------------------------------------
# The risk-free yield: 13-week Treasury bills
# --------------------------------------------------------------------------

TREASURY_AUCTIONS = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"


def load_tbill(start: str = FIRST_MONTH, end: str = SERIES_END, holdout: bool = False,
               cache_dir: Path | str = DEFAULT_CACHE) -> pd.Series:
    """The yield of the 13-week Treasury bill at each weekly auction, as a fraction a year.

    Source: the US Treasury's auction results (Fiscal Data API, no key), the high
    investment rate, a bond-equivalent yield. Indexed by issue date, from which the
    yield is earned. A tokenized money market fund holds bills like these, so this is
    the yield of the cash before the fund's fee. Stops before the holdout like the perp
    loaders.
    """
    import json

    _guard(end, holdout)
    cache = Path(cache_dir).parent / "treasury" / "bills-13w.parquet"
    if cache.exists():
        df = pd.read_parquet(cache)
    else:
        rows, page = [], 1
        while True:
            url = (f"{TREASURY_AUCTIONS}?filter=security_term:eq:13-Week,auction_date:gte:2019-01-01"
                   f"&fields=auction_date,issue_date,high_investment_rate&sort=auction_date"
                   f"&page%5Bsize%5D=1000&page%5Bnumber%5D={page}")
            payload = json.loads(_fetch(url))
            rows += payload["data"]
            if page >= payload["meta"]["total-pages"]:
                break
            page += 1
        df = pd.DataFrame(rows)
        df = df[df["high_investment_rate"] != "null"]
        df = pd.DataFrame({"issue_date": pd.to_datetime(df["issue_date"], utc=True),
                           "rate": df["high_investment_rate"].astype(float) / 100})
        df = df.groupby("issue_date")["rate"].mean().to_frame()      # cash-management bills can share a date
        cache.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(cache)
    rate = df["rate"]
    first = pd.Timestamp(start + "-01", tz="UTC") - pd.Timedelta(days=14)       # the bill in force on the first day
    return rate[(rate.index >= first) & (rate.index < _cutoff(holdout))]


def cash_rate_per_bar(index: pd.DatetimeIndex, tbill: pd.Series) -> np.ndarray:
    """The bill yield in force at each bar, as the simple return of one minute (365-day year)."""
    y = tbill.reindex(index, method="ffill").to_numpy()
    return np.nan_to_num(y) / (365 * 24 * 60)


# --------------------------------------------------------------------------
# A universe of perps, chosen by rule
# --------------------------------------------------------------------------

INDEX_PRODUCTS = {"DEFIUSDT", "BTCDOMUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT"}      # index contracts, not coins


def _prefixes(prefix: str) -> list[str]:
    """The sub-folders of ``prefix`` in the archive."""
    out, marker = [], ""
    while True:
        page = _fetch(f"{LISTING_URL}?delimiter=/&prefix={prefix}" + (f"&marker={marker}" if marker else "")).decode()
        out += re.findall(r"<Prefix>([^<]+)</Prefix>", page)
        if "<IsTruncated>true</IsTruncated>" not in page:
            return [p for p in out if p != prefix]
        marker = re.findall(r"<(?:Key|Prefix)>([^<]+)</(?:Key|Prefix)>", page)[-1]


def perp_listing(cache_dir: Path | str = DEFAULT_CACHE, refresh: bool = False) -> pd.DataFrame:
    """Every USDT-margined perp in the archive with its first and last month of daily klines.

    Delisted perps stay in the archive, so this is the listing as of today, survivors and
    the dead. Cached under ``data/``; ``refresh=True`` lists the archive again.
    """
    cache = Path(cache_dir) / "perp-listing.parquet"
    if cache.exists() and not refresh:
        return pd.read_parquet(cache)
    symbols = [p.rstrip("/").split("/")[-1] for p in _prefixes("data/futures/um/monthly/klines/")]
    perps = [s for s in symbols if s.isascii() and s.endswith("USDT") and "_" not in s]

    def months(s):
        keys = _listing(f"data/futures/um/monthly/klines/{s}/1d/")
        ms = sorted(re.findall(r"-(\d{4}-\d{2})\.zip$", k)[0] for k, _ in keys if k.endswith(".zip"))
        return (s, ms[0], ms[-1]) if ms else None

    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = [r for r in pool.map(months, perps) if r]
    df = pd.DataFrame(rows, columns=["symbol", "first_month", "last_month"]).set_index("symbol").sort_index()
    df.to_parquet(cache)
    return df


def perp_universe(listed_by: str, volume_from: str, volume_to: str, n: int = 10, holdout: bool = False) -> pd.DataFrame:
    """The ``n`` perps with the largest dollar volume from ``volume_from`` to ``volume_to`` (``YYYY-MM``),
    among those listed by ``listed_by`` and still trading at ``volume_to``. Index contracts are left out.

    Returns the dollar volume in billions and the first month of each, largest first.
    """
    _guard(volume_to, holdout)
    listing = perp_listing()
    pool = listing[(listing["first_month"] <= listed_by) & (listing["last_month"] >= volume_to)
                   & ~listing.index.isin(INDEX_PRODUCTS)]
    months = [p.strftime("%Y-%m") for p in pd.period_range(volume_from, volume_to, freq="M")]

    def volume(s):
        try:
            return s, sum(download_month(s, m, "1d")["quote_volume"].sum() for m in months)
        except FileNotFoundError:
            return s, np.nan

    with ThreadPoolExecutor(max_workers=8) as pool_:
        vol = dict(pool_.map(volume, pool.index))
    out = pd.DataFrame({"Dollar volume (billion)": pd.Series(vol) / 1e9, "Listed": pool["first_month"]}).dropna()
    return out.sort_values("Dollar volume (billion)", ascending=False).head(n)
