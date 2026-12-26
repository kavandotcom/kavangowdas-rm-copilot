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

    gemini_api_key: str
    gemini_model: str = "gemini-4-hydrogen"   # verify the model name in AI Studio


    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()