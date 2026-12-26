# It reads settings from environment variables or a .env file and exposes them as one typed object.
# Finding the .env file (lines 12–17):
#     Path(__file__).resolve().parents[3] starts at backend/app/core/config.py and goes up three levels. That lands on the repo root, so ENV_FILE points to <repo>/.env.
# The Settings class (lines 18–27):
#     It is basically reading environment variables and .env files to populate its fields.
# database_url (lines 29–35):
#     This constructs a database URL in the format that SQLAlchemy expects, using the other settings. It is used to connect to Postgres.
# settings = Settings() (line 38):
#     With this The rest of the app uses it with from app.core.config import settings


from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> parents[3] is the repo root, where .env lives
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    redis_url: str = "redis://localhost:6379/0"

    # Browser origins (scheme + host + port) allowed to call the API. In .env use JSON:
    # CORS_ORIGINS=["https://my-app.example.com"]
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    gemini_api_key: str
    gemini_model: str = "gemini-3.1-flash-lite"   # primary; verify the name in AI Studio
    # Used only after the primary has failed with a retryable error (429/500/503/timeout).
    # Pick a *different* model: free-tier quotas are per model, so a different model has
    # its own quota. Set to "" to disable the fallback.
    gemini_fallback_model: str = "gemini-3.5-flash-lite"
    # google-genai 3.x defaults to "v1", which lacks the "-latest" aliases and preview
    # models. "v1beta" is where AI Studio's models live.
    gemini_api_version: str = "v1beta"


    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()