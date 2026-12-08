"""Sleeve A: end-of-day flow momentum, and the sleeve-combination layer.

Timeline of one trading day (all decisions use information available at the time):

    15:30  signal z = (P_15:30 / C_{t-1} - 1) / sd_60      (sd uses data through t-1)
    15:30  enter with marketable limit orders  -> pay half-spread
    15:31  queue market-on-close (TIF = CLS) to flatten -> exit at the official close,
           no spread, small auction-slippage allowance
    16:00  flat. Nothing is carried overnight (the push is temporary and reverts).

Sizing: equal risk per ETF (1 / sd_60 of its 30-minute return), then the whole
sleeve is scaled to a 10% annual vol target with its own trailing 60-day vol
(lagged), with a hard cap on gross intraday notional.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import AUCTION_SLIP_BP, COMMISSION_BP, HALF_SPREAD_BP, MAX_GROSS, PORT_VOL, SLEEVE_VOL, VOL_LOOKBACK
from .data import rolling_vol
from .signals import positions, zscore

SQ252 = np.sqrt(252)


def _start_trading(net: pd.Series, lam: pd.Series) -> pd.Series:
    """Before the risk model has history the sleeve is not live; afterwards a day
    without a trade is a zero-return day."""
    first = lam.first_valid_index()
    out = net.loc[first:] if first is not None else net.iloc[0:0]
    return out.fillna(0.0)


def eod_sleeve(panel: dict, symbols: list[str], entry="15:30", kind="linear", k=0.0,
               weights: pd.DataFrame | pd.Series | None = None, vol_target=SLEEVE_VOL,
               cost_mult=1.0, aum: float | None = None, impact_y=1.0, max_gross=MAX_GROSS) -> dict:
    rod = panel[f"rod_{entry}"].reindex(columns=symbols)
    lh = panel[f"lh_{entry}"].reindex(columns=symbols)
    s = positions(zscore(rod), kind, k)
    hvol = rolling_vol(lh, VOL_LOOKBACK)
    unit = s / hvol / len(symbols)
    if weights is not None:
        unit = unit * weights
    raw = (unit * lh).sum(axis=1, min_count=1)
    lam = (vol_target / SQ252) / rolling_vol(raw.fillna(0), VOL_LOOKBACK)
    n = unit.mul(lam, axis=0)
    scale = (max_gross / n.abs().sum(axis=1)).clip(upper=1.0)
    n = n.mul(scale, axis=0)

    gross_ret = (n * lh).sum(axis=1, min_count=1)
    cost_bp = pd.Series({c: HALF_SPREAD_BP.get(c, 2.0) + AUCTION_SLIP_BP + COMMISSION_BP for c in symbols})
    tc = (n.abs() * cost_bp * 1e-4).sum(axis=1) * cost_mult
    imp = pd.Series(0.0, index=n.index)
    if aum:
        # square-root impact on entry (vs 15:30-16:00 volume) and exit (auction, same proxy)
        dv = panel["dv30"].reindex(columns=symbols).rolling(20, min_periods=10).median().shift(1)
        q = n.abs() * aum
        imp = (n.abs() * 2 * impact_y * hvol * np.sqrt(q / dv)).sum(axis=1)
    net = gross_ret - tc - imp
    return {"net": _start_trading(net, lam), "gross": _start_trading(gross_ret, lam),
            "cost": _start_trading(tc + imp, lam), "n": n, "lam": lam, "signal": s}


def combine(sleeves: dict[str, pd.Series], method="risk_parity", lookback=252, vol_target=PORT_VOL,
            max_lev=3.0) -> dict:
    """Combine sleeve return streams.

    risk_parity : weights ~ 1 / trailing vol (robust; no mean estimates - Week 3 lesson
                  that estimated means make MVO fragile and 1/N-type rules hard to beat)
    equal       : 50/50 notional
    mvo_shrunk  : max-Sharpe weights with sample means shrunk 50% to the grand mean and
                  a diagonal-shrunk covariance - reported only as a comparison
    Then the blend is scaled to the portfolio vol target with its trailing 60-day vol.
    """
    R = pd.DataFrame(sleeves).fillna(0.0)
    if method == "equal":
        w = pd.DataFrame(1.0 / R.shape[1], index=R.index, columns=R.columns)
    elif method == "risk_parity":
        iv = 1.0 / R.rolling(lookback, min_periods=60).std().shift(1)
        w = iv.div(iv.sum(axis=1), axis=0)
    elif method == "mvo_shrunk":
        rows = []
        for i in range(len(R)):
            hist = R.iloc[max(0, i - lookback):i]
            if len(hist) < 120:
                rows.append([np.nan] * R.shape[1]); continue
            mu = hist.mean(); mu = 0.5 * mu + 0.5 * mu.mean()
            S = hist.cov(); S = 0.5 * S + 0.5 * np.diag(np.diag(S))
            x = np.linalg.solve(S.values, mu.values)
            x = np.clip(x, 0, None)
            rows.append(x / x.sum() if x.sum() > 0 else np.full(R.shape[1], 1 / R.shape[1]))
        w = pd.DataFrame(rows, index=R.index, columns=R.columns)
    else:
        raise ValueError(method)
    blend = (w * R).sum(axis=1, min_count=1)
    lev = ((vol_target / SQ252) / blend.rolling(60, min_periods=40).std().shift(1)).clip(upper=max_lev)
    port = (blend * lev).dropna()
    return {"port": port, "weights": w, "lev": lev}
