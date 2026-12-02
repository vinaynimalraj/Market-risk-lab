"""Download and analyse the fixed SPY/TLT/GLD research portfolio."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform

import pandas as pd

from risk_platform.data import read_prices, validate_prices
from risk_platform.engine import analyse
from risk_platform.reporting import export_report


WEIGHTS = {"SPY": .60, "TLT": .30, "GLD": .10}
SETTINGS = {"currency": "USD", "nav": 1_000_000, "confidence": .99,
            "window": 252, "decay": .94}
SOURCE = "Yahoo Finance via yfinance"
CALENDAR = "XNYS"
REQUEST = {
    "start": "2010-01-01",
    "end": "2026-01-01",  # yfinance treats end as exclusive.
    "interval": "1d",
    "auto_adjust": True,
    "back_adjust": False,
    "repair": False,
    "keepna": True,
    "ignore_tz": True,
    "group_by": "column",
    "multi_level_index": True,
    "threads": False,
    "progress": False,
}
ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".real-data-cache"
OUTPUT = ROOT / "real_data_output"


def expected_sessions():
    import exchange_calendars

    last_day = pd.Timestamp(REQUEST["end"]) - pd.Timedelta(days=1)
    calendar = exchange_calendars.get_calendar(CALENDAR, start=REQUEST["start"], end=last_day)
    return calendar.sessions


def validate_study_prices(prices, sessions):
    if not prices.columns.is_unique or set(prices.columns) != set(WEIGHTS):
        raise ValueError("Adjusted closes must contain SPY, TLT and GLD exactly once.")
    prices = validate_prices(prices.loc[:, list(WEIGHTS)])
    if not prices.index.equals(sessions):
        missing = sessions.difference(prices.index)
        unexpected = prices.index.difference(sessions)
        raise ValueError(
            f"Dates do not match the expected {CALENDAR} sessions. "
            f"Missing: {len(missing)} (first: {missing[0] if len(missing) else 'none'}). "
            f"Unexpected: {len(unexpected)} (first: {unexpected[0] if len(unexpected) else 'none'})."
        )
    return prices.rename_axis("Date")


def adjusted_closes(raw, sessions):
    """With auto_adjust=True, yfinance returns the adjusted series as Close."""
    if not isinstance(raw, pd.DataFrame) or raw.empty:
        raise ValueError("Yahoo Finance returned no rows or an invalid price table.")
    if not isinstance(raw.columns, pd.MultiIndex) or raw.columns.nlevels != 2:
        raise ValueError("Expected grouped Yahoo Finance price columns.")
    if "Close" not in raw.columns.get_level_values(0):
        raise ValueError("Yahoo Finance did not return adjusted Close columns.")
    return validate_study_prices(raw["Close"], sessions)


def package_versions():
    return {"python": platform.python_version(),
            **{package: version(package) for package in
               ("numpy", "pandas", "scipy", "yfinance", "exchange-calendars")}}


def load_prices(cache, sessions, *, refresh=False):
    csv_path = cache / "adjusted_prices.csv"
    metadata_path = cache / "provenance.json"
    specification = dict(source=SOURCE, symbols=list(WEIGHTS), calendar=CALENDAR,
                         request=REQUEST, end_is_exclusive=True, price_field="Close")
    if refresh or not (csv_path.exists() or metadata_path.exists()):
        import yfinance

        cache.mkdir(parents=True, exist_ok=True)
        yfinance.set_tz_cache_location(str(cache / "yfinance"))
        raw = yfinance.download(list(WEIGHTS), **REQUEST)
        downloaded_at = datetime.now(timezone.utc).isoformat()
        downloaded = adjusted_closes(raw, sessions)
        payload = downloaded.to_csv(date_format="%Y-%m-%d").encode("utf-8")
        provenance = dict(**specification, downloaded_at_utc=downloaded_at,
                          download_versions=package_versions(), sha256=sha256(payload).hexdigest())
        prices = validate_study_prices(read_prices(payload.decode("utf-8")), sessions)
        csv_path.write_bytes(payload)
        metadata_path.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        return prices, provenance

    if not (csv_path.is_file() and metadata_path.is_file()):
        raise ValueError("Incomplete price cache. Use --refresh to download again.")
    payload = csv_path.read_bytes()
    provenance = json.loads(metadata_path.read_text(encoding="utf-8"))
    if (not isinstance(provenance, dict)
            or any(provenance.get(key) != value for key, value in specification.items())
            or provenance.get("sha256") != sha256(payload).hexdigest()
            or not provenance.get("downloaded_at_utc")
            or not provenance.get("download_versions")):
        raise ValueError("Cached prices or provenance failed verification. Use --refresh to download again.")
    return validate_study_prices(read_prices(payload.decode("utf-8")), sessions), provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Download a fresh price snapshot.")
    args = parser.parse_args()
    try:
        prices, provenance = load_prices(CACHE, expected_sessions(), refresh=args.refresh)
        report = analyse(prices, pd.Series(WEIGHTS), source=SOURCE, **SETTINGS)
        report["metadata"]["price_provenance"] = {
            **provenance, "price_rows": len(prices), "portfolio_weights": WEIGHTS,
            "analysis_versions": package_versions(),
        }
        html = export_report(report, OUTPUT)
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(1, f"Real-data study failed: {exc}\n")

    research = report["research"]
    selected = research["selected"]
    holdout = research["holdout"]
    print(f"Validated {len(prices):,} price rows from {prices.index[0].date()} to {prices.index[-1].date()}.")
    print(f"Selected on validation: {selected['model']}")
    print(f"Final holdout: {holdout['breaches']} / {holdout['observations']} breaches, "
          f"{holdout['expected_breaches']:.2f} expected, "
          f"mean quantile loss {holdout['mean_quantile_loss']:.6f}.")
    print(f"Report: {html}")


if __name__ == "__main__":
    main()
