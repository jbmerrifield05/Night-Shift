"""Project-wide settings: universe, leveraged-ETF map, cost assumptions, paths."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_env = __import__("os").environ.get("ROR_DATA")
# data/project inside the repo; falls back to ../data/project (the course "Trading" folder layout)
DATA = Path(_env) if _env else next((p for p in [ROOT / "data" / "project", ROOT.parent / "data" / "project"]
                                     if p.exists()), ROOT / "data" / "project")
RESULTS = ROOT / "results"
FIG = RESULTS / "figures"
TAB = RESULTS / "tables"

# ------------------------------------------------------------------ universe
# Pre-registered core universe (chosen on liquidity + presence of a large LETF
# complex, before looking at returns): broad market, tech, small caps, semis, bonds.
CORE = ["SPY", "QQQ", "IWM", "SMH", "TLT"]
# Full panel used for the cross-sectional "flow intensity" test
PANEL = ["SPY", "QQQ", "IWM", "DIA", "SMH", "SOXX", "XLK", "XLF", "XLE", "TLT", "IEF", "GLD"]

# Leveraged / inverse ETFs that rebalance in each underlying (leverage L).
# Daily rebalancing need = AUM * L * (L - 1) * r  ->  same sign as r for every L outside [0, 1].
LETF_MAP = {
    "SPY":  {"UPRO": 3, "SPXL": 3, "SPXU": -3, "SPXS": -3, "SSO": 2, "SDS": -2},
    "QQQ":  {"TQQQ": 3, "SQQQ": -3, "QLD": 2, "QID": -2},
    "IWM":  {"TNA": 3, "TZA": -3, "UWM": 2, "TWM": -2},
    "DIA":  {"UDOW": 3, "SDOW": -3},
    "SMH":  {"SOXL": 3, "SOXS": -3, "USD": 2},
    "SOXX": {"SOXL": 3, "SOXS": -3, "USD": 2},
    "XLK":  {"TECL": 3, "TECS": -3, "ROM": 2},
    "XLF":  {"FAS": 3, "FAZ": -3},
    "XLE":  {"ERX": 2, "ERY": -2},
    "TLT":  {"TMF": 3, "TMV": -3, "UBT": 2, "TBT": -2},
    "IEF":  {},
    "GLD":  {"UGL": 2, "GLL": -2},
}

# Single-stock leveraged ETFs (2x unless noted) -> underlying
SS_LETF = {
    "NVDA": {"NVDL": 2, "NVDU": 2, "NVDX": 2, "NVD": -2},
    "TSLA": {"TSLL": 2, "TSLT": 2, "TSLR": 2, "TSLZ": -2},
    "AAPL": {"AAPU": 2}, "AMZN": {"AMZU": 2}, "MSFT": {"MSFU": 2}, "META": {"METU": 2},
    "GOOGL": {"GGLL": 2}, "AMD": {"AMDL": 2}, "PLTR": {"PLTU": 2, "PTIR": 2},
    "COIN": {"CONL": 2}, "MSTR": {"MSTU": 2, "MSTX": 2, "MSTZ": -2}, "SMCI": {"SMCX": 2},
    "AVGO": {"AVL": 2}, "NFLX": {"NFXL": 2}, "MU": {"MUU": 2}, "ARM": {"ARMG": 2},
    "HOOD": {"HOOX": 2}, "INTC": {"INTW": 2},
}
CONTROLS = ["JNJ", "PG", "KO", "PEP", "MRK", "XOM", "CVX", "JPM", "HD", "MCD",
            "WMT", "UNH", "V", "MA", "COST", "ABBV"]

# ------------------------------------------------------------------ costs
# Half-spread paid on the 15:30 entry (marketable limit), in basis points.
# Conservative vs typical quoted spreads (SPY/QQQ ~0.2-0.3 bp half-spread).
HALF_SPREAD_BP = {"SPY": 0.5, "QQQ": 0.5, "IWM": 1.0, "DIA": 1.0, "SMH": 1.5, "SOXX": 2.5,
                  "XLK": 1.0, "XLF": 1.5, "XLE": 1.5, "TLT": 1.0, "IEF": 1.0, "GLD": 1.0}
AUCTION_SLIP_BP = 0.5      # exit in the closing auction: no spread, small slippage allowance
COMMISSION_BP = 0.0        # Alpaca: commission-free; SEC/TAF fees are < 0.3 bp on sells

# ------------------------------------------------------------------ strategy
ENTRY = "15:30"            # signal time / entry time (ET)
VOL_LOOKBACK = 60          # days for signal & risk scaling (always lagged one day)
SLEEVE_VOL = 0.10          # annualised vol target for each sleeve
PORT_VOL = 0.10            # annualised vol target for the combined portfolio
MAX_GROSS = 3.0            # cap on gross intraday notional / NAV (Alpaca gives 4x day-trading BP)
TRAIN_END = "2020-12-31"   # first walk-forward training window ends here

# Month-end rebalancing sleeve (Harvey, Mazzoleni & Melone)
ME_EQUITY, ME_BOND = "SPY", "IEF"
ME_DAYS = 5                # active over the last 5 trading days of each month
