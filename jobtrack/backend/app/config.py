from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    database_url: str = "postgresql+psycopg://jobs:jobs@db:5432/jobs"
    secret_key: str = "change-me"
    token_minutes: int = 60 * 12
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = "reminders@example.com"
    cors_origins: str = "http://localhost:5173"

settings = Settings()
