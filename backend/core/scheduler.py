"""APScheduler jobs for periodic data refresh."""

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from core.config import settings

logger = logging.getLogger(__name__)

_scheduler = BackgroundScheduler()


def _refresh_watchlist_prices() -> None:
    from db import SessionLocal
    from data.price import get_ohlcv
    from models.watchlist import WatchlistEntry

    db = SessionLocal()
    try:
        symbols = [e.symbol for e in db.query(WatchlistEntry).all()]
        for symbol in symbols:
            try:
                get_ohlcv(symbol, db)
            except Exception as exc:
                logger.error("Price refresh failed for %s: %s", symbol, exc)
    finally:
        db.close()


def _refresh_watchlist_sentiment() -> None:
    from db import SessionLocal
    from models.watchlist import WatchlistEntry
    from analysis.sentiment import score_texts
    from data.news import get_news
    from models.sentiment import SentimentScore
    from datetime import datetime

    db = SessionLocal()
    try:
        symbols = [e.symbol for e in db.query(WatchlistEntry).all()]
        for symbol in symbols:
            try:
                articles = get_news(symbol)
                texts = [
                    a.get("headline", "") or a.get("summary", "")
                    for a in articles
                    if a.get("headline") or a.get("summary")
                ]
                if not texts:
                    continue
                results = score_texts(texts)
                fetched_at = datetime.utcnow()
                for article, result in zip(articles, results):
                    db.add(SentimentScore(
                        symbol=symbol,
                        source="news",
                        source_url=article.get("url"),
                        text=result.text,
                        score=result.score,
                        label=result.label,
                        fetched_at=fetched_at,
                    ))
                db.commit()
            except Exception as exc:
                logger.error("Sentiment refresh failed for %s: %s", symbol, exc)
    finally:
        db.close()


def _refresh_earnings_calendar() -> None:
    from db import SessionLocal
    from models.watchlist import WatchlistEntry
    from data.earnings import get_earnings_calendar

    db = SessionLocal()
    try:
        symbols = [e.symbol for e in db.query(WatchlistEntry).all()]
        for symbol in symbols:
            try:
                get_earnings_calendar(symbol)
            except Exception as exc:
                logger.error("Earnings refresh failed for %s: %s", symbol, exc)
    finally:
        db.close()


def start_scheduler() -> None:
    """Register all refresh jobs and start the background scheduler."""
    interval = settings.refresh_interval_minutes

    _scheduler.add_job(
        _refresh_watchlist_prices,
        trigger=IntervalTrigger(minutes=interval),
        id="refresh_prices",
        replace_existing=True,
    )
    _scheduler.add_job(
        _refresh_watchlist_sentiment,
        trigger=IntervalTrigger(minutes=interval),
        id="refresh_sentiment",
        replace_existing=True,
    )
    _scheduler.add_job(
        _refresh_earnings_calendar,
        trigger=IntervalTrigger(hours=24),
        id="refresh_earnings",
        replace_existing=True,
    )

    _scheduler.start()
    logger.info(
        "Scheduler started. Refresh interval: %d min.", interval
    )


def stop_scheduler() -> None:
    """Gracefully shut down the scheduler."""
    if _scheduler.running:
        _scheduler.shutdown()
        logger.info("Scheduler stopped.")
