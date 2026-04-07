"""Watchlist endpoints: add/remove/list tracked symbols."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from api.deps import get_db
from models.watchlist import WatchlistEntry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/watchlist", tags=["watchlist"])

DB = Annotated[Session, Depends(get_db)]


# ── Response schemas ────────────────────────────────────────────────────────

class WatchlistEntryOut(BaseModel):
    id: int
    symbol: str
    notes: str | None

    model_config = {"from_attributes": True}


class WatchlistEntryCreate(BaseModel):
    symbol: str
    notes: str | None = None


# ── Routes ──────────────────────────────────────────────────────────────────

@router.get("", response_model=list[WatchlistEntryOut])
def list_watchlist(db: DB) -> list[WatchlistEntry]:
    """Return all symbols on the watchlist."""
    return db.query(WatchlistEntry).order_by(WatchlistEntry.symbol).all()


@router.post("", response_model=WatchlistEntryOut, status_code=status.HTTP_201_CREATED)
def add_to_watchlist(payload: WatchlistEntryCreate, db: DB) -> WatchlistEntry:
    """Add a symbol to the watchlist."""
    symbol = payload.symbol.upper().strip()
    existing = db.query(WatchlistEntry).filter(WatchlistEntry.symbol == symbol).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{symbol} is already on the watchlist.",
        )
    entry = WatchlistEntry(symbol=symbol, notes=payload.notes)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    logger.info("Added %s to watchlist.", symbol)
    return entry


@router.delete("/{symbol}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_watchlist(symbol: str, db: DB) -> None:
    """Remove a symbol from the watchlist."""
    symbol = symbol.upper().strip()
    entry = db.query(WatchlistEntry).filter(WatchlistEntry.symbol == symbol).first()
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{symbol} is not on the watchlist.",
        )
    db.delete(entry)
    db.commit()
    logger.info("Removed %s from watchlist.", symbol)
