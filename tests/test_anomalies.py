"""Tests for analysis.anomalies — no live network calls."""

import pandas as pd
import pytest

from analysis.anomalies import detect_price_gaps, detect_volume_spikes


def _make_ohlcv(volumes: list[int], closes: list[float], opens: list[float]) -> pd.DataFrame:
    """Build a minimal OHLCV DataFrame with a DatetimeIndex."""
    idx = pd.date_range("2024-01-01", periods=len(volumes), freq="B")
    return pd.DataFrame({"Volume": volumes, "Close": closes, "Open": opens}, index=idx)


class TestDetectVolumeSpikes:
    def test_spike_detected_above_threshold(self):
        base_volume = 1_000_000
        # 20 normal days + 1 spike day
        volumes = [base_volume] * 20 + [int(base_volume * 3)]
        closes = [100.0] * 21
        opens = [100.0] * 21

        df = _make_ohlcv(volumes, closes, opens)
        spikes = detect_volume_spikes("TEST", df, multiplier=2.5)

        assert len(spikes) == 1
        assert spikes[0].symbol == "TEST"
        assert spikes[0].multiplier >= 2.5

    def test_no_spike_below_threshold(self):
        volumes = [1_000_000] * 21  # flat volume
        closes = [100.0] * 21
        opens = [100.0] * 21

        df = _make_ohlcv(volumes, closes, opens)
        spikes = detect_volume_spikes("TEST", df, multiplier=2.5)

        assert spikes == []

    def test_missing_volume_column_raises(self):
        df = pd.DataFrame({"Close": [100.0] * 25})
        with pytest.raises(ValueError, match="Volume"):
            detect_volume_spikes("TEST", df)

    def test_returns_typed_dataclass(self):
        from analysis.anomalies import VolumeSpike

        volumes = [1_000_000] * 20 + [4_000_000]
        df = _make_ohlcv(volumes, [100.0] * 21, [100.0] * 21)
        spikes = detect_volume_spikes("AAPL", df, multiplier=2.5)

        assert isinstance(spikes[0], VolumeSpike)


class TestDetectPriceGaps:
    def test_gap_up_detected(self):
        closes = [100.0] * 10 + [100.0]
        opens = [100.0] * 10 + [103.5]   # 3.5 % gap up

        df = _make_ohlcv([1_000_000] * 11, closes, opens)
        gaps = detect_price_gaps("TEST", df, threshold_pct=2.0)

        assert len(gaps) == 1
        assert gaps[0].gap_type == "gap_up"
        assert gaps[0].gap_pct == pytest.approx(3.5, rel=1e-3)

    def test_gap_down_detected(self):
        closes = [100.0] * 5 + [100.0]
        opens = [100.0] * 5 + [96.0]   # -4 % gap down

        df = _make_ohlcv([1_000_000] * 6, closes, opens)
        gaps = detect_price_gaps("TEST", df, threshold_pct=2.0)

        assert len(gaps) == 1
        assert gaps[0].gap_type == "gap_down"

    def test_no_gap_within_threshold(self):
        closes = [100.0] * 5 + [100.0]
        opens = [100.0] * 5 + [100.5]   # 0.5 % — below threshold

        df = _make_ohlcv([1_000_000] * 6, closes, opens)
        gaps = detect_price_gaps("TEST", df, threshold_pct=2.0)

        assert gaps == []

    def test_missing_columns_raises(self):
        df = pd.DataFrame({"Volume": [1] * 5})
        with pytest.raises(ValueError):
            detect_price_gaps("TEST", df)
