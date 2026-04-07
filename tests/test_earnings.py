"""Tests for analysis.earnings_analysis — pure logic, no network calls."""

from datetime import date

import pandas as pd
import pytest

from analysis.earnings_analysis import (
    EPSSurprise,
    PostEarningsDrift,
    compute_eps_surprise,
    compute_post_earnings_drift,
)


class TestComputeEPSSurprise:
    def test_positive_surprise(self):
        result = compute_eps_surprise("AAPL", date(2024, 1, 25), eps_estimate=1.50, eps_actual=1.65)
        assert isinstance(result, EPSSurprise)
        assert result.surprise_pct == pytest.approx(10.0, rel=1e-3)

    def test_negative_surprise(self):
        result = compute_eps_surprise("AAPL", date(2024, 1, 25), eps_estimate=2.00, eps_actual=1.80)
        assert result.surprise_pct == pytest.approx(-10.0, rel=1e-3)

    def test_zero_estimate_returns_zero_pct(self):
        result = compute_eps_surprise("AAPL", date(2024, 1, 25), eps_estimate=0.0, eps_actual=1.0)
        assert result.surprise_pct == 0.0

    def test_fiscal_quarter_stored(self):
        result = compute_eps_surprise(
            "MSFT", date(2024, 4, 25), eps_estimate=2.82, eps_actual=2.94, fiscal_quarter="Q3 2024"
        )
        assert result.fiscal_quarter == "Q3 2024"


class TestComputePostEarningsDrift:
    def _price_df(self, closes: list[float], start: str = "2024-01-20") -> pd.DataFrame:
        idx = pd.date_range(start, periods=len(closes), freq="B")
        return pd.DataFrame({"Close": closes}, index=idx)

    def test_drift_1d_3d_5d(self):
        # pre-earnings: 5 days, then 5 post-earnings days
        closes = [100.0, 100.0, 100.0, 100.0, 100.0, 105.0, 103.0, 107.0, 106.0, 108.0]
        df = self._price_df(closes)
        report = date(2024, 1, 26)   # 6th trading day (index 5)

        result = compute_post_earnings_drift("AAPL", report, df)

        assert isinstance(result, PostEarningsDrift)
        assert result.drift_1d_pct == pytest.approx(5.0, rel=1e-2)
        assert result.drift_3d_pct == pytest.approx(7.0, rel=1e-2)
        assert result.drift_5d_pct == pytest.approx(8.0, rel=1e-2)

    def test_insufficient_data_returns_none(self):
        closes = [100.0, 102.0]
        df = self._price_df(closes)
        report = date(2024, 1, 22)   # day after first session

        result = compute_post_earnings_drift("TEST", report, df)
        assert result.drift_5d_pct is None

    def test_missing_close_column_raises(self):
        df = pd.DataFrame({"Volume": [1000] * 10})
        with pytest.raises(ValueError, match="Close"):
            compute_post_earnings_drift("TEST", date(2024, 1, 22), df)
