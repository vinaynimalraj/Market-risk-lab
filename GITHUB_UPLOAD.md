# Upload this update to your existing GitHub repository

This package contains the chronological research changes supplied from Codex
commit `d22864d`, regenerated example reports, and corrected local instructions.
The application code was reconstructed from your supplied patch. The ZIP does
not preserve the original commit history; a manual upload creates a new commit.

## Upload the project

1. Download `Market_Risk_Lab_Updated.zip` and extract it.
2. Open the inner `Market_Risk_Lab` folder.
3. In your existing GitHub repository, open its file upload page.
4. Drag the contents of that inner folder into the upload area, including the
   complete `risk_platform` and `example_output` folders and the files beside
   them. Keep the folders intact. Do not select files from inside each folder
   and upload them all at the root.
5. Before committing, check that upload paths include:
   - `risk_platform/backtesting.py`
   - `risk_platform/dashboard.html`
   - `example_output/risk_report.html`
6. Commit with: `Add chronological model selection and final holdout evaluation`.

In this recovered package, tests, example input CSVs and documentation are at
the root, matching the supplied Codex changes and the README. The two folders
above must remain folders.

## Remove superseded root copies after verifying the new folders

If your earlier upload placed the following files directly at the repository
root, remove those root copies after confirming their replacements exist.
Remove only the root copies; keep the files inside the new folders.

| Old root file | Replacement |
| --- | --- |
| `__init__.py` | `risk_platform/__init__.py` |
| `backtesting.py` | `risk_platform/backtesting.py` |
| `dashboard.html` | `risk_platform/dashboard.html` |
| `data.py` | `risk_platform/data.py` |
| `engine.py` | `risk_platform/engine.py` |
| `models.py` | `risk_platform/models.py` |
| `reporting.py` | `risk_platform/reporting.py` |
| `backtest.csv` | `example_output/backtest.csv` |
| `contributions.csv` | `example_output/contributions.csv` |
| `current_models.csv` | `example_output/current_models.csv` |
| `limit_checks.csv` | `example_output/limit_checks.csv` |
| `risk_report.html` | `example_output/risk_report.html` |
| `risk_report.json` | `example_output/risk_report.json` |
| `scenario_detail.csv` | `example_output/scenario_detail.csv` |
| `scenarios.csv` | `example_output/scenarios.csv` |
| `validation.csv` | `example_output/validation.csv` |

Keep root launchers such as `app.py`, `run_analysis.py` and `start_windows.bat`,
the requirements files, and root tests, documentation and demo input CSVs.
Do not upload `.venv`, caches, credentials or private portfolio data.

## Run the updated version

Double-click `start_windows.bat` with Python 3.10 or newer installed. You can
also open `example_output/risk_report.html` without installing Python to
explore the saved simulated example. See `START_HERE.md` for detailed setup.
