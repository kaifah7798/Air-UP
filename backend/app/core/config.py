"""
Air-UP Backend – Application Configuration
Reads all settings from environment variables / .env file.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyHttpUrl, validator
from typing import List, Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    # Application
    app_env: str = "development"
    app_secret_key: str = "change-me"
    debug: bool = False
    log_level: str = "INFO"
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]

    # Database
    database_url: str = "sqlite+aiosqlite:///./airup.db"
    database_pool_size: int = 10
    database_max_overflow: int = 20

    # IBM watsonx.ai
    watsonx_api_key: str = ""
    watsonx_project_id: str = ""
    watsonx_url: str = "https://us-south.ml.cloud.ibm.com"
    granite_model_id: str = "ibm/granite-13b-instruct-v2"

    # IBM Cloud Object Storage
    cos_api_key: str = ""
    cos_instance_id: str = ""
    cos_endpoint: str = "https://s3.us-south.cloud-object-storage.appdomain.cloud"
    cos_bucket_knowledge: str = "airup-knowledge"
    cos_bucket_reports: str = "airup-reports"

    # AQI Data Sources
    openaq_api_key: str = ""
    openaq_base_url: str = "https://api.openaq.org/v3"
    iqair_api_key: str = ""
    iqair_base_url: str = "https://api.airvisual.com/v2"
    waqi_token: str = ""
    waqi_base_url: str = "https://api.waqi.info"
    cpcb_api_key: str = ""

    # Weather API
    openweather_api_key: str = ""
    openweather_base_url: str = "https://api.openweathermap.org/data/2.5"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_aqi: int = 300
    cache_ttl_forecast: int = 1800
    cache_ttl_recommendations: int = 3600

    # JWT
    jwt_secret: str = "change-me-jwt"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # Email
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_from: str = "noreply@air-up.app"

    # Rate Limiting
    rate_limit_per_minute: int = 60

    # Vector DB
    chromadb_host: str = "localhost"
    chromadb_port: int = 8001
    chromadb_collection: str = "airup_knowledge"

    # Mock Mode
    use_mock_data: bool = True
    mock_city: str = "Delhi"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
