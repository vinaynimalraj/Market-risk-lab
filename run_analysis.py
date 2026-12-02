"""Generate a portable risk review from example data or CSV files."""
import argparse
from pathlib import Path

from app import analyse_payload
from risk_platform.reporting import export_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prices", type=Path, help="Daily adjusted prices CSV, all in base currency")
    parser.add_argument("--portfolio", type=Path, help="Asset/weight CSV")
    parser.add_argument("--scenarios", type=Path, help="Optional scenario/asset/shock CSV")
    parser.add_argument("--nav", type=float, default=1_000_000)
    parser.add_argument("--currency", default="GBP")
    parser.add_argument("--confidence", type=float, default=.99)
    parser.add_argument("--window", type=int, default=252)
    parser.add_argument("--decay", type=float, default=.94)
    parser.add_argument("--limits", type=Path, help="Optional JSON with Limits fields")
    parser.add_argument("--output", type=Path, default=Path("reports"))
    args = parser.parse_args()
    if bool(args.prices) != bool(args.portfolio):
        parser.error("Provide both --prices and --portfolio, or neither for the simulated example.")
    payload = {key: getattr(args, key) for key in ("nav", "currency", "confidence", "window", "decay")}
    try:
        if args.prices:
            payload.update(prices=args.prices.read_text(encoding="utf-8-sig"),
                           weights=args.portfolio.read_text(encoding="utf-8-sig"))
        if args.scenarios:
            payload["scenarios"] = args.scenarios.read_text(encoding="utf-8-sig")
        if args.limits:
            import json
            payload["limits"] = json.loads(args.limits.read_text(encoding="utf-8-sig"))
        report = analyse_payload(payload)
        html = export_report(report, args.output)
    except (ValueError, TypeError, OSError) as exc:
        parser.error(str(exc))
    print(f"Source: {report['metadata']['source']}")
    print(f"Report: {html.resolve()}")
    for row in report["current_models"]:
        print(f"{row['model']}: one-day VaR {row['var']:.2%}; ES {row['es']:.2%}")
    print("See the report for coverage diagnostics, risk limits and assumptions.")


if __name__ == "__main__":
    main()
