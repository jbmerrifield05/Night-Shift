#!/usr/bin/env python
"""
The Night Shift - Alpaca paper-trading bot
==========================================

Two short runs per trading day (US/Eastern):

  CLOSE run  (15:35 - 15:48)   target = overnight sleeve weights (src/ror/overnight.py)
                                       + month-end sleeve weights (src/ror/monthend.py)
                               -> market-on-close orders (TIF = CLS) for target - current.
                               Alpaca rejects CLS orders after 15:50.
  OPEN run   (09:00 - 09:27)   target = month-end sleeve only (saved by last night's run)
                               -> market-on-open orders (TIF = OPG) for target - current,
                               i.e. the overnight sleeve is sold in the opening auction.
                               Alpaca accepts OPG orders until 09:28.

The weights come from exactly the same functions the backtest uses.

Safety: paper endpoint unless --live; skips holidays and half-days; one run per mode per day
(client_order_id = ror-YYYYMMDD-<mode>-...); only touches the symbols it trades; kill switch at
-15% from the equity high-water mark (targets go to zero); gross cap per sleeve.

Usage
  python bot/live_bot.py --dry-run           print everything, send nothing
  python bot/live_bot.py                     mode picked by the clock (before noon = open)
  python bot/live_bot.py --mode close --now  run the close leg immediately (must be before 15:50 ET)

Keys: env ALPACA_API_KEY / ALPACA_SECRET_KEY, or bot/alpaca_keys.py (git-ignored) with
API_KEY = "..." and SECRET_KEY = "...".
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest, StockLatestQuoteRequest, StockLatestTradeRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import GetCalendarRequest, GetOrdersRequest, MarketOrderRequest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ror import config as cfg                                   # noqa: E402
from ror.monthend import live_target                             # noqa: E402
from ror.overnight import NIGHT, live_night_weights              # noqa: E402

ET = ZoneInfo("America/New_York")
LOG_DIR = ROOT / "logs"
STATE = LOG_DIR / "state.json"
KILL_DD = 0.15
ME = [cfg.ME_EQUITY, cfg.ME_BOND]
UNIVERSE = sorted(set(NIGHT) | set(ME))


def now_et() -> datetime:
    return datetime.now(ET)


def log(msg: str):
    print(f"{now_et():%Y-%m-%d %H:%M:%S} ET | {msg}", flush=True)


def wait_until(hh, mm, skip=False):
    target = now_et().replace(hour=hh, minute=mm, second=0, microsecond=0)
    if skip or now_et() >= target:
        return
    secs = (target - now_et()).total_seconds()
    log(f"sleeping {secs / 60:.1f} min until {target:%H:%M}")
    time.sleep(secs)


def load_keys():
    """Env vars, else bot/alpaca_keys.py, else ask (input is visible so pasting is easy to check)."""
    k, s = (os.environ.get("ALPACA_API_KEY") or "").strip(), (os.environ.get("ALPACA_SECRET_KEY") or "").strip()
    if k and s:
        return k.strip(), s.strip()
    kf = Path(__file__).with_name("alpaca_keys.py")
    if kf.exists():
        ns: dict = {}
        try:
            exec(kf.read_text(), ns)
        except Exception as e:                                          # noqa: BLE001
            print(f"bot/alpaca_keys.py could not be read ({e}) - asking again")
        if str(ns.get("API_KEY", "")).strip() and str(ns.get("SECRET_KEY", "")).strip():
            return ns["API_KEY"].strip(), ns["SECRET_KEY"].strip()
    if sys.stdin and sys.stdin.isatty():
        print("Paste your PAPER keys (saved to bot/alpaca_keys.py, which git ignores).")
        k = input("API key: ").strip()
        s = input("Secret key: ").strip()
        if k and s:
            kf.write_text(f'API_KEY = "{k}"\nSECRET_KEY = "{s}"\n')
            return k, s
    sys.exit("No Alpaca keys: set ALPACA_API_KEY / ALPACA_SECRET_KEY or fill in bot/alpaca_keys.py")


# ----------------------------------------------------------------- data
def daily_history(dc, years=4) -> dict:
    """Daily bars (split + dividend adjusted) through today's partial bar (for today's open)."""
    end = now_et() - timedelta(minutes=16)                              # free plan: SIP is 15 min delayed
    start = end - timedelta(days=365 * years + 30)
    for feed in (DataFeed.SIP, DataFeed.IEX):
        try:
            df = dc.get_stock_bars(StockBarsRequest(symbol_or_symbols=UNIVERSE, timeframe=TimeFrame.Day,
                                                    start=start, end=end, adjustment=Adjustment.ALL, feed=feed)).df
            break
        except Exception as e:                                          # noqa: BLE001
            log(f"{feed} daily bars failed ({str(e)[:80]}), trying next feed")
    df = df.reset_index()
    ts = pd.to_datetime(df["timestamp"], utc=True).dt.tz_convert("America/New_York")
    df["date"] = ts.dt.tz_localize(None).dt.normalize()
    return {k: df.pivot(index="date", columns="symbol", values=k) for k in ["open", "close"]}


def live_prices(dc, syms) -> pd.Series:
    """Mid quote from the IEX real-time feed; last trade if the quote is empty or wide."""
    q = dc.get_stock_latest_quote(StockLatestQuoteRequest(symbol_or_symbols=syms, feed=DataFeed.IEX))
    px = {}
    for s in syms:
        b, a = (float(q[s].bid_price), float(q[s].ask_price)) if s in q else (0.0, 0.0)
        if b > 0 and a > 0 and a >= b and a / b - 1 < 0.005:
            px[s] = (a + b) / 2
    missing = [s for s in syms if s not in px]
    if missing:
        t = dc.get_stock_latest_trade(StockLatestTradeRequest(symbol_or_symbols=missing, feed=DataFeed.IEX))
        for s in missing:
            if s in t:
                px[s] = float(t[s].price)
    return pd.Series(px)


def session_info(tc, today):
    """(trading day?, full day?, trading days left in the month after today)."""
    month_end = (pd.Timestamp(today) + pd.offsets.MonthEnd(0)).date()
    cal = tc.get_calendar(GetCalendarRequest(start=today, end=month_end))
    if not cal or pd.Timestamp(cal[0].date).date() != today:
        return False, False, 0
    c = cal[0].close
    c = c if isinstance(c, datetime) else datetime.combine(cal[0].date, c)
    if c.tzinfo is not None:
        c = c.astimezone(ET)
    return True, c.hour == 16, len(cal) - 1


def positions(tc) -> pd.Series:
    return pd.Series({p.symbol: float(p.qty) for p in tc.get_all_positions()}, dtype=float)


def split_cross(cur: float, tgt: float) -> list[float]:
    """Orders from cur to tgt that never flip long<->short inside one order."""
    if tgt == cur:
        return []
    if cur != 0 and np.sign(tgt) == -np.sign(cur):
        return [-cur, tgt]
    return [tgt - cur]


def send(tc, dry, sym, qty, tif, cid, note):
    side = OrderSide.BUY if qty > 0 else OrderSide.SELL
    log(f"{'DRY ' if dry else ''}{tif.value.upper()} {side.value.upper()} {abs(int(qty))} {sym}  {note}")
    if dry:
        return True
    try:
        tc.submit_order(MarketOrderRequest(symbol=sym, qty=abs(int(qty)), side=side, time_in_force=tif,
                                           client_order_id=cid))
        return True
    except Exception as e:                                              # noqa: BLE001
        log(f"   rejected: {e}")
        return False


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["open", "close", "auto"], default="auto")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--now", action="store_true", help="do not wait for the scheduled minute")
    ap.add_argument("--live", action="store_true", help="LIVE endpoint (default paper)")
    a = ap.parse_args()
    mode = a.mode if a.mode != "auto" else ("open" if now_et().hour < 12 else "close")
    dry = a.dry_run

    key, secret = load_keys()
    tc = TradingClient(key, secret, paper=not a.live)
    dc = StockHistoricalDataClient(key, secret)
    today = now_et().date()
    LOG_DIR.mkdir(exist_ok=True)
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    rec = {"date": str(today), "mode": mode, "dry_run": dry, "orders": []}

    is_open, full_day, days_left = session_info(tc, today)
    if not is_open and not dry:
        log("market closed today - nothing to do"); return
    if mode == "close" and not full_day and not dry:
        log("half-day session - standing aside"); return
    prefix = f"ror-{today:%Y%m%d}-{mode}"
    done = tc.get_orders(GetOrdersRequest(status=QueryOrderStatus.ALL, after=datetime.combine(today, datetime.min.time(), ET)))
    if any((o.client_order_id or "").startswith(prefix) for o in done) and not dry:
        log(f"{mode} leg already sent today - exiting"); return

    equity = float(tc.get_account().equity)
    state["hwm"] = max(state.get("hwm", equity), equity)
    dd = equity / state["hwm"] - 1
    kill = dd < -KILL_DD
    rec.update({"equity": equity, "hwm": state["hwm"], "drawdown": round(dd, 4), "kill_switch": kill})
    log(f"mode={mode}  equity ${equity:,.2f}  drawdown {dd:.1%}  trading days left in month after today: {days_left}")

    if mode == "close":
        wait_until(15, 35, skip=a.now or dry)
        if now_et().hour == 15 and now_et().minute >= 49 and not dry:
            log("too close to the 15:50 CLS cutoff - not trading today"); return
        hist = daily_history(dc)
        w_night = live_night_weights(hist["close"], hist["open"])
        px = live_prices(dc, UNIVERSE)
        close_hist = hist["close"].loc[: pd.Timestamp(today) - pd.Timedelta(days=1)]
        me = live_target(close_hist, px, days_left, today=pd.Timestamp(today))
        w = pd.Series(0.0, index=UNIVERSE).add(w_night, fill_value=0)
        for s, v in me["w"].items():
            w[s] = w.get(s, 0.0) + v
        if kill:
            w[:] = 0.0
            me["w"] = {k: 0.0 for k in me["w"]}
        tgt = (w * equity / px).fillna(0).round().astype(int)
        state["me_shares"] = {s: int(round(me["w"][s] * equity / px[s])) for s in ME}
        rec.update({"night_weights": w_night.round(4).to_dict(), "monthend": {k: v for k, v in me.items() if k != "w"},
                    "monthend_weights": me["w"], "prices": px.round(4).to_dict(), "target_shares": tgt.to_dict()})
        log("tonight's weights: " + ", ".join(f"{s} {w[s]:+.3f}" for s in UNIVERSE)
            + f"  | month-end active={me['active']} signal={me['signal']:+.2f}")
        tif = TimeInForce.CLS
    else:
        wait_until(9, 10, skip=a.now or dry)
        late = now_et().hour > 9 or (now_et().hour == 9 and now_et().minute >= 28)
        tgt = pd.Series({s: int(v) for s, v in state.get("me_shares", {}).items()}, dtype=int).reindex(UNIVERSE).fillna(0).astype(int)
        if kill:
            tgt[:] = 0
        rec["target_shares"] = tgt.to_dict()
        tif = TimeInForce.DAY if late else TimeInForce.OPG
        if late:
            log("after the 09:28 OPG cutoff - using regular market orders instead")

    cur = positions(tc)
    for s in UNIVERSE:
        c, t = float(cur.get(s, 0.0)), float(tgt.get(s, 0))
        for j, q in enumerate(split_cross(c, t)):
            ok = send(tc, dry, s, q, tif, f"{prefix}-{s}-{j}", f"(position {c:+.0f} -> {t:+.0f})")
            rec["orders"].append({"t": f"{now_et():%H:%M:%S}", "sym": s, "qty": int(q), "tif": tif.value, "ok": ok})
    if not rec["orders"]:
        log("already at target - no orders")

    if not dry:
        STATE.write_text(json.dumps(state, indent=2))
    (LOG_DIR / f"{today}-{mode}{'-dry' if dry else ''}.json").write_text(json.dumps(rec, indent=2, default=str))
    log("done")


if __name__ == "__main__":
    main()
