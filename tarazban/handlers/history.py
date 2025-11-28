from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from tarazban.db.base import SessionLocal
from tarazban.db.models import Transaction, User

router = Router()


@router.message(Command("history"))
async def history(message: Message):
    parts = (message.text or "").split()
    try:
        n = int(parts[1]) if len(parts) > 1 else 10
    except Exception:
        n = 10

    tg_id = message.from_user.id if message.from_user else None
    if tg_id is None:
        await message.answer("کاربر ناشناس")
        return

    with SessionLocal() as db:
        user = db.query(User).filter(User.telegram_id == tg_id).one_or_none()
        if not user:
            await message.answer("هنوز رکوردی ندارید.")
            return
        rows = (
            db.query(Transaction)
            .filter(Transaction.user_id == user.id)
            .order_by(Transaction.occurred_at.desc(), Transaction.id.desc())
            .limit(n)
            .all()
        )

    if not rows:
        await message.answer("رکوردی یافت نشد.")
        return

    lines = []
    for r in rows:
        sign = "+" if r.type.value == "income" else "-"
        lines.append(f"{sign}{r.amount:,} {r.currency} | {r.category} | {r.description or ''}")

    await message.answer("\n".join(lines))
