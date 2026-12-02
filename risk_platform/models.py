"""One-day loss forecasts. All quantities are fractions of portfolio NAV.

Positive loss means losing money; negative loss means a gain. We deliberately
do not floor forecasts at zero, as doing so changes their statistical meaning.
"""
from dataclasses import dataclass

import numpy as np
from scipy.stats import norm


@dataclass(frozen=True)
class Forecast:
    var: float
    es: float


def checked_losses(losses, confidence):
    values = np.asarray(losses, dtype=float)
    if values.ndim != 1 or len(values) < 2 or not np.isfinite(values).all():
        raise ValueError("Supply at least two finite daily losses in one dimension.")
    if not np.isfinite(confidence) or not 0 < confidence < 1:
        raise ValueError("Confidence must lie strictly between zero and one.")
    return values


def tail_weights(losses, confidence):
    """Weights for the worst (1-confidence) of an empirical distribution.

Each observation has probability 1/n. Fractional mass at the boundary is
included, so a 2.52-observation tail uses two full observations and 0.52 of
the next. Tied losses share their probability mass equally for attribution.
    """
    values = checked_losses(losses, confidence)
    mass = len(values) * (1 - confidence)
    nearest = round(mass)
    if nearest > 0 and np.isclose(mass, nearest, atol=1e-12, rtol=0):
        mass = float(nearest)
    full = int(np.floor(mass))
    order = np.argsort(-values, kind="stable")
    weights = np.zeros(len(values))
    weights[order[:full]] = 1
    if full < len(values):
        weights[order[full]] = mass - full
    boundary = values[order[min(full, len(values) - 1)]]
    tied = values == boundary
    weights[tied] = weights[tied].sum() / tied.sum()
    return weights / mass


def historical(losses, confidence=0.99):
    values = checked_losses(losses, confidence)
    return Forecast(
        float(np.quantile(values, confidence, method="inverted_cdf")),
        float(tail_weights(values, confidence) @ values),
    )


def gaussian(losses, confidence=0.99):
    values = checked_losses(losses, confidence)
    mean, sigma = float(values.mean()), float(values.std(ddof=1))
    z = norm.ppf(confidence)
    return Forecast(float(mean + sigma * z),
                    float(mean + sigma * norm.pdf(z) / (1 - confidence)))


def ewma_gaussian(losses, confidence=0.99, decay=0.94):
    """Finite-window, normalised EWMA second moment; assumed zero mean."""
    values = checked_losses(losses, confidence)
    if not np.isfinite(decay) or not 0 < decay < 1:
        raise ValueError("EWMA decay must lie strictly between zero and one.")
    weights = decay ** np.arange(len(values) - 1, -1, -1)
    weights /= weights.sum()
    sigma = np.sqrt(weights @ values**2)
    z = norm.ppf(confidence)
    return Forecast(float(sigma * z),
                    float(sigma * norm.pdf(z) / (1 - confidence)))


MODEL_NAMES = ("Historical", "Gaussian", "EWMA Gaussian")


def forecast_model(name, losses, confidence, decay):
    if name == "Historical":
        return historical(losses, confidence)
    if name == "Gaussian":
        return gaussian(losses, confidence)
    if name == "EWMA Gaussian":
        return ewma_gaussian(losses, confidence, decay)
    raise ValueError(f"Unknown model: {name}")


def forecast_all(losses, confidence=0.99, decay=0.94):
    return {name: forecast_model(name, losses, confidence, decay) for name in MODEL_NAMES}
