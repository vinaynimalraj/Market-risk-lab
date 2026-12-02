# Start here: Market Risk Lab

You now have a first version of a market risk modelling and validation project.
It runs locally in your browser, with Python doing the calculations.

## 1. Open the ready-made example

Open `example_output/risk_report.html` in your browser. No installation is needed
to explore this saved report. You can change the selected model and chart period.
The portfolio and prices are **simulated**, not actual market data.

The example starts with £1,000,000 of NAV (net asset value). Its positions are
55% synthetic US equity, 25% synthetic UK equity, 20% synthetic bonds and a 10%
short synthetic gold position. Residual cash is 10%; gross asset exposure is 110%.
All example price series are already expressed in GBP.

## 2. Run the application on Windows

1. Extract the whole ZIP into a normal folder, for example
   `Documents\projects\Market_Risk_Lab`. Do not run it from inside the ZIP.
2. Ensure Python 3.10 or newer is installed.
3. Double-click `start_windows.bat`.
4. On first use, it creates a private Python environment and installs three
   packages. This setup needs an internet connection.
5. Your browser should open at `http://127.0.0.1:8765`.
6. Keep the terminal window open while using the application. Press Ctrl+C in
   that window to stop it.

If the browser does not open, paste the address above into it. If the port is
occupied, run `.venv\Scripts\python.exe app.py --port 8766` from the project folder.

After installation, the application needs no internet connection and sends no
portfolio data to an external service. CSVs are processed in memory by your local
Python server. Export results you want to keep: closing or reloading the page
does not preserve your uploaded portfolio or settings.

Manual PowerShell setup, from the extracted project folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

If `py` is unavailable but `python --version` works, use `python -m venv .venv`
for the first command. No PowerShell activation policy change is required.

macOS/Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

## 3. Your first learning exercise

1. Select **Historical**. Read the one-day VaR and Expected Shortfall.
2. Find one red breach marker on the chart. The day's loss exceeded the threshold
   forecast using only preceding observations. Hover to see its date and values.
3. Select **EWMA Gaussian** and compare the thresholds around a volatile period.
4. Open **Portfolio and model settings**. Change confidence from 99% to 95%,
   then click **Run risk review**. Compare thresholds and expected breach counts.
5. Inspect the gold position's ES contribution. A short position can either add
   risk or offset risk, depending on returns in the portfolio's tail scenarios.
6. Read the model validation table. "Not rejected" means insufficient evidence
   against that particular null hypothesis, not a verified or safe model.

At 99% confidence with a 252-observation lookback, historical ES uses only 2.52
observations of tail probability mass. The application highlights this limitation.

## 4. Use your own data

Open **Portfolio and model settings** and upload both files:

- `prices.csv`: `Date` followed by asset columns. Dates must be unique,
  increasing and formatted `YYYY-MM-DD`. Use positive, complete, daily adjusted
  prices; do not mix asset currencies. Convert prices into your base currency
  before import. The application cannot verify adjustment quality or trading calendars.
- `portfolio.csv`: exactly `asset,weight`. Names must match the price columns.
  Weights are signed fractions of NAV, so `0.25` is a 25% long and `-0.10` is
  a 10% short. Residual cash/financing is calculated automatically.
- Optional `scenarios.csv`: exactly `scenario,asset,shock`. Include every asset
  once for each scenario, using `0` for unchanged assets. `-0.20` is a 20% fall.

Use `demo_prices.csv`, `demo_portfolio.csv` and `demo_scenarios.csv`
as format examples. Uploading these example files still means you are using
synthetic data, even though the dashboard labels them "uploaded data".

You need more daily returns than the lookback. A 252-observation lookback needs
at least 254 price rows to produce one out-of-sample observation; several years
of daily prices provide more meaningful research evidence.

Changing the currency label **does not convert prices**. The chosen NAV is in
that same currency. The risk calculations do not connect to a broker or place trades.

## 5. Export and test

In the browser, use **Save HTML report**, **Download results** (JSON), or
**Export backtest CSV**. The saved HTML remains interactive and works offline.

Generate all report files from the command line:

```powershell
.\.venv\Scripts\python.exe run_analysis.py
.\.venv\Scripts\python.exe -m unittest discover -v
```

The first command creates `reports/` with an HTML review, JSON results and CSVs.
The second runs the numerical and data-validation tests. On macOS/Linux, replace
`.\.venv\Scripts\python.exe` with `.venv/bin/python`.

See `LEARNING_PATH.md` to understand the code, and `METHODOLOGY.md` for
the model definitions, assumptions and statistical limitations.

## 6. Inspect the chronological research section

The dashboard now splits dated losses into 60% development, 20% validation and
20% final holdout observations. Validation selects one of the three risk models
using mean VaR quantile loss. The selected model's name and settings are fixed
before its final holdout is evaluated. Each forecast uses only observations
available before its date, including earlier holdout observations once available.

The default simulated example selects EWMA Gaussian and records five breaches
over 300 holdout observations, versus three nominally expected. The small expected
breach count limits statistical conclusions. These are fictional results.

The model selector at the top controls the full-history displays. The model
chosen by validation remains separately identified in Chronological research.
Fix the settings before studying the final holdout; choosing settings after
looking at it compromises that period as an independent assessment.

For updating your existing GitHub repository, see `GITHUB_UPLOAD.md`.

## 7. Run the real-data study

The normal `start_windows.bat` dashboard still opens the simulated example.
The real-data research runner is a separate command. It downloads daily adjusted
USD prices for the fixed SPY 60%, TLT 30%, GLD 10% portfolio from 2010 through 2025.

Open PowerShell in this project folder. With Python 3.12 installed, run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-real-data.txt
.\.venv\Scripts\python.exe run_real_data.py
Start-Process .\real_data_output\risk_report.html
```

If you already created `.venv` using Python 3.12, start with the install command.
The first download requires internet access. Subsequent runs verify and reuse
the local snapshot unless you explicitly request `--refresh`.

The generated report shows REAL MARKET DATA and USD. `REAL_DATA_STUDY.md` explains
the findings: the selected EWMA Gaussian model had 14 breaches over 805 holdout
observations in the independently checked run. Nominal coverage was narrowly
rejected by the exact binomial test at 5%; this is a research finding to examine.

Keep `.real-data-cache` and `real_data_output` off GitHub. The separate personal
snapshot archive preserves the prices, provenance and complete reports. If you
restore that archive for an exact rerun, put its `.real-data-cache` and
`real_data_output` folders beside `run_real_data.py` in your local project only.
