from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TechFiesta Judge Portal"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = (
        "postgresql+psycopg://judge_panel:local_dev_only_change_me@localhost:5432/judge_panel"
    )

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
