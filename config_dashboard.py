import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class DashboardConfig:
    # Database configuration
    db_host: str = os.getenv("DB_HOST", "localhost")
    db_port: int = int(os.getenv("DB_PORT", "5432"))
    db_name: str = os.getenv("DB_NAME", "session_analysis")
    db_user: str = os.getenv("DB_USER", "agentzero")
    db_password: str = os.getenv("DB_PASSWORD", "")

    # Ingestion configuration
    session_storage_path: str = os.getenv(
        "SESSION_STORAGE_PATH",
        os.path.expanduser("~/.local/share/opencode/storage/session/"),
    )
    part_storage_path: str = os.getenv(
        "PART_STORAGE_PATH", os.path.expanduser("~/.local/share/opencode/storage/part/")
    )

    # API configuration
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))

    # WebSocket configuration
    websocket_host: str = os.getenv("WEBSOCKET_HOST", "0.0.0.0")
    websocket_port: int = int(os.getenv("WEBSOCKET_PORT", "8001"))

    # Processing configuration
    max_concurrent_processing: int = int(os.getenv("MAX_CONCURRENT_PROCESSING", "5"))
    debounce_time: float = float(
        os.getenv("DEBOUNCE_TIME", "1.0")
    )  # seconds between updates

    @property
    def database_url(self) -> str:
        if self.db_password:
            return f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
        return (
            f"postgresql://{self.db_user}@{self.db_host}:{self.db_port}/{self.db_name}"
        )


# Global config instance
config = DashboardConfig()
