from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Environment
    env: str = "development"

    # Database
    database_url: str = "sqlite:///./dev.db"

    # Data sources
    finnhub_api_key: str = ""
    polygon_api_key: str = ""
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "market-tool/1.0"
    x_bearer_token: str = ""

    # Scheduling
    refresh_interval_minutes: int = 30

    # Anomaly detection thresholds
    volume_spike_multiplier: float = 2.5
    gap_threshold_pct: float = 2.0

    # Data freshness windows (seconds)
    price_freshness_seconds: int = 900       # 15 min
    news_freshness_seconds: int = 1800       # 30 min
    social_freshness_seconds: int = 3600     # 1 hr
    earnings_freshness_seconds: int = 86400  # 24 hr

    # FinBERT
    finbert_model: str = "ProsusAI/finbert"
    finbert_batch_size: int = 32


settings = Settings()
