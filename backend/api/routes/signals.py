"""Signal endpoints: list anomaly signals and trigger detection runs."""

import json
import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from analysis.anomalies import detect_price_gaps, detect_volume_spikes
from api.deps import get_db
from data.price import get_ohlcv
from models.signal import Signal

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/signals", tags=["signals"])

DB = Annotated[Session, Depends(get_db)]

_PAGE_SIZE = 50


# ── Response schemas ────────────────────────────────────────────────────────

class SignalOut(BaseModel):
    id: int
    symbol: str
    signal_type: str
    value: float
    threshold: float
    date: datetime
    detected_at: datetime

    model_config = {"from_attributes": True}


class PaginatedSignals(BaseModel):
    items: list[SignalOut]
    total: int
    page: int
    page_size: int


# ── Routes ──────────────────────────────────────────────────────────────────

@router.get("", response_model=PaginatedSignals)
def list_signals(
    db: DB,
    symbol: str | None = Query(None, description="Filter by ticker"),
    signal_type: str | None = Query(None, description="volume_spike | gap_up | gap_down"),
    page: int = Query(1, ge=1),
) -> PaginatedSignals:
    """List detected signals with optional filters, paginated."""
    q = db.query(Signal).order_by(Signal.date.desc())
    if symbol:
        q = q.filter(Signal.symbol == symbol.upper())
    if signal_type:
        q = q.filter(Signal.signal_type == signal_type)

    total = q.count()
    items = q.offset((page - 1) * _PAGE_SIZE).limit(_PAGE_SIZE).all()
    return PaginatedSignals(items=items, total=total, page=page, page_size=_PAGE_SIZE)


@router.get("/{symbol}", response_model=list[SignalOut])
def signals_for_symbol(symbol: str, db: DB) -> list[Signal]:
    """Return all signals for a specific ticker."""
    return (
        db.query(Signal)
        .filter(Signal.symbol == symbol.upper())
        .order_by(Signal.date.desc())
        .all()
    )


@router.post("/detect/{symbol}", response_model=list[SignalOut], status_code=status.HTTP_200_OK)
def detect_signals(symbol: str, db: DB) -> list[Signal]:
    """Run anomaly detection for a symbol and persist any new signals.

    Fetches fresh OHLCV data, runs volume-spike and gap detection, then
    upserts results to the database.
    """
    symbol = symbol.upper().strip()
    try:
        df = get_ohlcv(symbol, db)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to fetch price data for {symbol}: {exc}",
        ) from exc

    spikes = detect_volume_spikes(symbol, df)
    gaps = detect_price_gaps(symbol, df)

    new_signals: list[Signal] = []

    for spike in spikes:
        sig = Signal(
            symbol=symbol,
            signal_type="volume_spike",
            value=spike.multiplier,
            threshold=spike.threshold,
            date=datetime.combine(spike.date, datetime.min.time()),
            extra_json=json.dumps({"volume": spike.volume, "avg_volume": spike.avg_volume}),
        )
        db.add(sig)
        new_signals.append(sig)

    for gap in gaps:
        sig = Signal(
            symbol=symbol,
            signal_type=gap.gap_type,
            value=gap.gap_pct,
            threshold=gap.threshold,
            date=datetime.combine(gap.date, datetime.min.time()),
            extra_json=json.dumps(
                {"prior_close": gap.prior_close, "open_price": gap.open_price}
            ),
        )
        db.add(sig)
        new_signals.append(sig)

    db.commit()
    for sig in new_signals:
        db.refresh(sig)

    logger.info("detect_signals(%s): persisted %d signal(s).", symbol, len(new_signals))
    return new_signals
