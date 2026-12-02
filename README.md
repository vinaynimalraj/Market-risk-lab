# Market Risk Lab

A Python market risk research project that estimates one-day portfolio losses
and evaluates VaR forecasts against subsequent observations. The application
supports historical, Gaussian and EWMA Gaussian models, stress scenarios, risk
contributions and configurable limit checks.

**Start with [START_HERE.md](START_HERE.md).** A portable example report is included
at `example_output/risk_report.html`. All bundled price observations are synthetic.

## Scope

- Strict import validation for daily adjusted prices and signed NAV weights.
- Empirical VaR and fractional-tail Expected Shortfall.
- Normal-distribution and finite-window EWMA normal-distribution alternatives.
- Rolling forecasts whose training data ends before each target observation.
- Exact binomial coverage, Kupiec coverage and first-order independence diagnostics.
- Quantile forecast loss measured over the same evaluation dates for every model.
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
python -m unittest discover -s tests -v
```

First installation requires package downloads. Analyses and the dashboard then
run offline. The HTTP server binds only to `127.0.0.1`; it is not an authenticated
multi-user service and should not be exposed publicly.

Custom inputs:

```sh
python run_analysis.py --prices data/demo_prices.csv --portfolio data/demo_portfolio.csv --scenarios data/demo_scenarios.csv --nav 1000000 --currency GBP --confidence 0.99 --window 252 --output reports
```

That command still uses fictional data. For actual research, supply documented,
licensed, adjusted market data with a consistent currency and trading calendar.
The project does not download or redistribute actual market prices.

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
| `tests/` | Numerical, data, API and export checks |
| `docs/` | Methodology, learning path and verification record |

The implementation uses NumPy, pandas, SciPy and Python's standard library.
It has no broker connection, AI runtime requirement, external chart scripts or
paid data subscription. `requirements-tested.txt` records the exact numerical
package versions used for the delivered verification.
