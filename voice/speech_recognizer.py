"""Microphone speech recognition worker for JAGGU AI."""

from PySide6.QtCore import QThread, Signal

try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    sr = None
    SR_AVAILABLE = False


class SpeechRecognitionWorker(QThread):
    """Background thread that listens to the microphone and emits recognized text."""

    recognized = Signal(str)
    error = Signal(str)
    status_changed = Signal(str)

    def __init__(self, timeout: int = 6, phrase_time_limit: int = 12, parent=None) -> None:
        super().__init__(parent)
        self.timeout = timeout
        self.phrase_time_limit = phrase_time_limit
        self._stop_requested = False

    def request_stop(self) -> None:
        """Signal the worker to abort."""
        self._stop_requested = True

    def run(self) -> None:
        """Capture audio from the default microphone and transcribe via Google Speech API."""
        if not SR_AVAILABLE:
            self.error.emit("SpeechRecognition package is not installed.")
            return

        recognizer = sr.Recognizer()
        recognizer.dynamic_energy_threshold = True

        try:
            with sr.Microphone() as source:
                if self._stop_requested:
                    return
                self.status_changed.emit("Calibrating ambient noise...")
                recognizer.adjust_for_ambient_noise(source, duration=0.5)

                if self._stop_requested:
                    return
                self.status_changed.emit("Listening...")
                audio = recognizer.listen(
                    source,
                    timeout=self.timeout,
                    phrase_time_limit=self.phrase_time_limit,
                )

            if self._stop_requested:
                return

            self.status_changed.emit("Transcribing...")
            text = recognizer.recognize_google(audio)
            if text:
                self.recognized.emit(text)
            else:
                self.error.emit("Could not understand audio.")
        except sr.WaitTimeoutError:
            self.error.emit("No speech detected before timeout.")
        except sr.UnknownValueError:
            self.error.emit("Speech was unintelligible. Please try again.")
        except sr.RequestError as exc:
            self.error.emit(f"Speech recognition service error: {exc}")
        except OSError as exc:
            self.error.emit(f"Microphone error: {exc}")
        except Exception as exc:
            self.error.emit(f"Voice input error: {exc}")
