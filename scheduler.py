"""
scheduler.py — щоденна перевірка підписок та рекурентні списання
"""

import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram.ext import Application

import database as db
from wayforpay import charge_recurring
from handlers import _kick_from_group

logger = logging.getLogger(__name__)


async def check_subscriptions(bot_app: Application):
    """
    Запускається щодня о 10:00.
    Перевіряє у кого сьогодні закінчується підписка → списує кошти.
    Якщо списання невдале → деактивує + повідомляє.
    """
    today = datetime.now().date()
    users = db.get_all_active_users()

    for user in users:
        if not user["sub_end"]:
            continue

        sub_end = datetime.fromisoformat(user["sub_end"]).date()

        # За 3 дні до кінця — попередження
        if (sub_end - today).days == 3:
            try:
                await bot_app.bot.send_message(
                    user["user_id"],
                    "⏰ Нагадування: твоя підписка діє ще 3 дні.\n"
                    "Наступне списання — автоматично з твоєї картки. "
                    "Переконайся що є кошти 💳"
                )
            except Exception:
                pass

        # День списання = дата закінчення
        if sub_end <= today:
            token = user["wfp_token"]

            if token:
                # Спробуємо рекурентне списання
                result = charge_recurring(user["user_id"], token)
                status = result.get("transactionStatus", "")

                if status == "Approved":
                    db.activate_user(user["user_id"], token)
                    logger.info(f"[scheduler] Recurring OK for {user['user_id']}")
                    try:
                        await bot_app.bot.send_message(
                            user["user_id"],
                            "✅ Підписку поновлено! 1 199 грн списано з картки.\n"
                            "Продовжуємо тренуватись 💪"
                        )
                    except Exception:
                        pass
                else:
                    # Списання не вдалось
                    await _handle_payment_failure(bot_app, user)
            else:
                # Немає токена — надіслати посилання на оплату
                await _handle_payment_failure(bot_app, user)


async def _handle_payment_failure(bot_app: Application, user):
    from wayforpay import create_payment_link
    import keyboards as kb

    uid = user["user_id"]
    db.deactivate_user(uid)
    await _kick_from_group(bot_app.bot, uid)

    try:
        url, order_ref = create_payment_link(uid)
        db.create_payment(uid, order_ref, "1199")
        await bot_app.bot.send_message(
            uid,
            "😔 Не вдалось автоматично поновити підписку.\n"
            "Доступ до програми тимчасово закрито.\n\n"
            "Натисни кнопку нижче щоб поновити вручну 👇",
            reply_markup=kb.pay_button(url)
        )
    except Exception as e:
        logger.error(f"[scheduler] _handle_payment_failure error: {e}")


def start_scheduler(bot_app: Application) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="Europe/Kyiv")
    scheduler.add_job(
        check_subscriptions,
        "cron",
        hour=10,
        minute=0,
        args=[bot_app]
    )
    scheduler.start()
    logger.info("[scheduler] Started")
    return scheduler
