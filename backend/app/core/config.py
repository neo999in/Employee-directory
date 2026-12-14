from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from environment variables / backend/.env. Nothing is hardcoded."""

    DATABASE_URL: str = "sqlite:///./data/employees.db"
    # Comma-separated frontend origins allowed to call the API (only needed when the
    # frontend is served from a different origin, e.g. the Vite dev server).
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Built frontend (index.html + assets) served by the API. Ignored if the folder is missing.
    STATIC_DIR: str = "static"
    SEED_ON_STARTUP: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
