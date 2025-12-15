from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///:memory:"
    log_level: str = "info"

    class Config:
        env_file = ".env"


settings = Settings()

