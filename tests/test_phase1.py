"""Phase 1 tests: Config, AIClient, and MainWindow initialization."""

from core.config import AppConfig
from core.ai_client import AIClient


def test_config_defaults():
    cfg = AppConfig()
    assert cfg.openai_model == "gpt-4o-mini"
    assert cfg.has_valid_api_key() is False


def test_ai_client_missing_key_message():
    cfg = AppConfig(openai_api_key="")
    client = AIClient(cfg)
    reply = client.send_message("Hello")
    assert "not configured" in reply.lower()
