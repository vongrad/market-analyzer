from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


class SentimentScore(Base):
    """FinBERT sentiment score linked to source text for traceability."""

    __tablename__ = "sentiment_scores"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    source: Mapped[str] = mapped_column(String(50))        # news | reddit | stocktwits
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    text: Mapped[str] = mapped_column(Text)                # original text for traceability
    score: Mapped[float] = mapped_column(Float)            # [-1.0, 1.0]
    label: Mapped[str] = mapped_column(String(20))         # positive | negative | neutral
    fetched_at: Mapped[datetime] = mapped_column(DateTime)
    scored_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, server_default=func.now()
    )
