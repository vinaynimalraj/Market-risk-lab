import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from risk_platform.backtesting import rolling_backtest
from risk_platform.data import demo_data, read_prices, read_weights
from risk_platform.engine import Limits, analyse, read_scenarios, scenario_analysis
from risk_platform.reporting import export_report, report_html


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prices, cls.weights = demo_data()
        cls.prices = prices.iloc[:100]
        cls.report = analyse(cls.prices, cls.weights, window=40, confidence=.95)

    def test_forecasts_exclude_realised_and_future_losses(self):
        dates = pd.bdate_range("2025-01-01", periods=70)
        losses = pd.Series(np.linspace(-.01, .02, 70), index=dates)
        first = rolling_backtest(losses, window=20)
        changed = losses.copy()
        changed.iloc[35:] += .25
        second = rolling_backtest(changed, window=20)
        cutoff = dates[35].date().isoformat()
        columns = ["date", "model", "var", "es", "training_end"]
        pd.testing.assert_frame_equal(first.loc[first.date <= cutoff, columns],
                                      second.loc[second.date <= cutoff, columns])
        self.assertTrue((first.training_end < first.date).all())

    def test_chronological_research_freezes_selection_and_forecasts(self):
        baseline = self.report["research"]
        changed_prices = self.prices.copy()
        # First holdout loss is the return ending at price index 80.
        changed_prices.iloc[80:, 0] *= 4
        changed = analyse(changed_prices, self.weights, window=40, confidence=.95)["research"]
        self.assertEqual(baseline["validation"], changed["validation"])
        self.assertEqual(baseline["selected"], changed["selected"])
        self.assertEqual(baseline["selected"]["model"],
                         min(baseline["validation"], key=lambda row: row["mean_quantile_loss"])["model"])

        periods = baseline["periods"]
        self.assertEqual([period["observations"] for period in periods], [59, 20, 20])
        self.assertEqual(periods[0]["start"], self.prices.index[1].date().isoformat())
        self.assertEqual(periods[1]["end"], self.prices.index[79].date().isoformat())
        original_rows = pd.DataFrame(baseline["holdout"]["forecasts"])
        changed_rows = pd.DataFrame(changed["holdout"]["forecasts"])
        self.assertEqual(original_rows.date.iloc[0], periods[2]["start"])
        self.assertEqual(original_rows.date.iloc[-1], periods[2]["end"])
        self.assertEqual(set(original_rows.model), {baseline["selected"]["model"]})
        self.assertTrue((original_rows.training_end < original_rows.date).all())
        columns = ["date", "model", "training_end", "var", "es"]
        pd.testing.assert_series_equal(original_rows.loc[0, columns], changed_rows.loc[0, columns])
        self.assertNotEqual(original_rows.actual_loss.iloc[0], changed_rows.actual_loss.iloc[0])
        self.assertEqual(original_rows.training_end.iloc[1], original_rows.date.iloc[0])
        self.assertNotEqual(original_rows.es.iloc[1], changed_rows.es.iloc[1])
        self.assertTrue(any("Final holdout" in warning and "expected breaches" in warning
                            for warning in baseline["warnings"]))

    def test_late_warmup_leaves_selection_unavailable(self):
        result = analyse(self.prices, self.weights, window=80)["research"]
        self.assertEqual(result["validation"], [])
        self.assertIsNone(result["selected"])
        self.assertIsNone(result["holdout"])
        self.assertTrue(any("No validation dates" in warning for warning in result["warnings"]))

    def test_first_backtest_forecast_by_hand(self):
        dates = pd.bdate_range("2025-01-01", periods=23)
        losses = pd.Series(np.arange(23) / 1000, index=dates)
        result = rolling_backtest(losses, window=20, confidence=.95)
        first = result.iloc[0]
        self.assertEqual(first.date, dates[20].date().isoformat())
        self.assertAlmostEqual(first["var"], .018)
        self.assertAlmostEqual(first.es, .019)
        self.assertAlmostEqual(first.actual_loss, .020)
        self.assertTrue(first.breach)

    def test_contributions_reconcile(self):
        r = self.report
        total_es = sum(x["es_contribution"] for x in r["contributions"])
        self.assertAlmostEqual(total_es, r["current_models"][0]["es"])
        total_vol = sum(x["annual_vol_contribution"] for x in r["contributions"])
        self.assertAlmostEqual(total_vol, r["metadata"]["annualised_volatility"])

    def test_nav_scales_money_but_not_fractional_risk(self):
        doubled = analyse(self.prices, self.weights, nav=2_000_000, window=40, confidence=.95)
        self.assertEqual(self.report["backtest"], doubled["backtest"])
        for a, b in zip(self.report["current_models"], doubled["current_models"]):
            self.assertAlmostEqual(a["var"], b["var"])
            self.assertAlmostEqual(a["var_amount"] * 2, b["var_amount"])

    def test_short_position_profit_on_price_fall(self):
        weights = pd.Series({"A": -.5})
        rows, detail = scenario_analysis({"fall": {"A": -.2}}, weights, 1000)
        self.assertAlmostEqual(rows[0]["loss_amount"], -100)
        self.assertAlmostEqual(detail[0]["loss_contribution"], -.1)

    def test_five_day_replay_fixed_units_by_hand(self):
        # Opposite returns cancel daily for rebalanced weights but fixed-unit
        # cumulative price changes do not. Check the latter is used.
        prices = pd.DataFrame({"A": 100 * 1.01 ** np.arange(32),
                               "B": 100 * .99 ** np.arange(32)},
                              index=pd.bdate_range("2025-01-01", periods=32))
        weights = pd.Series({"A": .5, "B": .5})
        r = analyse(prices, weights, window=20)
        expected = -(.5 * (1.01**5 - 1) + .5 * (.99**5 - 1))
        self.assertAlmostEqual(r["historical_replay"]["loss"], expected)

    def test_identical_long_short_positions_cancel(self):
        p = pd.DataFrame({"A": self.prices.EQUITY_US, "B": self.prices.EQUITY_US})
        r = analyse(p, pd.Series({"A": .5, "B": -.5}), window=40)
        for row in r["current_models"]:
            self.assertAlmostEqual(row["var"], 0)
            self.assertAlmostEqual(row["es"], 0)

    def test_limit_alerts(self):
        r = analyse(self.prices, self.weights, window=40, limits=Limits(gross_exposure=.5))
        check = next(x for x in r["limit_checks"] if x["check"] == "Gross exposure")
        self.assertEqual(check["status"], "BREACH")

    def test_single_asset_and_zero_volatility(self):
        prices = pd.DataFrame({"CASHLIKE": np.full(50, 100.)},
                              index=pd.bdate_range("2025-01-01", periods=50))
        r = analyse(prices, pd.Series({"CASHLIKE": 1.}), window=20)
        self.assertEqual(r["metadata"]["annualised_volatility"], 0)
        json.dumps(r, allow_nan=False)

    def test_portable_exports(self):
        with tempfile.TemporaryDirectory() as directory:
            path = export_report(self.report, directory)
            self.assertTrue(path.is_file())
            self.assertEqual(json.loads((Path(directory) / "risk_report.json").read_text())["metadata"], self.report["metadata"])
            csv = pd.read_csv(Path(directory) / "backtest.csv")
            self.assertEqual(len(csv), (99 - 40) * 3)

    def test_uploaded_name_cannot_close_script_tag(self):
        r = dict(self.report)
        r["malicious_name"] = '</script><script>alert("injection")</script>__LIVE_MODE__'
        html = report_html(r)
        self.assertNotIn(r["malicious_name"], html)
        self.assertIn('\\u003c/script>', html)
        self.assertIn('__LIVE_MODE__', html)


