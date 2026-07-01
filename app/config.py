from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root is two levels up from this file (app/config.py -> app -> root).
ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Runtime configuration.

    Data lives in flat JSON files that are loaded once at startup, so the only
    thing worth configuring is where those files are. Values can be overridden
    with environment variables (e.g. RECORDS_PATH=/some/where/records.json).
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    records_path: Path = ROOT_DIR / "data" / "records.json"
    llm_responses_path: Path = ROOT_DIR / "data" / "mock_llm_responses.json"


settings = Settings()
