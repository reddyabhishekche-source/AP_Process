from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://ap_user:ap_pass@localhost:5432/ap_process"
    database_url_sync: str = "postgresql://ap_user:ap_pass@localhost:5432/ap_process"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    jwt_refresh_token_expire_days: int = 7

    # IMAP
    imap_host: str = "localhost"
    imap_port: int = 993
    imap_user: str = ""
    imap_password: str = ""
    imap_mailbox: str = "INBOX"
    imap_poll_interval_seconds: int = 300

    # Storage
    storage_backend: str = "local"  # "local" or "s3"
    s3_bucket: str = "ap-process-documents"
    s3_region: str = "us-east-1"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    local_storage_path: str = "./uploads"

    # AI / OCR
    ai_provider: str = "anthropic"
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    ocr_provider: str = "tesseract"  # "tesseract" or "textract"

    # ERP
    erp_provider: str = "netsuite"
    erp_base_url: str = ""
    erp_api_key: str = ""
    erp_sync_enabled: bool = False

    # Business rules
    approval_tolerance_pct: float = 5.0
    high_value_threshold: float = 10000.00
    stp_confidence_threshold: float = 0.95
    approval_sla_hours: int = 48

    # App
    app_env: str = "development"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
