from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from tarazban.db.models import TxType

# Persian and Arabic-Indic digits mapping to Latin
_DIGIT_MAP = str.maketrans({
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})

_MULTIPLIERS = {
    "هزار": 1_000,
    "میلیون": 1_000_000,
    "میلیارد": 1_000_000_000,
}

_CURRENCY_WORDS = {"تومان", "تومن", "توما", "ریال", "rial", "toman", "tomaan", "irr"}

_INCOME_HINTS = {"درآمد", "حقوق", "salary", "ورودی", "+"}
_EXPENSE_HINTS = {"خرج", "هزینه", "پرداخت", "-"}

_DEFAULT_CURRENCY = "TOMAN"

_CATEGORY_HINTS = {
    "غذا": "food",
    "ناهار": "food",
    "صبحانه": "food",
    "شام": "food",
    "حمل": "transport",
    "تاکسی": "transport",
    "اسنپ": "transport",
    "سوخت": "transport",
    "کرایه": "rent",
    "اجاره": "rent",
    "قبض": "utilities",
    "برق": "utilities",
    "آب": "utilities",
    "گاز": "utilities",
    "اینترنت": "utilities",
    "تفریح": "entertainment",
    "کافه": "entertainment",
    "قهوه": "entertainment",
}


@dataclass
class ParsedTransaction:
    type: TxType
    amount: int
    currency: str
    category: str
    description: Optional[str]


def normalize_digits(text: str) -> str:
    return text.translate(_DIGIT_MAP)


def parse_amount(text: str) -> Optional[int]:
    # Normalize common joiners and zero-width characters
    t = re.sub(r"[\u200c\u200f]", "", text)
    # Extract first number possibly with separators (spaces, commas)
    m = re.search(r"(\d{1,3}(?:[ ,\.]?\d{3})*|\d+)", t)
    if not m:
        return None
    raw = m.group(1)
    raw = re.sub(r"[ ,\.\u200c]", "", raw)

    amount = int(raw)

    # Look around for multipliers like هزار/میلیون
    window = t[max(0, m.start()-12): m.end()+12]
    for k, mul in _MULTIPLIERS.items():
        if k in window:
            amount *= mul
            break
    return amount


def infer_type(text: str) -> TxType:
    if any(h in text for h in _INCOME_HINTS):
        return TxType.income
    if any(h in text for h in _EXPENSE_HINTS):
        return TxType.expense
    # Default to expense
    return TxType.expense


def detect_currency(text: str) -> str:
    lower = text.lower()
    if "ریال" in lower or "rial" in lower or "irr" in lower:
        return "IRR"
    if any(w in lower for w in ["تومان", "تومن", "toman", "tomaan"]):
        return "TOMAN"
    return _DEFAULT_CURRENCY


def guess_category(text: str) -> str:
    for k, v in _CATEGORY_HINTS.items():
        if k in text:
            return v
    return "other"


def parse_text_entry(text: str) -> Optional[ParsedTransaction]:
    t = normalize_digits(text)
    amount = parse_amount(t)
    if amount is None:
        return None

    tx_type = infer_type(t)
    currency = detect_currency(t)
    category = guess_category(t)

    # Description = input text stripped of amount/currency keywords, best-effort
    desc = re.sub(r"\s*(تومان|تومن|توما|ریال|rial|irr|toman|tomaan)\s*", " ", t, flags=re.IGNORECASE)
    return ParsedTransaction(type=tx_type, amount=amount, currency=currency, category=category, description=desc.strip())
