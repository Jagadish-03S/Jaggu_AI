"""Playwright browser automation for JAGGU AI."""

from urllib.parse import quote_plus
from core.safety import safety_manager

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    sync_playwright = None
    PLAYWRIGHT_AVAILABLE = False


def navigate_and_read(target: str, headless: bool = False) -> tuple[str, str]:
    """Open a URL or search query in Chromium and return (title, text_snippet)."""
    if not PLAYWRIGHT_AVAILABLE:
        raise RuntimeError(
            "playwright is not installed. Run 'pip install playwright' and 'playwright install chromium'."
        )
    if not safety_manager.is_tool_allowed("browser_navigate"):
        raise PermissionError("Tool 'browser_navigate' is not in the safety allowlist.")
    if safety_manager.is_emergency_stopped():
        raise RuntimeError("Action blocked: Emergency STOP is active.")

    url = target.strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        url = f"https://www.google.com/search?q={quote_plus(url)}"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=20000)
        title = page.title()
        body_text = page.inner_text("body")[:1500]
        browser.close()
        return title, body_text.strip()
