"""Phase 3 tests: safety allowlist, confirmation checks, and emergency stop."""

from core.safety import SafetyManager


def test_allowlist_and_disallowed_tools():
    sm = SafetyManager()
    assert sm.is_tool_allowed("move_mouse") is True
    assert sm.is_tool_allowed("click_mouse") is True
    assert sm.is_tool_allowed("arbitrary_shell_exec") is False


def test_risky_action_requires_confirmation():
    sm = SafetyManager()
    assert sm.requires_confirmation("delete important file") is True
    assert sm.requires_confirmation("complete purchase") is True
    assert sm.requires_confirmation("open notepad") is False


def test_emergency_stop_toggle():
    sm = SafetyManager()
    assert sm.is_emergency_stopped() is False
    sm.trigger_emergency_stop()
    assert sm.is_emergency_stopped() is True
    sm.clear_emergency_stop()
    assert sm.is_emergency_stopped() is False
