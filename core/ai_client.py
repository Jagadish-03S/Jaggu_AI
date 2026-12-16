"""OpenAI API client with conversation context management."""

from typing import List, Dict
from openai import OpenAI, AuthenticationError, APIConnectionError, RateLimitError, APIError
from core.config import AppConfig


SYSTEM_PROMPT = (
    "You are JAGGU AI, a professional, intelligent, and helpful Windows desktop "
    "personal AI assistant. Be concise, accurate, and clear. "
    "You are currently in Phase 1 (Chat & Voice). Screen vision, mouse/keyboard control, "
    "and browser automation will be enabled in upcoming phases."
)


class AIClient:
    """Manages conversation history and OpenAI chat completions."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.history: List[Dict[str, str]] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        self._client: OpenAI | None = None
        self._init_client()

    def _init_client(self) -> None:
        """Initialize the OpenAI client if an API key is configured."""
        if self.config.has_valid_api_key():
            self._client = OpenAI(api_key=self.config.openai_api_key)
        else:
            self._client = None

    def reload_config(self, config: AppConfig) -> None:
        """Update configuration and reinitialize the OpenAI client."""
        self.config = config
        self._init_client()

    def clear_history(self) -> None:
        """Reset conversation history while keeping the system prompt."""
        self.history = [{"role": "system", "content": SYSTEM_PROMPT}]

    def test_connection(self) -> tuple[bool, str]:
        """Verify OpenAI API connectivity and model availability without exposing the key."""
        if not self._client:
            return False, "API Disconnected (Missing .env key)"
        try:
            self._client.models.retrieve(self.config.openai_model)
            return True, "API Connected"
        except AuthenticationError:
            return False, "API Disconnected (Invalid key)"
        except APIConnectionError:
            return False, "API Disconnected (Network error)"
        except Exception as exc:
            return False, f"API Disconnected ({type(exc).__name__})"

    def send_message(self, user_text: str) -> str:
        """Send a user message and return the assistant's reply."""
        text = user_text.strip()
        if not text:
            return ""

        if not self._client:
            return (
                "OpenAI API key is not configured. Please add your OPENAI_API_KEY "
                "to the .env file (or configure it in Settings) and try again."
            )

        self.history.append({"role": "user", "content": text})

        # Keep history bounded while preserving system prompt
        if len(self.history) > self.config.max_history_messages + 1:
            self.history = [self.history[0]] + self.history[-self.config.max_history_messages:]

        try:
            response = self._client.chat.completions.create(
                model=self.config.openai_model,
                messages=self.history,
                temperature=0.7,
            )
            reply = response.choices[0].message.content or ""
            self.history.append({"role": "assistant", "content": reply})
            return reply
        except AuthenticationError:
            self.history.pop()
            return "Authentication failed: Please check your OPENAI_API_KEY in .env."
        except RateLimitError:
            self.history.pop()
            return "Rate limit reached: Please wait a moment or check your OpenAI quota."
        except APIConnectionError:
            self.history.pop()
            return "Network error: Unable to reach the OpenAI API. Check your internet connection."
        except APIError as exc:
            self.history.pop()
            return f"OpenAI API error: {exc}"
        except Exception as exc:
            self.history.pop()
            return f"Unexpected error: {exc}"

    def send_vision_message(
        self,
        user_text: str,
        image_base64: str,
        ocr_text: str = "",
        window_title: str = "",
    ) -> str:
        """Send a screenshot and optional OCR context to a vision-capable model."""
        if not self._client:
            return (
                "OpenAI API key is not configured. Please add your OPENAI_API_KEY "
                "to the .env file (or configure it in Settings) and try again."
            )

        context_note = ""
        if window_title:
            context_note += f"Active Window: {window_title}\n"
        if ocr_text:
            context_note += f"OCR Text Snippet:\n{ocr_text[:1500]}\n"

        prompt = f"{context_note}\nUser Request: {user_text}".strip()

        try:
            response = self._client.chat.completions.create(
                model=self.config.openai_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_base64}",
                                    "detail": "auto",
                                },
                            },
                        ],
                    },
                ],
                temperature=0.5,
            )
            return response.choices[0].message.content or ""
        except AuthenticationError:
            return "Authentication failed: Please check your OPENAI_API_KEY in .env."
        except RateLimitError:
            return "Rate limit reached: Please wait a moment or check your OpenAI quota."
        except APIConnectionError:
            return "Network error: Unable to reach the OpenAI API."
        except APIError as exc:
            return f"OpenAI API error: {exc}"
        except Exception as exc:
            return f"Unexpected vision error: {exc}"
