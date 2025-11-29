from __future__ import annotations

from typing import Optional
import time
import logging
from pathlib import Path

from tarazban.config import settings

try:
    from openai import OpenAI  # type: ignore
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore

try:
    import assemblyai as aai  # type: ignore
except Exception:  # pragma: no cover
    aai = None  # type: ignore


class SpeechToText:
    def __init__(self) -> None:
        self.provider = settings.AI_PROVIDER.lower().strip()
        self.api_key = settings.OPENAI_API_KEY
        self._client = None
        self._unavailable_reason = None
        self._last_error_message = None
        if self.provider == "openai" and OpenAI and self.api_key:
            try:
                self._client = OpenAI(api_key=self.api_key)
            except Exception:
                self._client = None
                self._unavailable_reason = "خطا در اتصال به سرویس OpenAI"
        elif self.provider == "assemblyai" and aai and settings.ASSEMBLYAI_API_KEY:
            try:
                aai.settings.api_key = settings.ASSEMBLYAI_API_KEY  # type: ignore
                # Prefer Persian (Farsi) transcription with punctuation and formatting
                try:
                    cfg = aai.TranscriptionConfig(language_code="fa", punctuate=True, format_text=True)  # type: ignore
                    self._client = aai.Transcriber(config=cfg)  # type: ignore
                except Exception:
                    # Fallback to default transcriber if config class unavailable
                    self._client = aai.Transcriber()  # type: ignore
            except Exception:
                self._client = None
                self._unavailable_reason = "خطا در اتصال به سرویس AssemblyAI"
        else:
            if self.provider == "openrouter":
                self._unavailable_reason = "تبدیل گفتار با OpenRouter پشتیبانی نمی‌شود؛ فقط متن را پردازش می‌کند. برای صدا AI_PROVIDER=openai تنظیم کنید."
            elif self.provider == "assemblyai":
                self._unavailable_reason = "کلید یا کتابخانه AssemblyAI موجود نیست."
            elif self.provider == "none":
                self._unavailable_reason = "هیچ ارائه‌دهنده‌ای فعال نیست."
            else:
                self._unavailable_reason = "ارائه‌دهنده ناشناخته برای تبدیل گفتار." 

    def available(self) -> bool:
        return bool(self._client)

    def unavailable_message(self) -> str:
        return self._unavailable_reason or "تبدیل گفتار فعال نیست."

    def transcribe_bytes(self, content: bytes, filename: str = "audio.ogg") -> Optional[str]:
        if not self._client:
            return None

        if self.provider == "openai":
            # Retry a few times on transient errors (429/5xx)
            delays = [0.0, 0.7, 1.2]
            for i, delay in enumerate(delays):
                if delay:
                    time.sleep(delay)
                try:
                    transcript = self._client.audio.transcriptions.create(
                        model="whisper-1",
                        file=(filename, content),
                        response_format="text",
                    )
                    return str(transcript)
                except Exception as e:
                    msg = str(e)
                    self._last_error_message = (
                        "محدودیت نرخ یا خطای موقت سرویس تبدیل گفتار (OpenAI). لطفاً دوباره تلاش کنید یا متن ارسال کنید."
                        if ("429" in msg or "Too Many Requests" in msg or "rate" in msg.lower())
                        else "خطا در تبدیل گفتار؛ لطفاً مجدداً تلاش کنید یا متن ارسال کنید."
                    )
                    logging.warning(f"STT transcription attempt {i+1} failed: {msg}")
                    continue
            return None

        if self.provider == "assemblyai":
            try:
                tmp_dir = Path("data") / "tmp"
                tmp_dir.mkdir(parents=True, exist_ok=True)
                tmp_path = tmp_dir / (filename or "audio.ogg")
                with open(tmp_path, "wb") as f:
                    f.write(content)
                transcript = self._client.transcribe(str(tmp_path))  # type: ignore
                text = getattr(transcript, "text", None)
                try:
                    tmp_path.unlink(missing_ok=True)  # type: ignore
                except Exception:
                    pass
                return str(text) if text else None
            except Exception as e:
                self._last_error_message = "خطا در تبدیل گفتار با AssemblyAI. لطفاً دوباره تلاش کنید یا متن ارسال کنید."
                logging.warning(f"AssemblyAI STT failed: {e}")
                return None

        return None

    def error_message(self) -> str:
        return self._last_error_message or self.unavailable_message()
