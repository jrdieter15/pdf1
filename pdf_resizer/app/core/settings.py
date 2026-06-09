from pydantic import BaseSettings


class Settings(BaseSettings):
    app_name: str = "PDF Resizer"
    host: str = "127.0.0.1"
    port: int = 8000
    default_dpi: int = 300
    max_upload_mb: int = 50
    shared_link_ttl_seconds: int = 86400
    storage_dir: str | None = None
    encryption_key: str | None = None
    high_dpi_warning_threshold: int = 600
    max_dpi: int = 900
    high_dpi_rate_limit_per_minute: int = 10
    rate_limit_window_seconds: int = 60
    environment: str = "development"

    class Config:
        env_prefix = "PDF_RESIZER_"


settings = Settings()
