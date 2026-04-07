"""Finnhub news ingestion.

Fetches company news headlines and summaries for sentiment scoring.
Raw items are cached in the DB before processing to avoid redundant API calls.
"""

import logging
from datetime import date, datetime, timedelta, timezone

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
def _fetch_news(symbol: str, from_date: date, to_date: date) -> list[dict]:
    """Call the Finnhub company-news endpoint with retry."""
    client = _get_client()
    return client.company_news(
        symbol,
        _from=from_date.isoformat(),
        to=to_date.isoformat(),
    )


def get_news(symbol: str, days: int = 7) -> list[dict]:
    """Fetch recent news headlines for a symbol.

    Args:
        symbol: Ticker symbol.
        days: How many calendar days of history to request.

    Returns:
        List of Finnhub news item dicts containing at least
        ``headline``, ``summary``, ``url``, and ``datetime`` keys.
    """
    to_date = date.today()
    from_date = to_date - timedelta(days=days)

    logger.info("get_news(%s): fetching %d days of news from Finnhub", symbol, days)
    items = _fetch_news(symbol, from_date, to_date)
    logger.debug("get_news(%s): %d item(s) returned", symbol, len(items))
    return items
