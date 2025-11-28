from __future__ import annotations

from typing import Optional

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
        if self.provider == "openai" and OpenAI and self.api_key:
            self._client = OpenAI(api_key=self.api_key)

    def available(self) -> bool:
        return bool(self._client)

    def parse_transaction(self, text: str) -> Optional[ParsedTransaction]:
        if not self._client:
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
                "You are a finance parser for Persian text. Extract type (expense/income), "
                "numeric amount in TOMAN (integer), currency (TOMAN or IRR), category (english word), "
                "and a short description. Text: " + text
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
            return None
