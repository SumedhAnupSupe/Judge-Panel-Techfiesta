from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TechFiesta Judge Portal"
    # Fail closed: local development must opt in through APP_ENV=development.
    app_env: str = "production"
    api_v1_prefix: str = "/api/v1"
    database_url: str = (
        "postgresql+psycopg://judge_panel:local_dev_only_change_me@localhost:5432/judge_panel"
    )

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
