from http.client import HTTPConnection
from http.server import HTTPServer
import json
import threading
import unittest

from app import analyse_payload, make_handler
from risk_platform.data import demo_data
from risk_platform.engine import analyse


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prices, weights = demo_data()
        cls.prices = prices.iloc[:55]
        cls.weights = weights
        report = analyse(cls.prices, cls.weights, window=20)
        cls.server = HTTPServer(("127.0.0.1", 0), make_handler(report, "test-token"))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, payload=None, token="test-token"):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        headers = {"Content-Type": "application/json", "X-Risk-Token": token}
        connection.request(method, path, body=json.dumps(payload) if payload is not None else None,
                           headers=headers)
        response = connection.getresponse()
        status, body, response_headers = response.status, response.read(), dict(response.getheaders())
        connection.close()
        return status, body, response_headers

    def test_homepage_and_no_arbitrary_file_access(self):
        status, body, headers = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Understand the downside", body)
        self.assertIn("Content-Security-Policy", headers)
        self.assertEqual(self.request("GET", "/../../app.py")[0], 404)

    def test_api_requires_dashboard_token(self):
        self.assertEqual(self.request("POST", "/api/analyse", {}, token="wrong")[0], 403)

    def test_valid_custom_csv_analysis(self):
        payload = dict(prices=self.prices.to_csv(),
                       weights=self.weights.rename_axis("asset").to_csv(), window=20,
                       confidence=.95, nav=200_000, currency="GBP")
        status, body, _ = self.request("POST", "/api/analyse", payload)
        self.assertEqual(status, 200)
        report = json.loads(body)
        self.assertEqual(report["metadata"]["nav"], 200_000)
        self.assertEqual(report["metadata"]["backtest_observations"], 34)

    def test_malformed_input_is_clear_error(self):
        status, body, _ = self.request("POST", "/api/analyse", {"prices": "bad"})
        self.assertEqual(status, 400)
        self.assertIn("both", json.loads(body)["error"])

    def test_sample_files_download(self):
        for name in ["prices.csv", "portfolio.csv", "scenarios.csv"]:
            status, body, headers = self.request("GET", "/sample/" + name)
            self.assertEqual(status, 200)
            self.assertGreater(len(body), 30)
            self.assertIn("text/csv", headers["Content-Type"])

    def test_invalid_payload_type(self):
        with self.assertRaises(ValueError):
            analyse_payload([])


if __name__ == "__main__":
    unittest.main()
