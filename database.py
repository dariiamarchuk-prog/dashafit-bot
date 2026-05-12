import sqlite3
import contextlib
from datetime import datetime, timedelta
from config import SUBSCRIPTION_DAYS

DB_PATH = "dashafit.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id     INTEGER PRIMARY KEY,
                username    TEXT,
                full_name   TEXT,
                phone       TEXT,
                joined_at   TEXT DEFAULT (datetime('now')),
                is_active   INTEGER DEFAULT 0,
                sub_start   TEXT,
                sub_end     TEXT,
                wfp_token   TEXT
            );

            CREATE TABLE IF NOT EXISTS payments (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id         INTEGER,
                order_ref       TEXT UNIQUE,
                amount          TEXT,
                status          TEXT,
                created_at      TEXT DEFAULT (datetime('now')),
                completed_at    TEXT
            );

            CREATE TABLE IF NOT EXISTS progress (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER,
                created_at  TEXT DEFAULT (datetime('now')),
                weight      REAL,
                chest       REAL,
                waist       REAL,
                hips        REAL,
                note        TEXT
            );

            CREATE TABLE IF NOT EXISTS progress_photos (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER,
                created_at  TEXT DEFAULT (datetime('now')),
                file_id     TEXT,
                caption     TEXT
            );

            CREATE TABLE IF NOT EXISTS content (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                category    TEXT,
                subcategory TEXT,
                title       TEXT,
                body        TEXT,
                url         TEXT,
                sort_order  INTEGER DEFAULT 0
            );
        """)
        _seed_content(conn)


def _seed_content(conn):
    """Заповнює початковий контент якщо таблиця порожня."""
    existing = conn.execute("SELECT COUNT(*) FROM content").fetchone()[0]
    if existing > 0:
        return

    workouts = [
        # (category, subcategory, title, body, url, sort)
        ("workouts", "beginners", "🟢 Тренування 1 — Старт без болю",
         "Ідеальне перше тренування. Без стрибків, м'який темп. Підходить після пологів та після паузи.",
         "https://youtu.be/ЗАМІНИТИ_1", 1),
        ("workouts", "beginners", "🟢 Тренування 2 — Прокидаємо тіло",
         "Розминка + базові вправи стоячи. 20 хвилин.",
         "https://youtu.be/ЗАМІНИТИ_2", 2),
        ("workouts", "fatburn", "🔥 Спалення 1 — Кардіо вдома",
         "Інтервальне тренування 25 хвилин. Без обладнання.",
         "https://youtu.be/ЗАМІНИТИ_3", 1),
        ("workouts", "fatburn", "🔥 Спалення 2 — Табата для схуднення",
         "4 раунди × 4 хвилини. Максимальний ефект за мінімум часу.",
         "https://youtu.be/ЗАМІНИТИ_4", 2),
        ("workouts", "glutes", "🍑 Сідниці 1 — Базові вправи",
         "Присідання, мости, відведення. 30 хвилин.",
         "https://youtu.be/ЗАМІНИТИ_5", 1),
        ("workouts", "glutes", "🍑 Сідниці 2 — Пульсації та ізометрія",
         "Глибока робота з м'язами без стрибків.",
         "https://youtu.be/ЗАМІНИТИ_6", 2),
        ("workouts", "abs", "💪 Прес 1 — Плоский живіт",
         "Тільки підлога і 20 хвилин. Без скручень — безпечно для спини.",
         "https://youtu.be/ЗАМІНИТИ_7", 1),
        ("workouts", "back", "🧘 Спина та постава",
         "Розтяжка + зміцнення. Ідеально після сидячого дня.",
         "https://youtu.be/ЗАМІНИТИ_8", 1),
    ]

    nutrition = [
        ("nutrition", "1200", "🥗 План на 1200 ккал",
         "Сніданок, обід, вечеря + 2 перекуси. Дефіцит для схуднення.",
         "", 1),
        ("nutrition", "1500", "🥗 План на 1500 ккал",
         "Збалансоване харчування для активних дівчат.",
         "", 2),
        ("nutrition", "1800", "🥗 План на 1800 ккал",
         "Підтримуюче харчування. Для тих хто багато тренується.",
         "", 3),
        ("nutrition", "recipes", "🍳 Рецепти тижня",
         "Смачно, швидко, корисно. Оновлюється щотижня.",
         "", 4),
        ("nutrition", "guide", "📖 Гайд по харчуванню",
         "Як рахувати КБЖУ, що їсти до/після тренування, як не зриватись.",
         "", 5),
    ]

    guides = [
        ("guides", "start", "✅ Чек-лист першого дня",
         "Що зробити у перший день програми щоб не злитись.",
         "", 1),
        ("guides", "recovery", "😴 Гайд по відновленню",
         "Сон, вода, розтяжка — чому це важливіше ніж ще одне тренування.",
         "", 2),
        ("guides", "motivation", "🔥 Як не кинути через тиждень",
         "Психологія звички. Прості техніки щоб залишатись у грі.",
         "", 3),
        ("guides", "faq", "❓ FAQ — відповіді на всі питання",
         "Найпоширеніші питання учасниць і чесні відповіді.",
         "", 4),
    ]

    for row in workouts + nutrition + guides:
        conn.execute(
            "INSERT INTO content (category, subcategory, title, body, url, sort_order) VALUES (?,?,?,?,?,?)",
            row
        )


# ── Users ──────────────────────────────────────────────

def upsert_user(user_id, username=None, full_name=None):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO users (user_id, username, full_name)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username  = excluded.username,
                full_name = excluded.full_name
        """, (user_id, username, full_name))


