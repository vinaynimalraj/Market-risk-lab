# Methodology and research boundaries

## Data and portfolio convention

Let P[i,t] be a daily adjusted asset price in the portfolio base currency.
Simple asset return r[i,t] = P[i,t] / P[i,t-1] - 1. Input rows must be ordered
and complete. Missing prices are rejected rather than forward-filled. Date
spacing is checked only for obviously non-daily input; holiday calendars and
price adjustment quality cannot be established from a CSV alone.

With signed, constant NAV weights w[i], daily hypothetical portfolio loss is
L[t] = -sum(w[i] * r[i,t]). Positive L means loss; negative L means profit.
The position vector is held fixed across one-day observations; constant NAV
scales every day's hypothetical loss into money. This reconstructs a fixed
portfolio across history. It does not claim to reconstruct actual trading,
daily NAV, buy-and-hold performance, or financing requirements.

Weights need not sum to one. Gross exposure is sum(abs(w)); net exposure is
sum(w). Cash/financing is 1 - net exposure and earns zero. Short borrowing costs,
transaction costs, bid-ask spreads, market impact, margin and FX conversion
are excluded. Prices must already include any desired split/dividend adjustments.

## One-day models

For confidence alpha, VaR is an alpha quantile of the loss distribution.
Forecasts are signed; a negative threshold can indicate a gain rather than a loss.

### Historical

Each of the n lookback losses has probability 1/n. VaR uses the inverse empirical
CDF, implemented by NumPy's `quantile(..., method="inverted_cdf")`.
Expected Shortfall averages exactly the worst q = n*(1-alpha) observations of
tail mass. For q = k + f, it uses the k largest losses plus fraction f of the
next, divided by q. Boundary ties share their tail mass equally for attribution.

Example: losses 0,1,...,9 at 75% confidence give VaR 7 and ES
(9 + 8 + 0.5*7)/2.5 = 8.2. This avoids approximating ES by taking every observed
loss greater than or equal to VaR, which can include too much probability mass.

At n=252 and alpha=.99, the tail mass is only 2.52 observations. ES is highly
sensitive to the worst few sample days; the application highlights this.

### Gaussian

Losses are assumed normal with sample mean mu and sample standard deviation s
(ddof=1). With z = normal quantile(alpha), forecasts are:

- VaR = mu + s*z.
- ES = mu + s*normal_density(z)/(1-alpha).

This is a distributional assumption, not a claim about actual market returns.

### EWMA Gaussian

The mean is assumed zero. For losses oldest to newest, weights are proportional
to lambda^(n-1),...,lambda,1 and normalised to sum to one. Estimated variance is
the weighted sum of squared losses, not a demeaned weighted sample variance.
Normal VaR/ES use its square root and a zero mean. Lambda defaults to .94.

This is a finite-window normalised EWMA estimator, not an infinite-history
recursion or a fitted GARCH model. It reacts to recent squared losses but retains
the normal-tail assumption.

## Chronological research workflow

The split is applied to the N dated portfolio losses after converting prices
to returns. The first price establishes the baseline for the first return.
Development ends after floor(0.6 N) losses, validation ends after floor(0.8 N)
losses, and the final holdout contains the remainder. Development supplies the
initial lookback history.

Confidence, lookback length and EWMA decay are supplied before a run. Each
candidate is scored on the same validation dates with a full prior lookback.
The model with the smallest mean VaR quantile loss wins. Exact ties follow
the order Historical, Gaussian, EWMA Gaussian. Coverage and breach clustering
are diagnostic statistics and do not enter the selection rule. If no validation
date has a full lookback, selection and final holdout evaluation are unavailable.

The selection and its settings are frozen before scoring the final holdout.
Rolling estimates on each holdout date use the full prior lookback, which can
include earlier holdout losses as they become available. Repeatedly consulting
holdout results while choosing settings compromises the holdout as an independent
assessment. The full-history rolling comparison remains descriptive and plays
no role in selecting the model. The bundled example uses simulated prices.

## Rolling forecasts and diagnostics

For target t, training uses observations t-window,...,t-1. Neither realised
loss L[t] nor later observations enter that forecast. The latest current-risk
estimate uses the last full window and is intended for the next observation,
whose calendar date is not guessed.

