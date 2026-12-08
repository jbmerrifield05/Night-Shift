"""Load the Alpaca pulls (see scripts/fetch_project_data.py) into tidy wide frames.

Conventions
-----------
* All timestamps are converted to US/Eastern. Intraday bars are labelled by their
  START time (Alpaca convention): the 15:15 15-minute bar covers 15:15-15:30, so
  its close is the last trade before 15:30.
* Only regular-session bars (09:30-16:00) are used intraday.
* Daily bars give the official open / close (auction prints).
* Prices are split- and dividend-adjusted (Adjustment.ALL) in both daily and
  intraday pulls, so returns are total returns and the two frequencies line up.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import DATA

RTH_START, RTH_END = 9 * 60 + 30, 16 * 60


def _read(dataset: str) -> pd.DataFrame:
    files = sorted((DATA / dataset).glob("*.csv.gz"))
    if not files:
        raise FileNotFoundError(f"No files in {DATA / dataset} - run scripts/fetch_project_data.py first")
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    ts = pd.to_datetime(df["timestamp"], utc=True).dt.tz_convert("America/New_York")
    df["date"] = ts.dt.tz_localize(None).dt.normalize()
    df["minute"] = ts.dt.hour * 60 + ts.dt.minute
    df = df.drop(columns="timestamp")
    return df.drop_duplicates(["symbol", "date", "minute"]).sort_values(["symbol", "date", "minute"])


def load_daily() -> dict[str, pd.DataFrame]:
    """Wide (date x symbol) frames: open, close, volume, dollar volume."""
    df = _read("daily_all")
    out = {k: df.pivot(index="date", columns="symbol", values=k) for k in ["open", "high", "low", "close", "volume"]}
    out["dvol"] = out["close"] * out["volume"]
    return out


def load_intraday(dataset: str) -> pd.DataFrame:
    """Long frame of regular-session bars with bar length attached."""
    df = _read(dataset)
    df = df[(df["minute"] >= RTH_START) & (df["minute"] < RTH_END)].copy()
    step = df.groupby("symbol")["minute"].diff()
    df.attrs["bar"] = int(step[step > 0].mode().iloc[0])
    if "vwap" not in df:
        df["vwap"] = df["close"]
    return df


def _hhmm(t: str) -> int:
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def price_at(intra: pd.DataFrame, t: str) -> pd.DataFrame:
    """Last traded price at clock time t (close of the last bar that ENDS at or before t)."""
    bar = intra.attrs["bar"]
    x = intra[intra["minute"] + bar <= _hhmm(t)]
    last = x.groupby(["date", "symbol"])["close"].last()
    return last.unstack("symbol")


def dollar_volume_between(intra: pd.DataFrame, a: str, b: str) -> pd.DataFrame:
    """Dollar volume traded in [a, b) from bars fully inside the window."""
    bar = intra.attrs["bar"]
    x = intra[(intra["minute"] >= _hhmm(a)) & (intra["minute"] + bar <= _hhmm(b))]
    dv = (x["volume"] * x["vwap"]).groupby([x["date"], x["symbol"]]).sum()
    return dv.unstack("symbol")


def last_bar_minute(intra: pd.DataFrame) -> pd.DataFrame:
    """Start minute of the last regular-session bar each day (detects half-days)."""
    return intra.groupby(["date", "symbol"])["minute"].max().unstack("symbol")


def first_bar_dates() -> pd.Series:
    """First daily bar of every symbol (used for LETF launch dates)."""
    p = DATA / "first_bar_dates.csv"
    s = pd.read_csv(p, index_col=0).iloc[:, 0]
    return pd.to_datetime(s, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()


def letf_launch_dates(daily_close: pd.DataFrame, tickers: list[str], earliest="2022-06-01") -> pd.Series:
    """Point-in-time launch date of each single-stock LETF.

    Tickers get recycled, so we take the first bar on/after `earliest` that is
    preceded by a gap of > 30 days (or by no history at all). A ticker with
    continuous history straddling `earliest` is an old security -> dropped.
    """
    out = {}
    for t in tickers:
        if t not in daily_close:
            continue
        d = daily_close[t].dropna().index
        if len(d) == 0:
            continue
        gaps = pd.Series(d[1:] - d[:-1], index=d[1:])
        starts = [d[0]] + list(gaps[gaps > pd.Timedelta(days=30)].index)
        starts = [s for s in starts if s >= pd.Timestamp(earliest)]
        if starts:
            out[t] = starts[0]
    return pd.Series(out, dtype="datetime64[ns]")


def rolling_vol(x: pd.DataFrame | pd.Series, n: int, min_frac=0.66):
    """Rolling std known at the START of day t (i.e. uses data through t-1)."""
    return x.rolling(n, min_periods=int(n * min_frac)).std().shift(1)


def ann_factor() -> float:
    return np.sqrt(252)
