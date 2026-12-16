"""Allowlisted Windows application launcher."""

import subprocess
from core.safety import safety_manager

APPROVED_APPS: dict[str, list[str]] = {
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "paint": ["mspaint.exe"],
    "explorer": ["explorer.exe"],
    "edge": ["msedge.exe"],
    "chrome": ["chrome.exe"],
    "vscode": ["code"],
}


def get_approved_app_names() -> list[str]:
    """Return sorted list of approved application names."""
    return sorted(APPROVED_APPS.keys())


def open_approved_app(app_name: str) -> str:
    """Launch an approved application if allowed by the safety policy."""
    if not safety_manager.is_tool_allowed("open_app"):
        raise PermissionError("Tool 'open_app' is not in the safety allowlist.")
    if safety_manager.is_emergency_stopped():
        raise RuntimeError("Action blocked: Emergency STOP is active.")

    key = app_name.strip().lower()
    if key not in APPROVED_APPS:
        raise ValueError(
            f"Application '{app_name}' is not in APPROVED_APPS. "
            f"Allowed: {', '.join(get_approved_app_names())}"
        )

    cmd = APPROVED_APPS[key]
    subprocess.Popen(cmd, shell=False)
    return f"Launched approved application: {key}"
