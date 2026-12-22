from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TechFiesta Judge Portal"
    app_env: str = "production"
    api_v1_prefix: str = "/api/v1"
    database_url: str = (
        "postgresql+psycopg://judge_panel:local_dev_only_change_me@localhost:5432/judge_panel"
    )
    auth_secret_key: str = "change-this-demo-secret-before-deployment"
    auth_token_expire_minutes: int = 480
    auth_cookie_name: str = "judge_panel_token"
    auth_cookie_secure: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
