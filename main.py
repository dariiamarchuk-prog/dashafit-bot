"""
main.py — точка входу. Запускає бота + вебхук-сервер + планувальник.
"""

import asyncio
import logging
import sys
from aiohttp import web

from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters
)

from config import BOT_TOKEN, WEBHOOK_HOST, WEBHOOK_PATH, WEBAPP_PORT
import database as db
from handlers import (
    cmd_start, cmd_admin, cmd_view_user,
    handle_callback, handle_photo, handle_text
)
from webhook_server import build_web_app
from scheduler import start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


async def main():
    db.init_db()
    logger.info("DB initialized")

    # ── Telegram Application ───────────────────────────
    bot_app = Application.builder().token(BOT_TOKEN).build()

    bot_app.add_handler(CommandHandler("start",  cmd_start))
    bot_app.add_handler(CommandHandler("admin",  cmd_admin))
    bot_app.add_handler(CommandHandler("view",   cmd_view_user))
    bot_app.add_handler(CallbackQueryHandler(handle_callback))
    bot_app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    bot_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    await bot_app.initialize()

    # ── Встановлюємо webhook ───────────────────────────
    if WEBHOOK_HOST:
        webhook_url = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"
        await bot_app.bot.set_webhook(
            url=webhook_url,
            allowed_updates=["message", "callback_query"]
        )
        logger.info(f"Webhook set: {webhook_url}")
    else:
        logger.warning("WEBHOOK_HOST not set — running in polling mode for local dev")
        await bot_app.updater.start_polling()

    # ── Планувальник ───────────────────────────────────
    scheduler = start_scheduler(bot_app)

    # ── Веб-сервер ─────────────────────────────────────
    await bot_app.start()
    web_app = build_web_app(bot_app)
    runner  = web.AppRunner(web_app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", WEBAPP_PORT)
    await site.start()
    logger.info(f"Server started on port {WEBAPP_PORT}")

    # Тримаємо живим
    try:
        await asyncio.Event().wait()
    finally:
        scheduler.shutdown()
        await bot_app.stop()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
