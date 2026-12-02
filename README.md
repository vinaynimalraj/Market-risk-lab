# Market Risk Lab

A Python market risk research project that estimates one-day portfolio losses
and evaluates VaR forecasts against subsequent observations. The application
supports historical, Gaussian and EWMA Gaussian models, stress scenarios, risk
contributions and configurable limit checks.

**Start with [START_HERE.md](START_HERE.md).** A portable example report is included
at `example_output/risk_report.html` and shows the chronological workflow. All
bundled price observations are simulated.

## Scope

- Strict import validation for daily adjusted prices and signed NAV weights.
- Empirical VaR and fractional-tail Expected Shortfall.
- Normal-distribution and finite-window EWMA normal-distribution alternatives.
- Rolling forecasts whose training data ends before each target observation.
- Exact binomial coverage, Kupiec coverage and first-order independence diagnostics.
- Chronological 60% development, 20% validation and 20% final holdout split.
- Validation selects Historical, Gaussian or EWMA Gaussian by lowest mean VaR
  quantile loss over identical dates. Coverage and clustering are reported
  alongside the scores.
- The final holdout evaluates the selected model with frozen settings and a
  rolling lookback that may include already observed holdout losses.
- Historical ES and annualised volatility contributions that reconcile to portfolio risk.
- Hypothetical asset shocks and a separately labelled fixed-unit five-observation replay.
- Editable, illustrative VaR, ES, stress, gross exposure and position limits.
- Local browser application, portable interactive HTML, JSON and CSV exports.

This version uses constant NAV and fixed target weights to calculate one-day
hypothetical P&L. It is not a strategy performance backtest. Prices must already
be in the base currency; costs, margin, liquidity, derivatives and financing
charges are excluded. Expected Shortfall has no statistical backtest in v0.1.
This is an educational project, not a production risk control or a regulatory model.

## Run

Python 3.10 or newer. Windows users can double-click `start_windows.bat`.

```sh
python -m pip install -r requirements.txt
python app.py
python run_analysis.py --output reports
python -m unittest discover -v
node test_dashboard.cjs  # optional JavaScript dashboard checks
```

First installation requires package downloads. Analyses and the dashboard then
run offline. The HTTP server binds only to `127.0.0.1`; it is not an authenticated
multi-user service and should not be exposed publicly.

Custom inputs:

```sh
python run_analysis.py --prices demo_prices.csv --portfolio demo_portfolio.csv --scenarios demo_scenarios.csv --nav 1000000 --currency GBP --confidence 0.99 --window 252 --output reports
```

That command uploads simulated CSVs through the custom-input route. Use
`python run_analysis.py --output reports` for the built-in example with its
**SIMULATED DATA** label. For actual research, supply documented,
licensed, adjusted market data with a consistent currency and trading calendar.
The project does not download or redistribute actual market prices.

## Reading the research results

The dashboard and JSON report include period dates, validation scores, frozen
settings and final holdout results. When the lookback is longer than the
available history at the start of validation, scoring starts at the first date
with a full lookback. Without any scored validation dates, selection and
holdout results are unavailable. Warnings flag periods with fewer than 250
scored dates or fewer than 20 expected breaches. Fix the research settings before
inspecting the holdout. Rerunning with settings chosen after viewing the holdout
compromises its independence.

## Project map

| File | Responsibility |
| --- | --- |
| `risk_platform/models.py` | VaR, ES, normal and EWMA forecasts |
| `risk_platform/backtesting.py` | Rolling forecasts and statistical diagnostics |
| `risk_platform/data.py` | CSV validation and synthetic data generator |
| `risk_platform/engine.py` | Portfolio calculations, scenarios, attribution and limits |
| `risk_platform/reporting.py` | HTML, JSON and CSV exports |
| `risk_platform/dashboard.html` | Dashboard display and browser controls |
| `app.py` | Local Python web server |
| `run_analysis.py` | Command-line report generation |
| `test_*.py`, `test_dashboard.cjs` | Numerical, data, API, export and dashboard checks |
| `METHODOLOGY.md`, `LEARNING_PATH.md`, `VERIFICATION.md` | Research conventions, learning path and verification record |

The implementation uses NumPy, pandas, SciPy and Python's standard library.
It has no broker connection, AI runtime requirement, external chart scripts or
paid data subscription. `requirements-tested.txt` records the exact numerical
package versions used for the delivered verification.

## Real-data research example

Read `REAL_DATA_STUDY.md` for the independently reproduced study results,
snapshot identifiers and interpretation. `GITHUB_UPLOAD.md` explains this update.

This separate study uses daily USD adjusted closes for **SPY (60%), TLT (30%)
and GLD (10%)** from 2010 through 2025. Its hypothetical NAV is **USD 1,000,000**.
The study fixes confidence at **99%**, the lookback at **252 observations**, and
EWMA decay at **0.94**. The same chronological 60/20/20 workflow selects the model
by validation quantile loss and evaluates it on the final holdout.

From the repository root in **Windows PowerShell** with Python 3.12 installed:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-real-data.txt
.\.venv\Scripts\python.exe run_real_data.py
Start-Process .\real_data_output\risk_report.html
.\.venv\Scripts\python.exe -m unittest discover -v
```

The first run needs access to Yahoo Finance. It requests adjusted daily closes
with `start=2010-01-01`, exclusive `end=2026-01-01`, and
`auto_adjust=True`. It checks the full date sequence against the XNYS trading
calendar for these US-listed ETFs and rejects missing ticker values, missing
sessions and extra dates. It uses no price repair or filling.

A successful download is cached in `.real-data-cache/` and reused on subsequent
runs. The cache and `real_data_output/` are Git-ignored. The report JSON records
the download timestamp, request settings, package versions and SHA-256 of the
cached adjusted-close CSV. Preserve the CSV and its accompanying provenance
JSON together to reproduce the study. Yahoo Finance may revise historical
adjustments, so a later download can yield a different hash and results.
Real market prices are retrieved locally and are subject to the provider's terms.
The provider supplies a current adjusted-price snapshot rather than archival
point-in-time data. The analysis assumes fixed weights and constant NAV and
scores one-day VaR. The clustering diagnostic has limited power when breaches
are sparse.

To replace the cache with a new validated download:

```powershell
.\.venv\Scripts\python.exe run_real_data.py --refresh
```

If the provider request fails, review the error and run the same command on a
computer that can reach Yahoo Finance. The simulated example remains available
through `run_analysis.py` and `example_output/`.
