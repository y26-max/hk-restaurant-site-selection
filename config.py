from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    APP_NAME: str = "Hong Kong Restaurant Locator"
    DEBUG: bool = True
    SECRET_KEY: str = "hk-restaurant-locator-secret-key-2024"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_DAYS: int = 7
    DATABASE_URL: str = "sqlite:///data/hk_locator.db"
    BASE_DIR: Path = Path(__file__).resolve().parent

    class Config:
        env_file = ".env"


settings = Settings()
