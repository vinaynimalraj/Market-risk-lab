"""Local-only dashboard. Run: python app.py"""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import secrets
import threading
import webbrowser

from risk_platform.data import demo_data, read_prices, read_weights
from risk_platform.engine import Limits, analyse, default_scenarios, read_scenarios
from risk_platform.reporting import report_html


def analyse_payload(payload):
    if not isinstance(payload, dict):
        raise ValueError("Request must be a JSON object.")
    supplied_prices, supplied_weights = "prices" in payload, "weights" in payload
    if supplied_prices != supplied_weights:
        raise ValueError("Upload both prices and portfolio weights.")
    if supplied_prices:
        prices = read_prices(payload["prices"])
        weights = read_weights(payload["weights"], prices.columns)
        source = "User-supplied prices; provenance not verified"
    else:
        prices, weights = demo_data()
        source = "SIMULATED: fictional example data, seed 42"
    scenarios = read_scenarios(payload["scenarios"], prices.columns) if "scenarios" in payload else None
    settings = {k: payload[k] for k in ("nav", "currency", "confidence", "window", "decay") if k in payload}
    if "limits" in payload:
        if not isinstance(payload["limits"], dict):
            raise ValueError("Limits must be an object.")
        settings["limits"] = Limits(**payload["limits"])
    return analyse(prices, weights, source=source, scenarios=scenarios, **settings)


def make_handler(initial_report, token):
    class Handler(BaseHTTPRequestHandler):
        def send(self, status, body, content_type):
            if isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(body)

        def error_json(self, status, message):
            self.send(status, json.dumps({"error": message}), "application/json; charset=utf-8")

        def do_GET(self):
            if self.path == "/":
                self.send(200, report_html(initial_report, live=True, token=token), "text/html; charset=utf-8")
            elif self.path.startswith("/sample/"):
                prices, weights = demo_data()
                name = self.path.removeprefix("/sample/")
                if name == "prices.csv":
                    body = prices.to_csv(float_format="%.10f")
                elif name == "portfolio.csv":
                    body = weights.rename_axis("asset").to_csv()
                elif name == "scenarios.csv":
                    import pandas as pd
                    body = pd.DataFrame([dict(scenario=n, asset=a, shock=s)
                                         for n, v in default_scenarios(weights).items()
                                         for a, s in v.items()]).to_csv(index=False)
                else:
                    self.error_json(404, "File not found.")
                    return
                self.send(200, body, "text/csv; charset=utf-8")
            else:
                self.error_json(404, "Page not found.")

        def do_POST(self):
            if self.path != "/api/analyse":
                self.error_json(404, "Endpoint not found.")
                return
            if not secrets.compare_digest(self.headers.get("X-Risk-Token", ""), token):
                self.error_json(403, "Reload the dashboard before submitting.")
                return
            if self.headers.get_content_type() != "application/json":
                self.error_json(415, "Send application/json.")
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 5_000_000:
                    self.error_json(413, "Upload up to 5 MB of JSON/CSV data.")
                    return
                payload = json.loads(self.rfile.read(length))
                report = analyse_payload(payload)
                body = json.dumps(report, allow_nan=False)
            except (ValueError, TypeError, KeyError, OverflowError) as exc:
                self.error_json(400, str(exc))
                return
            self.send(200, body, "application/json; charset=utf-8")

        def log_message(self, format, *args):
            # Avoid logging filenames, portfolio values or raw request bodies.
            pass
    return Handler


def main():
    parser = argparse.ArgumentParser(description="Run the local Market Risk Lab dashboard.")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    print("Calculating the simulated example…", flush=True)
    initial = analyse_payload({})
    token = secrets.token_hex(24)
    try:
        server = HTTPServer(("127.0.0.1", args.port), make_handler(initial, token))
    except OSError as exc:
        raise SystemExit(f"Cannot open port {args.port}: {exc}. Try python app.py --port 8766")
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"Open {url}\nKeep this terminal open. Press Ctrl+C to stop.", flush=True)
    if not args.no_browser:
        timer = threading.Timer(.5, webbrowser.open, args=(url,))
        timer.daemon = True
        timer.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
