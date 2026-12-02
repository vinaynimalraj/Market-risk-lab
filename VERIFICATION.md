# Verification record — 2 December 2026

## Executed successfully

- Python 3.12, NumPy 2.3.5, pandas 2.2.3 and SciPy 1.17.0.
- `python -m unittest discover -s tests -v`: **37 tests passed**.
- `python run_analysis.py --output example_output`: HTML, JSON and CSV outputs
  generated successfully from the deterministic fictional portfolio.
- Python source compilation passed.
- `node tests/test_dashboard.cjs http://127.0.0.1:8877` with a temporary local
  application server: **six dashboard logic smoke checks passed**. These use a
  minimal DOM stub, not a browser rendering engine.

The Python tests include manually checkable empirical VaR/ES, exact tail mass,
tie handling, Gaussian formulas, recent-observation weighting, scaling,
zero volatility, short-position signs, coverage boundaries, clustered breaches,
strict CSV checks, no future-data leakage, fixed-unit stress replay, attribution
reconciliation, exports, API errors and valid uploaded-CSV processing.

The JavaScript smoke checks cover initial report rendering, model selection,
chart period selection, CSV/JSON export contents, safe asset-label rendering,
and an actual API submission that updates portfolio NAV and confidence.

## Delivered example

Every bundled observation is synthetic. Default settings: GBP 1,000,000 NAV,
99% confidence, 252-observation lookback. Current one-day loss estimates:

| Model | VaR | Expected Shortfall |
| --- | ---: | ---: |
| Historical | £18,683.14 | £20,861.56 |
| Gaussian | £19,045.00 | £21,797.58 |
| EWMA Gaussian | £21,579.36 | £24,722.70 |

There are 1,248 out-of-sample observations per model. All three exact coverage
tests are not rejected at 5% in this particular example; this does not establish
accuracy. The example's largest hypothetical stress loss breaches the illustrative
15% limit. These are outputs of a synthetic learning exercise, not market findings.

## Not verified here

- Real-browser visual rendering and the browser HTML-save/re-export interaction.
  The available preview browser could not reach the local Python server.
- The Windows batch launcher on a Windows installation. It was prepared with
  Windows line endings; setup and recovery commands are in `START_HERE.md`.
- External price provenance, trading calendars, live market integration,
  production suitability, regulatory compliance or any model's future accuracy.

No browser binaries, environment-specific paths, credentials or package caches
are included in the deliverable. Node.js is optional and only needed for the
additional dashboard logic checks; the application itself needs Python.
