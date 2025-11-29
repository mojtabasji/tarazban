from __future__ import annotations

from typing import Optional
import json
import re
import httpx
import logging
import traceback

from tarazban.config import settings
from tarazban.db.models import TxType
from tarazban.services.parser import ParsedTransaction

try:
    from openai import OpenAI  # type: ignore
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore


class AIClient:
    def __init__(self) -> None:
        self.provider = settings.AI_PROVIDER.lower().strip()
        self.api_key = settings.OPENAI_API_KEY
        self._client = None
        self._http = None
        if self.provider == "openai" and OpenAI and self.api_key:
            self._client = OpenAI(api_key=self.api_key)
        elif self.provider == "openrouter" and settings.PROVIDER_URL and self.api_key:
            self._http = httpx.Client(timeout=20)
        elif self.provider == "assemblyai":
            # For now, analysis falls back to local parser unless ASSEMBLYAI_USE_LEMUR is enabled.
            try:
                import assemblyai as aai  # type: ignore
                if settings.ASSEMBLYAI_API_KEY:
                    aai.settings.api_key = settings.ASSEMBLYAI_API_KEY  # type: ignore
                    self._client = aai  # store module ref if needed later
            except Exception:
                self._client = None

    def available(self) -> bool:
        return bool(self._client)

    def parse_transaction(self, text: str) -> Optional[ParsedTransaction]:
        # OpenRouter path
        if self.provider == "openrouter":
            return self._parse_via_openrouter(text)

        # AssemblyAI path (optional LeMUR; currently no-op unless enabled)
        if self.provider == "assemblyai":
            if getattr(settings, "ASSEMBLYAI_USE_LEMUR", False) and self._client is not None:
                try:
                    # Placeholder for LeMUR-based extraction
                    return None
                except Exception:
                    return None
            return None

        # Only OpenAI supports responses.parse flow
        if self.provider != "openai" or not self._client:
            return None

        try:
            # Use OpenAI responses.parse for structured output
            schema = {
                "type": "object",
                "properties": {
                    "type": {"type": "string", "enum": ["expense", "income"]},
                    "amount": {"type": "integer"},
                    "currency": {"type": "string"},
                    "category": {"type": "string"},
                    "description": {"type": "string"},
                },
                "required": ["type", "amount"],
                "additionalProperties": False,
            }
            prompt = (
                "You are a finance parser for Persian text. Do NOT translate; keep Persian words in description/category when needed. "
                "Extract type (expense/income), numeric amount in TOMAN (integer), currency (TOMAN or IRR), category (english word if available or 'other'), "
                "and a short Persian description. Text: " + text
            )
            rsp = self._client.responses.parse(
                model="gpt-4.1-mini",
                input=prompt,
                temperature=0,
                response_format={"type": "json_schema", "json_schema": {"name": "tx", "schema": schema}},
            )
            data = rsp.output_parsed if hasattr(rsp, "output_parsed") else None
            if not data:
                return None
            tx_type = TxType(data.get("type", "expense"))
            amount = int(data.get("amount", 0))
            currency = (data.get("currency") or "TOMAN").upper()
            category = data.get("category") or "other"
            description = data.get("description") or None
            if amount <= 0:
                return None
            return ParsedTransaction(type=tx_type, amount=amount, currency=currency, category=category, description=description)
        except Exception:
            logging.error("Error in parse_transaction: %s", traceback.format_exc())
            return None

    def _parse_via_openrouter(self, text: str) -> Optional[ParsedTransaction]:
        if not self._http or not settings.PROVIDER_URL or not self.api_key:
            return None
        try:
            prompt = (
                "You are a finance parser for Persian text. Do NOT translate; keep description in Persian. Return ONLY one JSON object with keys: "
                "type (expense|income), amount (integer TOMAN), currency (TOMAN|IRR), category (english or 'other'), description (Persian). "
                "Text: " + text
            )
            body = {
                "model": settings.OPENROUTER_MODEL,
                "messages": [
                    {"role": "system", "content": "Return strict JSON only, no prose."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0,
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            rsp = self._http.post(settings.PROVIDER_URL, headers=headers, json=body)
            rsp.raise_for_status()
            data = rsp.json()
            content = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
            )
            if not content:
                return None
            # Extract JSON from content robustly
            m = re.search(r"\{[\s\S]*\}", content)
            if not m:
                return None
            obj = json.loads(m.group(0))
            tx_type = TxType(obj.get("type", "expense"))
            amount = int(obj.get("amount", 0))
            currency = (obj.get("currency") or "TOMAN").upper()
            category = obj.get("category") or "other"
            description = obj.get("description") or None
            if amount <= 0:
                return None
            return ParsedTransaction(type=tx_type, amount=amount, currency=currency, category=category, description=description)
        except Exception:
            return None

    def get_formatted_summary(self, text: str) -> Optional[str]:
        """Ask AI to format a compact response: `$amount #description, *to`.

        Returns the raw content string, and logs full AI output for debugging.
        """
        try:
            # OpenRouter branch
            if self.provider == "openrouter" and self._http and settings.PROVIDER_URL and self.api_key:
                prompt = (
                    "دستور: فقط همین قالب را برگردان و هیچ متن دیگری اضافه نکن. "
                    "زبان: خروجی را دقیقا فارسی برگردان؛ ترجمه نکن. "
                    "قالب: `$<amount> #<short_description>, *to` — amount به تومان (عدد صحیح)، توضیح کوتاه فارسی.\n"
                    "متن: " + text
                )
                body = {
                    "model": settings.OPENROUTER_MODEL,
                    "messages": [
                        {"role": "system", "content": "Return EXACTLY one line in the required format."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0,
                }
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                }
                rsp = self._http.post(settings.PROVIDER_URL, headers=headers, json=body)
                rsp.raise_for_status()
                data = rsp.json()
                content = (
                    data.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                )
                logging.info(f"AI raw response (openrouter): {content}")
                return content.strip() or None

            # OpenAI branch
            if self.provider == "openai" and self._client:
                try:
                    prompt = (
                        "Return EXACTLY: `$<amount> #<short_description>, *to` (Persian output, no translation; keep Farsi in description). Amount is TOMAN integer. Text: " + text
                    )
                    rsp = self._client.responses.create(
                        model="gpt-4.1-mini",
                        input=prompt,
                        temperature=0,
                    )
                    content = getattr(rsp, "output_text", None)
                    logging.info(f"AI raw response (openai): {content}")
                    return (content or "").strip() or None
                except Exception as e:
                    logging.warning(f"AI formatted summary failed (openai): {e}")
                    return None
        except Exception as e:
            logging.warning(f"AI formatted summary failed: {e}")
            return None
        return None
