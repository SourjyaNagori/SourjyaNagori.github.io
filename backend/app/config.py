from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    secret_key: str = "dev-portfolio-secret-change-in-production"
    admin_username: str = "admin"
    admin_password: str = "change-me-strong-password"
    database_url: str = ""
    sqlite_path: str = "portfolio.db"
    allowed_origins: str = (
        "https://sourjyanagori.github.io,"
        "http://127.0.0.1:5500,http://localhost:5500,"
        "http://127.0.0.1:7004,http://localhost:7004"
    )
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()