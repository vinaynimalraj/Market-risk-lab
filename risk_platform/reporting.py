"""Portable HTML reports and machine-readable exports."""
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent.parent


def report_html(report, *, live=False, token=""):
    # Escape '<' so an uploaded asset name cannot terminate the JSON script tag.
    payload = json.dumps(report, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (ROOT / "risk_platform" / "dashboard.html").read_text(encoding="utf-8")
    return (template.replace("__LIVE_MODE__", "true" if live else "false")
            .replace("__API_TOKEN__", token)
            .replace("__REPORT_JSON__", payload))


def export_report(report, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "risk_report.html").write_text(report_html(report), encoding="utf-8")
    (directory / "risk_report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    for key in ("backtest", "current_models", "contributions", "scenarios", "scenario_detail", "limit_checks"):
        pd.DataFrame(report[key]).to_csv(directory / f"{key}.csv", index=False)
    # Flatten nested transition counts explicitly for portable CSV output.
    validation = pd.DataFrame(report["validation"]).copy()
    validation["transitions"] = validation.transitions.map(json.dumps)
    validation.to_csv(directory / "validation.csv", index=False)
    return directory / "risk_report.html"
