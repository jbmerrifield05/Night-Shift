"""Offline test of bot/live_bot.py: fake Alpaca clients serve the downloaded daily bars.
    python tests/test_bot_offline.py close|open"""
import os, sys, types, uuid
from datetime import datetime, time as dtime
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bot")); sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("ALPACA_API_KEY", "x"); os.environ.setdefault("ALPACA_SECRET_KEY", "y")
import live_bot as B
from ror import data as D

daily_long = pd.concat([pd.read_csv(f) for f in sorted((D.DATA / "daily_all").glob("*.csv.gz"))])
daily_long["timestamp"] = pd.to_datetime(daily_long["timestamp"], utc=True)
LAST = daily_long.sort_values("timestamp").groupby("symbol")["close"].last()


class FakeData:
    def get_stock_bars(self, req):
        a, b = pd.Timestamp(req.start), pd.Timestamp(req.end)
        a = a.tz_localize("UTC") if a.tzinfo is None else a.tz_convert("UTC")
        b = b.tz_localize("UTC") if b.tzinfo is None else b.tz_convert("UTC")
        m = daily_long["symbol"].isin(req.symbol_or_symbols) & (daily_long["timestamp"] >= a) & (daily_long["timestamp"] < b)
        return types.SimpleNamespace(df=daily_long[m].set_index(["symbol", "timestamp"]))

    def get_stock_latest_quote(self, req):
        return {s: types.SimpleNamespace(bid_price=LAST[s] * 0.9999, ask_price=LAST[s] * 1.0001) for s in req.symbol_or_symbols}

    def get_stock_latest_trade(self, req):
        return {s: types.SimpleNamespace(price=LAST[s]) for s in req.symbol_or_symbols}


class FakeTrade:
    def __init__(self, pos):
        self.pos, self.sent = pos, []

    def get_calendar(self, req):
        return [types.SimpleNamespace(date=d.date(), open=datetime.combine(d.date(), dtime(9, 30)),
                                      close=datetime.combine(d.date(), dtime(16, 0))) for d in pd.bdate_range(req.start, req.end)]

    def get_orders(self, req): return []
    def get_account(self): return types.SimpleNamespace(equity="100000")
    def get_all_positions(self): return [types.SimpleNamespace(symbol=s, qty=str(q)) for s, q in self.pos.items() if q]

    def submit_order(self, req):
        self.sent.append((req.symbol, req.side.value, req.qty, req.time_in_force.value, req.client_order_id))
        return types.SimpleNamespace(id=uuid.uuid4())


mode = sys.argv[1] if len(sys.argv) > 1 else "close"
ft = FakeTrade({"SPY": 10.0} if mode == "close" else {"SPY": 17.0, "QQQ": 12.0, "IWM": 60.0, "SMH": 9.0})
B.TradingClient = lambda *a, **k: ft
B.StockHistoricalDataClient = lambda *a, **k: FakeData()
B.LOG_DIR = ROOT / "tests" / "logs"; B.STATE = B.LOG_DIR / "state.json"
B.time.sleep = lambda s: None
sys.argv = ["live_bot.py", "--mode", mode, "--now"]
B.main()
print("orders sent:", ft.sent)
