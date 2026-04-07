# Market Sentiment & Anomaly Analysis Tool

A personal market research dashboard that aggregates sentiment signals and flags market anomalies to support informed trading decisions. It pulls data from multiple sources — financial news, Reddit, X/Twitter, StockTwits, and earnings calendars — runs NLP-based sentiment scoring and statistical anomaly detection, and presents everything through a React dashboard.

> **This tool surfaces explainable signals. It does not predict prices.**

---

## What problem does it solve?

Staying on top of a stock watchlist is time-consuming. Relevant information is scattered across news feeds, social platforms, earnings reports, and price charts, and spotting meaningful events (an unusual volume surge, a sentiment shift after an earnings miss, a gap open that the market quickly filled) requires constant monitoring.

This tool centralises that signal aggregation. For each symbol on your watchlist it continuously:

1. **Monitors price action** for statistical anomalies — volume spikes and gap opens that exceed configurable thresholds
2. **Scores the news and social chatter** using FinBERT, a financial-domain NLP model, so you can see at a glance whether sentiment is shifting positive or negative and drill down to the exact source texts
3. **Tracks earnings events** — upcoming dates, EPS estimates vs actuals, surprise percentages, and how the price drifted in the 1, 3, and 5 sessions that followed

Every output links back to its source. A sentiment score always shows the original headline or post. An anomaly signal shows the exact value and the threshold it breached. The goal is to give you fast, auditable context so your own judgment can work from better information.

---

## Features

- **Anomaly detection** — flags volume spikes (>2.5× 20-day average) and price gaps (>2% open vs prior close); both thresholds are configurable per run
- **Sentiment scoring** — batches news headlines and social posts through [FinBERT](https://huggingface.co/ProsusAI/finbert), returning a score in `[-1.0, 1.0]` with the source text stored alongside it for full traceability
- **Multi-source social data** — ingests from Reddit (via PRAW), StockTwits, and X/Twitter (cashtag search); each source fails independently so a missing API key doesn't break the others
- **Earnings calendar** — tracks upcoming report dates, EPS estimates vs actuals, surprise %, and post-earnings price drift at 1/3/5 sessions
- **Configurable thresholds** — all detection parameters are environment-variable overrides, never hardcoded, so analysts control what counts as anomalous
- **Scheduled refresh** — APScheduler keeps price, sentiment, and earnings data fresh in the background on a configurable interval
- **React dashboard** — dark-themed UI with pages for Dashboard (overview), Watchlist (manage symbols + trigger detection), Earnings (calendar + surprise table), and Alerts (per-symbol signal + sentiment deep-dive)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2, Alembic |
| Scheduling | APScheduler |
| Price data | yfinance (dev), Polygon.io (prod) |
| News | Finnhub API |
| Social | Reddit (PRAW), StockTwits, X/Twitter (tweepy) |
| NLP | FinBERT (`ProsusAI/finbert`) via HuggingFace |
| Database | SQLite (dev) → PostgreSQL (prod) |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Recharts |
| Packaging | [uv](https://github.com/astral-sh/uv) |

---

## Project Structure

```
market_analyzer/
├── backend/
│   ├── main.py                  # FastAPI entry point
│   ├── db.py                    # SQLAlchemy engine + Base
│   ├── api/
│   │   ├── deps.py              # Shared dependencies (DB session)
│   │   └── routes/              # watchlist, signals, earnings, sentiment
│   ├── core/
│   │   ├── config.py            # All settings via pydantic-settings
│   │   └── scheduler.py         # APScheduler refresh jobs
│   ├── data/
│   │   ├── price.py             # OHLCV fetching (yfinance / Polygon)
│   │   ├── news.py              # Finnhub news ingestion
│   │   ├── social.py            # Reddit + StockTwits + X ingestion
│   │   └── earnings.py          # Earnings calendar + history
│   ├── analysis/
│   │   ├── anomalies.py         # Volume spike + gap detection
│   │   ├── sentiment.py         # FinBERT scoring pipeline
│   │   └── earnings_analysis.py # EPS surprise + post-earnings drift
│   └── models/                  # SQLAlchemy ORM models
├── frontend/
│   └── src/
│       ├── api/                 # Typed Axios client
│       ├── components/          # Navbar, SignalCard, SentimentBadge, PriceChart
│       └── pages/               # Dashboard, Watchlist, Earnings, Alerts
├── alembic/                     # Database migrations
├── tests/                       # pytest suite (no live network calls)
├── scripts/
│   ├── seed_watchlist.py        # Seed default symbols
│   └── run_scheduler.py         # Run scheduler manually
├── .env.example
├── pyproject.toml
└── alembic.ini
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) (`pip install uv` or see uv docs)
- Node.js 18+

### 1. Configure environment

```bash
cp .env.example backend/.env
```

Fill in your API keys in `backend/.env`:

| Variable | Source |
|---|---|
| `FINNHUB_API_KEY` | [finnhub.io](https://finnhub.io) — free tier available |
| `POLYGON_API_KEY` | [polygon.io](https://polygon.io) — prod only |
| `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET` | [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps) → create a *script* app, use `http://localhost:8080` as redirect URI |
| `X_BEARER_TOKEN` | [developer.twitter.com](https://developer.twitter.com) → Project → App → Bearer Token (Basic tier required) |

### 2. Install Python dependencies

```bash
uv sync --group dev
```

### 3. Run database migrations

```bash
alembic upgrade head
```

### 4. Seed the watchlist *(optional)*

```bash
uv run python scripts/seed_watchlist.py
```

Adds AAPL, MSFT, GOOGL, AMZN, NVDA, TSLA, META, SPY.

### 5. Start the backend

```bash
cd backend
uv run uvicorn main:app --reload --port 8000
```

API docs available at [http://localhost:8000/docs](http://localhost:8000/docs).

### 6. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard available at [http://localhost:5173](http://localhost:5173).

---

## API Overview

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/watchlist` | List watched symbols |
| `POST` | `/watchlist` | Add a symbol |
| `DELETE` | `/watchlist/{symbol}` | Remove a symbol |
| `GET` | `/signals` | List anomaly signals (paginated) |
| `POST` | `/signals/detect/{symbol}` | Run anomaly detection |
| `GET` | `/sentiment` | List sentiment scores (paginated) |
| `GET` | `/sentiment/{symbol}/summary` | Aggregated sentiment stats |
| `POST` | `/sentiment/analyze/{symbol}` | Fetch + score all sources |
| `GET` | `/earnings` | List earnings events (paginated) |
| `POST` | `/earnings/refresh/{symbol}` | Pull fresh earnings data |

---

## Configuration

All thresholds and settings are controlled via environment variables:

| Variable | Default | Description |
|---|---|---|
| `VOLUME_SPIKE_MULTIPLIER` | `2.5` | Volume must exceed N × 20-day average |
| `GAP_THRESHOLD_PCT` | `2.0` | Minimum gap size (%) to flag |
| `REFRESH_INTERVAL_MINUTES` | `30` | Scheduler refresh cadence |
| `DATABASE_URL` | `sqlite:///./dev.db` | SQLAlchemy connection string |
| `ENV` | `development` | `development` or `production` |

---

## Running Tests

```bash
uv run pytest tests/ -v
```

All external API calls are mocked — no network access required.

---

## Database Migrations

```bash
# Generate a migration after model changes
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Roll back one step
alembic downgrade -1
```

---

## Design Philosophy

- **Signals, not predictions** — every output is traceable to its source data
- **Configurable thresholds** — tune what counts as anomalous without touching code
- **Raw data visible** — sentiment scores always link back to the original text
- **Human judgment stays central** — the tool informs decisions, never automates them
