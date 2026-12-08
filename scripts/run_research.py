"""Run the full research pipeline -> results/tables/*.csv, results/figures/*.png, results/summary.json,
results/deck_data.json (everything the deck shows).

    python scripts/run_research.py

Part 1  The hypothesis we started with: leveraged-ETF end-of-day flow momentum (what died).
Part 2  The strategy the data supports: the Night Shift (hold only from closing to opening auction).
Part 3  Month-end rebalancing sleeve and the combined portfolio.
Part 4  Robustness: split samples, variants, multiple testing over EVERYTHING tried, costs, capacity.
"""
from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
warnings.filterwarnings("ignore")

from ror import config as cfg                                   # noqa: E402
from ror import data as D                                        # noqa: E402
from ror.backtest import combine, eod_sleeve                     # noqa: E402
from ror.metrics import by_year, drawdown_series, fmt_table, nw_tstat, sharpe, summary  # noqa: E402
from ror.monthend import monthend_sleeve                         # noqa: E402
from ror.overnight import NIGHT, intraday_returns, night_sleeve, night_weights, overnight_returns  # noqa: E402
from ror.research import GRID, bucket_means, multiple_testing, predictive_reg, regression_table  # noqa: E402
from ror.signals import build_panel, zscore                      # noqa: E402

t0 = time.time()
cfg.FIG.mkdir(parents=True, exist_ok=True)
cfg.TAB.mkdir(parents=True, exist_ok=True)
S: dict = {}
DD: dict = {}


def log(m):
    print(f"[{time.time() - t0:6.1f}s] {m}", flush=True)


def save(df, name, index=True):
    df.to_csv(cfg.TAB / f"{name}.csv", index=index)


def r4(d):
    return {str(k): (round(float(v), 4) if v is not None and np.isfinite(v) else None) for k, v in d.items()}


# ============================================================================ data
log("loading data")
daily = D.load_daily()
etf = D.load_intraday("etf_15min")
lb = D.last_bar_minute(etf)["SPY"]
last_full = lb[lb >= 15 * 60 + 45].index.max()                  # drop a partial session if pulled intraday
daily = {k: v.loc[:last_full] for k, v in daily.items()}
etf = etf[etf["date"] <= last_full]
etf.attrs["bar"] = 15
panel = build_panel(daily, etf, cfg.PANEL)
spy = daily["close"]["SPY"].pct_change()
S["sample"] = f"{daily['close'].index.min():%b %Y} - {last_full:%b %Y}"
S["sample_exact"] = f"{daily['close'].index.min():%Y-%m-%d} to {last_full:%Y-%m-%d}"
last_bar = etf[etf["minute"] == 15 * 60 + 45].pivot(index="date", columns="symbol", values="close")
S["close_vs_last_bar_bp"] = r4((daily["close"].reindex(last_bar.index)[cfg.CORE] / last_bar[cfg.CORE] - 1).abs().median() * 1e4)

# ============================================================================ PART 1: what died
A = eod_sleeve(panel, cfg.CORE)                                 # pre-registered spec
S["eod"] = r4(summary(A["net"], spy))
S["eod_gross_sharpe"] = sharpe(A["gross"])
yA = pd.DataFrame({"gross": by_year(A["gross"])["Sharpe"], "net": by_year(A["net"])["Sharpe"]})
save(yA, "eod_sharpe_by_year")
letf = sum((L * (L - 1)) * daily["dvol"][e] for u in cfg.LETF_MAP.values() for e, L in u.items() if e in daily["dvol"])
letf_y = letf.groupby(letf.index.year).mean() / 1e9
reg = regression_table(panel, cfg.PANEL, "15:30", periods={"2016-19": ("2016", "2019"), "2020-22": ("2020", "2022"),
                                                           "2023-26": ("2023", "2026"), "Full": (None, None)})
