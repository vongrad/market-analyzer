"""Anomaly detection: volume spikes and price gaps.

All thresholds are read from core.config.settings so analysts can tune them
without touching code.
"""

import logging
from dataclasses import dataclass
from datetime import date

import pandas as pd

from core.config import settings

logger = logging.getLogger(__name__)

_VOLUME_LOOKBACK = 20  # trading days used for rolling average


@dataclass
class VolumeSpike:
    """A session where volume exceeded the rolling average by the configured multiplier."""

    symbol: str
    date: date
    volume: int
    avg_volume: float
    multiplier: float   # actual ratio (volume / avg_volume)
    threshold: float    # configured VOLUME_SPIKE_MULTIPLIER at detection time


@dataclass
class PriceGap:
    """A session where the open price gapped significantly from the prior close."""

    symbol: str
    date: date
    gap_type: str       # "gap_up" | "gap_down"
    prior_close: float
    open_price: float
    gap_pct: float      # signed percentage ((open - prior_close) / prior_close * 100)
    threshold: float    # configured GAP_THRESHOLD_PCT at detection time


def detect_volume_spikes(
    symbol: str,
    df: pd.DataFrame,
    multiplier: float | None = None,
) -> list[VolumeSpike]:
    """Detect sessions where volume exceeds the rolling 20-day average by a given multiplier.

    Args:
        symbol: Ticker symbol (used for labelling results).
        df: OHLCV DataFrame with a DatetimeIndex and a ``Volume`` column.
            Must contain at least ``_VOLUME_LOOKBACK + 1`` rows.
        multiplier: Override for ``settings.volume_spike_multiplier``.

    Returns:
        List of VolumeSpike dataclasses, one per flagged session, ordered by date.
    """
    threshold = multiplier if multiplier is not None else settings.volume_spike_multiplier

    if "Volume" not in df.columns:
        raise ValueError("DataFrame must contain a 'Volume' column.")

    rolling_avg = df["Volume"].rolling(_VOLUME_LOOKBACK).mean()
    ratio = df["Volume"] / rolling_avg

    spikes: list[VolumeSpike] = []
    for idx in df.index[_VOLUME_LOOKBACK:]:
        r = ratio.loc[idx]
        if pd.isna(r):
            continue
        if r >= threshold:
            spikes.append(
                VolumeSpike(
                    symbol=symbol,
                    date=idx.date() if hasattr(idx, "date") else idx,
                    volume=int(df.loc[idx, "Volume"]),
                    avg_volume=float(rolling_avg.loc[idx]),
                    multiplier=float(r),
                    threshold=threshold,
                )
            )

    logger.debug("detect_volume_spikes(%s): %d spike(s) found", symbol, len(spikes))
    return spikes


def detect_price_gaps(
    symbol: str,
    df: pd.DataFrame,
    threshold_pct: float | None = None,
) -> list[PriceGap]:
    """Detect sessions where the open price gaps from the prior close beyond a threshold.

    Args:
        symbol: Ticker symbol.
        df: OHLCV DataFrame with a DatetimeIndex and ``Open`` / ``Close`` columns,
            sorted ascending.
        threshold_pct: Override for ``settings.gap_threshold_pct`` (absolute value, %).

    Returns:
        List of PriceGap dataclasses ordered by date.
    """
    threshold = threshold_pct if threshold_pct is not None else settings.gap_threshold_pct

    required = {"Open", "Close"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"DataFrame missing columns: {missing}")

    gaps: list[PriceGap] = []
    closes = df["Close"].values
    opens = df["Open"].values
    indices = df.index

    for i in range(1, len(df)):
        prior_close = closes[i - 1]
        open_price = opens[i]
        if prior_close == 0:
            continue
        gap_pct = (open_price - prior_close) / prior_close * 100

        if abs(gap_pct) >= threshold:
            idx = indices[i]
            gaps.append(
                PriceGap(
                    symbol=symbol,
                    date=idx.date() if hasattr(idx, "date") else idx,
                    gap_type="gap_up" if gap_pct > 0 else "gap_down",
                    prior_close=float(prior_close),
                    open_price=float(open_price),
                    gap_pct=float(gap_pct),
                    threshold=threshold,
                )
            )

    logger.debug("detect_price_gaps(%s): %d gap(s) found", symbol, len(gaps))
    return gaps
