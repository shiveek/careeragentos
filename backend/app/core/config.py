from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "CareerAgentOS API"
    app_version: str = "0.1.0"
    app_env: str = "development"

    database_url: str
    redis_url: str

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    jd_analyzer_version: str = "1.0.0"

    runner_token_expiry_hours: int = 720
    runner_heartbeat_timeout_seconds: int = 180
    runner_task_lease_seconds: int = 900
    runner_min_version: str = "0.1.0"

    cors_origins: str | None = None
    frontend_url: str = "http://localhost:5173"
    api_base_url: str = "http://localhost:8000"

    artifact_storage_backend: str | None = None
    object_storage_provider: str = "local"  # "local" or "s3"
    s3_endpoint: str | None = None
    object_storage_endpoint: str | None = None
    s3_bucket: str | None = None
    object_storage_bucket: str | None = None
    s3_access_key: str | None = None
    object_storage_access_key: str | None = None
    s3_secret_key: str | None = None
    object_storage_secret_key: str | None = None
    s3_region: str | None = None
    object_storage_region: str = "us-east-1"

    @property
    def storage_provider(self) -> str:
        return (self.artifact_storage_backend or self.object_storage_provider).lower()

    @property
    def s3_endpoint_url(self) -> str | None:
        return self.s3_endpoint or self.object_storage_endpoint

    @property
    def s3_bucket_name(self) -> str:
        return self.s3_bucket or self.object_storage_bucket or "careeragentos-artifacts"

    @property
    def s3_access_key_id(self) -> str | None:
        return self.s3_access_key or self.object_storage_access_key

    @property
    def s3_secret_access_key(self) -> str | None:
        return self.s3_secret_key or self.object_storage_secret_key

    @property
    def s3_region_name(self) -> str:
        return self.s3_region or self.object_storage_region or "us-east-1"

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Ensure managed Postgres URLs (postgres:// or postgresql://) use the psycopg v3 driver."""
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return "postgresql+psycopg://" + value[len("postgres://"):]
            if value.startswith("postgresql://"):
                return "postgresql+psycopg://" + value[len("postgresql://"):]
        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()