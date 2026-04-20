from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    max_upload_size_mb: int = 20
    frontend_url: str = "http://localhost:8000"

    @property
    def frontend_url_list(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_url.split(",")]

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