save(reg, "eod_predictive_regressions", index=False)
z = zscore(panel["rod_15:30"][cfg.CORE])
pre = predictive_reg(panel["lh_15:30"][cfg.CORE].loc[:"2023"].stack(), z.loc[:"2023"].stack())
post = predictive_reg(panel["lh_15:30"][cfg.CORE].loc["2024":].stack(), z.loc["2024":].stack())
S["eod_slope_t_2016_2023"], S["eod_slope_t_2024_2026"] = pre["t"], post["t"]
S["eod_gross_pre2024"], S["eod_gross_post2024"] = sharpe(A["gross"].loc[:"2023"]), sharpe(A["gross"].loc["2024":])
S["eod_net_pre2024"], S["eod_net_post2024"] = sharpe(A["net"].loc[:"2023"]), sharpe(A["net"].loc["2024":])
S["letf_flow_2016_2019"] = float(letf_y.loc[2016:2019].mean())
S["letf_flow_2024_2026"] = float(letf_y.loc[2024:2026].mean())
DD["eod_years"] = [str(y) for y in yA.index]
DD["eod_gross"] = yA["gross"].round(2).tolist()
DD["eod_net"] = yA["net"].round(2).tolist()
DD["letf_flow_bn"] = letf_y.reindex(yA.index).round(1).tolist()
b = bucket_means(panel, cfg.CORE)
save(b, "eod_signal_deciles")
DD["dec_lh"] = b["LH (bp)"].round(2).tolist()
DD["dec_next"] = b["Next overnight (bp)"].round(2).tolist()
log(f"EOD sleeve net {S['eod']['Sharpe']:.2f} (gross {S['eod_gross_sharpe']:.2f})")

# ============================================================================ PART 2: the night shift
on_all = overnight_returns(daily, cfg.PANEL)
id_all = intraday_returns(daily, cfg.PANEL)
cc_all = daily["close"][cfg.PANEL].pct_change()
split = pd.DataFrame({"Overnight": on_all.apply(sharpe), "Intraday": id_all.apply(sharpe), "Buy & hold": cc_all.apply(sharpe),
                      "Overnight ann. ret": on_all.mean() * 252, "Intraday ann. ret": id_all.mean() * 252})
save(split, "night_vs_day_by_etf")
S["split"] = split.round(3).to_dict("index")
DD["split_etf"] = list(split.index)
DD["split_on"] = split["Overnight"].round(2).tolist()
DD["split_id"] = split["Intraday"].round(2).tolist()
share = (on_all[NIGHT].mean() / cc_all[NIGHT].mean())
S["overnight_share_of_return"] = r4(share)

N = night_sleeve(daily)
rN = N["net"]
S["night"] = r4(summary(rN, spy))
S["night_gross_sharpe"] = sharpe(N["gross"])
S["night_avg_gross"] = float(N["w"].abs().sum(axis=1).loc[rN.index].mean())
S["night_by_year"] = r4(by_year(rN)["Sharpe"])
save(by_year(rN), "night_by_year")
# same-vol buy & hold benchmark (the honest comparison)
bh = (night_weights(on_all[NIGHT]).sum(axis=1) * 0 + 1)                    # placeholder index
bh_ret = cc_all[NIGHT].mean(axis=1).reindex(rN.index)
bh_scaled = bh_ret * (rN.std() / bh_ret.std())
S["bh_same_vol"] = r4(summary(bh_scaled, spy))
# beta to the overnight market move itself (what we are really long)
spy_on = on_all["SPY"].reindex(rN.index)
x = pd.concat([rN, spy_on], axis=1).dropna()
S["beta_to_spy_overnight"] = float(np.polyfit(x.iloc[:, 1], x.iloc[:, 0], 1)[0])
log(f"Night sleeve net Sharpe {S['night']['Sharpe']:.2f}, t {S['night']['t-stat (NW)']:.2f}")

# mechanism: next overnight return by decile of the day's close-to-close move (forced selling after down days)
d = pd.concat({"z": (cc_all[NIGHT] / D.rolling_vol(cc_all[NIGHT], 60)).stack(),
               "next_on": on_all[NIGHT].shift(-1).stack()}, axis=1).dropna()
d["dec"] = pd.qcut(d["z"], 10, labels=False) + 1
g = d.groupby("dec")["next_on"]
mech = pd.DataFrame({"mean_bp": g.mean() * 1e4, "se_bp": g.std() / np.sqrt(g.size()) * 1e4, "n": g.size()})
save(mech, "night_mechanism_deciles")
DD["mech_bp"] = mech["mean_bp"].round(2).tolist()
S["mech_d1_d3_bp"] = float(mech["mean_bp"].iloc[:3].mean())
S["mech_d8_d10_bp"] = float(mech["mean_bp"].iloc[-3:].mean())
S["mech_t_diff"] = float(stats.ttest_ind(d.loc[d.dec <= 3, "next_on"], d.loc[d.dec >= 8, "next_on"], equal_var=False).statistic)
# after high-volatility days (more forced de-leveraging) the overnight premium should be larger
v = D.rolling_vol(spy, 20).shift(-1).reindex(on_all.index)                # vol known at the close of the day
on_basket = on_all[NIGHT].mean(axis=1).shift(-1)                          # next night
q = pd.qcut(v.reindex(on_basket.index), 3, labels=["Low vol", "Mid vol", "High vol"])
S["mech_by_vol_bp"] = r4(on_basket.groupby(q).mean() * 1e4)

