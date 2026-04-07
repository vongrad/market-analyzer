"""Seed the watchlist with a default set of symbols for local development.

Usage (from project root):
    uv run python scripts/seed_watchlist.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from db import SessionLocal, init_db
from models.watchlist import WatchlistEntry

DEFAULT_SYMBOLS = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "TSLA", "META", "SPY"]


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        added = []
        for symbol in DEFAULT_SYMBOLS:
            exists = db.query(WatchlistEntry).filter(WatchlistEntry.symbol == symbol).first()
            if not exists:
                db.add(WatchlistEntry(symbol=symbol))
                added.append(symbol)
        db.commit()
        if added:
            print(f"Seeded watchlist with: {', '.join(added)}")
        else:
            print("Watchlist already populated — nothing added.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
