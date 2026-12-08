# The Night Shift

**Getting paid to hold what other traders must dump by 4 pm.**
FIN 7053 Algorithmic Trading - final project - Jackson Merrifield - December 2026

## The idea in one paragraph

A lot of capital is forced to trade at the close. Leveraged ETFs must trade `AUM x L(L-1) x r`
with the day's move, day traders lose half their buying power overnight (4x -> 2x), and market
makers go home flat. I first tried to **front-run** the leveraged-ETF flow (15:30 -> close). On
Alpaca data that edge was there through 2023 before costs, but it is negative net of costs
(Sharpe -0.46) and has flipped sign since 2024, as leveraged-ETF activity grew ~9x. The
crowd arrived. What survives is the other side of the same story: **provide the liquidity the
forced sellers need** by buying in the closing auction and selling in the opening auction. Most of the
equity-ETF return in 2016-2026 was earned overnight.

| | Night sleeve | Portfolio (night + month-end) | SPY at same vol |
|---|---|---|---|
| Sharpe (net) | 1.07 | 1.15 | 0.83 |
| Annual return / vol | 11.1% / 10.4% | 12.9% / 11.3% | 9.3% / 11.3% |
| Max drawdown | -19.7% | -15.3% | -22.3% |
| CAPM alpha (t) / beta | 6.6% (2.55) / 0.30 | 9.5% (2.97) / 0.23 | - |

Sample 2016-01-04 to 2026-12-07, Alpaca SIP bars. The night basket's t-stat (3.64) clears the Bonferroni hurdle
(3.60) for all 160 variants tried, including the failed end-of-day ones.

| Sleeve | Rule | Execution |
|---|---|---|
| **Night** | hold SPY, QQQ, IWM, SMH from close to open; equal risk (1/sd60), basket at 10% vol, gross <= 1.5x | market-on-close buy (`TIF=CLS`, by 15:50) and market-on-open sell (`TIF=OPG`, by 09:28) |
| **Month-end** | last 5 trading days of the month: lean against the 60/40 drift (SPY vs IEF), measured at 15:45 | market-on-close |

## Repository

```
src/ror/            research package, shared by the backtest and the live bot
  overnight.py      the night sleeve (backtest + live weights, same function)
  monthend.py       month-end rebalancing sleeve (backtest + live target)
  backtest.py       end-of-day LETF-flow sleeve (the idea that died) + sleeve combination
  signals.py        intraday decomposition, EOD signal, leveraged-ETF flow intensity
  research.py       predictive regressions, walk-forward, multiple testing
  eventstudy.py     single-stock LETF launch difference-in-differences (not used in the deck)
  data.py, metrics.py, plots.py, config.py
scripts/
  fetch_project_data.py   pulls all data from Alpaca (paper keys are fine)
  run_research.py         every number and chart -> results/
bot/
  live_bot.py             the trader: --mode close (15:35) and --mode open (09:10)
  github-actions-trade.yml  scheduler (copy to .github/workflows/)
  run_bot.bat             Windows Task Scheduler alternative
results/            summary.json, tables/, deck_data.json
slides/             The_Night_Shift.pptx and its generator (node slides/build_deck.js)
tests/              offline bot test against fake Alpaca clients
```

## Reproduce

```bash
pip install -r requirements.txt
python scripts/fetch_project_data.py      # ~15 min, prompts for Alpaca keys
python scripts/run_research.py            # ~10 s -> results/
```

## Run the bot

```bash
python bot/live_bot.py --mode close --dry-run   # what it would do tonight
python bot/live_bot.py --mode close             # waits for 15:35 ET, sends market-on-close orders
python bot/live_bot.py --mode open              # next morning: sells in the opening auction
```

To automate it, push the repo to GitHub, copy `bot/github-actions-trade.yml` to `.github/workflows/trade.yml`,
and add `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` as Actions secrets. The workflow starts both legs early and the bot
sleeps until its slot. Safety: paper endpoint unless `--live`; skips holidays and half-days; idempotent
order IDs; kill switch at -15% from the high-water mark.

## Bias controls

Look-ahead: weights use data through the current open; month-end drift is measured at 15:45. Snooping: the
night sleeve has no fitted parameters, and every variant tried is reported with Bonferroni / BH / BY corrections.
Survivorship: the universe was fixed in advance. Costs: 0.5 bp per auction fill, with a 0-4 bp sweep and a square-root impact stress test.

## References

Baltussen, Da, Lammers & Martens (2021), JFE; Barbon, Beckmeyer, Buraschi & Moerke (2022);
Bogousslavsky (2021), JFE; Boyarchenko, Larsen & Whelan (2023), RFS; Cheng & Madhavan (2009);
Gao, Han, Li & Zhou (2018), JFE; Harvey, Liu & Zhu (2016), RFS; Harvey, Mazzoleni & Melone (2025);
Hendershott, Livdan & Roesch (2020), JFE; Lou, Polk & Skouras (2019), JFE.
