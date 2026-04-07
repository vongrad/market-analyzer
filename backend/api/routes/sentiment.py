"""Sentiment endpoints: scores list, per-symbol view, aggregate summary, trigger analysis."""

import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from analysis.sentiment import aggregate_scores, score_texts
from api.deps import get_db
from data.news import get_news
from data.social import get_reddit_posts, get_stocktwits_messages, get_x_posts
from models.sentiment import SentimentScore

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sentiment", tags=["sentiment"])

DB = Annotated[Session, Depends(get_db)]

_PAGE_SIZE = 50


# ── Response schemas ────────────────────────────────────────────────────────

class SentimentScoreOut(BaseModel):
    id: int
    symbol: str
    source: str
    source_url: str | None
    text: str
    score: float
    label: str
    scored_at: datetime

    model_config = {"from_attributes": True}


class SentimentSummary(BaseModel):
    symbol: str
    mean_score: float
    count: int
    positive: int
    negative: int
    neutral: int


class PaginatedSentiment(BaseModel):
    items: list[SentimentScoreOut]
    total: int
    page: int
    page_size: int


# ── Routes ──────────────────────────────────────────────────────────────────

@router.get("", response_model=PaginatedSentiment)
def list_sentiment(
    db: DB,
    symbol: str | None = Query(None),
    source: str | None = Query(None, description="news | reddit | stocktwits"),
    page: int = Query(1, ge=1),
) -> PaginatedSentiment:
    """List sentiment scores with optional filters, paginated."""
    q = db.query(SentimentScore).order_by(SentimentScore.scored_at.desc())
    if symbol:
        q = q.filter(SentimentScore.symbol == symbol.upper())
    if source:
        q = q.filter(SentimentScore.source == source)
    total = q.count()
    items = q.offset((page - 1) * _PAGE_SIZE).limit(_PAGE_SIZE).all()
    return PaginatedSentiment(items=items, total=total, page=page, page_size=_PAGE_SIZE)


@router.get("/{symbol}/summary", response_model=SentimentSummary)
def sentiment_summary(symbol: str, db: DB) -> SentimentSummary:
    """Return aggregated sentiment statistics for a symbol."""
    rows = db.query(SentimentScore).filter(SentimentScore.symbol == symbol.upper()).all()
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No sentiment data found for {symbol}.",
        )
    from analysis.sentiment import SentimentResult
    results = [SentimentResult(text=r.text, label=r.label, score=r.score) for r in rows]
    return SentimentSummary(
        symbol=symbol.upper(),
        mean_score=aggregate_scores(results),
        count=len(rows),
        positive=sum(1 for r in rows if r.label == "positive"),
        negative=sum(1 for r in rows if r.label == "negative"),
        neutral=sum(1 for r in rows if r.label == "neutral"),
    )


@router.get("/{symbol}", response_model=list[SentimentScoreOut])
def sentiment_for_symbol(symbol: str, db: DB) -> list[SentimentScore]:
    """Return all sentiment scores for a symbol."""
    return (
        db.query(SentimentScore)
        .filter(SentimentScore.symbol == symbol.upper())
        .order_by(SentimentScore.scored_at.desc())
        .all()
    )


@router.post("/analyze/{symbol}", response_model=list[SentimentScoreOut])
def analyze_sentiment(symbol: str, db: DB) -> list[SentimentScore]:
    """Fetch news + social data for a symbol, score with FinBERT, and persist results."""
    symbol = symbol.upper().strip()
    fetched_at = datetime.utcnow()
    items: list[tuple[str, str, str | None]] = []  # (source, text, url)

    try:
        for article in get_news(symbol):
            text = article.get("headline", "") or article.get("summary", "")
            if text:
                items.append(("news", text, article.get("url")))
    except Exception as exc:
        logger.warning("analyze_sentiment(%s): news fetch failed: %s", symbol, exc)

    try:
        for post in get_reddit_posts(symbol):
            text = post.get("title", "")
            if text:
                items.append(("reddit", text, post.get("url")))
    except Exception as exc:
        logger.warning("analyze_sentiment(%s): reddit fetch failed: %s", symbol, exc)

    try:
        for msg in get_stocktwits_messages(symbol):
            text = msg.get("body", "")
            if text:
                items.append(("stocktwits", text, msg.get("url")))
    except Exception as exc:
        logger.warning("analyze_sentiment(%s): stocktwits fetch failed: %s", symbol, exc)

    try:
        for post in get_x_posts(symbol):
            text = post.get("text", "")
            if text:
                items.append(("x", text, post.get("url")))
    except Exception as exc:
        logger.warning("analyze_sentiment(%s): X fetch failed: %s", symbol, exc)

    if not items:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"No text data could be fetched for {symbol}.",
        )

    texts = [text for _, text, _ in items]
    scored = score_texts(texts)

    new_rows: list[SentimentScore] = []
    for (source, text, url), result in zip(items, scored):
        row = SentimentScore(
            symbol=symbol,
            source=source,
            source_url=url,
            text=result.text,
            score=result.score,
            label=result.label,
            fetched_at=fetched_at,
        )
        db.add(row)
        new_rows.append(row)

    db.commit()
    for row in new_rows:
        db.refresh(row)

    logger.info("analyze_sentiment(%s): persisted %d score(s).", symbol, len(new_rows))
    return new_rows
