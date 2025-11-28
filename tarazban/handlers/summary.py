from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from tarazban.config import settings
from tarazban.db.base import SessionLocal
from tarazban.db.models import Transaction, User, TxType

router = Router()


def _period_dates(keyword: str):
    tz = ZoneInfo(settings.TZ)
    now = datetime.now(tz)
    keyword = (keyword or "").lower()
    if keyword in {"this_month", "this-month", "month"}:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end = now
    elif keyword in {"last_month", "last-month"}:
        first_this = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_end = first_this - timedelta(seconds=1)
        start = last_month_end.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end = last_month_end
    elif keyword in {"last_7d", "7d"}:
        start = (now - timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
    elif keyword in {"this_week", "week"}:
        # Assuming week starts on Saturday for Iran locale; adjust as needed
        wd = (now.weekday() + 2) % 7  # shift so Saturday=0
        start = (now - timedelta(days=wd)).replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
    else:
        start = (now - timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
    return start, end


@router.message(Command("summary"))
async def summary(message: Message):
    parts = (message.text or "").split()
    period = parts[1] if len(parts) > 1 else "this_month"
    start, end = _period_dates(period)

    tg_id = message.from_user.id if message.from_user else None
    if tg_id is None:
        await message.answer("کاربر ناشناس")
        return

    with SessionLocal() as db:
        user = db.query(User).filter(User.telegram_id == tg_id).one_or_none()
        if not user:
            await message.answer("هنوز رکوردی ندارید.")
            return
        q = (
            db.query(Transaction)
            .filter(Transaction.user_id == user.id)
            .filter(Transaction.occurred_at >= start)
            .filter(Transaction.occurred_at <= end)
        )
        rows = q.all()

    total_exp = sum(r.amount for r in rows if r.type == TxType.expense)
    total_inc = sum(r.amount for r in rows if r.type == TxType.income)
    balance = total_inc - total_exp

    msg = (
        f"خلاصه دوره {period}:\n"
        f"- هزینه: {total_exp:,} TOMAN\n"
        f"- درآمد: {total_inc:,} TOMAN\n"
        f"- تراز: {balance:,} TOMAN\n"
        f"- تراکنش‌ها: {len(rows)}"
    )
    await message.answer(msg)
