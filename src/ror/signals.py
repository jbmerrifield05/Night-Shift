"""Intraday return decomposition and the end-of-day (EOD) flow signal.

For every symbol i and day t (all prices adjusted):

    r_rod(t)  = P_entry(t) / C(t-1) - 1     "rest of day": prior close -> entry time
    r_lh(t)   = C(t) / P_entry(t) - 1       "last half hour": entry -> official close
    r_on(t)   = O(t) / C(t-1) - 1           overnight
    r_fh(t)   = P_10:00(t) / C(t-1) - 1     overnight + first half hour (Gao et al. 2018)
    r_next(t) = O(t+1) / C(t) - 1           next overnight (does the push revert?)

Signal  z(t) = r_rod(t) / sd_60(r_rod)   with sd known before day t.

Leveraged-ETF rebalancing need for underlying i (Cheng & Madhavan 2009):

    Flow_i(t) = sum_j AUM_j * L_j (L_j - 1) * r_i(t)

L(L-1) is positive for every leverage outside [0, 1] (3x: 6, -3x: 12, 2x: 2, -2x: 6),
so bull AND bear funds trade in the direction of the day's move. AUM history is
not on Alpaca, so the flow-intensity proxy uses lagged 20-day LETF dollar volume
relative to the underlying's dollar volume:

    FI_i(t) = sum_j L_j (L_j - 1) * DV20_j(t-1) / DV20_i(t-1)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import data as D
from .config import LETF_MAP, VOL_LOOKBACK


def build_panel(daily: dict, intra: pd.DataFrame, symbols: list[str], entries=("15:30", "15:45")) -> dict:
    syms = [s for s in symbols if s in daily["close"].columns]
    C = daily["close"][syms]
    O = daily["open"][syms]
    Cprev = C.shift(1)
    days = D.price_at(intra, entries[0]).index
    p = {}
    for e in entries:
        Pe = D.price_at(intra, e).reindex(columns=syms)
        p[f"rod_{e}"] = (Pe / Cprev.reindex(Pe.index) - 1)
        p[f"lh_{e}"] = (C.reindex(Pe.index) / Pe - 1)
    p["on"] = (O / Cprev - 1).reindex(days)
    p["fh"] = (D.price_at(intra, "10:00").reindex(columns=syms) / Cprev.reindex(days) - 1)
    p["cc"] = (C / Cprev - 1).reindex(days)
    p["next_on"] = (O.shift(-1) / C - 1).reindex(days)
    p["next_cc"] = (C.shift(-1) / C - 1).reindex(days)
    p["dv30"] = D.dollar_volume_between(intra, "15:30", "16:00").reindex(index=days, columns=syms)
    p["dvday"] = daily["dvol"][syms].reindex(days)

    # half-days (13:00 close) and days with missing bars are removed from every series
    last_bar = D.last_bar_minute(intra).reindex(index=days, columns=syms)
    full_day = last_bar >= 15 * 60 + 30
    for k in list(p):
        p[k] = p[k].where(full_day)
    p["full_day"] = full_day
    return p


def flow_intensity(daily: dict, underlyings: list[str], window=20) -> pd.DataFrame:
    """Lagged LETF rebalancing-intensity proxy (see module docstring)."""
    dv = daily["dvol"].rolling(window, min_periods=10).mean().shift(1)
    out = {}
    for u in underlyings:
        tot = 0.0
        for etf, L in LETF_MAP.get(u, {}).items():
            if etf in dv:
                tot = tot + (L * (L - 1)) * dv[etf].fillna(0)
        out[u] = (tot / dv[u]) if not np.isscalar(tot) else pd.Series(0.0, index=dv.index)
    return pd.DataFrame(out)


def zscore(r_rod: pd.DataFrame, n=VOL_LOOKBACK) -> pd.DataFrame:
    return r_rod / D.rolling_vol(r_rod, n)


def positions(z: pd.DataFrame, kind="linear", k=0.0, cap=2.0) -> pd.DataFrame:
    """Map the standardised signal into a direction/size in [-1, 1]."""
    if kind == "sign":
        s = np.sign(z)
    elif kind == "linear":
        s = z.clip(-cap, cap) / cap
    else:
        raise ValueError(kind)
    return s.where(z.abs() > k, 0.0).where(z.notna())
