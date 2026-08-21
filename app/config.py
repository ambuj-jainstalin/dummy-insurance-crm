from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Insurance CRM Mock API"
    app_version: str = "1.0.0"
    database_url: str = "sqlite:///./insurance_crm.db"
    api_prefix: str = "/api/v1"
    crm_api_key: str | None = None
    cors_origins: str = "*"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    class Config:
        env_file = ".env"


settings = Settings()
