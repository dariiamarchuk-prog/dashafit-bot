"""
webhook_server.py — HTTP-сервер для вебхуків Wayforpay і Telegram
"""

import json
import logging
from aiohttp import web
from telegram import Update
from telegram.ext import Application

import database as db
from wayforpay import verify_webhook_signature, build_response_signature
from handlers import add_to_group, _kick_from_group
from config import BOT_TOKEN, WEBHOOK_PATH, WEBAPP_PORT, ADMIN_IDS

logger = logging.getLogger(__name__)


async def wayforpay_webhook(request: web.Request) -> web.Response:
    """Приймає POST від Wayforpay після оплати / рекурентного списання."""
    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Bad JSON")

    logger.info(f"[WFP webhook] {data}")

    # Перевіряємо підпис
    if not verify_webhook_signature(data):
        logger.warning("[WFP webhook] Invalid signature!")
        return web.Response(status=403, text="Invalid signature")

    order_ref = data.get("orderReference", "")
    status    = data.get("transactionStatus", "")
    token     = data.get("token", "")   # токен картки для рекурентних

    payment = db.get_payment(order_ref)

    if status == "Approved":
        db.update_payment(order_ref, "approved")

        # Знаходимо user_id з order_ref (формат: dashafit_{user_id}_{ts})
        parts = order_ref.split("_")
        if len(parts) >= 2:
            try:
                user_id = int(parts[1])
            except ValueError:
                user_id = None

            if user_id:
                db.activate_user(user_id, wfp_token=token or None)

                # Надіслати доступ через бота
                app = request.app["bot_app"]
                await add_to_group(app.bot, user_id)

                # Повідомити адміна
                user = db.get_user(user_id)
                name = (user["full_name"] or user["username"] or str(user_id)) if user else str(user_id)
                for admin_id in ADMIN_IDS:
                    try:
                        await app.bot.send_message(
                            admin_id,
                            f"💰 Нова оплата!\n👤 {name}\n💳 1 199 грн\nOrder: {order_ref}"
                        )
                    except Exception:
                        pass

    elif status in ("Declined", "Expired", "Refunded"):
        db.update_payment(order_ref, status.lower())

        parts = order_ref.split("_")
        if len(parts) >= 2:
            try:
                user_id = int(parts[1])
            except ValueError:
                user_id = None

            if user_id:
                db.deactivate_user(user_id)
                app = request.app["bot_app"]

                # Повідомити учасницю
                try:
                    await app.bot.send_message(
                        user_id,
                        "⚠️ На жаль, оплату не вдалось провести.\n"
                        "Доступ до програми тимчасово закрито.\n\n"
                        "Натисни /start щоб поновити підписку."
                    )
                except Exception:
                    pass

                # Видалити з групи
                await _kick_from_group(app.bot, user_id)

    # Відповідь яку вимагає Wayforpay
    resp_body = build_response_signature(order_ref, "accept", "Ok")
    return web.json_response(resp_body)


async def telegram_webhook(request: web.Request) -> web.Response:
    """Приймає апдейти від Telegram."""
    app = request.app["bot_app"]
    try:
        data   = await request.json()
        update = Update.de_json(data, app.bot)
        await app.process_update(update)
    except Exception as e:
        logger.error(f"[TG webhook] {e}")
    return web.Response(text="ok")


def build_web_app(bot_app: Application) -> web.Application:
    web_app = web.Application()
    web_app["bot_app"] = bot_app

    web_app.router.add_post("/wayforpay-webhook", wayforpay_webhook)
    web_app.router.add_post(WEBHOOK_PATH, telegram_webhook)

    return web_app
