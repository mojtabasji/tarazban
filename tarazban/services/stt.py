from __future__ import annotations

from typing import Optional

from tarazban.config import settings

try:
    from openai import OpenAI  # type: ignore
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore


class SpeechToText:
    def __init__(self) -> None:
        self.provider = settings.AI_PROVIDER.lower().strip()
        self.api_key = settings.OPENAI_API_KEY
        self._client = None
        if self.provider == "openai" and OpenAI and self.api_key:
            self._client = OpenAI(api_key=self.api_key)

    def available(self) -> bool:
        return bool(self._client)

    def transcribe_bytes(self, content: bytes, filename: str = "audio.ogg") -> Optional[str]:
        if not self._client:
            return None
        try:
            # Whisper-like transcription via OpenAI
            # Using v1 audio transcription endpoint (model may vary by availability)
            transcript = self._client.audio.transcriptions.create(
                model="gpt-4o-mini-transcribe",
                file=(filename, content),
                response_format="text",
            )
            return str(transcript)
        except Exception:
            return None
