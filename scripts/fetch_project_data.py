#!/usr/bin/env python
"""
fetch_project_data.py  -  FIN 7053 final project data pull (Alpaca)
===================================================================

Downloads every Alpaca dataset the project research needs and saves it under
    Trading/data/project/<dataset>/<year>.csv.gz

Run it from a terminal (or a notebook cell with !python ...):
    python fetch_project_data.py

Keys are read, in order, from
    1. environment variables ALPACA_API_KEY / ALPACA_SECRET_KEY
    2. a file alpaca_keys.py next to this script containing
           API_KEY = "PK..."
           SECRET_KEY = "..."
    3. a prompt (paste them in)

Safe to re-run: chunks that already exist are skipped, so if it stops part-way
just run it again. Expect roughly 5-10 minutes on a normal connection.

Datasets
--------
daily_all     : daily bars (split + dividend adjusted), 2016 -> today, every symbol
                below. For leveraged ETFs the first bar also gives the launch date.
etf_15min     : 15-minute bars for the tradeable ETFs (intraday-momentum tests)
stock_30min   : 30-minute bars for large caps with / without single-stock
                leveraged ETFs (LETF-launch event study)
"""
import getpass
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data" / "project"
START_YEAR = 2016
END = datetime.now(timezone.utc) - timedelta(minutes=20)   # free SIP access excludes the last 15 min

# ---------------------------------------------------------------- universe
# Tradeable underlyings (ETFs)
CORE_ETFS = ["SPY", "QQQ", "IWM", "DIA", "SMH", "SOXX", "XLK", "XLF", "XLE", "TLT", "IEF", "GLD"]

# Index / sector leveraged & inverse ETFs (flow-intensity proxies, launch dates)
INDEX_LETFS = ["TQQQ", "SQQQ", "QLD", "QID", "UPRO", "SPXU", "SPXL", "SPXS", "SSO", "SDS",
               "TNA", "TZA", "UWM", "TWM", "SOXL", "SOXS", "USD", "TECL", "TECS", "ROM",
               "FAS", "FAZ", "ERX", "ERY", "TMF", "TMV", "UBT", "TBT", "UDOW", "SDOW",
               "NUGT", "DUST", "UGL", "GLL"]

# Large caps that got single-stock leveraged ETFs (2022-2025) + controls without one
LETF_STOCKS = ["NVDA", "TSLA", "AAPL", "AMZN", "MSFT", "META", "GOOGL", "AMD", "PLTR",
               "COIN", "MSTR", "SMCI", "AVGO", "NFLX", "MU", "ARM", "HOOD", "INTC"]
CONTROL_STOCKS = ["JNJ", "PG", "KO", "PEP", "MRK", "XOM", "CVX", "JPM", "HD", "MCD",
                  "WMT", "UNH", "V", "MA", "COST", "ABBV"]

# Single-stock leveraged ETFs (unknown / delisted tickers are skipped automatically)
SS_LETFS = ["TSLL", "TSLT", "TSLR", "TSLZ", "NVDL", "NVDU", "NVDX", "NVD", "AAPU", "AMZU",
            "MSFU", "METU", "GGLL", "AMDL", "PLTU", "PTIR", "CONL", "MSTU", "MSTX", "MSTZ",
            "SMCX", "AVL", "NFXL", "MUU", "ARMG", "HOOX", "INTW"]

DATASETS = [
    # name,          symbols,                                                       timeframe
    ("daily_all",   CORE_ETFS + INDEX_LETFS + LETF_STOCKS + CONTROL_STOCKS + SS_LETFS, TimeFrame.Day),
    ("etf_15min",   CORE_ETFS,                                                      TimeFrame(15, TimeFrameUnit.Minute)),
    ("stock_30min", LETF_STOCKS + CONTROL_STOCKS,                                   TimeFrame(30, TimeFrameUnit.Minute)),
]


# ---------------------------------------------------------------- helpers
def load_keys():
    k, s = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
    if k and s:
        return k, s
    kf = HERE / "alpaca_keys.py"
    if kf.exists():
        ns = {}
        exec(kf.read_text(), ns)
        if ns.get("API_KEY") and ns.get("SECRET_KEY"):
            return ns["API_KEY"], ns["SECRET_KEY"]
    print("Alpaca keys not found in env vars or alpaca_keys.py - paste them (paper keys are fine).")
    return input("API key: ").strip(), getpass.getpass("Secret key: ").strip()


