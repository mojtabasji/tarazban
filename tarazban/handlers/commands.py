from __future__ import annotations

from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from tarazban.db.base import SessionLocal
from tarazban.db.models import User

router = Router()


@router.message(CommandStart())
async def start(message: Message):
    with SessionLocal() as db:
        tg_id = message.from_user.id if message.from_user else None
        if tg_id is not None:
            user = db.query(User).filter(User.telegram_id == tg_id).one_or_none()
            if not user:
                user = User(
                    telegram_id=tg_id,
                    username=message.from_user.username if message.from_user else None,
                    first_name=message.from_user.first_name if message.from_user else None,
                    last_name=message.from_user.last_name if message.from_user else None,
                )
                db.add(user)
                db.commit()
    await message.answer(
        "سلام! من ترازبان هستم.\n"
        "- برای ثبت هزینه/درآمد، فقط متن پیام بده: مثلا '120000 تومان ناهار'\n"
        "- تاریخچه: /history 10\n"
        "- خلاصه: /summary this_month\n"
        "- راهنما: /help"
    )


@router.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(
        "راهنما:\n"
        "- هزینه/درآمد: مثلا '۵۰ هزار تومان قهوه' یا '+ 200000 حقوق'\n"
        "- تاریخچه: /history N (پیشفرض 10)\n"
        "- خلاصه: /summary this_month|last_month|last_7d|this_week"
    )
