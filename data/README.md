# Data

Market data is not committed (Alpaca's terms, and size). To rebuild it:

```bash
python scripts/fetch_project_data.py      # paper keys are fine; ~5-10 minutes
```

That writes `data/project/`:

| folder | what | used for |
|---|---|---|
| `daily_all/` | daily bars 2016-today, split + dividend adjusted, ~100 symbols (ETFs, leveraged ETFs, large caps, single-stock LETFs) | closes, opens, dollar volume, LETF launch dates |
| `etf_15min/` | 15-minute bars for 12 ETFs | the 15:30 signal, last-half-hour returns, closing-window volume |
| `stock_30min/` | 30-minute bars for 34 large caps | single-stock LETF launch event study |
| `first_bar_dates.csv` | first daily bar of every symbol | point-in-time launch dates |

Feed: SIP (consolidated tape) where the account allows it, otherwise IEX - see `manifest.json`.
