from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


class Signal(Base):
    """Detected anomaly signal (volume_spike, gap_up, gap_down)."""

    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    signal_type: Mapped[str] = mapped_column(String(50))  # volume_spike | gap_up | gap_down
    value: Mapped[float] = mapped_column(Float)           # observed metric value
    threshold: Mapped[float] = mapped_column(Float)       # threshold that was breached
    date: Mapped[datetime] = mapped_column(DateTime, index=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, server_default=func.now()
    )
    extra_json: Mapped[str | None] = mapped_column(Text, nullable=True)
