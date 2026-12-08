"""Natural experiment: did end-of-day momentum in a stock strengthen once a
single-stock leveraged ETF on it started trading?

Design (difference-in-differences on a predictive slope)
--------------------------------------------------------
y_it = r_LH(i,t) - mean_j r_LH(j,t)        last-half-hour return, net of the day's
                                              market-wide move (date fixed effect)
x_it = z_ROD(i,t) - mean_j z_ROD(j,t)      standardised rest-of-day return, same demeaning

    y_it = sum_year b_year * x_it  +  g * x_it * Post_it  +  d * Post_it  + e_it

Post_it = 1 once stock i has a single-stock LETF (launch date = first bar of its
first LETF, point-in-time). b_year absorbs any market-wide change in the slope;
g is the extra end-of-day continuation caused by LETF rebalancing. SEs are
clustered by date. Controls are large caps that never got a single-stock LETF in
the sample. A continuous 'dose' version replaces Post with the LETF-flow intensity.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from .data import rolling_vol


def stock_panel(panel: dict, launch: pd.Series, treated: list[str], controls: list[str], entry="15:30"):
    syms = [s for s in treated + controls if s in panel[f"rod_{entry}"].columns]
    rod = panel[f"rod_{entry}"][syms]
    lh = panel[f"lh_{entry}"][syms]
    z = rod / rolling_vol(rod, 60)
    zdm = z.sub(z.mean(axis=1), axis=0)
    ydm = lh.sub(lh.mean(axis=1), axis=0) * 1e4                 # basis points
    long = pd.concat({"y": ydm.stack(), "x": zdm.stack()}, axis=1).dropna().reset_index()
    long.columns = ["date", "symbol", "y", "x"]
    long["treated"] = long["symbol"].isin(treated).astype(int)
    ld = long["symbol"].map(launch)
    long["post"] = ((long["treated"] == 1) & ld.notna() & (long["date"] >= ld)).astype(int)
    long["year"] = long["date"].dt.year.astype(str)
    return long


def did_regression(long: pd.DataFrame) -> dict:
    m = smf.ols("y ~ C(year):x + x:post + post", data=long).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(long["date"])[0]})
    return {"gamma (bp per 1 sd)": m.params["x:post"], "t": m.tvalues["x:post"],
            "pre/control slope (avg)": float(np.mean([v for k, v in m.params.items() if k.startswith("C(year)")])),
            "N": int(m.nobs), "model": m}


def event_time_slopes(long: pd.DataFrame, launch: pd.Series, freq="Q") -> pd.DataFrame:
    """Treated-minus-control slope by event quarter (for the chart)."""
    long = long.copy()
    long["q"] = long["date"].dt.to_period(freq)

    def slope(g):
        v = g["x"].var()
        return g["x"].cov(g["y"]) / v if v > 0 and len(g) > 20 else np.nan

    b = long.groupby(["symbol", "q"]).apply(slope, include_groups=False).rename("b").reset_index()
    ctrl = b[~b["symbol"].isin(launch.index)].groupby("q")["b"].mean().rename("bc")
    t = b[b["symbol"].isin(launch.index)].merge(ctrl, on="q")
    t["db"] = t["b"] - t["bc"]
    lq = t["symbol"].map(launch).dt.to_period(freq)
    t["event_q"] = [(q - l).n if pd.notna(l) else np.nan for q, l in zip(t["q"], lq)]
    out = t.groupby("event_q")["db"].agg(["mean", "std", "count"])
    out["se"] = out["std"] / np.sqrt(out["count"])
    return out.loc[-8:8]
