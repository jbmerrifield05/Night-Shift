"""Performance and risk statistics (course conventions: 252 days, Sharpe scales with sqrt(T))."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm


def nw_tstat(x: pd.Series, lags=5) -> float:
    """Newey-West t-statistic of the mean of a daily return series."""
    x = x.dropna()
    if len(x) < 30:
        return np.nan
    res = sm.OLS(x.values, np.ones(len(x))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return float(res.tvalues[0])


def max_drawdown(r: pd.Series) -> float:
    w = (1 + r.fillna(0)).cumprod()
    return float((w / w.cummax() - 1).min())


def drawdown_series(r: pd.Series) -> pd.Series:
    w = (1 + r.fillna(0)).cumprod()
    return w / w.cummax() - 1


def max_dd_duration(r: pd.Series) -> int:
    """Longest stretch (trading days) below a previous high-water mark."""
    dd = drawdown_series(r) < 0
    best = cur = 0
    for v in dd.values:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def summary(r: pd.Series, mkt: pd.Series | None = None, active: pd.Series | None = None) -> dict:
    r = r.dropna()
    mu, sd = r.mean(), r.std()
    down = r[r < 0].std()
    out = {
        "Ann. return": mu * 252,
        "Ann. vol": sd * np.sqrt(252),
        "Sharpe": mu / sd * np.sqrt(252) if sd > 0 else np.nan,
        "Sortino": mu / down * np.sqrt(252) if down and down > 0 else np.nan,
        "t-stat (NW)": nw_tstat(r),
        "Max drawdown": max_drawdown(r),
        "Max DD length (days)": max_dd_duration(r),
        "Skew": float(r.skew()),
        "Excess kurtosis": float(r.kurt()),
        "Hit rate": float((r[r != 0] > 0).mean()),
        "Days": int(len(r)),
    }
    if mkt is not None:
        m = mkt.reindex(r.index).dropna()
        y = r.reindex(m.index)
        X = sm.add_constant(m.values)
        res = sm.OLS(y.values, X).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
        out["CAPM alpha (ann.)"] = float(res.params[0] * 252)
        out["alpha t-stat"] = float(res.tvalues[0])
        out["CAPM beta"] = float(res.params[1])
        out["Corr. with SPY"] = float(np.corrcoef(y, m)[0, 1])
    return out


def sharpe(r: pd.Series) -> float:
    r = r.dropna()
    return float(r.mean() / r.std() * np.sqrt(252)) if r.std() > 0 else np.nan


def by_year(r: pd.Series) -> pd.DataFrame:
    g = r.dropna().groupby(r.dropna().index.year)
    return pd.DataFrame({"Return": g.sum(), "Vol": g.std() * np.sqrt(252),
                         "Sharpe": g.mean() / g.std() * np.sqrt(252), "Days": g.size()})


def fmt_table(d: dict) -> pd.Series:
    pct = {"Ann. return", "Ann. vol", "Max drawdown", "CAPM alpha (ann.)", "Hit rate"}
    return pd.Series({k: (f"{v:.1%}" if k in pct else (f"{v:.2f}" if isinstance(v, float) else v)) for k, v in d.items()})
