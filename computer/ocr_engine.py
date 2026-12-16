"""Tesseract OCR wrapper for extracting text from screenshots."""

from pathlib import Path

try:
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    pytesseract = None
    Image = None
    OCR_AVAILABLE = False


def extract_text(image_path: Path) -> str:
    """Extract visible text from an image using Tesseract OCR."""
    if not OCR_AVAILABLE:
        return "[OCR unavailable: install pytesseract and Pillow]"

    try:
        with Image.open(image_path) as img:
            text = pytesseract.image_to_string(img)
            return text.strip() or "[No readable text detected on screen]"
    except pytesseract.TesseractNotFoundError:
        return (
            "[Tesseract OCR binary not found. Install Tesseract for Windows "
            "and add it to PATH to enable local OCR.]"
        )
    except Exception as exc:
        return f"[OCR error: {exc}]"
