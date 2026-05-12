from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

# ── Головне меню (активний користувач) ─────────────────

def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏋️ Тренування",   callback_data="menu_workouts")],
        [InlineKeyboardButton("🥗 Харчування",    callback_data="menu_nutrition")],
        [InlineKeyboardButton("📊 Мій прогрес",   callback_data="menu_progress")],
        [InlineKeyboardButton("💬 Ком'юніті",     callback_data="menu_chat")],
        [InlineKeyboardButton("📚 Корисне",       callback_data="menu_guides")],
        [InlineKeyboardButton("⚙️ Мій кабінет",  callback_data="menu_cabinet")],
    ])


# ── Тренування ──────────────────────────────────────────

def workouts_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🟢 Для початківців",  callback_data="wk_beginners")],
        [InlineKeyboardButton("🔥 Спалення жиру",    callback_data="wk_fatburn")],
        [InlineKeyboardButton("🍑 Сідниці та ноги",  callback_data="wk_glutes")],
        [InlineKeyboardButton("💪 Прес та живіт",    callback_data="wk_abs")],
        [InlineKeyboardButton("🧘 Спина та постава", callback_data="wk_back")],
        [InlineKeyboardButton("◀️ Назад",            callback_data="back_main")],
    ])


# ── Харчування ──────────────────────────────────────────

def nutrition_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🥗 До 1200 ккал",     callback_data="nt_1200")],
        [InlineKeyboardButton("🥗 1200–1500 ккал",   callback_data="nt_1500")],
        [InlineKeyboardButton("🥗 1500–1800 ккал",   callback_data="nt_1800")],
        [InlineKeyboardButton("🍳 Рецепти тижня",    callback_data="nt_recipes")],
        [InlineKeyboardButton("📖 Гайд по харчуванню", callback_data="nt_guide")],
        [InlineKeyboardButton("◀️ Назад",            callback_data="back_main")],
    ])


# ── Прогрес ─────────────────────────────────────────────

def progress_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📸 Завантажити фото", callback_data="pr_photo")],
        [InlineKeyboardButton("📏 Внести заміри",    callback_data="pr_measurements")],
        [InlineKeyboardButton("📈 Моя динаміка",     callback_data="pr_history")],
        [InlineKeyboardButton("◀️ Назад",            callback_data="back_main")],
    ])


# ── Корисне ─────────────────────────────────────────────

def guides_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Чек-лист першого дня",    callback_data="gd_start")],
        [InlineKeyboardButton("😴 Гайд по відновленню",     callback_data="gd_recovery")],
        [InlineKeyboardButton("🔥 Як не кинути",            callback_data="gd_motivation")],
        [InlineKeyboardButton("❓ FAQ",                     callback_data="gd_faq")],
        [InlineKeyboardButton("◀️ Назад",                   callback_data="back_main")],
    ])


# ── Кабінет ─────────────────────────────────────────────

def cabinet_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 Стан підписки",       callback_data="cab_status")],
        [InlineKeyboardButton("🔄 Поновити підписку",   callback_data="cab_renew")],
        [InlineKeyboardButton("❌ Скасувати підписку",  callback_data="cab_cancel")],
        [InlineKeyboardButton("◀️ Назад",               callback_data="back_main")],
    ])


# ── Підтвердження скасування ────────────────────────────

def cancel_confirm():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Так, скасувати",  callback_data="cab_cancel_confirm")],
        [InlineKeyboardButton("◀️ Ні, залишитись", callback_data="back_main")],
    ])


# ── Оплата ──────────────────────────────────────────────

def pay_button(url: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 Оплатити 1 199 грн/міс", url=url)],
    ])


def back_to_main():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Головне меню", callback_data="back_main")],
    ])


# ── Адмін ───────────────────────────────────────────────

def admin_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👥 Всі учасниці",       callback_data="adm_users")],
        [InlineKeyboardButton("📊 Активні підписки",   callback_data="adm_active")],
        [InlineKeyboardButton("📢 Розсилка",           callback_data="adm_broadcast")],
        [InlineKeyboardButton("📝 Управління контентом", callback_data="adm_content")],
    ])


def admin_content_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Додати тренування",   callback_data="adm_add_workout")],
        [InlineKeyboardButton("➕ Додати харчування",   callback_data="adm_add_nutrition")],
        [InlineKeyboardButton("➕ Додати гайд",         callback_data="adm_add_guide")],
        [InlineKeyboardButton("◀️ Назад",               callback_data="adm_back")],
    ])
