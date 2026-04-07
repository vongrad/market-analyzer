"""FastAPI application entry point.

Run from the backend/ directory:
    uv run uvicorn main:app --reload --port 8000
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import earnings, sentiment, signals, watchlist
from core.config import settings
from core.scheduler import start_scheduler, stop_scheduler
from db import init_db

logging.basicConfig(
    level=logging.DEBUG if settings.env == "development" else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Market Sentiment & Anomaly Analysis Tool",
    description="Aggregates sentiment signals and flags market anomalies to support trading decisions.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(watchlist.router)
app.include_router(signals.router)
app.include_router(earnings.router)
app.include_router(sentiment.router)


# ── Lifecycle ─────────────────────────────────────────────────────────────────
@app.on_event("startup")
def on_startup() -> None:
    init_db()
    start_scheduler()
    logger.info("Application started (env=%s).", settings.env)


@app.on_event("shutdown")
def on_shutdown() -> None:
    stop_scheduler()
    logger.info("Application shut down.")


@app.get("/health")
def health() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "env": settings.env}
