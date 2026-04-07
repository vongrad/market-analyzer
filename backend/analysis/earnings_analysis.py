"""Earnings analysis: EPS surprise calculation and post-earnings drift detection."""

import logging
from dataclasses import dataclass
from datetime import date

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class EPSSurprise:
    """EPS estimate vs actual with surprise percentage."""

    symbol: str
    report_date: date
    fiscal_quarter: str | None
    eps_estimate: float
    eps_actual: float
    surprise_pct: float   # (actual - estimate) / |estimate| * 100


@dataclass
class PostEarningsDrift:
    """Price drift in the sessions following an earnings report."""

    symbol: str
    report_date: date
    drift_1d_pct: float | None   # next session return
    drift_3d_pct: float | None   # cumulative 3-session return
    drift_5d_pct: float | None   # cumulative 5-session return


def compute_eps_surprise(
    symbol: str,
    report_date: date,
    eps_estimate: float,
    eps_actual: float,
    fiscal_quarter: str | None = None,
) -> EPSSurprise:
    """Compute EPS surprise percentage.

    Args:
        symbol: Ticker symbol.
        report_date: Date the earnings were reported.
        eps_estimate: Consensus EPS estimate.
        eps_actual: Reported EPS.
        fiscal_quarter: e.g. "Q1 2025".

    Returns:
        EPSSurprise dataclass.
    """
    if eps_estimate == 0:
        logger.warning(
            "compute_eps_surprise(%s): estimate is 0, surprise_pct set to 0.0", symbol
        )
        surprise_pct = 0.0
    else:
        surprise_pct = (eps_actual - eps_estimate) / abs(eps_estimate) * 100

    return EPSSurprise(
        symbol=symbol,
        report_date=report_date,
        fiscal_quarter=fiscal_quarter,
        eps_estimate=eps_estimate,
        eps_actual=eps_actual,
        surprise_pct=round(surprise_pct, 4),
    )


def compute_post_earnings_drift(
    symbol: str,
    report_date: date,
    price_df: pd.DataFrame,
) -> PostEarningsDrift:
    """Calculate cumulative price drift for 1, 3, and 5 sessions after earnings.

    Args:
        symbol: Ticker symbol.
        report_date: Earnings report date (used to locate position in price_df).
        price_df: OHLCV DataFrame with a DatetimeIndex sorted ascending, containing
                  at least a ``Close`` column.

    Returns:
        PostEarningsDrift with None for windows that don't have enough data.
    """
    if "Close" not in price_df.columns:
        raise ValueError("price_df must contain a 'Close' column.")

    # Locate the first session on or after the report date
    report_ts = pd.Timestamp(report_date)
    future = price_df[price_df.index >= report_ts]

    if future.empty:
        return PostEarningsDrift(
            symbol=symbol, report_date=report_date,
            drift_1d_pct=None, drift_3d_pct=None, drift_5d_pct=None,
        )

    base_close = price_df.loc[price_df.index < report_ts, "Close"]
    if base_close.empty:
        return PostEarningsDrift(
            symbol=symbol, report_date=report_date,
            drift_1d_pct=None, drift_3d_pct=None, drift_5d_pct=None,
        )

    base = float(base_close.iloc[-1])

    def _drift(n: int) -> float | None:
        if len(future) < n:
            return None
        return round((float(future["Close"].iloc[n - 1]) - base) / base * 100, 4)

    return PostEarningsDrift(
        symbol=symbol,
        report_date=report_date,
        drift_1d_pct=_drift(1),
        drift_3d_pct=_drift(3),
        drift_5d_pct=_drift(5),
    )
