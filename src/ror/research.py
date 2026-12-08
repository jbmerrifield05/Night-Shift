"""Evidence and robustness: predictive regressions, walk-forward, multiple testing, capacity."""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

from .backtest import eod_sleeve
from .metrics import nw_tstat, sharpe


# ----------------------------------------------------------- predictive regressions
def predictive_reg(y: pd.Series, x: pd.Series, lags=5) -> dict:
    d = pd.concat([y, x], axis=1).dropna()
    if len(d) < 60:
        return {"beta": np.nan, "t": np.nan, "R2 (%)": np.nan, "N": len(d)}
    res = sm.OLS(d.iloc[:, 0], sm.add_constant(d.iloc[:, 1])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return {"beta": res.params.iloc[1], "t": res.tvalues.iloc[1], "R2 (%)": res.rsquared * 100, "N": int(res.nobs)}


def regression_table(panel: dict, symbols, entry="15:30", y="lh", periods=None) -> pd.DataFrame:
    """r_LH on r_ROD per ETF (and per sub-period)."""
    rows = []
    periods = periods or {"Full": (None, None)}
    for s in symbols:
        for name, (a, b) in periods.items():
            yy = panel[f"{y}_{entry}"][s].loc[a:b] if y == "lh" else panel[y][s].loc[a:b]
            xx = panel[f"rod_{entry}"][s].loc[a:b]
            rows.append({"ETF": s, "Period": name, **predictive_reg(yy, xx)})
    return pd.DataFrame(rows)


def bucket_means(panel: dict, symbols, entry="15:30", n=10) -> pd.DataFrame:
    """Mean last-half-hour and next-overnight return (bp) by decile of the standardised signal."""
    from .signals import zscore
    z = zscore(panel[f"rod_{entry}"][symbols]).stack()
    lh = panel[f"lh_{entry}"][symbols].stack()
    nx = panel["next_on"][symbols].stack()
    d = pd.concat({"z": z, "lh": lh, "next_on": nx}, axis=1).dropna()
    d["bucket"] = pd.qcut(d["z"], n, labels=False) + 1
    g = d.groupby("bucket")
    out = pd.DataFrame({"z_mid": g["z"].mean(), "LH (bp)": g["lh"].mean() * 1e4,
                        "LH se (bp)": g["lh"].std() / np.sqrt(g.size()) * 1e4,
                        "Next overnight (bp)": g["next_on"].mean() * 1e4, "N": g.size()})
    return out


# ----------------------------------------------------------- walk-forward (Week 4)
GRID = {"entry": ["15:30", "15:45"], "kind": ["linear", "sign"], "k": [0.0, 0.5, 1.0]}


def grid_returns(panel, symbols, grid=GRID) -> dict:
    out = {}
    for e, kind, k in itertools.product(grid["entry"], grid["kind"], grid["k"]):
        out[(e, kind, k)] = eod_sleeve(panel, symbols, entry=e, kind=kind, k=k)["net"]
    return out


def walk_forward(rets: dict, first_test_year: int, last_year: int, mode="anchored", train_years=3) -> dict:
    """mode: anchored (growing window), rolling (last `train_years`), standard (1y train -> next 1y)."""
    oos, rows = [], []
    for y in range(first_test_year, last_year + 1):
        if mode == "anchored":
            a = None
        elif mode == "rolling":
            a = str(y - train_years)
        else:
            a = str(y - 1)
        b = str(y - 1)
        is_sr = {p: sharpe(r.loc[a:b]) for p, r in rets.items()}
        best = max(is_sr, key=lambda p: -np.inf if np.isnan(is_sr[p]) else is_sr[p])
        test = rets[best].loc[str(y)]
        oos.append(test)
        rows.append({"Test year": y, "Chosen": f"{best[0]} {best[1]} k={best[2]}",
                     "IS Sharpe": is_sr[best], "OOS Sharpe": sharpe(test)})
    tab = pd.DataFrame(rows)
    tab["WFE"] = tab["OOS Sharpe"] / tab["IS Sharpe"]
    r = pd.concat(oos)
    return {"table": tab, "oos": r, "WFE": float(tab["OOS Sharpe"].mean() / tab["IS Sharpe"].mean()),
            "CR": float((tab["OOS Sharpe"] > 0).mean()), "OOS Sharpe": sharpe(r)}


# ----------------------------------------------------------- multiple testing (Week 4)
def multiple_testing(series: dict, alpha=0.05) -> pd.DataFrame:
    from scipy import stats
    rows = []
    for name, r in series.items():
        r = r.dropna()
        t = nw_tstat(r)
        p = 2 * (1 - stats.norm.cdf(abs(t))) if np.isfinite(t) else 1.0
        rows.append({"Test": name, "Sharpe": sharpe(r), "t (NW)": t, "p": p})
    df = pd.DataFrame(rows)
    for m, lab in [("bonferroni", "Bonferroni"), ("fdr_bh", "BH"), ("fdr_by", "BY")]:
        df[lab] = multipletests(df["p"].values, alpha=alpha, method=m)[0]
    df["t > 3 (HLZ)"] = df["t (NW)"] > 3
    return df.sort_values("t (NW)", ascending=False)


# ----------------------------------------------------------- capacity (Weeks 2, 4, 5)
def capacity_curve(panel, symbols, aums=(1e6, 1e7, 5e7, 1e8, 2.5e8, 5e8, 1e9, 2e9, 5e9), **kw) -> pd.DataFrame:
    rows = []
    for a in aums:
        res = eod_sleeve(panel, symbols, aum=a, **kw)
        r = res["net"]
        rows.append({"AUM ($)": a, "Net Sharpe": sharpe(r), "Net ann. return": r.mean() * 252,
                     "Ann. $ P&L": r.mean() * 252 * a, "Impact+cost (bp/day)": res["cost"].mean() * 1e4})
    return pd.DataFrame(rows)