# ============================================================================ PART 3: month-end + portfolio
px45 = D.price_at(etf, "15:45")
B = monthend_sleeve(daily, px_signal=px45)
rB = B["net"]
S["monthend"] = r4(summary(rB, spy))
idx = rN.index.intersection(rB.index)
S["corr_night_me"] = float(np.corrcoef(rN.reindex(idx), rB.reindex(idx))[0, 1])
S["corr_night_eod"] = float(np.corrcoef(rN.reindex(A["net"].index).fillna(0), A["net"].fillna(0))[0, 1])
P = combine({"Night": rN.reindex(idx).fillna(0), "Month-end": rB.reindex(idx).fillna(0)}, method="risk_parity")
rP = P["port"]
S["port"] = r4(summary(rP, spy))
S["port_weights"] = r4(P["weights"].mean())
save(by_year(rP), "portfolio_by_year")
spy_same = spy.reindex(rP.index) * (rP.std() / spy.reindex(rP.index).std())
S["spy_same_vol"] = r4(summary(spy_same))
tab = pd.DataFrame({"Night sleeve": fmt_table(summary(rN, spy)), "Month-end sleeve": fmt_table(summary(rB, spy)),
                    "Portfolio": fmt_table(summary(rP, spy)), "SPY (same vol)": fmt_table(summary(spy_same)),
                    "EOD momentum (dropped)": fmt_table(summary(A["net"], spy))})
save(tab, "headline_metrics")
wk = lambda r: (1 + r.fillna(0)).cumprod().resample("W-FRI").last()       # noqa: E731
cum = pd.DataFrame({"Portfolio": wk(rP), "Night sleeve": wk(rN.reindex(rP.index)),
                    "SPY (same vol)": wk(spy_same), "EOD momentum (dropped)": wk(A["net"].reindex(rP.index))}).dropna()
DD["cum"] = {"dates": [f"{x:%Y-%m-%d}" for x in cum.index], **{k: cum[k].round(4).tolist() for k in cum}}
dds = pd.DataFrame({"Portfolio": drawdown_series(rP), "SPY (same vol)": drawdown_series(spy_same)}).resample("W-FRI").min()
DD["dd"] = {"dates": [f"{x:%Y-%m-%d}" for x in dds.index], **{k: dds[k].round(4).tolist() for k in dds}}
DD["port_years"] = [str(y) for y in by_year(rP).index]
DD["port_sharpe_by_year"] = by_year(rP)["Sharpe"].round(2).tolist()
DD["night_sharpe_by_year"] = by_year(rN)["Sharpe"].reindex(by_year(rP).index).round(2).tolist()
log(f"portfolio Sharpe {S['port']['Sharpe']:.2f}; corr(night, month-end) {S['corr_night_me']:.2f}")

# ============================================================================ PART 4: robustness
rob = {
    "Pre-registered (4 ETFs, 10% vol)": sharpe(rN),
    "First half 2016-2020": sharpe(rN.loc[:"2020"]),
    "Second half 2021-2026": sharpe(rN.loc["2021":]),
    "Ex-2020": sharpe(rN[rN.index.year != 2020]),
    "Equal $ weights": sharpe(night_sleeve(daily, vol_target=0.10, max_gross=1.5)["net"]) if False else None,
    "SPY only": sharpe(night_sleeve(daily, ["SPY"])["net"]),
    "QQQ only": sharpe(night_sleeve(daily, ["QQQ"])["net"]),
    "IWM only": sharpe(night_sleeve(daily, ["IWM"])["net"]),
    "SMH only": sharpe(night_sleeve(daily, ["SMH"])["net"]),
    "+ DIA, XLK, XLF, XLE": sharpe(night_sleeve(daily, NIGHT + ["DIA", "XLK", "XLF", "XLE"])["net"]),
    "Costs x3 (1.5 bp per auction)": sharpe(night_sleeve(daily, slip_bp=1.5)["net"]),
    "Night minus day (market-neutral)": sharpe(night_sleeve(daily, short_day=True)["net"]),
}
rob = pd.Series({k: v for k, v in rob.items() if v is not None})
save(rob.rename("Sharpe").to_frame(), "night_robustness")
S["robustness"] = r4(rob)
DD["rob_labels"], DD["rob_values"] = list(rob.index), rob.round(2).tolist()

