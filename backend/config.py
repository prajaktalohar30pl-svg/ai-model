import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _read_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer.") from exc
    if parsed < 1:
        raise ValueError(f"{name} must be greater than zero.")
    return parsed


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    gemini_model: str
    max_output_tokens: int
    max_input_chars: int
    max_requests_per_minute: int
    max_history_messages: int
    gemini_timeout_seconds: int
    rate_limit_window_seconds: int

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            gemini_model=os.getenv(
                "GEMINI_MODEL", "gemini-3.1-flash-lite-preview"
            ).strip(),
            max_output_tokens=_read_int("MAX_OUTPUT_TOKENS", 800),
            max_input_chars=_read_int("MAX_INPUT_CHARS", 4000),
            max_requests_per_minute=_read_int("MAX_REQUESTS_PER_MINUTE", 10),
            max_history_messages=_read_int("MAX_HISTORY_MESSAGES", 12),
            gemini_timeout_seconds=_read_int("GEMINI_TIMEOUT_SECONDS", 30),
            rate_limit_window_seconds=_read_int("RATE_LIMIT_WINDOW_SECONDS", 60),
        )

    def validate_startup(self) -> None:
        if not self.gemini_api_key or self.gemini_api_key == "your_api_key_here":
            raise RuntimeError(
                "GEMINI_API_KEY is missing. Copy .env.example to .env and add "
                "your Gemini API key before starting the application."
            )
        if not self.gemini_model:
            raise RuntimeError("GEMINI_MODEL must not be empty.")


settings = Settings.from_environment()
