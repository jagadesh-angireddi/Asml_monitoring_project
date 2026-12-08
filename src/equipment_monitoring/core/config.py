from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "Equipment Monitoring API"

    APP_ENV: str = "development"

    DATABASE_URL: str = "sqlite:///./equipment.db"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )
    REDIS_URL: str = "redis://localhost:6379/0"
    SIMULATOR_BASE_URL: str = "http://127.0.0.1:8000"

settings = Settings()