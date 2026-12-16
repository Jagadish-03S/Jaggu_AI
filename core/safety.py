"""Safety policy, tool allowlist, and emergency stop state for JAGGU AI."""

import threading

ALLOWED_TOOLS = frozenset({
    "move_mouse",
    "click_mouse",
    "type_text",
    "press_hotkey",
    "capture_screen",
    "read_screen",
    "open_app",
    "browser_navigate",
})

RISKY_KEYWORDS = (
    "delete",
    "remove",
    "format",
    "purchase",
    "buy",
    "checkout",
    "pay",
    "send email",
    "send message",
)


class SafetyManager:
    """Thread-safe emergency stop and action validation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._emergency_stopped = False

    def trigger_emergency_stop(self) -> None:
        with self._lock:
            self._emergency_stopped = True

    def clear_emergency_stop(self) -> None:
        with self._lock:
            self._emergency_stopped = False

    def is_emergency_stopped(self) -> bool:
        with self._lock:
            return self._emergency_stopped

    def is_tool_allowed(self, tool_name: str) -> bool:
        return tool_name in ALLOWED_TOOLS

    def requires_confirmation(self, action_description: str) -> bool:
        lower = action_description.lower()
        return any(kw in lower for kw in RISKY_KEYWORDS)


safety_manager = SafetyManager()
