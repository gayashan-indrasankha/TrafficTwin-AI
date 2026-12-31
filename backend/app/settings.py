"""Settings read from environment variables or the .env file in the repository root."""

from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # TT_DATA_DIR fills data_dir, and so on. Empty values in .env count as "not set".
    model_config = SettingsConfigDict(
        env_prefix="TT_", env_file=REPO_ROOT / ".env", env_ignore_empty=True, extra="ignore"
    )

    data_dir: Path | None = None
    speed_forecast_scheme: Literal["70-15-15", "70-10-20"] = "70-15-15"
    simulation_dir: Path | None = None
    artifacts_dir: Path = REPO_ROOT / "artifacts"
    manifests_dir: Path = REPO_ROOT / "data" / "manifests"
    database_path: Path = REPO_ROOT / "artifacts" / "app.sqlite3"

    @field_validator("data_dir", "simulation_dir", "artifacts_dir", "manifests_dir", "database_path")
    @classmethod
    def make_absolute(cls, value: Path | None) -> Path | None:
        """Read relative paths from the repository root, wherever the server was started."""
        return None if value is None else (REPO_ROOT / value).resolve()

    @field_validator("data_dir")
    @classmethod
    def keep_raw_data_outside_the_repository(cls, value: Path | None) -> Path | None:
        if value is not None and value.is_relative_to(REPO_ROOT):
            raise ValueError("TT_DATA_DIR must be outside the repository")
        return value
