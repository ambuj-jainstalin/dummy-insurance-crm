from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Insurance CRM Mock API"
    app_version: str = "1.0.0"
    database_url: str = "sqlite:///./insurance_crm.db"
    api_prefix: str = "/api/v1"

    class Config:
        env_file = ".env"


settings = Settings()
