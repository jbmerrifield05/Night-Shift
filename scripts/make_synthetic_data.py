"""Synthetic data in the exact Alpaca schema - ONLY for testing the pipeline end to end.
It contains an injected end-of-day effect, so its 'results' mean nothing."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

out = Path(sys.argv[1] if len(sys.argv) > 1 else "data/synthetic")
rng = np.random.default_rng(7)
days = pd.bdate_range("2016-01-04", "2026-12-04")
etfs = ["SPY", "QQQ", "IWM", "DIA", "SMH", "SOXX", "XLK", "XLF", "XLE", "TLT", "IEF", "GLD"]
letfs = {"TQQQ": "2016-01-04", "SQQQ": "2016-01-04", "UPRO": "2016-01-04", "SPXU": "2016-01-04",
         "SOXL": "2016-01-04", "SOXS": "2016-01-04", "TNA": "2016-01-04", "TMF": "2016-01-04",
         "NVDL": "2022-12-13", "TSLL": "2022-08-09", "CONL": "2022-08-09"}
stocks = ["NVDA", "TSLA", "COIN", "KO", "PG", "JNJ"]


def sim(sym, start, beta_eod, vol, bar):
    d = days[days >= start]
    n_bars = 390 // bar
    rows_d, rows_i = [], []
    px = 100.0
    for i, day in enumerate(d):
        on = rng.normal(0.0002, vol * 0.4)
        o = px * (1 + on)
        r = rng.normal(0, vol / np.sqrt(n_bars), n_bars)
        path = o * np.cumprod(1 + r)
        k = n_bars - (30 // bar)
        rod = path[k - 1] / px - 1
        b = beta_eod(day)
        path[k:] = path[k - 1] * np.cumprod(1 + r[k:] + b * rod / (30 // bar))
        c = path[-1]
        v = rng.integers(1e5, 1e6, n_bars)
        et = pd.Timestamp(day).tz_localize("America/New_York")
        for j in range(n_bars):
            ts = (et + pd.Timedelta(minutes=570 + j * bar)).tz_convert("UTC")
            rows_i.append((sym, ts, path[j], path[j], path[j], path[j], int(v[j]), 10, path[j]))
        rows_d.append((sym, et.tz_convert("UTC"), o, max(o, c), min(o, c), c, int(v.sum()), 100, c))
        px = c
    cols = ["symbol", "timestamp", "open", "high", "low", "close", "volume", "trade_count", "vwap"]
    return pd.DataFrame(rows_d, columns=cols), pd.DataFrame(rows_i, columns=cols)


def save(df, name):
    (out / name).mkdir(parents=True, exist_ok=True)
    yr = pd.to_datetime(df["timestamp"]).dt.year
    for y, g in df.groupby(yr):
        g.to_csv(out / name / f"{y}.csv.gz", index=False, compression="gzip")


D, E, S = [], [], []
for s in etfs:
    d, i = sim(s, "2016-01-04", lambda t: 0.04, 0.011, 15); D.append(d); E.append(i)
for s, st in letfs.items():
    d, _ = sim(s, st, lambda t: 0.0, 0.03, 390); D.append(d)
for s in stocks:
    launch = {"NVDA": "2022-12-13", "TSLA": "2022-08-09", "COIN": "2022-08-09"}.get(s)
    f = (lambda t, L=launch: 0.06 if (L and t >= pd.Timestamp(L)) else -0.02)
    d, i = sim(s, "2016-01-04", f, 0.02, 30); D.append(d); S.append(i)
D = pd.concat(D); save(D, "daily_all"); save(pd.concat(E), "etf_15min"); save(pd.concat(S), "stock_30min")
D.groupby("symbol")["timestamp"].min().to_csv(out / "first_bar_dates.csv")
print("synthetic data written to", out)
