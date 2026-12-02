# Real-data risk study: fixed SPY / TLT / GLD portfolio

## Research question

Which of three one-day VaR models has the lowest validation quantile loss for
this fixed portfolio, and does the selected model achieve nominal 99% coverage
in a separate final holdout?

## Portfolio and protocol

The hypothetical portfolio has 60% SPY, 30% TLT and 10% GLD, expressed in USD,
with USD 1,000,000 constant NAV. Confidence is 99%, the lookback is 252 daily
observations and EWMA decay is 0.94. These settings were specified before this
study and were not changed in response to the holdout results.

Daily loss is the negative weighted sum of asset simple returns. This is a
fixed-exposure hypothetical P&L series, not actual fund or strategy performance.
The first 60% of losses provide development history, the next 20% select a model
by mean VaR quantile loss, and the last 20% evaluate only that selected model.
Each forecast uses the preceding lookback window; earlier holdout observations
can enter later forecasts after they have become observable.

| Period | First loss date | Last loss date | Observations |
| --- | --- | --- | ---: |
| Development | 2010-01-05 | 2019-08-06 | 2,413 |
| Validation | 2019-08-07 | 2022-10-14 | 805 |
| Final holdout | 2022-10-17 | 2025-12-31 | 805 |

## Data provenance

Source: Yahoo Finance via yfinance. Downloaded 2026-12-02T15:43:43.018708+00:00.
The request covers 2010-01-01 inclusive to 2026-01-01 exclusive with
`auto_adjust=True`, `repair=False`, `keepna=True`, interval `1d`.
The adjusted series is supplied as `Close`. All 4,024 price dates were checked
against the XNYS calendar; all three assets have complete, positive prices.
There are 4,023 resulting portfolio loss observations.

Package versions for this independent run:
`{"exchange-calendars": "4.13.4", "numpy": "2.3.5", "pandas": "2.2.3", "python": "3.12.16", "scipy": "1.17.0", "yfinance": "1.8.0"}`.

SHA-256 of this run's cached adjusted-close CSV:
`b7784978ecb308d8b26772d37c16f47bcfb2034ce09cbd62e82dfbe44479aeeb`.

The summary supplied from the earlier Codex run recorded download time
2026-12-02 15:35:54 UTC and CSV hash
`4600bc8dea5dbd9fede026f03f2d69a7bd3d943c7d333e28a167427908588718`.
That earlier cache was not supplied here. The independent download has a different
hash and slightly different numerical scores; its selected model, breach counts
and reported coverage conclusions reproduce the earlier headline findings.
The exact cause of the byte differences cannot be established without both CSVs.
Retain each CSV and its own provenance together. A hash verifies snapshot
integrity, not the correctness of the external data source.

## Validation selection

| Model | Mean quantile loss | Breaches / 805 |
| --- | ---: | ---: |
| Historical | 0.000478882 | 15 |
| Gaussian | 0.000526861 | 27 |
| EWMA Gaussian | 0.000352380 | 25 |

EWMA Gaussian has the lowest validation score and was frozen as the selected
model. Quantile loss is a forecast score in fractional-NAV units; it is not the
average realised monetary loss. Lower is better for this score over the same
forecast dates. Selection by this score does not guarantee nominal coverage:
the selected model had 25 validation breaches versus 8.05 nominally expected.

## Final holdout result

| Metric | Result |
| --- | ---: |
| Selected model | EWMA Gaussian |
| Scored observations | 805 |
| VaR breaches | 14 |
| Nominal expected breaches | 8.05 |
| Observed breach rate | 1.7391% |
| Mean quantile loss | 0.000245227 |
| Exact two-sided coverage p-value | 0.04784385 |
| Asymptotic Kupiec coverage p-value | 0.05642997 |
| Exploratory independence p-value | 0.23739818 |

The observed breach rate exceeds the nominal 1%. Under the exact binomial test's
independent-breach assumptions, nominal coverage is rejected at the 5% level.
The rejection is narrow. The asymptotic Kupiec test does not reject at that
level, so the conclusion is sensitive to the choice of diagnostic in this
limited-breach sample. This is evidence to investigate, not proof of universal
model failure or a reason to tune repeatedly until a test is no longer rejected.

First-order transition counts [00,01;10,11] are `[[777, 13], [13, 1]]`. Sparse
transitions restrict the clustering diagnostic's power. Its non-rejection does
not establish independence. Only 8.05 breaches are nominally expected in this
holdout, which limits the strength of coverage and clustering inference.

## Interpretation and limits

The preferred validation score did not ensure satisfactory final-holdout
coverage in this one portfolio and period. A risk review would investigate the
individual breach dates, forecast responsiveness and distributional assumptions.
Any resulting model changes should be described as further development; the
already inspected holdout is no longer an untouched assessment for those changes.

The study uses a current vendor-adjusted historical snapshot rather than
archival point-in-time prices. Prices can be revised. It assumes fixed weights,
constant NAV and zero financing/cash returns. It omits transaction costs,
liquidity, margin, FX conversion and derivative convexity. The study evaluates
VaR forecasts; it does not statistically validate Expected Shortfall. The chosen
portfolio and date range limit generalisation to other portfolios and horizons.

## Reproduce

See the Real-data research example section of `README.md`. The code creates
`.real-data-cache/` and `real_data_output/` locally and excludes both from Git.
Use the preserved cache for an exact snapshot rerun. `--refresh` deliberately
replaces it with a newly validated snapshot, which may change the data and results.
The standalone report and the separate personal snapshot archive are not part
of the GitHub source upload.
