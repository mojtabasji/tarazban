import asyncio
import logging
from zoneinfo import ZoneInfo
from datetime import datetime

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from tarazban.config import settings
from tarazban.db.base import init_db
from tarazban.logging_setup import setup_logging
from tarazban.handlers.commands import router as commands_router
from tarazban.handlers.transactions import router as transactions_router
from tarazban.handlers.history import router as history_router
from tarazban.handlers.summary import router as summary_router


def setup_timezone():
    try:
        ZoneInfo(settings.TZ)
    except Exception:
        pass


async def main() -> None:
    setup_logging()
    logging.info("Starting TarazBan bot")
    setup_timezone()
    init_db()

    bot = Bot(token=settings.TELEGRAM_BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    dp.include_router(commands_router)
    dp.include_router(transactions_router)
    dp.include_router(history_router)
    dp.include_router(summary_router)

    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
