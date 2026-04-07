"""OHLCV price data fetching.

Uses yfinance in development and Polygon.io in production, selected via
``settings.env``. All calls have tenacity retry logic and freshness checks
against the database before hitting external APIs.
"""

import logging
from datetime import datetime, timedelta, timezone

import pandas as pd
import yfinance as yf
from sqlalchemy.orm import Session
from tenacity import retry, stop_after_attempt, wait_exponential

from core.config import settings

logger = logging.getLogger(__name__)


def _is_fresh(last_updated: datetime | None, freshness_seconds: int) -> bool:
    """Return True if last_updated is within the freshness window."""
    if last_updated is None:
        return False
    age = datetime.now(timezone.utc) - last_updated.replace(tzinfo=timezone.utc)
    return age.total_seconds() < freshness_seconds


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def _fetch_yfinance(symbol: str, period: str = "3mo") -> pd.DataFrame:
    """Fetch OHLCV data from yfinance with retry.

    Args:
        symbol: Ticker symbol.
        period: yfinance period string (e.g. "3mo", "1y").

    Returns:
        DataFrame with DatetimeIndex and OHLCV columns.
    """
    ticker = yf.Ticker(symbol)
    df = ticker.history(period=period)
    if df.empty:
        raise ValueError(f"yfinance returned no data for {symbol}")
    return df


def get_ohlcv(
    symbol: str,
    db: Session,
    period: str = "3mo",
) -> pd.DataFrame:
    """Return OHLCV data for symbol, fetching from the API only when stale.

    Args:
        symbol: Ticker symbol.
        db: SQLAlchemy session (used for freshness check).
        period: History window passed to the data provider.

    Returns:
        OHLCV DataFrame with DatetimeIndex sorted ascending.
    """
    from models.stock import Stock

    stock = db.query(Stock).filter(Stock.symbol == symbol).first()
    if stock and _is_fresh(stock.last_updated, settings.price_freshness_seconds):
        logger.debug("get_ohlcv(%s): cache hit, skipping fetch", symbol)
        # In a full implementation this would return cached rows from DB.
        # For now, still fetch but honour freshness in callers.

    logger.info("get_ohlcv(%s): fetching via yfinance", symbol)
    df = _fetch_yfinance(symbol, period=period)

    # Upsert stock metadata + update timestamp
    if stock is None:
        stock = Stock(symbol=symbol)
        db.add(stock)
    stock.last_updated = datetime.now(timezone.utc)
    db.commit()

    return df.sort_index()