class DataValidationTests(unittest.TestCase):
    def test_csv_roundtrip_and_asset_alignment(self):
        prices, weights = demo_data()
        restored = read_prices(prices.to_csv())
        restored_weights = read_weights(weights.iloc[::-1].rename_axis("asset").to_csv(), prices.columns)
        np.testing.assert_allclose(prices, restored)
        np.testing.assert_allclose(weights, restored_weights)

    def test_bad_prices_rejected(self):
        examples = [
            "Date,A\n2025-01-01,100\n2025-01-01,101\n2025-01-02,102\n",
            "Date,A\n2025-01-03,100\n2025-01-02,101\n2025-01-04,102\n",
            "Date,A\n2025-01-01,100\n2025-01-02,\n2025-01-03,102\n",
            "Date,A\n2025-01-01,100\n2025-01-02,0\n2025-01-03,102\n",
            "Date,A,A\n2025-01-01,100,100\n2025-01-02,101,101\n2025-01-03,102,102\n",
        ]
        for text in examples:
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_prices(text)

    def test_asset_mismatch_and_duplicates_rejected(self):
        for text in ["asset,weight\nA,.5\nB,.5", "asset,weight\nA,.5\nA,.5"]:
            with self.assertRaises(ValueError):
                read_weights(text, ["A"])

    def test_scenarios_validate_coverage_and_bounds(self):
        for text in ["scenario,asset,shock\nfall,A,-1.1", "scenario,asset,shock\nfall,B,-.1"]:
            with self.assertRaises(ValueError):
                read_scenarios(text, ["A"])

    def test_bad_configuration_rejected(self):
        prices, weights = demo_data()
        for kwargs in [dict(window=19), dict(window=20.5), dict(confidence=1),
                       dict(nav=-1), dict(currency="pounds"), dict(decay=1),
                       dict(limits=Limits(var=float("nan")))]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                analyse(prices, weights, **kwargs)


if __name__ == "__main__":
    unittest.main()
