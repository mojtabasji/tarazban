from __future__ import annotations

from aiogram import Router, F
from aiogram.types import Message

from tarazban.db.base import SessionLocal
from tarazban.db.models import Transaction, User
from tarazban.services.ai_client import AIClient
from tarazban.services.parser import parse_text_entry
from tarazban.services.stt import SpeechToText

router = Router()

_ai = AIClient()
_stt = SpeechToText()


@router.message(F.voice)
async def handle_voice(message: Message):
    if not _stt.available():
        await message.answer(_stt.unavailable_message())
        return
    file = await message.bot.get_file(message.voice.file_id)
    content = await message.bot.download_file(file.file_path)
    data = content.read()
    text = _stt.transcribe_bytes(data, filename="voice.ogg")
    if not text:
        await message.answer(_stt.error_message())
        return
    await handle_text_impl(message, text)


@router.message(F.text & ~F.text.startswith("/"))
async def handle_text(message: Message):
    await handle_text_impl(message, message.text or "")


async def handle_text_impl(message: Message, text: str):
    # Ask AI to produce compact response for debug/logging
    formatted = _ai.get_formatted_summary(text)
    if formatted:
        await message.answer(formatted)

    parsed = None
    if _ai.available():
        parsed = _ai.parse_transaction(text)
    if not parsed:
        parsed = parse_text_entry(text)
    if not parsed:
        await message.answer("قادر به تشخیص مبلغ/نوع تراکنش نبودم. لطفا فرمت را اصلاح کنید.")
        return

    with SessionLocal() as db:
        tg_id = message.from_user.id if message.from_user else None
        if tg_id is None:
            await message.answer("شناسه کاربر یافت نشد.")
            return
        user = db.query(User).filter(User.telegram_id == tg_id).one_or_none()
        if not user:
            user = User(
                telegram_id=tg_id,
                username=message.from_user.username if message.from_user else None,
                first_name=message.from_user.first_name if message.from_user else None,
                last_name=message.from_user.last_name if message.from_user else None,
            )
            db.add(user)
            db.flush()

        tx = Transaction(
            user_id=user.id,
            type=parsed.type,
            amount=parsed.amount,
            currency=parsed.currency,
            category=parsed.category,
            description=parsed.description,
        )
        db.add(tx)
        db.commit()

    sign = "+" if parsed.type.value == "income" else "-"
    await message.answer(f"ثبت شد: {sign}{parsed.amount:,} {parsed.currency} ({parsed.category})")
