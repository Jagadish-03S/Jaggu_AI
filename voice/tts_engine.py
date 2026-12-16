"""Thread-safe Text-to-Speech (TTS) engine using pyttsx3."""

import queue
import threading
from PySide6.QtCore import QObject, Signal

try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    pyttsx3 = None
    TTS_AVAILABLE = False


class TTSEngine(QObject):
    """Non-blocking text-to-speech engine running on a dedicated daemon thread."""

    speaking_started = Signal()
    speaking_finished = Signal()
    error = Signal(str)

    def __init__(self, rate: int = 175, volume: float = 0.9, parent=None) -> None:
        super().__init__(parent)
        self._rate = rate
        self._volume = volume
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._thread.start()

    def speak(self, text: str) -> None:
        """Queue text to be spoken aloud."""
        cleaned = text.strip()
        if not cleaned or not TTS_AVAILABLE:
            return
        self._queue.put(cleaned)

    def stop(self) -> None:
        """Clear pending speech queue."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    def set_rate(self, rate: int) -> None:
        """Update speech rate (words per minute)."""
        self._rate = max(80, min(300, rate))

    def set_volume(self, volume: float) -> None:
        """Update speech volume (0.0 to 1.0)."""
        self._volume = max(0.0, min(1.0, volume))

    def shutdown(self) -> None:
        """Stop the TTS worker thread cleanly."""
        self.stop()
        self._stop_event.set()
        self._queue.put(None)

    def _worker_loop(self) -> None:
        """Process queued speech items sequentially."""
        while not self._stop_event.is_set():
            text = self._queue.get()
            if text is None:
                break
            try:
                self.speaking_started.emit()
                engine = pyttsx3.init()
                engine.setProperty("rate", self._rate)
                engine.setProperty("volume", self._volume)
                engine.say(text)
                engine.runAndWait()
                engine.stop()
            except Exception as exc:
                self.error.emit(f"TTS error: {exc}")
            finally:
                self.speaking_finished.emit()