A breach is I[t] = 1 if L[t] > VaR[t], otherwise zero. Equality is not a breach.
The nominal expected count is N*(1-alpha). With discrete empirical quantiles,
ties and finite samples, the actual expected rate need not equal that nominal
rate exactly. These backtests are research diagnostics, not automatic model certification.

- **Exact binomial coverage**: two-sided test under independent Bernoulli
  breaches with probability p=1-alpha. The UI uses this test for its coverage
  conclusion, at 5%. Both under- and over-exceedance can lead to rejection.
- **Kupiec coverage**: twice the difference between unrestricted Bernoulli
  log likelihood at observed breach proportion and the likelihood at p.
  Its asymptotic reference distribution is chi-squared with one degree of freedom.
  Zero and all-breach boundaries use the limit convention 0*log(0)=0.
- **First-order independence**: compare pooled transition likelihood against
  separate breach probabilities conditional on the preceding breach indicator.
  Its usual asymptotic reference is chi-squared with one degree of freedom.
  If a previous-day state was never observed, the diagnostic is unavailable.
  Sparse transitions are flagged and p-values are exploratory. Independence
  testing cannot detect every form of temporal dependence.
- **Quantile loss**: error e=L-VaR, score=(alpha-1[e<0])*e. Smaller average score
  is better for this scoring rule over identical dates. This is not evidence
  that a model dominates at every horizon, confidence or portfolio.

Coverage and independence are reported separately; there is no combined
conditional-coverage claim. Repeated or overlapping training windows and a
limited number of breaches restrict inference. The dashboard flags either
evaluation period when it has fewer than 250 scored observations or fewer than
20 expected breaches. These thresholds are descriptive warnings. P-values
receive no multiple-testing adjustment. "Not rejected" is not "passed".
ES forecasts are displayed but ES is **not statistically backtested** in v0.1.

## Attribution

Annualised portfolio volatility is sqrt(w'Cov(r)w)*sqrt(252), using the latest
lookback sample covariance. Asset Euler contributions are
w[i]*(Cov(r)w)[i]/portfolio_daily_sigma * sqrt(252). They sum to portfolio
annualised volatility. Degenerate zero-volatility portfolios return zero
contributions. The annualisation convention is a descriptive square-root-time
scaling and is not a multi-day VaR estimate.

Historical ES contributions average each asset's loss -w[i]*r[i,t] using the
same fractional tail scenario weights as portfolio ES. They sum to historical
portfolio ES. Negative contributions offset losses in these selected scenarios;
they are not guaranteed hedges in future crises.

## Stress tests and limits

Hypothetical scenarios explicitly specify each asset's return shock. Portfolio
loss is -sum(w[i]*shock[i]). These are instantaneous what-if scenarios without
assigned probabilities. The largest-position shock is chosen adverse to that
position's sign; the uniform up/down shocks help expose long/short behaviour.
They are illustrative and do not establish adequate scenario coverage.

The historical replay selects the largest five-observation portfolio loss in
the supplied history, using each asset's cumulative return over that window.
Asset units remain fixed over the five returns. It does not compound daily
constant-weight portfolio returns. Selection is in hindsight and includes all
supplied history, independent of the current model lookback. A replay of
synthetic data is not a replay of an actual historical crisis. Different stress
horizons remain labelled and should not be treated as equivalent probabilities.

Default limits are examples: one-day VaR 3%, ES 4%, stress loss 15%, gross
exposure 2 times NAV and largest absolute asset weight 60%. They are editable,
are not recommendations and are not derived from a hedge fund mandate or
regulation. There is no regulatory traffic-light or capital calculation.

## Sources for further reading

- NumPy, empirical quantile methods:
  https://numpy.org/doc/2.3/reference/generated/numpy.quantile.html
- SciPy, exact binomial test:
  https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html
- G. P. Samanta et al., *Measuring Market Risk – An Application of Value-at-risk
  to Select Government Bonds in India*, RBI: model comparison and backtesting
  discussion. This is a banking research reference, not hedge fund regulation:
  https://www.rbi.org.in/scripts/bs_viewcontent.aspx?Id=2246
- Man Group, *The Many Hats of the Multi-Strat Risk Manager*, for investment
  risk context: https://www.man.com/insights/many-hats-multi-strat-risk

The implemented model definitions and conventions above take precedence when
interpreting this application's results.
