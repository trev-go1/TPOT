from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./tpot.db"
    cors_origins: str = "http://localhost:5173"
    log_level: str = "info"

    # AWS
    aws_region: str = "us-east-1"

    # GitHub
    github_token: str = ""
    github_target_repo: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]


settings = Settings()
