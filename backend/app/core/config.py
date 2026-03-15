"""
EdgeFlow AI — Application Configuration
"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    APP_NAME: str = "EdgeFlow AI"
    DEBUG: bool = False

    # API Keys
    ANTHROPIC_API_KEY: str = ""
    API_FOOTBALL_KEY: str = ""
    POLYMARKET_API_KEY: str = ""
    KALSHI_API_KEY: str = ""
    THE_ODDS_API_KEY: str = ""

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://edgeflow:edgeflow_secret@localhost/edgeflow"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # AI Model
    AI_MODEL: str = "claude-sonnet-4-20250514"
    AI_MAX_TOKENS: int = 4096

    # Risk thresholds
    MIN_EDGE_THRESHOLD: float = 0.05     # 5% minimum edge to flag opportunity
    HIGH_RISK_ODDS_THRESHOLD: float = 3.0  # Odds above this = high risk

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