FEED = {"feed": DataFeed.SIP}          # switches to IEX automatically if SIP is not allowed


def _request(client, symbols, tf, start, end):
    req = StockBarsRequest(symbol_or_symbols=symbols, timeframe=tf, start=start, end=end,
                           adjustment=Adjustment.ALL, feed=FEED["feed"])
    bars = client.get_stock_bars(req)
    df = bars.df
    return df.reset_index() if df is not None and len(df) else pd.DataFrame()


def _bad_symbol(msg):
    return any(t in msg for t in ("invalid symbol", "not found", "422", "400"))


def fetch(client, symbols, tf, start, end):
    """Fetch a block of symbols. A bad ticker makes it fall back to one-by-one;
    a network / key problem raises so that nothing half-empty is saved."""
    last = None
    for attempt in range(5):
        try:
            return _request(client, symbols, tf, start, end)
        except Exception as e:                                   # noqa: BLE001
            msg, last = str(e).lower(), e
            if FEED["feed"] == DataFeed.SIP and "subscription" in msg:
                print("   SIP feed not permitted on this account -> switching to IEX feed")
                FEED["feed"] = DataFeed.IEX
                continue
            if _bad_symbol(msg):
                break                                            # go symbol-by-symbol
            wait = 20 if ("429" in msg or "rate" in msg) else 3 * (attempt + 1)
            print(f"   retry {attempt + 1} in {wait}s: {str(e)[:100]}")
            time.sleep(wait)
    else:
        raise RuntimeError(f"giving up on {symbols[:3]}...: {last}")
    frames = []
    for s in symbols:
        try:
            frames.append(_request(client, [s], tf, start, end))
        except Exception as e:                                   # noqa: BLE001
            if not _bad_symbol(str(e).lower()):
                raise
            print(f"   skipped {s} (not available)")
    frames = [f for f in frames if len(f)]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def main():
    key, secret = load_keys()
    client = StockHistoricalDataClient(key, secret)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"Saving to {OUT}")
    t0 = time.time()
    saved_any = any(OUT.glob("*/*.csv.gz"))

    for name, symbols, tf in DATASETS:
        folder = OUT / name
        folder.mkdir(exist_ok=True)
        block = 40 if name == "daily_all" else 6          # symbols per request
        for year in range(START_YEAR, END.year + 1):
            path = folder / f"{year}.csv.gz"
            if path.exists():
                continue
            start = datetime(year, 1, 1, tzinfo=timezone.utc)
            end = min(datetime(year + 1, 1, 1, tzinfo=timezone.utc), END)
            try:
                parts = [fetch(client, symbols[i:i + block], tf, start, end)
                         for i in range(0, len(symbols), block)]
            except Exception as e:                               # noqa: BLE001
                print(f"{name:12s} {year}: FAILED ({str(e)[:120]}) - not saved, re-run later")
                if not saved_any:
                    print("\nThe very first request failed - check the keys / internet connection.")
                    return 1
                continue
            parts = [p for p in parts if len(p)]
            if not parts:
                print(f"{name:12s} {year}: no data returned - not saved")
                continue
            df = pd.concat(parts, ignore_index=True)
            df.to_csv(path, index=False, compression="gzip")
            saved_any = True
            print(f"{name:12s} {year}: {len(df):>9,} rows  ({df['symbol'].nunique() if len(df) else 0} symbols)"
                  f"  [{time.time() - t0:5.0f}s]")

    # launch dates of every leveraged ETF = first daily bar (point-in-time, no look-ahead)
    files = sorted((OUT / "daily_all").glob("*.csv.gz"))
    if not files:
        print("\nNo daily data saved - check the keys / internet connection and re-run.")
        return 1
    daily = pd.concat([pd.read_csv(p) for p in files])
    first = daily.groupby("symbol")["timestamp"].min().sort_values()
    first.to_csv(OUT / "first_bar_dates.csv")
    json.dump({"run_utc": datetime.now(timezone.utc).isoformat(), "feed": str(FEED["feed"]),
               "end_utc": END.isoformat(), "symbols_found": int(daily["symbol"].nunique())},
              open(OUT / "manifest.json", "w"), indent=2)
    print(f"\nDone in {time.time() - t0:.0f}s, feed = {FEED['feed']}. "
          f"{daily['symbol'].nunique()} symbols with daily data. Files are in {OUT}")


if __name__ == "__main__":
    sys.exit(main())
