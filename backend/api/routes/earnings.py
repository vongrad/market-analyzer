"""Earnings endpoints: calendar, historical EPS surprises, post-earnings drift."""

import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from api.deps import get_db
from data.earnings import get_earnings_calendar, get_historical_earnings
from models.earnings import EarningsEvent

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/earnings", tags=["earnings"])

DB = Annotated[Session, Depends(get_db)]

_PAGE_SIZE = 50


# ── Response schemas ────────────────────────────────────────────────────────

class EarningsEventOut(BaseModel):
    id: int
    symbol: str
    report_date: datetime
    fiscal_quarter: str | None
    eps_estimate: float | None
    eps_actual: float | None
    surprise_pct: float | None

    model_config = {"from_attributes": True}


class PaginatedEarnings(BaseModel):
    items: list[EarningsEventOut]
    total: int
    page: int
    page_size: int


# ── Routes ──────────────────────────────────────────────────────────────────

@router.get("", response_model=PaginatedEarnings)
def list_earnings(
    db: DB,
    symbol: str | None = Query(None),
    page: int = Query(1, ge=1),
) -> PaginatedEarnings:
    """List earnings events, optionally filtered by symbol, paginated."""
    q = db.query(EarningsEvent).order_by(EarningsEvent.report_date.desc())
    if symbol:
        q = q.filter(EarningsEvent.symbol == symbol.upper())
    total = q.count()
    items = q.offset((page - 1) * _PAGE_SIZE).limit(_PAGE_SIZE).all()
    return PaginatedEarnings(items=items, total=total, page=page, page_size=_PAGE_SIZE)


@router.get("/{symbol}", response_model=list[EarningsEventOut])
def earnings_for_symbol(symbol: str, db: DB) -> list[EarningsEvent]:
    """Return all stored earnings events for a symbol."""
    return (
        db.query(EarningsEvent)
        .filter(EarningsEvent.symbol == symbol.upper())
        .order_by(EarningsEvent.report_date.desc())
        .all()
    )


@router.post("/refresh/{symbol}", response_model=list[EarningsEventOut])
def refresh_earnings(symbol: str, db: DB) -> list[EarningsEvent]:
    """Fetch fresh earnings data from Finnhub and upsert into the database."""
    symbol = symbol.upper().strip()
    try:
        calendar = get_earnings_calendar(symbol)
        historical = get_historical_earnings(symbol)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to fetch earnings data for {symbol}: {exc}",
        ) from exc

    upserted: list[EarningsEvent] = []

    for item in historical:
        period = item.get("period", "")
        event = (
            db.query(EarningsEvent)
            .filter(EarningsEvent.symbol == symbol, EarningsEvent.fiscal_quarter == period)
            .first()
        )
        if event is None:
            event = EarningsEvent(symbol=symbol, fiscal_quarter=period,
                                  report_date=datetime.fromisoformat(period) if period else datetime.utcnow())
            db.add(event)
        event.eps_estimate = item.get("estimate")
        event.eps_actual = item.get("actual")
        event.surprise_pct = item.get("surprisePercent")
        upserted.append(event)

    db.commit()
    for e in upserted:
        db.refresh(e)

    logger.info("refresh_earnings(%s): upserted %d event(s).", symbol, len(upserted))
    return upserted
