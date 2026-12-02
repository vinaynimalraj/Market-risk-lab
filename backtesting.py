"""Rolling forecasts and coverage diagnostics, without future observations."""
import numpy as np
import pandas as pd
from scipy.special import xlogy
from scipy.stats import binomtest, chi2

from .models import forecast_all


def _bernoulli_ll(successes, failures, probability):
    return float(xlogy(successes, probability) + xlogy(failures, 1 - probability))


def coverage_statistics(breaches, confidence):
    raw = np.asarray(breaches)
    if raw.ndim != 1 or not len(raw) or not np.isin(raw, [0, 1]).all():
        raise ValueError("Breach indicators must be a non-empty binary sequence.")
    if not np.isfinite(confidence) or not 0 < confidence < 1:
        raise ValueError("Confidence must lie strictly between zero and one.")
    hits = raw.astype(int)
    n, x = len(hits), int(hits.sum())
    probability = 1 - confidence
    lr = max(0., -2 * (_bernoulli_ll(x, n - x, probability)
                       - _bernoulli_ll(x, n - x, x / n)))
    # A two-sided test can reject for too few breaches as well as too many.
    exact_p = float(binomtest(x, n, probability).pvalue)
    counts = np.zeros((2, 2), dtype=int)
    for previous, current in zip(hits[:-1], hits[1:]):
        counts[previous, current] += 1
    ind_lr = ind_p = None
    if len(hits) > 1 and (counts.sum(axis=1) > 0).all():
        p = counts[:, 1].sum() / counts.sum()
        null_ll = _bernoulli_ll(counts[:, 1].sum(), counts[:, 0].sum(), p)
        alt_ll = sum(_bernoulli_ll(row[1], row[0], row[1] / row.sum())
                     for row in counts)
        ind_lr = max(0., -2 * (null_ll - alt_ll))
        ind_p = float(chi2.sf(ind_lr, 1))
    return {
        "observations": n, "breaches": x, "expected_breaches": n * probability,
        "breach_rate": x / n, "kupiec_lr": lr,
        "kupiec_p": float(chi2.sf(lr, 1)), "exact_coverage_p": exact_p,
        "coverage_conclusion": "Rejected at 5%" if exact_p < .05 else "Not rejected at 5%",
        "independence_lr": ind_lr, "independence_p": ind_p,
        "transitions": counts.tolist(),
        "independence_note": (
            "Unavailable: both previous-day states were not observed."
            if ind_p is None else
            "Sparse transitions: asymptotic p-value is exploratory."
            if (counts < 5).any() else "Asymptotic first-order independence diagnostic."
        ),
    }


def rolling_backtest(losses, window=252, confidence=.99, decay=.94):
    if not isinstance(window, int) or isinstance(window, bool) or window < 20:
        raise ValueError("Lookback must be an integer of at least 20 observations.")
    if not isinstance(losses, pd.Series) or not isinstance(losses.index, pd.DatetimeIndex):
        raise ValueError("Losses need a DatetimeIndex.")
    if (not losses.index.is_unique or not losses.index.is_monotonic_increasing
            or not np.isfinite(losses.to_numpy(dtype=float)).all()):
        raise ValueError("Losses must be finite and dates unique and increasing.")
    if len(losses) <= window:
        raise ValueError(f"Need more than {window} daily returns for a backtest.")
    rows = []
    values = losses.to_numpy(dtype=float)
    for t in range(window, len(losses)):
        # Slice excludes t: the realised loss is never part of its own forecast.
        forecasts = forecast_all(values[t - window:t], confidence, decay)
        for name, forecast in forecasts.items():
            actual = float(values[t])
            error = actual - forecast.var
            rows.append({
                "date": losses.index[t].date().isoformat(), "model": name,
                "training_start": losses.index[t - window].date().isoformat(),
                "training_end": losses.index[t - 1].date().isoformat(),
                "actual_loss": actual, "var": forecast.var, "es": forecast.es,
                "breach": bool(actual > forecast.var),
                "quantile_loss": (confidence - float(error < 0)) * error,
            })
    return pd.DataFrame(rows)


def summarise_backtest(backtest, confidence):
    summaries = []
    for name, group in backtest.groupby("model", sort=False):
        stats = coverage_statistics(group.breach, confidence)
        stats.update(model=name, mean_var=float(group["var"].mean()),
                     mean_quantile_loss=float(group.quantile_loss.mean()))
        summaries.append(stats)
    return summaries
