"""Sleeve N: the night shift - hold equity ETFs only from the closing auction to the opening auction.

Why it pays (the "forced flow" story)
-------------------------------------
A lot of capital MUST be flat or de-levered by 16:00:
  * Reg-T day-trading buying power is 4x intraday but only 2x overnight, so leveraged day
    traders and prop desks must cut exposure into the close;
  * intraday market makers and HFTs end the day flat by mandate;
  * leveraged/inverse ETFs dump stock into the close on down days.
They pay for immediacy at the close; whoever can carry inventory overnight is the liquidity
provider and earns a premium when the position is unwound at the open (Bogousslavsky 2021;
Lou, Polk & Skouras 2019; Hendershott, Livdan & Roesch 2020 - most of the equity premium is
earned overnight).

Rule (no estimated means, nothing fitted)
-----------------------------------------
At the close of day t:   w_i = (1 / sd60_i) / N, scaled so the basket's trailing 60-day vol of
overnight returns hits the vol target, gross capped.  All inputs known at the close of t.
Return realised at the open of t+1:  sum_i w_i * (O_i(t+1) / C_i(t) - 1).
Execution: market-on-close buy (Alpaca TIF = CLS), market-on-open sell (TIF = OPG):
both prints are auctions, so no bid-ask spread; we charge an auction-slippage allowance per side.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import AUCTION_SLIP_BP
from .data import rolling_vol

NIGHT = ["SPY", "QQQ", "IWM", "SMH"]
NIGHT_VOL = 0.10
NIGHT_MAX_GROSS = 1.5


def overnight_returns(daily: dict, symbols=NIGHT) -> pd.DataFrame:
    """Row t = return from the close of the previous trading day to the open of day t."""
    C, O = daily["close"][symbols], daily["open"][symbols]
    return O / C.shift(1) - 1


def intraday_returns(daily: dict, symbols=NIGHT) -> pd.DataFrame:
    C, O = daily["close"][symbols], daily["open"][symbols]
    return C / O - 1


def night_weights(on: pd.DataFrame, vol_target=NIGHT_VOL, max_gross=NIGHT_MAX_GROSS, n=60) -> pd.DataFrame:
    """Weights applied to row t of `on` (the night that ends at the open of t), using only
    overnight returns up to row t-1 - i.e. what is known at the close of day t-1."""
    hv = rolling_vol(on, n)
    unit = (1.0 / hv) / on.shape[1]
    raw = (unit * on).sum(axis=1, min_count=1)
    lam = (vol_target / np.sqrt(252)) / rolling_vol(raw.fillna(0), n)
    w = unit.mul(lam, axis=0)
    cap = (max_gross / w.abs().sum(axis=1)).clip(upper=1.0)
    return w.mul(cap, axis=0)


def night_sleeve(daily: dict, symbols=NIGHT, vol_target=NIGHT_VOL, slip_bp=AUCTION_SLIP_BP, max_gross=NIGHT_MAX_GROSS,
                 short_day: bool = False) -> dict:
    """Backtest. short_day=True adds the market-neutral 'night minus day' variant (short the
    same basket from open to close)."""
    on = overnight_returns(daily, symbols)
    w = night_weights(on, vol_target, max_gross)
    gross = (w * on).sum(axis=1, min_count=1)
    turn = 2 * w.abs().sum(axis=1)                       # in at the close, out at the open
    if short_day:
        idr = intraday_returns(daily, symbols)
        gross = gross - (w * idr).sum(axis=1, min_count=1)
        turn = 2 * turn
    net = gross - turn * slip_bp * 1e-4
    first = w.dropna(how="all").index.min()
    return {"net": net.loc[first:].fillna(0.0), "gross": gross.loc[first:].fillna(0.0), "w": w, "turn": turn}


def live_night_weights(daily_close: pd.DataFrame, daily_open: pd.DataFrame, symbols=NIGHT,
                       vol_target=NIGHT_VOL, max_gross=NIGHT_MAX_GROSS) -> pd.Series:
    """Weights for TONIGHT given daily bars through TODAY's open (today's close not needed).
    Same code path as the backtest: append a placeholder row for tomorrow and read its weights."""
    C, O = daily_close[symbols].copy(), daily_open[symbols].copy()
    on = O / C.shift(1) - 1
    on.loc[on.index[-1] + pd.Timedelta(days=1)] = np.nan
    return night_weights(on, vol_target, max_gross).iloc[-1].fillna(0.0)
