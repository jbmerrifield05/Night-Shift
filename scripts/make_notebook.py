"""Builds notebooks/research_walkthrough.ipynb - a readable tour of the evidence that
imports the same package the backtest and bot use. Execute it with
    jupyter nbconvert --to notebook --execute --inplace notebooks/research_walkthrough.ipynb
"""
from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("# Riding the Rebalancers - research walkthrough\n"
       "FIN 7053 final project, Jackson Merrifield.\n\n"
       "**Idea.** Leveraged ETFs must trade `AUM x L(L-1) x r` in the direction of the day's move before the close, "
       "and 60/40 funds must rebalance at month-end. Both are mechanical, public and on a clock. "
       "Sleeve A trades 15:30 -> close in the direction of the day; Sleeve B leans against the 60/40 drift over the last five trading days of the month.\n\n"
       "Every number in the deck comes from `scripts/run_research.py`; this notebook walks through the same objects step by step."),
    code("import sys, json\nsys.path.insert(0, '../src')\nimport pandas as pd, numpy as np\n"
         "pd.set_option('display.float_format', lambda v: f'{v:,.4f}')\n"
         "from ror import config as cfg, data as D\nfrom ror.signals import build_panel, zscore, flow_intensity\n"
         "from ror.backtest import eod_sleeve, combine\nfrom ror.monthend import monthend_sleeve\n"
         "from ror.research import regression_table, bucket_means, predictive_reg\nfrom ror.metrics import summary, by_year, fmt_table\n"
         "print('data folder:', cfg.DATA)"),
    md("## 1. Data\nAlpaca bars (SIP), split- and dividend-adjusted. Intraday bars are labelled by their start time, so the "
       "15:15 bar's close is the last trade before 15:30. Half-days are dropped."),
    code("daily = D.load_daily()\netf = D.load_intraday('etf_15min')\npanel = build_panel(daily, etf, cfg.PANEL)\n"
         "print(panel['lh_15:30'].index.min().date(), '->', panel['lh_15:30'].index.max().date(), '|', panel['lh_15:30'].shape)"),
    md("## 2. Does the last half hour follow the rest of the day?\n"
       "Predictive regression `r(15:30->close) = a + b * r(prev close->15:30)` with Newey-West t-stats, by ETF and sub-period."),
    code("periods = {'2016-19': ('2016','2019'), '2020-22': ('2020','2022'), '2023-26': ('2023','2026'), 'Full': (None, None)}\n"
         "reg = regression_table(panel, cfg.PANEL, '15:30', periods=periods)\n"
         "reg.pivot(index='ETF', columns='Period', values='t')[list(periods)]"),
    code("bucket_means(panel, cfg.CORE)"),
    md("## 3. Link to the mechanism: leveraged-ETF flow intensity\n"
       "`FI = sum_j L_j(L_j-1) x DV20(LETF_j) / DV20(ETF)`, lagged one day."),
    code("fi = flow_intensity(daily, cfg.PANEL)\npd.DataFrame({'FI (avg)': fi.mean(), 'slope': reg[reg.Period=='Full'].set_index('ETF')['beta']}).sort_values('FI (avg)')"),
    md("## 4. Sleeve A - end-of-day flow (pre-registered spec: linear signal, 15:30 entry, no threshold)"),
    code("spy = daily['close']['SPY'].pct_change()\nA = eod_sleeve(panel, cfg.CORE)\nfmt_table(summary(A['net'], spy))"),
    code("by_year(A['net'])"),
    md("## 5. Sleeve B - month-end 60/40 rebalancing (signal measured at 15:45, traded in the closing auction)"),
    code("B = monthend_sleeve(daily, px_signal=D.price_at(etf, '15:45'))\nfmt_table(summary(B['net'], spy))"),
    md("## 6. Portfolio (risk parity, 10% vol target)"),
    code("idx = A['net'].index.intersection(B['net'].index)\n"
         "port = combine({'A': A['net'].reindex(idx), 'B': B['net'].reindex(idx)})['port']\n"
         "print('corr(A,B) =', round(np.corrcoef(A['net'].reindex(idx), B['net'].reindex(idx))[0,1], 3))\nfmt_table(summary(port, spy))"),
    md("## 7. Robustness, walk-forward, multiple testing, capacity, event study\nSee `results/tables/` (written by `scripts/run_research.py`)."),
    code("from pathlib import Path\nT = Path('../results/tables')\nfor f in ['walkforward_anchored', 'robustness', 'capacity', 'cost_sensitivity']:\n"
         "    print(f'\\n== {f}'); print(pd.read_csv(T / f'{f}.csv').to_string(index=False))"),
    code("print(json.dumps(json.load(open('../results/summary.json')).get('event_study', {}), indent=2))"),
]
nb["cells"] = cells
out = Path(__file__).resolve().parents[1] / "notebooks" / "research_walkthrough.ipynb"
out.parent.mkdir(exist_ok=True)
nbf.write(nb, out)
print("wrote", out)