# costs: slippage per auction side
cs = pd.Series({bp: sharpe(night_sleeve(daily, slip_bp=bp)["net"]) for bp in [0, 0.5, 1, 2, 3, 4]})
save(cs.rename("Sharpe").to_frame(), "night_cost_sensitivity")
S["cost_sensitivity"] = r4(cs)
DD["cost_bp"], DD["cost_sharpe"] = [str(k) for k in cs.index], cs.round(2).tolist()

# capacity: square-root law (impact per side = sd_daily x sqrt(order / ADV), Toth et al. 2011),
# plus a participation check against the opening auction (proxy: 1% of daily $ volume - conservative)
dv = daily["dvol"][NIGHT].rolling(20, min_periods=10).median().shift(1)
sig = D.rolling_vol(cc_all[NIGHT], 60)
caps = []
for aum in [1e6, 1e7, 5e7, 1e8, 2.5e8, 5e8, 1e9, 2.5e9, 5e9]:
    q = N["w"][NIGHT].abs() * aum
    imp = (N["w"][NIGHT].abs() * 2 * sig * np.sqrt(q / dv)).sum(axis=1)
    r = rN - imp.reindex(rN.index).fillna(0)
    part = (q / (0.01 * dv)).loc["2024":].median().max()
    caps.append({"AUM": aum, "Net Sharpe": sharpe(r), "Ann. $ P&L": r.mean() * 252 * aum,
                 "Impact (bp/day)": float(imp.reindex(rN.index).loc["2024":].mean() * 1e4),
                 "Share of opening auction (max ETF, 2024+)": float(part)})
cap = pd.DataFrame(caps)
save(cap, "night_capacity", index=False)
S["capacity"] = cap.round(4).to_dict("list")
DD["cap_aum"], DD["cap_sharpe"] = cap["AUM"].tolist(), cap["Net Sharpe"].round(2).tolist()
DD["cap_part"] = cap["Share of opening auction (max ETF, 2024+)"].round(3).tolist()

# multiple testing over EVERYTHING we tried (EOD grid on 12 ETFs + night variants + sleeves)
tests = {}
for s in cfg.PANEL:
    for e in GRID["entry"]:
        for kd in GRID["kind"]:
            for k in GRID["k"]:
                tests[f"EOD {s} {e} {kd} k={k}"] = eod_sleeve(panel, [s], entry=e, kind=kd, k=k)["net"]
tests["EOD core (pre-registered)"] = A["net"]
for s in cfg.PANEL:
    tests[f"Night {s}"] = night_sleeve(daily, [s])["net"]
tests["Night basket (pre-registered)"] = rN
tests["Night minus day"] = night_sleeve(daily, short_day=True)["net"]
tests["Month-end"] = rB
mt = multiple_testing(tests)
save(mt, "multiple_testing_all", index=False)
n_tests = len(mt)
bonf_t = float(stats.norm.ppf(1 - 0.05 / (2 * n_tests)))
mt_i = mt.set_index("Test")
S["mt"] = {"n_tests": n_tests, "bonferroni_t": bonf_t, "night_t": float(mt_i.loc["Night basket (pre-registered)", "t (NW)"]),
           "night_bonf": bool(mt_i.loc["Night basket (pre-registered)", "Bonferroni"]),
           "night_by": bool(mt_i.loc["Night basket (pre-registered)", "BY"]),
           "eod_t": float(mt_i.loc["EOD core (pre-registered)", "t (NW)"]), "me_t": float(mt_i.loc["Month-end", "t (NW)"]),
           "n_bonf": int(mt["Bonferroni"].sum()), "n_by": int(mt["BY"].sum()), "n_t3": int(mt["t > 3 (HLZ)"].sum())}
log(f"multiple testing: {n_tests} tests, Bonferroni t* {bonf_t:.2f}, night t {S['mt']['night_t']:.2f}")


# ============================================================================ write
def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 6)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


json.dump(_clean(S), open(cfg.RESULTS / "summary.json", "w"), indent=2, default=str)
json.dump(_clean(DD), open(cfg.RESULTS / "deck_data.json", "w"))
log("wrote results/summary.json and results/deck_data.json")
