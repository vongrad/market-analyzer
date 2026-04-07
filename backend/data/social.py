"""Social sentiment data ingestion: Reddit (PRAW), StockTwits (REST), and X/Twitter (tweepy)."""

import logging

import httpx
import praw
from tenacity import retry, stop_after_attempt, wait_exponential

from core.config import settings

logger = logging.getLogger(__name__)

_reddit: praw.Reddit | None = None
_x_client = None  # tweepy.Client — lazy-loaded

STOCKTWITS_API_URL = "https://api.stocktwits.com/api/2/streams/symbol/{symbol}.json"


# ── Reddit ────────────────────────────────────────────────────────────────────

def _get_reddit() -> praw.Reddit:
    global _reddit
    if _reddit is None:
        if not settings.reddit_client_id or not settings.reddit_client_secret:
            raise RuntimeError("REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET are not set.")
        _reddit = praw.Reddit(
            client_id=settings.reddit_client_id,
            client_secret=settings.reddit_client_secret,
            user_agent=settings.reddit_user_agent,
        )
    return _reddit


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def get_reddit_posts(symbol: str, subreddit: str = "wallstreetbets", limit: int = 50) -> list[dict]:
    """Fetch recent posts mentioning the symbol from a subreddit.

    Args:
        symbol: Ticker symbol to search for.
        subreddit: Subreddit name (without r/).
        limit: Maximum number of posts to return.

    Returns:
        List of dicts with ``title``, ``selftext``, ``url``, and ``created_utc``.
    """
    reddit = _get_reddit()
    sub = reddit.subreddit(subreddit)
    results = []
    for post in sub.search(symbol, sort="new", limit=limit):
        results.append(
            {
                "title": post.title,
                "selftext": post.selftext,
                "url": post.url,
                "created_utc": post.created_utc,
                "score": post.score,
            }
        )
    logger.debug("get_reddit_posts(%s, r/%s): %d post(s)", symbol, subreddit, len(results))
    return results


# ── StockTwits ────────────────────────────────────────────────────────────────

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def get_stocktwits_messages(symbol: str) -> list[dict]:
    """Fetch the latest StockTwits messages for a symbol.

    Args:
        symbol: Ticker symbol (StockTwits uses the same convention).

    Returns:
        List of dicts with ``body``, ``created_at``, and optional ``sentiment`` keys.
    """
    url = STOCKTWITS_API_URL.format(symbol=symbol)
    with httpx.Client(timeout=10) as client:
        response = client.get(url)
        response.raise_for_status()
        data = response.json()

    messages = data.get("messages", [])
    logger.debug("get_stocktwits_messages(%s): %d message(s)", symbol, len(messages))
    return [
        {
            "body": m.get("body", ""),
            "created_at": m.get("created_at"),
            "sentiment": m.get("entities", {}).get("sentiment", {}).get("basic"),
            "url": f"https://stocktwits.com/message/{m.get('id')}",
        }
        for m in messages
    ]


# ── X / Twitter ───────────────────────────────────────────────────────────────

def _get_x_client():
    """Lazy-load a tweepy.Client using the Bearer Token (read-only)."""
    global _x_client
    if _x_client is None:
        import tweepy  # deferred — only required if X is configured

        if not settings.x_bearer_token:
            raise RuntimeError("X_BEARER_TOKEN is not set in environment.")
        _x_client = tweepy.Client(bearer_token=settings.x_bearer_token, wait_on_rate_limit=True)
    return _x_client


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=30))
def get_x_posts(symbol: str, limit: int = 50) -> list[dict]:
    """Search recent X posts for a cashtag mention.

    Uses the v2 recent-search endpoint (requires at least Basic tier API access).

    Args:
        symbol: Ticker symbol — searched as a cashtag (e.g. ``$AAPL``).
        limit: Maximum number of posts to return (max 100 per request).

    Returns:
        List of dicts with ``text``, ``created_at``, and ``url`` keys.
    """
    client = _get_x_client()
    query = f"${symbol} lang:en -is:retweet -is:reply"
    limit = min(limit, 100)  # v2 recent search max per request

    response = client.search_recent_tweets(
        query=query,
        max_results=limit,
        tweet_fields=["created_at", "author_id"],
    )

    tweets = response.data or []
    results = [
        {
            "text": t.text,
            "created_at": str(t.created_at),
            "url": f"https://x.com/i/web/status/{t.id}",
        }
        for t in tweets
    ]
    logger.debug("get_x_posts($%s): %d tweet(s)", symbol, len(results))
    return results
