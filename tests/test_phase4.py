"""Phase 4 tests: approved application allowlist and rejection of unapproved apps."""

import pytest
from computer.app_launcher import get_approved_app_names, open_approved_app


def test_approved_apps_list():
    apps = get_approved_app_names()
    assert "notepad" in apps
    assert "calculator" in apps


def test_unapproved_app_raises():
    with pytest.raises(ValueError):
        open_approved_app("arbitrary_malicious_binary")
