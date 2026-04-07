"""Earnings calendar and transcript fetching via Finnhub."""

import logging
from datetime import date, timedelta

import finnhub
from tenacity import retry, stop_after_attempt, wait_exponential

from core.config import settings

logger = logging.getLogger(__name__)

_client: finnhub.Client | None = None


def _get_client() -> finnhub.Client:
    global _client
    if _client is None:
        if not settings.finnhub_api_key:
            raise RuntimeError("FINNHUB_API_KEY is not set in environment.")
        _client = finnhub.Client(api_key=settings.finnhub_api_key)
    return _client


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def get_earnings_calendar(symbol: str, lookahead_days: int = 90) -> list[dict]:
    """Fetch upcoming earnings events for a symbol from Finnhub.

    Args:
        symbol: Ticker symbol.
        lookahead_days: How many calendar days ahead to look.

    Returns:
        List of earnings calendar dicts with at least ``date``, ``epsEstimate``,
        ``epsActual``, and ``quarter`` keys.
    """
    client = _get_client()
    from_date = date.today()
    to_date = from_date + timedelta(days=lookahead_days)

    data = client.earnings_calendar(
        _from=from_date.isoformat(),
        to=to_date.isoformat(),
        symbol=symbol,
        international=False,
    )

    events = data.get("earningsCalendar", [])
    logger.debug("get_earnings_calendar(%s): %d event(s)", symbol, len(events))
    return events


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def get_historical_earnings(symbol: str) -> list[dict]:
    """Fetch historical EPS surprises for a symbol.

    Args:
        symbol: Ticker symbol.

    Returns:
        List of dicts with ``period``, ``estimate``, ``actual``, and ``surprisePercent``.
    """
    client = _get_client()
    data = client.company_earnings(symbol, limit=8)
    logger.debug("get_historical_earnings(%s): %d quarter(s)", symbol, len(data))
    return data
