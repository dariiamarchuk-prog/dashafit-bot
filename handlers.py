"""
handlers.py — всі обробники команд і callback-кнопок
"""

from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

import database as db
import keyboards as kb
from config import PRIVATE_GROUP_LINK, PRIVATE_GROUP_ID, ADMIN_IDS
from wayforpay import create_payment_link


# ══════════════════════════════════════════════════════════
# УТИЛІТИ
# ══════════════════════════════════════════════════════════

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def require_active(func):
    """Декоратор: блокує доступ неактивним користувачам."""
    async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        uid  = update.effective_user.id
        user = db.get_user(uid)
        if not user or not user["is_active"]:
            await _send_paywall(update, ctx)
            return
        return await func(update, ctx)
    return wrapper


async def _send_paywall(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    db.upsert_user(
        uid,
        update.effective_user.username,
        update.effective_user.full_name
    )
    try:
        url, order_ref = create_payment_link(uid)
        db.create_payment(uid, order_ref, "1199")
    except Exception:
        url = "https://dasha-fit.lovable.app"

    text = (
        "👋 Привіт! Це бот програми *Місячна трансформація*.\n\n"
        "Щоб отримати доступ до тренувань, харчування та ком'юніті — "
        "оформи підписку за *1 199 грн/міс*.\n\n"
        "Перша оплата — і доступ відкривається миттєво 🔓"
    )
    if update.callback_query:
        await update.callback_query.message.reply_text(
            text, parse_mode=ParseMode.MARKDOWN, reply_markup=kb.pay_button(url)
        )
    else:
        await update.message.reply_text(
            text, parse_mode=ParseMode.MARKDOWN, reply_markup=kb.pay_button(url)
        )


# ══════════════════════════════════════════════════════════
# СТАРТ
# ══════════════════════════════════════════════════════════

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid  = update.effective_user.id
    name = update.effective_user.first_name or "красунечко"

    db.upsert_user(
        uid,
        update.effective_user.username,
        update.effective_user.full_name
    )

    # Адмін → своє меню
    if is_admin(uid):
        await update.message.reply_text(
            f"👩‍💼 Привіт, адміне!\nВибери дію:",
            reply_markup=kb.admin_menu()
        )
        return

    user = db.get_user(uid)
    if user and user["is_active"]:
        await update.message.reply_text(
            f"Привіт, {name}! 🌸 Рада бачити тебе знову.\n"
            "Вибери що тебе цікавить:",
            reply_markup=kb.main_menu()
        )
    else:
        await _send_paywall(update, ctx)


# ══════════════════════════════════════════════════════════
# ГОЛОВНЕ МЕНЮ (callback)
# ══════════════════════════════════════════════════════════

async def handle_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data  = query.data
    uid   = update.effective_user.id

    # ── Адмін callbacks ────────────────────────────────
    if data.startswith("adm_"):
        await _admin_callback(update, ctx, data)
        return

    # ── Перевірка активності для решти ────────────────
    user = db.get_user(uid)
    if not user or not user["is_active"]:
        await _send_paywall(update, ctx)
        return

    # ── Навігація ──────────────────────────────────────
    if data == "back_main":
        await query.edit_message_text(
            "Вибери розділ:", reply_markup=kb.main_menu()
        )

    elif data == "menu_workouts":
        await query.edit_message_text(
            "🏋️ *Тренування*\nВибери категорію:",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=kb.workouts_menu()
        )

    elif data == "menu_nutrition":
        await query.edit_message_text(
            "🥗 *Харчування*\nВибери план або рецепти:",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=kb.nutrition_menu()
        )

    elif data == "menu_progress":
        await query.edit_message_text(
            "📊 *Мій прогрес*\nТвої дані видно тільки тобі та тренеру:",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=kb.progress_menu()
        )

    elif data == "menu_chat":
        await query.edit_message_text(
            f"💬 *Наше ком'юніті*\n\nТут ми підтримуємо одна одну, "
            f"діляємось результатами і мотивацією 💪\n\n"
            f"👉 {PRIVATE_GROUP_LINK}",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=kb.back_to_main()
        )

    elif data == "menu_guides":
        await query.edit_message_text(
            "📚 *Корисні матеріали*:",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=kb.guides_menu()
        )

    elif data == "menu_cabinet":
        await _show_cabinet(update, ctx)

    # ── Тренування ─────────────────────────────────────
    elif data.startswith("wk_"):
        sub = data[3:]
        await _show_content_list(update, "workouts", sub)

    # ── Харчування ─────────────────────────────────────
    elif data.startswith("nt_"):
        sub = data[3:]
        await _show_content_list(update, "nutrition", sub)

    # ── Гайди ──────────────────────────────────────────
    elif data.startswith("gd_"):
        sub = data[3:]
        await _show_content_list(update, "guides", sub)

    # ── Прогрес ────────────────────────────────────────
    elif data == "pr_photo":
        ctx.user_data["awaiting"] = "photo"
        await query.edit_message_text(
            "📸 Надішли фото (можна кілька).\n"
            "Вони зберігаються конфіденційно — "
            "бачиш тільки ти і тренер.\n\n"
            "Надішли фото або /skip щоб повернутись.",
            reply_markup=kb.back_to_main()
        )

    elif data == "pr_measurements":
        ctx.user_data["awaiting"] = "measurements"
        await query.edit_message_text(
            "📏 *Внести заміри*\n\n"
            "Надішли у форматі:\n"
            "`вага груди талія стегна`\n\n"
            "Наприклад: `65.5 90 72 98`\n\n"
            "Одиниця — кг і см. Якщо якийсь показник не знаєш — пиши 0.",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=kb.back_to_main()
        )

    elif data == "pr_history":
        await _show_progress_history(update, ctx)

    # ── Кабінет ────────────────────────────────────────
    elif data == "cab_status":
        await _show_cabinet(update, ctx)

    elif data == "cab_renew":
        url, order_ref = create_payment_link(uid)
        db.create_payment(uid, order_ref, "1199")
        await query.edit_message_text(
            "💳 Поновити підписку — 1 199 грн/міс:",
            reply_markup=kb.pay_button(url)
        )

    elif data == "cab_cancel":
        await query.edit_message_text(
            "❌ Ти точно хочеш скасувати підписку?\n\n"
            "Після скасування доступ до тренувань та чату буде закрито.",
            reply_markup=kb.cancel_confirm()
        )

    elif data == "cab_cancel_confirm":
        db.deactivate_user(uid)
        await _kick_from_group(ctx, uid)
        await query.edit_message_text(
            "Підписку скасовано. Шкода бачити тебе йдучою 😢\n\n"
            "Якщо захочеш повернутись — завжди чекаємо!\n"
            "Натисни /start щоб оформити підписку знову."
        )


# ══════════════════════════════════════════════════════════
# КОНТЕНТ
# ══════════════════════════════════════════════════════════

async def _show_content_list(update: Update, category: str, subcategory: str):
    query   = update.callback_query
    items   = db.get_content(category, subcategory)

    if not items:
        await query.edit_message_text(
            "Контент скоро з'явиться тут 🔜",
            reply_markup=kb.back_to_main()
        )
        return

    text = ""
    for item in items:
        text += f"*{item['title']}*\n{item['body']}"
        if item["url"]:
            text += f"\n▶️ [Дивитись]({item['url']})"
        text += "\n\n"

    await query.edit_message_text(
        text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb.back_to_main(),
        disable_web_page_preview=True
    )


# ══════════════════════════════════════════════════════════
# ПРОГРЕС
# ══════════════════════════════════════════════════════════

async def handle_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user = db.get_user(uid)
    if not user or not user["is_active"]:
        return

    if ctx.user_data.get("awaiting") != "photo":
        return

    file_id = update.message.photo[-1].file_id
    caption = update.message.caption or ""
    db.save_photo(uid, file_id, caption)

    await update.message.reply_text(
        "📸 Фото збережено! Тільки ти і тренер можете його бачити ✅",
        reply_markup=kb.back_to_main()
    )
    ctx.user_data.pop("awaiting", None)


async def handle_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid  = update.effective_user.id
    text = update.message.text.strip()

    user = db.get_user(uid)
    if not user or not user["is_active"]:
        return

    awaiting = ctx.user_data.get("awaiting")

    if awaiting == "measurements":
        parts = text.split()
        if len(parts) != 4:
            await update.message.reply_text(
                "⚠️ Потрібно 4 числа через пробіл: `вага груди талія стегна`\n"
                "Наприклад: `65.5 90 72 98`",
                parse_mode=ParseMode.MARKDOWN
            )
            return
        try:
            w, c, wa, h = [float(p) for p in parts]
        except ValueError:
            await update.message.reply_text("⚠️ Введи лише числа, будь ласка.")
            return

        db.save_measurements(uid, w, c, wa, h)
        ctx.user_data.pop("awaiting", None)
        await update.message.reply_text(
            f"✅ Заміри збережено!\n"
            f"⚖️ Вага: {w} кг\n"
            f"📐 Груди: {c} | Талія: {wa} | Стегна: {h} см",
            reply_markup=kb.back_to_main()
        )

    elif awaiting == "broadcast_text" and is_admin(uid):
        ctx.user_data["broadcast_msg"] = text
        ctx.user_data.pop("awaiting", None)
        users = db.get_all_active_users()
        sent = 0
        for u in users:
            try:
                await ctx.bot.send_message(u["user_id"], text)
                sent += 1
            except Exception:
                pass
        await update.message.reply_text(
            f"✅ Розсилку надіслано {sent} учасницям.",
            reply_markup=kb.admin_menu()
        )

    elif awaiting and awaiting.startswith("adm_add_") and is_admin(uid):
        await _process_admin_add_content(update, ctx, awaiting, text)


async def _show_progress_history(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid   = update.effective_user.id

    rows = db.get_measurements(uid)
    if not rows:
        await query.edit_message_text(
            "📈 Замірів поки немає. Почни відстежувати прогрес — це мотивує!",
            reply_markup=kb.progress_menu()
        )
        return

    text = "📈 *Твій прогрес*\n\n"
    for r in rows:
        date = r["created_at"][:10]
        text += (
            f"📅 {date}: ⚖️{r['weight']}кг | "
            f"Г:{r['chest']} Т:{r['waist']} С:{r['hips']} см\n"
        )

    await query.edit_message_text(
        text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb.progress_menu()
    )


# ══════════════════════════════════════════════════════════
# КАБІНЕТ
# ══════════════════════════════════════════════════════════

async def _show_cabinet(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid   = update.effective_user.id
    user  = db.get_user(uid)

    sub_end = user["sub_end"][:10] if user["sub_end"] else "—"
    status  = "✅ Активна" if user["is_active"] else "❌ Неактивна"

    text = (
        f"⚙️ *Мій кабінет*\n\n"
        f"Статус підписки: {status}\n"
        f"Діє до: {sub_end}\n"
        f"Вартість: 1 199 грн/міс\n\n"
        f"Наступне списання відбудеться автоматично."
    )
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb.cabinet_menu()
    )


# ══════════════════════════════════════════════════════════
# ГРУПА — додавання / видалення
# ══════════════════════════════════════════════════════════

async def add_to_group(ctx: ContextTypes.DEFAULT_TYPE, user_id: int):
    """Надсилає посилання на закриту групу."""
    try:
        await ctx.bot.send_message(
            user_id,
            f"🎉 Вітаємо в програмі!\n\n"
            f"💬 Приєднуйся до нашого ком'юніті:\n{PRIVATE_GROUP_LINK}\n\n"
            f"А тут — твій особистий кабінет з тренуваннями та харчуванням 👇",
            reply_markup=kb.main_menu()
        )
    except Exception as e:
        print(f"[add_to_group] error: {e}")


async def _kick_from_group(ctx: ContextTypes.DEFAULT_TYPE, user_id: int):
    """Видаляє з групи при скасуванні підписки."""
    if not PRIVATE_GROUP_ID:
        return
    try:
        await ctx.bot.ban_chat_member(PRIVATE_GROUP_ID, user_id)
        await ctx.bot.unban_chat_member(PRIVATE_GROUP_ID, user_id)
    except Exception as e:
        print(f"[kick_from_group] error: {e}")


# ══════════════════════════════════════════════════════════
# АДМІН
# ══════════════════════════════════════════════════════════

async def cmd_admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    await update.message.reply_text("👩‍💼 Адмін-панель:", reply_markup=kb.admin_menu())


async def _admin_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE, data: str):
    query = update.callback_query
    uid   = update.effective_user.id

    if not is_admin(uid):
        await query.answer("Немає доступу", show_alert=True)
        return

    if data == "adm_users":
        users = db.get_all_users()
        text  = f"👥 Всього користувачів: {len(users)}\n\n"
        for u in users[:20]:   # перші 20
            status = "✅" if u["is_active"] else "❌"
            name   = u["full_name"] or u["username"] or str(u["user_id"])
            end    = u["sub_end"][:10] if u["sub_end"] else "—"
            text  += f"{status} {name} | до {end}\n"
        await query.edit_message_text(text, reply_markup=kb.admin_menu())

    elif data == "adm_active":
        users  = db.get_all_active_users()
        text   = f"✅ Активних підписок: {len(users)}\n"
        text  += f"💰 Місячний дохід: {len(users) * 1199:,} грн"
        await query.edit_message_text(text, reply_markup=kb.admin_menu())

    elif data == "adm_broadcast":
        ctx.user_data["awaiting"] = "broadcast_text"
        await query.edit_message_text(
            "📢 Напиши текст розсилки. "
            "Він буде надісланий усім активним учасницям:"
        )

    elif data == "adm_content":
        await query.edit_message_text(
            "📝 Управління контентом:",
            reply_markup=kb.admin_content_menu()
        )

    elif data in ("adm_add_workout", "adm_add_nutrition", "adm_add_guide"):
        ctx.user_data["awaiting"] = data
        cat = {"adm_add_workout": "тренування",
               "adm_add_nutrition": "харчування",
               "adm_add_guide": "гайд"}[data]
        await query.edit_message_text(
            f"➕ Додати {cat}.\n\n"
            "Надішли у форматі:\n"
            "`підкатегорія | Заголовок | Опис | https://youtube-url`\n\n"
            "Наприклад:\n"
            "`glutes | Сідниці 3 — Резистанс | Робота з гумкою 30хв | https://youtu.be/xxx`"
        )

    elif data == "adm_back":
        await query.edit_message_text("👩‍💼 Адмін-панель:", reply_markup=kb.admin_menu())


async def _process_admin_add_content(update: Update, ctx: ContextTypes.DEFAULT_TYPE,
                                     awaiting: str, text: str):
    cat_map = {
        "adm_add_workout":   "workouts",
        "adm_add_nutrition": "nutrition",
        "adm_add_guide":     "guides",
    }
    category = cat_map.get(awaiting)
    parts = [p.strip() for p in text.split("|")]
    if len(parts) < 3:
        await update.message.reply_text(
            "⚠️ Формат: `підкатегорія | Заголовок | Опис | url`",
            parse_mode=ParseMode.MARKDOWN
        )
        return

    sub   = parts[0]
    title = parts[1]
    body  = parts[2]
    url   = parts[3] if len(parts) > 3 else ""

    db.add_content(category, sub, title, body, url)
    ctx.user_data.pop("awaiting", None)
    await update.message.reply_text(
        f"✅ Додано!\n*{title}* → {category}/{sub}",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb.admin_menu()
    )


# ══════════════════════════════════════════════════════════
# ПЕРЕГЛЯД ПРОГРЕСУ УЧАСНИЦІ (адмін)
# ══════════════════════════════════════════════════════════

async def cmd_view_user(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Адмін вводить /view 123456789 і бачить прогрес учасниці."""
    if not is_admin(update.effective_user.id):
        return
    if not ctx.args:
        await update.message.reply_text("Використання: /view <user_id>")
        return

    target_id = int(ctx.args[0])
    user      = db.get_user(target_id)
    if not user:
        await update.message.reply_text("Учасницю не знайдено.")
        return

    rows = db.get_measurements(target_id)
    text = (
        f"👤 {user['full_name'] or user['username']} (ID: {target_id})\n"
        f"Статус: {'✅ Активна' if user['is_active'] else '❌ Неактивна'}\n"
        f"Підписка до: {user['sub_end'][:10] if user['sub_end'] else '—'}\n\n"
        f"📏 Заміри:\n"
    )
    if rows:
        for r in rows:
            text += (
                f"📅 {r['created_at'][:10]}: "
                f"⚖️{r['weight']}кг Г:{r['chest']} Т:{r['waist']} С:{r['hips']}\n"
            )
    else:
        text += "Замірів немає\n"

    await update.message.reply_text(text)

    # Надіслати фото
    photos = db.get_photos(target_id)
    if photos:
        await update.message.reply_text(f"📸 Фото ({len(photos)} шт):")
        for ph in photos[:10]:
            await update.message.reply_photo(
                ph["file_id"],
                caption=f"{ph['created_at'][:10]} {ph['caption']}"
            )
