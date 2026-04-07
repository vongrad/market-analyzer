## Project Overview

A personal market research dashboard that aggregates sentiment signals and flags anomalies (volume spikes, price gaps, earnings events) to support informed trading decisions. The tool surfaces signals — it does not predict prices.

---

## Architecture

```
project-root/
├── backend/
│   ├── main.py               # FastAPI entry point
│   ├── api/
│   │   ├── routes/           # Endpoint routers (watchlist, signals, earnings, sentiment)
│   │   └── deps.py           # Shared dependencies (DB session, etc.)
│   ├── core/
│   │   ├── config.py         # Settings via pydantic-settings (.env loaded here)
│   │   └── scheduler.py      # APScheduler jobs for data refresh
│   ├── data/
│   │   ├── price.py          # yfinance / Polygon.io OHLCV fetching
│   │   ├── news.py           # Finnhub news ingestion
│   │   ├── social.py         # Reddit (PRAW) + StockTwits ingestion
│   │   └── earnings.py       # Earnings calendar + transcript fetching
│   ├── analysis/
│   │   ├── anomalies.py      # Volume spike + gap detection logic
│   │   ├── sentiment.py      # FinBERT scoring pipeline
│   │   └── earnings_analysis.py  # EPS surprise, post-earnings drift
│   ├── models/               # SQLAlchemy ORM models
│   └── db.py                 # Database session + init
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── pages/            # Dashboard, Watchlist, Earnings, Alerts
│   │   └── api/              # Axios client + typed API calls
│   └── package.json
├── scripts/
│   └── seed_watchlist.py     # One-off scripts for setup/testing
├── tests/
│   ├── test_anomalies.py
│   ├── test_sentiment.py
│   └── test_earnings.py
├── .env.example
├── requirements.txt
└── CLAUDE.md
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Backend framework | FastAPI |
| Price/volume data | `yfinance` (dev), Polygon.io (prod) |
| News data | Finnhub API |
| Social data | PRAW (Reddit), StockTwits API |
| NLP / Sentiment | FinBERT via HuggingFace `transformers` |
| Database | SQLite (dev) → PostgreSQL (prod) |
| ORM | SQLAlchemy 2.x |
| Task scheduling | APScheduler |
| Frontend | React 18 + TypeScript |
| Charting | Recharts |
| Styling | Tailwind CSS |
| HTTP client | Axios |

---

## Environment Variables

All secrets and config live in `.env`. Never hardcode credentials. See `.env.example`:

```
# Data Sources
FINNHUB_API_KEY=
POLYGON_API_KEY=
REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=
REDDIT_USER_AGENT=market-tool/1.0

# Database
DATABASE_URL=sqlite:///./dev.db

# App
ENV=development
REFRESH_INTERVAL_MINUTES=30
```

---

## Key Modules & Conventions

### Anomaly Detection (`analysis/anomalies.py`)
- Volume spike: flag when volume > `VOLUME_SPIKE_MULTIPLIER` × 20-day average (default: 2.5×)
- Gap up/down: flag when open deviates from prior close by > `GAP_THRESHOLD_PCT` % (default: 2.0%)
- All thresholds must be configurable via `core/config.py`, never hardcoded
- Functions return typed dataclasses, not raw dicts

### Sentiment Scoring (`analysis/sentiment.py`)
- Use `ProsusAI/finbert` model from HuggingFace
- Scores are stored as floats in range [-1.0, 1.0] (negative → positive)
- Always store the source text alongside the score for traceability
- Batch inference where possible — don't score one headline at a time

### Data Fetching (`data/`)
- All external API calls must have retry logic (use `tenacity`)
- Cache raw responses in DB before processing — don't re-fetch if fresh data exists
- Define "freshness" per data type: price (15 min), news (30 min), social (1 hr), earnings calendar (24 hr)

### API Routes (`api/routes/`)
- Follow REST conventions: nouns for resources, standard HTTP verbs
- All responses use Pydantic response models — no raw dicts returned
- Paginate any list endpoint that could return >50 items

---

## Database

- Migrations managed with **Alembic**
- Always create a migration for schema changes: `alembic revision --autogenerate -m "description"`
- Never modify existing migrations — create new ones
- Key tables: `stocks`, `signals`, `sentiment_scores`, `earnings_events`, `watchlist`

---

## Testing

- Use `pytest` with `pytest-asyncio` for async tests
- Mock all external API calls in tests — no live network calls in test suite
- Minimum coverage targets: analysis modules 80%, API routes 70%
- Run tests: `pytest tests/ -v`

---

## Code Style

- Follow **PEP 8**; use `ruff` for linting and formatting
- Type hints required on all function signatures
- Docstrings on all public functions (Google style)
- No `print()` statements — use Python `logging` module
- Frontend: ESLint + Prettier, TypeScript strict mode enabled

---

## Running Locally

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev

# Run scheduler manually (for testing)
python -m scripts.run_scheduler
```

---

## Design Philosophy

- **Signals, not predictions** — every output is explainable and traceable to source data
- **Configurable thresholds** — analysts should control what counts as anomalous
- **Raw data visible** — sentiment scores always link back to the original text
- **Human judgment stays central** — the tool informs decisions, never automates them