"""Strict CSV validation and deterministic fictional example data."""
from io import StringIO

import numpy as np
import pandas as pd


def _read_csv(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("CSV input is empty.")
    # Inspect raw headers: pandas otherwise silently renames duplicate columns.
    import csv
    headers = next(csv.reader(StringIO(text)))
    if len(headers) != len(set(headers)) or any(not h or h != h.strip() for h in headers):
        raise ValueError("CSV headers must be unique, non-empty and have no surrounding spaces.")
    try:
        return pd.read_csv(StringIO(text))
    except Exception as exc:
        raise ValueError(f"Could not read CSV: {exc}") from exc


def validate_prices(prices):
    if not isinstance(prices.index, pd.DatetimeIndex):
        raise ValueError("Prices need dates as their index.")
    if (prices.index.hasnans or not prices.index.is_unique
            or not prices.index.is_monotonic_increasing or prices.index.tz is not None):
        raise ValueError("Price dates must be unique, increasing and timezone-free.")
    if not prices.columns.is_unique or prices.empty or len(prices) < 3:
        raise ValueError("Supply at least three rows and unique asset columns.")
    try:
        result = prices.astype(float)
    except (ValueError, TypeError) as exc:
        raise ValueError("Every price must be numeric.") from exc
    if not np.isfinite(result.to_numpy()).all() or (result <= 0).any().any():
        raise ValueError("Every price must be finite and positive. Missing values are rejected.")
    if len(prices) > 6000 or len(prices.columns) > 50:
        raise ValueError("This learning version supports up to 6,000 rows and 50 assets.")
    return result


def read_prices(text):
    frame = _read_csv(text)
    if "Date" not in frame or len(frame.columns) < 2:
        raise ValueError("Prices CSV needs Date and at least one asset column.")
    raw_dates = frame.pop("Date").astype(str)
    if not raw_dates.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all():
        raise ValueError("Use dates in YYYY-MM-DD format, with no time component.")
    try:
        frame.index = pd.to_datetime(raw_dates, format="%Y-%m-%d", errors="raise")
    except ValueError as exc:
        raise ValueError("Prices contain an invalid date.") from exc
    frame.index.name = "Date"
    return validate_prices(frame)


def validate_weights(weights, assets):
    if not isinstance(weights, pd.Series) or weights.empty or not weights.index.is_unique:
        raise ValueError("Each portfolio asset must appear exactly once.")
    if set(weights.index) != set(assets):
        raise ValueError("Portfolio assets must match the prices CSV columns exactly.")
    try:
        result = weights.reindex(assets).astype(float)
    except (ValueError, TypeError) as exc:
        raise ValueError("Weights must be numeric fractions of NAV.") from exc
    if not np.isfinite(result.to_numpy()).all() or result.abs().sum() == 0:
        raise ValueError("Weights must be finite and at least one position must be non-zero.")
    if result.abs().sum() > 10:
        raise ValueError("This learning version supports gross exposure up to 10 times NAV.")
    return result


def read_weights(text, assets):
    frame = _read_csv(text)
    if set(frame.columns) != {"asset", "weight"}:
        raise ValueError("Portfolio CSV must have exactly asset and weight columns.")
    if frame.asset.isna().any():
        raise ValueError("Asset names cannot be missing.")
    return validate_weights(frame.set_index("asset")["weight"], assets)


def demo_data(seed=42):
    """Synthetic prices, NOT historic market observations or named crisis replays."""
    rng = np.random.default_rng(seed)
    n = 1500
    correlation = np.array([[1, .72, -.1, .08], [.72, 1, -.05, .12],
                            [-.1, -.05, 1, .15], [.08, .12, .15, 1]])
    sigma = np.array([.010, .011, .004, .009])
    shocks = rng.multivariate_normal(np.zeros(4), correlation, n)
    # Common heavy-tail scale and two deliberately higher-volatility periods.
    shocks *= np.sqrt(6 / rng.chisquare(6, n))[:, None]
    regime = np.ones(n)
    regime[400:490] = 2.6
    regime[1000:1080] = 2.0
    log_returns = shocks * sigma * regime[:, None] + np.array([.0002, .00015, .00006, .0001])
    prices = pd.DataFrame(100 * np.exp(np.vstack([np.zeros(4), log_returns]).cumsum(axis=0)),
                          index=pd.bdate_range("2020-01-02", periods=n + 1),
                          columns=["EQUITY_US", "EQUITY_UK", "BONDS", "GOLD"])
    prices.index.name = "Date"
    weights = pd.Series([.55, .25, .20, -.10], index=prices.columns, name="weight")
    return prices, weights
