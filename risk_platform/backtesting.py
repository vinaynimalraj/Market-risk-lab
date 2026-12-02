"""Rolling forecasts and coverage diagnostics, without future observations."""
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy.special import xlogy
from scipy.stats import binomtest, chi2

from .models import MODEL_NAMES, forecast_model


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
    return _rolling_forecasts(losses, window, confidence, decay, window, MODEL_NAMES)


def _rolling_forecasts(losses, window, confidence, decay, start, models):
    rows = []
    values = losses.to_numpy(dtype=float)
    for t in range(max(window, start), len(losses)):
        # Slice excludes t: the realised loss is never part of its own forecast.
        for name in models:
            forecast = forecast_model(name, values[t - window:t], confidence, decay)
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


@dataclass(frozen=True)
class SelectedModel:
    model: str
    window: int
    confidence: float
    decay: float


def chronological_research(losses, window, confidence, decay):
    """Select using a pre-holdout prefix, then score the fixed specification."""
    n = len(losses)
    development_end = 3 * n // 5
    validation_end = 4 * n // 5
    bounds = (
        ("Development", 0, development_end),
        ("Validation", development_end, validation_end),
        ("Final holdout", validation_end, n),
    )
    periods = [
        dict(period=name, start=losses.index[start].date().isoformat(),
             end=losses.index[end - 1].date().isoformat(), observations=end - start)
        for name, start, end in bounds
    ]
    validation = []
    holdout = None
    selected = None
    warnings = []
    validation_count = max(0, validation_end - max(window, development_end))
    if validation_count < validation_end - development_end:
        warnings.append("The full lookback is unavailable for some validation dates. "
                        "Only dates with a complete prior window can be scored.")
    if validation_count:
        rows = _rolling_forecasts(losses.iloc[:validation_end], window, confidence,
                                  decay, development_end, MODEL_NAMES)
        validation = summarise_backtest(rows, confidence)
        # Stable model order breaks exact score ties.
        winner = min(validation, key=lambda row: row["mean_quantile_loss"])
        selected = SelectedModel(winner["model"], window, confidence, decay)
        rows = _rolling_forecasts(losses, selected.window, selected.confidence,
                                  selected.decay, validation_end, (selected.model,))
        holdout = summarise_backtest(rows, selected.confidence)[0]
        holdout["forecasts"] = rows.to_dict(orient="records")
    else:
        warnings.append("No validation dates have a complete prior lookback. "
                        "Model selection and final holdout evaluation are unavailable.")

    for name, count in (("Validation", validation_count),
                        ("Final holdout", holdout["observations"] if holdout else 0)):
        if 0 < count < 250:
            warnings.append(f"{name}: only {count} scored observations; evidence is limited.")
        expected = count * (1 - confidence)
        if 0 < expected < 20:
            warnings.append(f"{name}: only {expected:.2f} expected breaches; "
                            "coverage and clustering evidence is limited.")

    return dict(periods=periods, validation=validation,
                selected=asdict(selected) if selected else None,
                holdout=holdout, warnings=warnings)
