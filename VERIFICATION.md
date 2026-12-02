# Verification record — 2 December 2026

## Checks reported with the supplied Codex commit

Environment: Python 3.12.14, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0 and
Node.js 24.22.3.

| Check | Result |
| --- | --- |
| `python run_analysis.py --output example_output` | Regenerated the simulated HTML, JSON and seven CSV exports. |
| `python -m unittest discover -v` | All 39 tests passed, including future-data leakage, frozen validation selection, rolling holdout updates and insufficient validation history. |
| `node test_dashboard.cjs http://127.0.0.1:8878` with `python app.py --no-browser --port 8878` | All seven smoke checks passed. The test rendered the bundled HTML in a DOM stub and submitted a live API request. |
| Bundled output reconciliation | The embedded HTML payload matched the JSON export. A fresh simulated run reproduced the JSON apart from the generation timestamp. All seven CSV row counts matched the report. |
| `git diff --cached --check` | Passed. |

## Simulated example

The deterministic example uses GBP 1,000,000 NAV, 99% confidence, a
252-observation lookback and EWMA decay of 0.94. It contains 900 development,
300 validation and 300 final holdout observations.

| Candidate | Validation mean VaR quantile loss |
| --- | ---: |
| Historical | 0.000416 |
| Gaussian | 0.000405 |
| EWMA Gaussian | 0.000379 |

The selected EWMA Gaussian model recorded five holdout breaches versus three
expected, with a mean quantile loss of 0.000236. The exact coverage p-value was
0.233 and the exploratory first-order independence p-value was 0.680. Both
evaluation periods have sparse expected breaches. The prices and results describe
a simulated portfolio.

## Verification limits

The dashboard checks use a minimal DOM stub. Real-browser layout, the browser
HTML-save interaction, and the Windows launcher were outside this verification.

## Independent recovery checks — 2 December 2026

The source patch supplied in `Pasted markdown.md` was applied to matching base
files. All nine modified files matched the expected Git blob hashes in the
patch immediately after application, including the renamed package modules.
The regenerated reports were reconstructed locally rather than copied from the
other cloud workspace. Setup and learning instructions were corrected to match
the recovered root-level tests, documentation and demo inputs. `GITHUB_UPLOAD.md`
was added to explain folder preservation and removal of old root copies.

Recheck environment: Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0,
Node.js 24.22.3.

- `python -m unittest discover -v`: all 39 Python tests passed.
- `python run_analysis.py --output example_output`: regenerated the saved review.
- `node test_dashboard.cjs http://127.0.0.1:8878` with a temporary local server:
  all seven logic/API smoke checks passed.
- The HTML's embedded report matched the JSON exactly. All seven CSV row counts
  matched their JSON report collections.
- The reconstructed example reproduced EWMA Gaussian selection and five
  breaches over 300 holdout observations, with exact coverage p = 0.2329297266.
- Python source compilation passed.

Real-browser layout, the HTML-save interaction in a real browser and the Windows
launcher remain unverified here. This recovery did not push changes to GitHub.
