"""Screen capture and active window inspection using MSS and Windows API."""

import base64
import ctypes
from datetime import datetime
from pathlib import Path

try:
    import mss
    from PIL import Image
    MSS_AVAILABLE = True
except ImportError:
    mss = None
    Image = None
    MSS_AVAILABLE = False

from core.config import BASE_DIR

SCREENSHOT_DIR = BASE_DIR / "data" / "screenshots"


def get_active_window_title() -> str:
    """Return the title of the currently focused Windows window."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return "Unknown Window"
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return "Desktop / Untitled"
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value or "Desktop / Untitled"
    except Exception:
        return "Unknown Window"


def capture_screen(output_path: Path | None = None) -> Path:
    """Capture the primary monitor and save as PNG. Returns the saved file path."""
    if not MSS_AVAILABLE:
        raise RuntimeError("mss and Pillow are required for screen capture.")

    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    if output_path is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = SCREENSHOT_DIR / f"screen_{stamp}.png"

    with mss.mss() as sct:
        monitor = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
        raw = sct.grab(monitor)
        img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
        img.save(output_path, format="PNG")

    return output_path


def encode_image_base64(image_path: Path) -> str:
    """Read an image file and return its base64-encoded string."""
    return base64.b64encode(image_path.read_bytes()).decode("utf-8")
