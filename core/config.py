"""Application configuration loaded from environment variables."""

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH)


@dataclass
class AppConfig:
    """Central configuration for JAGGU AI."""

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    voice_enabled: bool = True
    voice_rate: int = 175
    voice_volume: float = 0.9
    max_history_messages: int = 30

    @classmethod
    def from_env(cls) -> "AppConfig":
        """Load configuration from environment variables."""
        load_dotenv(dotenv_path=ENV_PATH, override=True)
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
            voice_enabled=os.getenv("JAGGU_VOICE_ENABLED", "true").lower() == "true",
            voice_rate=int(os.getenv("JAGGU_VOICE_RATE", "175")),
            voice_volume=float(os.getenv("JAGGU_VOICE_VOLUME", "0.9")),
        )

    def has_valid_api_key(self) -> bool:
        """Return True if an OpenAI API key appears to be configured."""
        return bool(self.openai_api_key and self.openai_api_key != "your_openai_api_key_here")
