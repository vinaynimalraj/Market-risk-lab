from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import pandas as pd

from run_real_data import REQUEST, WEIGHTS, adjusted_closes, expected_sessions, load_prices


class RealDataImporterTests(unittest.TestCase):
    def setUp(self):
        # The exchange was closed on 1 January 2025.
        self.sessions = pd.DatetimeIndex(["2024-12-30", "2024-12-31", "2025-01-02", "2025-01-03"])
        closes = pd.DataFrame({"GLD": [244., 241., 245., 246.],
                               "TLT": [87., 88., 89., 90.],
                               "SPY": [588., 585., 584., 591.]}, index=self.sessions)
        self.raw = pd.concat({"Open": closes + 1, "Close": closes}, axis=1)

    @unittest.skipUnless(find_spec("exchange_calendars"), "optional real-data dependency")
    def test_calendar_covers_requested_period_and_closures(self):
        sessions = expected_sessions()
        self.assertEqual(sessions[0], pd.Timestamp("2010-01-04"))
        self.assertEqual(sessions[-1], pd.Timestamp("2025-12-31"))
        self.assertEqual(len(sessions), 4024)
        self.assertNotIn(pd.Timestamp("2025-01-09"), sessions)

    def test_extracts_adjusted_closes_in_portfolio_order(self):
        actual = adjusted_closes(self.raw, self.sessions)
        expected = self.raw["Close"].loc[:, list(WEIGHTS)].rename_axis("Date")
        pd.testing.assert_frame_equal(actual, expected)

    def test_rejects_missing_and_extra_assets(self):
        missing = self.raw.drop(columns=[("Close", "TLT")])
        extra = self.raw.rename(columns={"Open": "Close"})
        for raw in (missing, extra):
            with self.subTest(columns=raw.columns), self.assertRaisesRegex(ValueError, "exactly once"):
                adjusted_closes(raw, self.sessions)

    def test_rejects_missing_session_and_unexpected_date(self):
        for raw in (self.raw.drop(self.sessions[1]),
                    self.raw.rename(index={self.sessions[2]: pd.Timestamp("2025-01-01")})):
            with self.subTest(dates=raw.index), self.assertRaisesRegex(ValueError, "Missing: 1"):
                adjusted_closes(raw, self.sessions)

    def test_rejects_unsorted_duplicate_and_timezone_aware_dates(self):
        duplicate = self.raw.rename(index={self.sessions[2]: self.sessions[1]})
        for raw in (self.raw.iloc[::-1], duplicate, self.raw.tz_localize("UTC")):
            with self.subTest(dates=raw.index), self.assertRaisesRegex(ValueError, "dates"):
                adjusted_closes(raw, self.sessions)

    def test_rejects_partial_nonpositive_or_nonfinite_prices(self):
        for invalid_price in (float("nan"), 0, -1, float("inf")):
            raw = self.raw.copy()
            raw.loc[self.sessions[1], ("Close", "SPY")] = invalid_price
            with self.subTest(price=invalid_price), self.assertRaisesRegex(ValueError, "positive"):
                adjusted_closes(raw, self.sessions)

    def test_rejects_empty_download(self):
        with self.assertRaisesRegex(ValueError, "no rows"):
            adjusted_closes(self.raw.iloc[:0], self.sessions)

    def test_rejects_missing_or_invalid_provider_response(self):
        for raw in (None, "provider error", [1, 2, 3], pd.Series([1, 2])):
            with self.subTest(response=type(raw).__name__), self.assertRaisesRegex(ValueError, "no rows"):
                adjusted_closes(raw, self.sessions)

    def test_records_explicit_request_and_reuses_verified_snapshot(self):
        downloader = Mock(return_value=self.raw)
        provider = SimpleNamespace(download=downloader, set_tz_cache_location=Mock())
        with tempfile.TemporaryDirectory() as directory, patch.dict("sys.modules", yfinance=provider):
            cache = Path(directory)
            with patch("run_real_data.package_versions", return_value={"yfinance": "fixture"}):
                prices, provenance = load_prices(cache, self.sessions)
            self.assertEqual(REQUEST["start"], "2010-01-01")
            self.assertEqual(REQUEST["end"], "2026-01-01")
            self.assertIs(REQUEST["auto_adjust"], True)
            self.assertIs(REQUEST["repair"], False)
            self.assertIs(REQUEST["keepna"], True)
            downloader.assert_called_once_with(list(WEIGHTS), **REQUEST)
            snapshot = cache / "adjusted_prices.csv"
            self.assertEqual(provenance["sha256"], sha256(snapshot.read_bytes()).hexdigest())
            self.assertIn("downloaded_at_utc", provenance)
            self.assertEqual(provenance["download_versions"], {"yfinance": "fixture"})
            cached_prices, cached_provenance = load_prices(cache, self.sessions)
            pd.testing.assert_frame_equal(prices, cached_prices)
            self.assertEqual(provenance, cached_provenance)
            downloader.assert_called_once()

            downloader.return_value = self.raw.iloc[:0]
            with self.assertRaisesRegex(ValueError, "no rows"):
                load_prices(cache, self.sessions, refresh=True)
            self.assertEqual(load_prices(cache, self.sessions)[1], provenance)

            snapshot.write_bytes(snapshot.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "failed verification"):
                load_prices(cache, self.sessions)


if __name__ == "__main__":
    unittest.main()
