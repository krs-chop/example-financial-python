# Example Financial Python

Fetches daily market and macroeconomic data, saves it locally for separate analysis, and generates the nine-chart set from the market-summary example. It does not create an analysis or report. Run it on demand on macOS; no GitHub Actions workflow is required.

## Requirements

- macOS with Python 3.10 or newer
- Internet access for Yahoo Finance, Cboe, and (optionally) FRED
- A FRED API key only if you want live VA mortgage-rate and Treasury-yield data in the macro charts

## Run from macOS Terminal

```bash
./run_all.sh
```

The executable script creates `.env` from `.env.example` if needed, creates `.venv`, installs or updates the requirements, then fetches data and generates all charts. It can also be started from another working directory by passing its path, for example:

```bash
/path/to/example-financial-python/run_all.sh
```

Edit `.env` to configure the generated data files and chart folder. You can copy `.env.example` to `.env` before the first run to configure it in advance. Defaults are:

```dotenv
DATA_DIR=output/data
CHARTS_DIR=output/charts
MARKET_DATA_FILE=market_data.json
MACRO_DATA_FILE=macro_data.json
FRED_API_KEY=
MARKET_HISTORY_PERIOD=5y
```

Relative paths are resolved from the repository root. `MARKET_DATA_FILE` and `MACRO_DATA_FILE` are resolved relative to `DATA_DIR` unless they are absolute paths. `.env` is ignored by Git; do not commit API keys.

For FRED data, create a key at [FRED API keys](https://fred.stlouisfed.org/docs/api/api_key.html) and set `FRED_API_KEY` in `.env`. The mortgage chart fetches `OBMMIVA30YF`, the VA 30-year fixed mortgage rate, rather than the general consumer mortgage-rate series. Without a key, all nine charts are generated, but the mortgage and income-spread charts note that FRED data is unavailable.

To run the Python workflow directly without the shell bootstrap:

```bash
python -m app.run_all
```

The script writes:

- `market_data.json`: daily SPY, QQQ, ARKK, SCHD, JEPQ, VIIIX, VTSNX, VITAX, VIX, MOVE, 10-year yield, and OVX observations
- `macro_data.json`: mortgage rate, SPY trailing-dividend-yield proxy, and 10-year Treasury series
- Nine PNG charts: `spy.png`, `qqq.png`, `arkk.png`, `vix.png`, `move.png`, `tnx.png`, `ovx.png`, `mortgage.png`, and `income_spread.png`

By default, the JSON files go under `output/data/` and chart images go under `output/charts/`. Generated files are ignored by Git. These JSON files can be supplied to another agent or analysis tool independently of chart generation.

To re-render from the latest saved data without making network requests:

```bash
python -m app.generate_charts
```

The charts use a 252-observation display window. SPY and QQQ include moving averages, ARKK shows its three-month percentage change, and the remaining charts show volatility, yield, mortgage, or income-spread context. These visualizations are informational only, not financial advice.

## Tests

Run the chart-generation regression tests with:

```bash
python -m unittest discover -s tests
```

## Data sources

- Yahoo Finance via `yfinance`: SPY, QQQ, ARKK, SCHD, JEPQ, VIIIX, VTSNX, VITAX, MOVE, and the 10-year Treasury yield index
- Cboe historical CSVs: VIX and OVX
- FRED API: VA 30-year fixed mortgage rate (`OBMMIVA30YF`) and 10-year Treasury yield (optional API key)
- Yahoo Finance SPY dividend history: trailing 12-month dividend-yield proxy

Provider availability, data revisions, and terms may change. The scripts report required market-data fetch or schema failures rather than silently presenting incomplete market charts.
