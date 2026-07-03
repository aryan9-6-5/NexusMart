"""
Centralized configuration for NexusMart backend.
All paths, settings, and environment variables resolved here.
"""

from pathlib import Path
from functools import lru_cache


class Settings:
    """Application settings. Override via environment variables."""

    # Root of the project
    BASE_DIR: Path = Path(__file__).resolve().parent.parent

    # Data layer paths
    DATA_DIR: Path = BASE_DIR / "data"
    RAW_DIR: Path = DATA_DIR / "raw"
    BRONZE_DIR: Path = DATA_DIR / "bronze"
    SILVER_DIR: Path = DATA_DIR / "silver"
    GOLD_DIR: Path = DATA_DIR / "gold"
    MODELS_DIR: Path = DATA_DIR / "models"
    LOGS_DIR: Path = DATA_DIR / "logs"

    # Dataset-specific paths
    GOLD_HM: Path = GOLD_DIR / "hm"
    GOLD_OLIST: Path = GOLD_DIR / "olist"
    BRONZE_HM: Path = BRONZE_DIR / "hm"
    BRONZE_OLIST: Path = BRONZE_DIR / "olist"
    SILVER_HM: Path = SILVER_DIR / "hm"
    SILVER_OLIST: Path = SILVER_DIR / "olist"

    # Sources config
    SOURCES_FILE: Path = BASE_DIR / "sources.yaml"

    # API config
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_RELOAD: bool = True
    CORS_ORIGINS: list[str] = ["*"]

    def ensure_dirs(self) -> None:
        """Create all data directories if they don't exist."""
        for d in [
            self.RAW_DIR, self.BRONZE_DIR, self.SILVER_DIR,
            self.GOLD_DIR, self.MODELS_DIR, self.LOGS_DIR,
            self.GOLD_HM, self.GOLD_OLIST,
            self.BRONZE_HM, self.BRONZE_OLIST,
            self.SILVER_HM, self.SILVER_OLIST,
            self.MODELS_DIR / "churn",
            self.MODELS_DIR / "recommendations",
        ]:
            d.mkdir(parents=True, exist_ok=True)


@lru_cache()
def get_settings() -> Settings:
    """Singleton settings instance."""
    settings = Settings()
    settings.ensure_dirs()
    return settings
