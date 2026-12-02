# Learn the project in small steps

The aim is to understand and extend a working risk model, so you can explain
your decisions and calculations in an interview.

## Step 1: Read a loss number

For £1,000,000 NAV, a 20% asset weight and a -5% asset return:
asset loss = -0.20*(-0.05)*£1,000,000 = £10,000.
Change the weight to -20%: the loss is -£10,000, meaning a £10,000 gain.
This sign convention drives the rest of the project.

Find the line `losses = -(returns @ weights)` in `risk_platform/engine.py`.
The `@` operation takes weighted sums for every row of returns.

## Step 2: Understand historical VaR and ES

Read `historical` and `tail_weights` in `risk_platform/models.py`.
Work through the ten-loss example in `METHODOLOGY.md`.
Then read `test_empirical_var_and_fractional_es_by_hand` in the tests.

Explain why VaR is a threshold rather than the maximum possible loss, and why
ES needs to include fractional probability mass at its boundary.

## Step 3: Understand the forecast date

Read the slice `values[t - window:t]` in `risk_platform/backtesting.py`.
Python excludes the right endpoint. The target day's loss is therefore excluded.
In `backtest.csv`, compare `training_end` with `date`.

Run the test `test_forecasts_exclude_realised_and_future_losses`. It changes
future observations and confirms that earlier forecasts do not change.

## Step 4: Compare model assumptions

Read `gaussian` and `ewma_gaussian`. Explain the differences between sample
mean/sample volatility and zero mean/recently weighted squared losses.
Try confidence levels 95% and 99% and two lookbacks. Export both reviews before
reloading. Explain why the preferred model may depend on the evaluation period.

Use the Chronological research section to see which model was selected during
validation, then read its separate final holdout results. The 60/20/20 split is
now implemented. Do not choose the most favourable settings after seeing the
holdout and describe those results as an independent assessment.

## Step 5: Build risk judgement

Inspect a stress loss, a coverage result and a risk limit breach. Write a short
analyst note with: observation, possible explanation, evidence, limitation and
proposed next investigation. A model's non-rejection alone is insufficient.

## Useful next Codex tasks

These extend the project after you understand the baseline:

1. "Add reproducible imports of documented daily adjusted historical prices in
   one base currency. Record provenance, retrieval date and data quality checks,
   then evaluate the existing frozen-selection workflow on those inputs."
2. "Add a seeded Monte Carlo study that measures how often the coverage tests
   reject under correctly calibrated independent losses. Report Monte Carlo
   uncertainty and compare rare-breach sample sizes."
3. "Add filtered historical simulation using volatility estimates formed before
   each target day. Explain its assumptions and test that future losses cannot
   affect earlier forecasts."
4. "Add an asset-class scenario editor with clear shock units and complete asset
   coverage. Check long/short signs against manually calculated scenarios."

Use one task at a time, read its changes, run the tests and ask for an explanation
of any unfamiliar calculation. These extensions have not been implemented in v0.1.
