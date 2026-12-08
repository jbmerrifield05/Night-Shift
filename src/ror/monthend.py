"""Sleeve B: front-running calendar rebalancing of 60/40 funds.

Harvey, Mazzoleni & Melone ("The Unintended Consequences of Rebalancing"): a fund
that rebalances a 60/40 mix at month-end must sell equities/buy bonds when stocks
have outperformed bonds since the last rebalance (and the reverse). The price
pressure is concentrated in the last ~5 trading days of the month.

Signal at the close of day d-1 (only past data):
    drift(d-1) = 0.6 (1+R_eq) / [0.6 (1+R_eq) + 0.4 (1+R_bd)] - 0.6
    R = cumulative return since the previous month-end close.
Position held from close d-1 to close d, only if d is one of the last ME_DAYS
trading days of its month:
    short equity / long bonds when drift > 0  (stocks overweight -> funds sell stocks)
    size ~ -drift / sd(drift), legs vol-matched: r_spread = r_eq - h * r_bd,
    h = sd_60(r_eq) / sd_60(r_bd).
Execution: both legs via market-on-close orders (closing auction).
The exchange calendar is published in advance, so knowing which days are the
last five of the month is not look-ahead.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import AUCTION_SLIP_BP, MAX_GROSS, ME_BOND, ME_DAYS, ME_EQUITY, SLEEVE_VOL
from .data import rolling_vol


def monthend_sleeve(daily: dict, eq=ME_EQUITY, bd=ME_BOND, days=ME_DAYS, vol_target=SLEEVE_VOL,
                    cost_bp=AUCTION_SLIP_BP + 0.5, max_gross=MAX_GROSS, include_first_day=False,
                    px_signal: pd.DataFrame | None = None) -> dict:
    """px_signal: prices at ~15:45 (date x [eq, bd]). The live bot must send its
    market-on-close orders before 15:50, so it measures the drift at 15:45, not at
    the close. Passing these prices makes the backtest use exactly that information."""
    C = daily["close"][[eq, bd]].dropna()
    r = C.pct_change()
    idx = C.index
    month = pd.Series(idx.to_period("M"), index=idx)
    rank_from_end = month.groupby(month).cumcount(ascending=False)           # 0 = last trading day
    is_month_end = rank_from_end == 0

    # close of the previous month-end, carried forward through the current month
    ref = C.where(is_month_end).shift(1).ffill()
    P = C if px_signal is None else px_signal[[eq, bd]].reindex(idx).fillna(C)
    cum = P / ref - 1                                                         # through 15:45 (or close) of day t
    drift = 0.6 * (1 + cum[eq]) / (0.6 * (1 + cum[eq]) + 0.4 * (1 + cum[bd])) - 0.6
    drift_lag = drift.shift(1)                                                # known before the close of d-1
    sd = drift.rolling(756, min_periods=126).std().shift(1)
    sig = (-drift_lag / sd).clip(-2, 2) / 2                                   # in [-1, 1]

    active = rank_from_end < days
    if include_first_day:                                                     # residual push on day 1
        active = active | (rank_from_end.shift(1) == 0)
    sig = sig.where(active, 0.0)

    h = rolling_vol(r[eq], 60) / rolling_vol(r[bd], 60)
    spread = r[eq] - h * r[bd]
    sp_vol = rolling_vol(spread, 60)
    # scale so the sleeve runs ~vol_target per year counting only active days
    frac_active = days / 21.0
    k = (vol_target / np.sqrt(252 * frac_active)) / sp_vol
    w_eq = sig * k
    w_bd = -sig * k * h
    gross = w_eq.abs() + w_bd.abs()
    cap = (max_gross / gross).clip(upper=1.0)
    w_eq, w_bd = w_eq * cap, w_bd * cap

    pnl = w_eq * r[eq] + w_bd * r[bd]
    turn = w_eq.diff().abs() + w_bd.diff().abs()                              # traded at the close
    net = (pnl - turn * cost_bp * 1e-4).dropna()
    first = sd.first_valid_index()
    net = net.loc[first:]
    return {"net": net, "gross": pnl.loc[first:], "w_eq": w_eq, "w_bd": w_bd, "drift": drift,
            "active": active, "signal": sig}


def live_target(close_hist: pd.DataFrame, p_now: pd.Series, rank_today: int, eq=ME_EQUITY, bd=ME_BOND,
                days=ME_DAYS, vol_target=SLEEVE_VOL, max_gross=MAX_GROSS, today=None) -> dict:
    """Weights (fraction of NAV) to hold from today's close to tomorrow's close.

    Same rule as `monthend_sleeve`, evaluated for one day in the live bot:
      close_hist : daily closes through YESTERDAY (date x [eq, bd]), >= 3 years
      p_now      : prices at ~15:45 today
      rank_today : trading days left in the month after today (0 = today is month-end)
    Tomorrow is one of the last `days` trading days iff 1 <= rank_today <= days.
    """
    Cc = close_hist[[eq, bd]].dropna()
    idx = Cc.index
    today = pd.Timestamp(today) if today is not None else pd.Timestamp.today().normalize()
    month = pd.Series(idx.to_period("M"), index=idx)
    is_me = month != month.shift(-1)
    is_me.iloc[-1] = idx[-1].to_period("M") != today.to_period("M")
    ref_hist = Cc.where(is_me).shift(1).ffill()
    cum = Cc / ref_hist - 1
    drift_hist = 0.6 * (1 + cum[eq]) / (0.6 * (1 + cum[eq]) + 0.4 * (1 + cum[bd])) - 0.6
    sd = drift_hist.iloc[-756:].std()

    ref = Cc[is_me].iloc[-1] if is_me.any() else Cc.iloc[0]           # last completed month-end close
    c = p_now[[eq, bd]] / ref - 1
    drift = 0.6 * (1 + c[eq]) / (0.6 * (1 + c[eq]) + 0.4 * (1 + c[bd])) - 0.6
    active = 1 <= rank_today <= days
    sig = float(np.clip(-drift / sd, -2, 2) / 2) if (active and sd > 0) else 0.0

    r = Cc.pct_change().iloc[-60:]
    h = r[eq].std() / r[bd].std()
    sp_vol = (r[eq] - h * r[bd]).std()
    k = (vol_target / np.sqrt(252 * days / 21.0)) / sp_vol
    w_eq, w_bd = sig * k, -sig * k * h
    gross = abs(w_eq) + abs(w_bd)
    if gross > max_gross:
        w_eq, w_bd = w_eq * max_gross / gross, w_bd * max_gross / gross
    return {"w": {eq: w_eq, bd: w_bd}, "drift": float(drift), "signal": sig, "active": active,
            "rank_today": rank_today, "sd": float(sd), "h": float(h)}
