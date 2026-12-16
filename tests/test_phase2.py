"""Phase 2 tests: screen capture helpers, base64 encoding, and OCR fallback."""

from pathlib import Path
from computer.screen_capture import encode_image_base64, get_active_window_title
from computer.ocr_engine import extract_text


def test_get_active_window_title_returns_string():
    title = get_active_window_title()
    assert isinstance(title, str)
    assert len(title) > 0


def test_encode_image_base64(tmp_path: Path):
    sample = tmp_path / "sample.png"
    sample.write_bytes(b"\x89PNG\r\n\x1a\n")
    encoded = encode_image_base64(sample)
    assert isinstance(encoded, str)
    assert len(encoded) > 0


def test_extract_text_handles_missing_file(tmp_path: Path):
    missing = tmp_path / "does_not_exist.png"
    result = extract_text(missing)
    assert isinstance(result, str)
    assert len(result) > 0
