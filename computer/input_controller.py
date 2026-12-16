"""Controlled mouse and keyboard automation using PyAutoGUI."""

from core.safety import safety_manager

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.05
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    pyautogui = None
    PYAUTOGUI_AVAILABLE = False


def _ensure_ready(tool_name: str) -> None:
    if not PYAUTOGUI_AVAILABLE:
        raise RuntimeError("pyautogui is not installed.")
    if not safety_manager.is_tool_allowed(tool_name):
        raise PermissionError(f"Tool '{tool_name}' is not in the safety allowlist.")
    if safety_manager.is_emergency_stopped():
        raise RuntimeError("Action blocked: Emergency STOP is active.")


def move_mouse(x: int, y: int, duration: float = 0.25) -> str:
    """Move the mouse cursor to (x, y)."""
    _ensure_ready("move_mouse")
    pyautogui.moveTo(x, y, duration=max(0.0, duration))
    return f"Moved mouse to ({x}, {y})."


def click_mouse(x: int | None = None, y: int | None = None, button: str = "left") -> str:
    """Click the mouse at (x, y) or current position."""
    _ensure_ready("click_mouse")
    if button not in ("left", "right", "middle"):
        raise ValueError(f"Unsupported mouse button: {button}")
    if x is not None and y is not None:
        pyautogui.click(x=x, y=y, button=button)
        return f"Clicked {button} button at ({x}, {y})."
    pyautogui.click(button=button)
    return f"Clicked {button} button at current cursor position."


def type_text(text: str, interval: float = 0.02) -> str:
    """Type text using the keyboard."""
    _ensure_ready("type_text")
    pyautogui.write(text, interval=max(0.0, interval))
    return f"Typed {len(text)} characters."


def press_hotkey(*keys: str) -> str:
    """Press a keyboard shortcut (e.g., 'ctrl', 'c')."""
    _ensure_ready("press_hotkey")
    if not keys:
        raise ValueError("At least one key must be provided.")
    pyautogui.hotkey(*keys)
    return f"Pressed hotkey: {' + '.join(keys)}."