def get_user(user_id):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()


def activate_user(user_id, wfp_token=None):
    start = datetime.now()
    end   = start + timedelta(days=SUBSCRIPTION_DAYS)
    with get_conn() as conn:
        conn.execute("""
            UPDATE users SET is_active=1, sub_start=?, sub_end=?, wfp_token=?
            WHERE user_id=?
        """, (start.isoformat(), end.isoformat(), wfp_token, user_id))


def deactivate_user(user_id):
    with get_conn() as conn:
        conn.execute("UPDATE users SET is_active=0 WHERE user_id=?", (user_id,))


def get_all_active_users():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM users WHERE is_active=1").fetchall()


def get_all_users():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM users ORDER BY joined_at DESC").fetchall()


# ── Payments ───────────────────────────────────────────

def create_payment(user_id, order_ref, amount):
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO payments (user_id, order_ref, amount, status) VALUES (?,?,?,?)",
            (user_id, order_ref, amount, "pending")
        )


def update_payment(order_ref, status):
    with get_conn() as conn:
        conn.execute("""
            UPDATE payments SET status=?, completed_at=datetime('now')
            WHERE order_ref=?
        """, (status, order_ref))


def get_payment(order_ref):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM payments WHERE order_ref=?", (order_ref,)).fetchone()


# ── Progress ───────────────────────────────────────────

def save_measurements(user_id, weight, chest, waist, hips, note=""):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO progress (user_id, weight, chest, waist, hips, note)
            VALUES (?,?,?,?,?,?)
        """, (user_id, weight, chest, waist, hips, note))


def get_measurements(user_id):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM progress WHERE user_id=? ORDER BY created_at DESC LIMIT 10",
            (user_id,)
        ).fetchall()


def save_photo(user_id, file_id, caption=""):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO progress_photos (user_id, file_id, caption) VALUES (?,?,?)",
            (user_id, file_id, caption)
        )


def get_photos(user_id):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM progress_photos WHERE user_id=? ORDER BY created_at DESC",
            (user_id,)
        ).fetchall()


# ── Content ────────────────────────────────────────────

def get_content(category, subcategory=None):
    with get_conn() as conn:
        if subcategory:
            return conn.execute(
                "SELECT * FROM content WHERE category=? AND subcategory=? ORDER BY sort_order",
                (category, subcategory)
            ).fetchall()
        return conn.execute(
            "SELECT DISTINCT subcategory FROM content WHERE category=? ORDER BY sort_order",
            (category,)
        ).fetchall()


def add_content(category, subcategory, title, body, url="", sort_order=0):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO content (category, subcategory, title, body, url, sort_order) VALUES (?,?,?,?,?,?)",
            (category, subcategory, title, body, url, sort_order)
        )


def update_content(content_id, title=None, body=None, url=None):
    with get_conn() as conn:
        if title:
            conn.execute("UPDATE content SET title=? WHERE id=?", (title, content_id))
        if body:
            conn.execute("UPDATE content SET body=? WHERE id=?", (body, content_id))
        if url:
            conn.execute("UPDATE content SET url=? WHERE id=?", (url, content_id))


def delete_content(content_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM content WHERE id=?", (content_id,))
