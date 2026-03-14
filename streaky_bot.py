"""
Streaky — Telegram-бот для отслеживания привычек и streak-цепочек.
aiogram v3 · SQLite · dotenv · одиночный файл
"""

import asyncio
import logging
import sqlite3
import os
import aiohttp
import calendar
from datetime import datetime, date, timedelta
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
    BotCommand, BotCommandScopeDefault, BotCommandScopeChat,
)

load_dotenv()

# ─────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────
BOT_TOKEN        = os.getenv("BOT_TOKEN", "")
ADMIN_ID         = int(os.getenv("ADMIN_ID", "0"))
CRYPTOBOT_TOKEN  = os.getenv("CRYPTOBOT_TOKEN", "")
BANK_CARD        = os.getenv("BANK_CARD", "79000000000")
BANK_NAME        = os.getenv("BANK_NAME", "Т-Банк")
BANK_RECEIVER    = os.getenv("BANK_RECEIVER", "Имя Ф.")
BOT_USERNAME     = os.getenv("BOT_USERNAME", "streaky_bot")
DB_PATH          = "streaky.db"

# Цены подписки (руб.)
PRICE_7D   = 99
PRICE_30D  = 249
PRICE_90D  = 599

# ─────────────────────────────────────────────
#  КАСТОМНЫЕ СИМВОЛЫ (без стандартных emoji)
# ─────────────────────────────────────────────
S_BULLET    = "◦"   # пункт / элемент списка
S_CHECK     = "✔"   # выполнено
S_CROSS     = "✕"   # не выполнено / удалить
S_STAR      = "✦"   # всего / акцент
S_STREAK    = "✯"   # серия (streak)
S_TODAY     = "☛"   # сегодня / указатель
S_CAT       = "⬡"   # категория
S_STATS     = "◈"   # статистика / профиль
S_SETTINGS  = "✹"   # настройки
S_BACK      = "←"   # назад
S_ADD       = "⇢"   # добавить
S_SUB       = "♱"   # подписка / поддержка
S_LOCK      = "☒"   # заблокировано
S_CROWN     = "✧"   # активная подписка
S_LINE      = "─"   # разделитель
S_CHANNEL   = "☽"   # канал
S_ARROW     = "⬈"   # стрелка вверх
S_FIRE      = "◉"   # горит (streak живой)
S_WARN      = "◌"   # предупреждение / ожидание
S_PERCENT   = "▸"   # процент/прогресс
S_DAY       = "◆"   # день

# ─────────────────────────────────────────────
#  МЕНЮ (текст кнопок главного меню)
# ─────────────────────────────────────────────
BTN_TODAY    = f"{S_TODAY} Сегодня"
BTN_STATS    = f"{S_STATS} Статистика"
BTN_ADD      = f"{S_ADD} Добавить привычку"
BTN_CATS     = f"{S_CAT} Категории"
BTN_SETTINGS = f"{S_SETTINGS} Настройки"

# Новое меню (по скриншотам)
BTN_PROFILE     = "👤 Мой профиль"
BTN_AUTOMATION  = "📝 Автоматизация"
BTN_REMINDERS   = "🔔 Напоминания"
BTN_REPORTS     = "🛠 Редактор отчета"
BTN_SUBS        = "⭐ Подписка"
BTN_TZ          = "🕒 Часовой пояс"
BTN_LANG        = "🌐 Сменить язык"

BTN_TASKS_MENU  = "🗒 Задачи"
BTN_TASKS_CAL   = "📅 Календарь задач"
BTN_TASKS_MY    = "✏️ Мои задачи"

LANG_OPTIONS = [
    ("ru", "🇷🇺 Русский"),
    ("en", "🇺🇸 English"),
    ("kk", "🇰🇿 Қазақша"),
    ("uk", "🇺🇦 Українська"),
    ("de", "🇩🇪 Deutsch"),
    ("es", "🇪🇸 Español"),
]

TZ_OPTIONS = [
    ("UTC+3", "🇷🇺 Москва (UTC+3)"),
    ("UTC+3", "🇷🇺 СПб (UTC+3)"),
    ("UTC+5", "🇷🇺 Екатеринбург (UTC+5)"),
    ("UTC+7", "🇷🇺 Новосибирск (UTC+7)"),
    ("UTC+8", "🇷🇺 Иркутск (UTC+8)"),
    ("UTC+10", "🇷🇺 Владивосток (UTC+10)"),
    ("UTC+3", "🇷🇺 Казань (UTC+3)"),
    ("UTC+6", "🇰🇿 Алматы (UTC+6)"),
    ("UTC+5", "🇺🇿 Ташкент (UTC+5)"),
    ("UTC+6", "🇰🇬 Бишкек (UTC+6)"),
    ("UTC+4", "🇦🇲 Ереван (UTC+4)"),
    ("UTC+4", "🇬🇪 Тбилиси (UTC+4)"),
    ("UTC+4", "🇦🇿 Баку (UTC+4)"),
    ("UTC+3", "🇧🇾 Минск (UTC+3)"),
    ("UTC+0", "🇬🇧 Лондон (UTC+0)"),
    ("UTC+0", "🇮🇪 Дублин (UTC+0)"),
    ("UTC+1", "🇩🇪 Берлин (UTC+1)"),
    ("UTC+1", "🇫🇷 Париж (UTC+1)"),
    ("UTC+1", "🇮🇹 Рим (UTC+1)"),
    ("UTC+1", "🇪🇸 Мадрид (UTC+1)"),
    ("UTC+1", "🇳🇱 Амстердам (UTC+1)"),
    ("UTC+1", "🇧🇪 Брюссель (UTC+1)"),
    ("UTC+1", "🇦🇹 Вена (UTC+1)"),
    ("UTC+1", "🇨🇭 Цюрих (UTC+1)"),
    ("UTC+1", "🇵🇱 Варшава (UTC+1)"),
    ("UTC+1", "🇨🇿 Прага (UTC+1)"),
    ("UTC+1", "🇸🇪 Стокгольм (UTC+1)"),
    ("UTC+1", "🇳🇴 Осло (UTC+1)"),
    ("UTC+1", "🇩🇰 Копенгаген (UTC+1)"),
    ("UTC+2", "🇫🇮 Хельсинки (UTC+2)"),
    ("UTC+2", "🇬🇷 Афины (UTC+2)"),
    ("UTC+2", "🇷🇴 Бухарест (UTC+2)"),
    ("UTC-5", "🇺🇸 Нью-Йорк (UTC-5)"),
    ("UTC-5", "🇺🇸 Вашингтон (UTC-5)"),
    ("UTC-6", "🇺🇸 Чикаго (UTC-6)"),
    ("UTC-6", "🇺🇸 Даллас (UTC-6)"),
]

# ─────────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
log = logging.getLogger(__name__)

# ─────────────────────────────────────────────
#  DATABASE
# ─────────────────────────────────────────────
def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id         INTEGER UNIQUE NOT NULL,
            username            TEXT,
            full_name           TEXT,
            subscription_status TEXT DEFAULT 'trial',
            trial_end           TEXT,
            subscription_end    TEXT,
            reminder_time       TEXT DEFAULT '09:00',
            reminders_enabled   INTEGER DEFAULT 1,
            reg_date            TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name    TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS habits (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            user_id     INTEGER NOT NULL,
            name        TEXT NOT NULL,
            goal        TEXT DEFAULT '',
            created_at  TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id)     REFERENCES users(id)       ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS habit_stats (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            habit_id    INTEGER NOT NULL,
            total_count INTEGER DEFAULT 0,
            streak      INTEGER DEFAULT 0,
            best_streak INTEGER DEFAULT 0,
            last_done   TEXT,
            UNIQUE(user_id, habit_id),
            FOREIGN KEY (user_id)  REFERENCES users(id)  ON DELETE CASCADE,
            FOREIGN KEY (habit_id) REFERENCES habits(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS daily_progress (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            habit_id   INTEGER NOT NULL,
            date       TEXT NOT NULL,
            completed  INTEGER DEFAULT 0,
            UNIQUE(user_id, habit_id, date),
            FOREIGN KEY (user_id)  REFERENCES users(id)  ON DELETE CASCADE,
            FOREIGN KEY (habit_id) REFERENCES habits(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS payments (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id      INTEGER NOT NULL,
            amount       REAL NOT NULL,
            plan_days    INTEGER NOT NULL,
            method       TEXT NOT NULL,
            status       TEXT DEFAULT 'pending',
            invoice_id   TEXT,
            receipt_file TEXT,
            created_at   TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)
    _ensure_user_columns(conn)
    conn.commit()
    conn.close()


def _ensure_user_columns(conn: sqlite3.Connection):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "language" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'ru'")
    if "timezone" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN timezone TEXT DEFAULT 'UTC+3'")
    if "last_reminder_date" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN last_reminder_date TEXT")


# ── DB helpers: users ─────────────────────────
def db_get_user(telegram_id: int):
    with get_db() as c:
        return c.execute("SELECT * FROM users WHERE telegram_id=?", (telegram_id,)).fetchone()


def db_create_user(telegram_id: int, username: str, full_name: str):
    now       = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    trial_end = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as c:
        c.execute(
            "INSERT OR IGNORE INTO users "
            "(telegram_id, username, full_name, subscription_status, trial_end, reg_date) "
            "VALUES (?,?,?,'trial',?,?)",
            (telegram_id, username, full_name, trial_end, now)
        )
        c.commit()
    return db_get_user(telegram_id)


def db_get_or_create_user(telegram_id: int, username: str, full_name: str):
    u = db_get_user(telegram_id)
    return u if u else db_create_user(telegram_id, username, full_name)


def db_user_db_id(telegram_id: int) -> int:
    u = db_get_user(telegram_id)
    return u['id'] if u else 0


def db_check_subscription(telegram_id: int) -> str:
    """Возвращает актуальный статус: trial | active | expired"""
    u = db_get_user(telegram_id)
    if not u:
        return "expired"
    status = u['subscription_status']
    now    = datetime.now()
    if status == "trial" and u['trial_end']:
        if now > datetime.strptime(u['trial_end'], "%Y-%m-%d %H:%M:%S"):
            _db_set_status(telegram_id, "expired")
            return "expired"
        return "trial"
    if status == "active" and u['subscription_end']:
        if now > datetime.strptime(u['subscription_end'], "%Y-%m-%d %H:%M:%S"):
            _db_set_status(telegram_id, "expired")
            return "expired"
        return "active"
    if status in ("expired", "trial") and not u['subscription_end']:
        if status == "trial" and u['trial_end']:
            if now > datetime.strptime(u['trial_end'], "%Y-%m-%d %H:%M:%S"):
                _db_set_status(telegram_id, "expired")
                return "expired"
        return status
    return "expired"


def _db_set_status(telegram_id: int, status: str):
    with get_db() as c:
        c.execute("UPDATE users SET subscription_status=? WHERE telegram_id=?", (status, telegram_id))
        c.commit()


def db_activate_subscription(telegram_id: int, days: int):
    now      = datetime.now()
    u        = db_get_user(telegram_id)
    base     = now
    if u and u['subscription_status'] == 'active' and u['subscription_end']:
        try:
            base = datetime.strptime(u['subscription_end'], "%Y-%m-%d %H:%M:%S")
            if base < now:
                base = now
        except Exception:
            base = now
    new_end = (base + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as c:
        c.execute(
            "UPDATE users SET subscription_status='active', subscription_end=? WHERE telegram_id=?",
            (new_end, telegram_id)
        )
        c.commit()


def db_subscription_label(telegram_id: int) -> str:
    status = db_check_subscription(telegram_id)
    u      = db_get_user(telegram_id)
    if status == "active":
        end = u['subscription_end'][:10] if u['subscription_end'] else "—"
        return f"{S_CROWN} активна до {end}"
    if status == "trial":
        end = u['trial_end'][:10] if u['trial_end'] else "—"
        return f"{S_WARN} пробный период до {end}"
    return f"{S_LOCK} подписка истекла"


# ── DB helpers: categories ────────────────────
def db_get_categories(user_db_id: int):
    with get_db() as c:
        return c.execute(
            "SELECT * FROM categories WHERE user_id=? ORDER BY id", (user_db_id,)
        ).fetchall()


def db_create_category(user_db_id: int, name: str):
    with get_db() as c:
        c.execute("INSERT INTO categories (user_id, name) VALUES (?,?)", (user_db_id, name))
        c.commit()


def db_delete_category(cat_id: int, user_db_id: int):
    with get_db() as c:
        c.execute("DELETE FROM categories WHERE id=? AND user_id=?", (cat_id, user_db_id))
        c.commit()


# ── DB helpers: habits ────────────────────────
def db_get_habits_by_category(cat_id: int, user_db_id: int):
    with get_db() as c:
        return c.execute(
            "SELECT * FROM habits WHERE category_id=? AND user_id=? ORDER BY id",
            (cat_id, user_db_id)
        ).fetchall()


def db_get_all_user_habits(user_db_id: int):
    with get_db() as c:
        return c.execute(
            """SELECT h.*, c.name AS cat_name
               FROM habits h
               JOIN categories c ON c.id = h.category_id
               WHERE h.user_id=?
               ORDER BY h.category_id, h.id""",
            (user_db_id,)
        ).fetchall()


def db_create_habit(user_db_id: int, category_id: int, name: str, goal: str):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as c:
        c.execute(
            "INSERT INTO habits (category_id, user_id, name, goal, created_at) VALUES (?,?,?,?,?)",
            (category_id, user_db_id, name, goal, now)
        )
        c.commit()


def db_delete_habit(habit_id: int, user_db_id: int):
    with get_db() as c:
        c.execute("DELETE FROM habits WHERE id=? AND user_id=?", (habit_id, user_db_id))
        c.commit()


# ── DB helpers: daily progress & stats ───────
def db_today_str() -> str:
    return date.today().strftime("%Y-%m-%d")


def db_get_progress(user_db_id: int, habit_id: int, day: str) -> bool:
    with get_db() as c:
        row = c.execute(
            "SELECT completed FROM daily_progress WHERE user_id=? AND habit_id=? AND date=?",
            (user_db_id, habit_id, day)
        ).fetchone()
    return bool(row['completed']) if row else False


def db_get_stats(user_db_id: int, habit_id: int):
    with get_db() as c:
        row = c.execute(
            "SELECT * FROM habit_stats WHERE user_id=? AND habit_id=?",
            (user_db_id, habit_id)
        ).fetchone()
    return row


def db_ensure_stats(user_db_id: int, habit_id: int):
    with get_db() as c:
        c.execute(
            "INSERT OR IGNORE INTO habit_stats (user_id, habit_id) VALUES (?,?)",
            (user_db_id, habit_id)
        )
        c.commit()


def db_toggle_habit(user_db_id: int, habit_id: int) -> bool:
    """Переключает выполнение привычки на сегодня. Возвращает новый статус (True=выполнено)."""
    today = db_today_str()
    db_ensure_stats(user_db_id, habit_id)

    current = db_get_progress(user_db_id, habit_id, today)
    new_val  = 0 if current else 1

    with get_db() as c:
        c.execute(
            "INSERT INTO daily_progress (user_id, habit_id, date, completed) VALUES (?,?,?,?) "
            "ON CONFLICT(user_id, habit_id, date) DO UPDATE SET completed=excluded.completed",
            (user_db_id, habit_id, today, new_val)
        )
        c.commit()

    _recalc_stats(user_db_id, habit_id)
    return bool(new_val)


def _recalc_stats(user_db_id: int, habit_id: int):
    """Пересчитывает total_count, streak, best_streak для привычки."""
    with get_db() as c:
        rows = c.execute(
            "SELECT date, completed FROM daily_progress "
            "WHERE user_id=? AND habit_id=? AND completed=1 ORDER BY date DESC",
            (user_db_id, habit_id)
        ).fetchall()

    total = len(rows)
    streak = 0
    if rows:
        done_dates = sorted([r['date'] for r in rows], reverse=True)
        today      = db_today_str()
        check_date = today
        for d in done_dates:
            if d == check_date:
                streak += 1
                dt        = datetime.strptime(check_date, "%Y-%m-%d") - timedelta(days=1)
                check_date = dt.strftime("%Y-%m-%d")
            else:
                break

    with get_db() as c:
        old = c.execute(
            "SELECT best_streak FROM habit_stats WHERE user_id=? AND habit_id=?",
            (user_db_id, habit_id)
        ).fetchone()
        best = max(old['best_streak'] if old else 0, streak)
        last_done = rows[0]['date'] if rows else None
        c.execute(
            "UPDATE habit_stats SET total_count=?, streak=?, best_streak=?, last_done=? "
            "WHERE user_id=? AND habit_id=?",
            (total, streak, best, last_done, user_db_id, habit_id)
        )
        c.commit()


def db_today_summary(user_db_id: int):
    """Возвращает (habits_with_status, done_count, total_count)"""
    habits = db_get_all_user_habits(user_db_id)
    today  = db_today_str()
    result = []
    done   = 0
    for h in habits:
        db_ensure_stats(user_db_id, h['id'])
        completed = db_get_progress(user_db_id, h['id'], today)
        stats     = db_get_stats(user_db_id, h['id'])
        result.append({
            "id":        h['id'],
            "name":      h['name'],
            "goal":      h['goal'],
            "cat_name":  h['cat_name'],
            "completed": completed,
            "total":     stats['total_count'] if stats else 0,
            "streak":    stats['streak']      if stats else 0,
        })
        if completed:
            done += 1
    return result, done, len(result)


# ── DB helpers: payments ──────────────────────
def db_create_payment(user_db_id: int, amount: float, plan_days: int, method: str, invoice_id: str = None):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as c:
        cur = c.execute(
            "INSERT INTO payments (user_id, amount, plan_days, method, status, invoice_id, created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (user_db_id, amount, plan_days, method, "pending", invoice_id, now)
        )
        c.commit()
        return cur.lastrowid


def db_confirm_payment(payment_id: int) -> dict | None:
    with get_db() as c:
        pay = c.execute("SELECT * FROM payments WHERE id=?", (payment_id,)).fetchone()
        if not pay:
            return None
        c.execute("UPDATE payments SET status='confirmed' WHERE id=?", (payment_id,))
        c.commit()
    return dict(pay)


def db_cancel_payment(payment_id: int):
    with get_db() as c:
        c.execute("UPDATE payments SET status='cancelled' WHERE id=? AND status='pending'", (payment_id,))
        c.commit()


def db_get_pending_payments():
    with get_db() as c:
        return c.execute(
            "SELECT p.*, u.telegram_id, u.full_name FROM payments p "
            "JOIN users u ON u.id=p.user_id "
            "WHERE p.status IN ('pending','sent') ORDER BY p.created_at"
        ).fetchall()


# ─────────────────────────────────────────────
#  CRYPTOBOT API
# ─────────────────────────────────────────────
CRYPTOBOT_API = "https://pay.crypt.bot/api"


async def get_usdt_rate() -> float:
    if CRYPTOBOT_TOKEN:
        try:
            async with aiohttp.ClientSession() as s:
                async with s.get(
                    f"{CRYPTOBOT_API}/getExchangeRates",
                    headers={"Crypto-Pay-API-Token": CRYPTOBOT_TOKEN},
                    timeout=aiohttp.ClientTimeout(total=8)
                ) as r:
                    data  = await r.json()
                    items = data.get("result", [])
                    for item in items:
                        src  = item.get("source", "").upper()
                        tgt  = item.get("target", "").upper()
                        rate = float(item.get("rate", "0"))
                        if src == "USDT" and tgt == "RUB" and rate > 1:
                            return rate
                    for item in items:
                        src  = item.get("source", "").upper()
                        tgt  = item.get("target", "").upper()
                        rate = float(item.get("rate", "0"))
                        if src == "RUB" and tgt == "USDT" and rate > 0:
                            return round(1.0 / rate, 4)
        except Exception as e:
            log.warning(f"CryptoBot rate error: {e}")
    return 90.0


async def create_crypto_invoice(amount_rub: float):
    if not CRYPTOBOT_TOKEN:
        return None
    try:
        rate        = await get_usdt_rate()
        amount_usdt = round(amount_rub / rate, 2)
        async with aiohttp.ClientSession() as s:
            async with s.post(
                f"{CRYPTOBOT_API}/createInvoice",
                headers={"Crypto-Pay-API-Token": CRYPTOBOT_TOKEN},
                json={
                    "asset": "USDT",
                    "amount": str(amount_usdt),
                    "description": f"Streaky подписка {amount_rub:.0f}₽",
                    "expires_in": 3600
                },
                timeout=aiohttp.ClientTimeout(total=10)
            ) as r:
                data = await r.json()
                if data.get("ok"):
                    inv = data["result"]
                    return {
                        "pay_url":    inv["pay_url"],
                        "invoice_id": inv["invoice_id"],
                        "rate":       rate,
                        "usdt":       amount_usdt
                    }
    except Exception as e:
        log.error(f"Crypto invoice error: {e}")
    return None


async def check_crypto_invoice(invoice_id: str) -> bool:
    if not CRYPTOBOT_TOKEN:
        return False
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(
                f"{CRYPTOBOT_API}/getInvoices",
                headers={"Crypto-Pay-API-Token": CRYPTOBOT_TOKEN},
                params={"invoice_ids": invoice_id},
                timeout=aiohttp.ClientTimeout(total=10)
            ) as r:
                data  = await r.json()
                items = data.get("result", {}).get("items", [])
                return bool(items) and items[0].get("status") == "paid"
    except Exception as e:
        log.error(f"Crypto check error: {e}")
    return False


# ─────────────────────────────────────────────
#  FSM STATES
# ─────────────────────────────────────────────
class AddHabitStates(StatesGroup):
    choose_category = State()
    enter_name      = State()
    enter_goal      = State()

class AddCategoryStates(StatesGroup):
    enter_name = State()

class DeleteCategoryStates(StatesGroup):
    choose = State()

class DeleteHabitStates(StatesGroup):
    choose = State()

class PayBankStates(StatesGroup):
    waiting_receipt = State()

class AdminStates(StatesGroup):
    broadcast = State()


# ─────────────────────────────────────────────
#  KEYBOARDS
# ─────────────────────────────────────────────
def kb_main():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=BTN_PROFILE)],
        [KeyboardButton(text=BTN_AUTOMATION), KeyboardButton(text=BTN_REMINDERS)],
        [KeyboardButton(text=BTN_REPORTS),    KeyboardButton(text=BTN_SUBS)],
        [KeyboardButton(text=BTN_TZ),         KeyboardButton(text=BTN_LANG)],
    ], resize_keyboard=True)


def kb_main_expired():
    """Урезанное меню для истёкших пользователей."""
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=BTN_PROFILE)],
        [KeyboardButton(text=BTN_SUBS)],
    ], resize_keyboard=True)


def kb_tasks_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=BTN_TASKS_CAL, callback_data="tasks_calendar")],
        [InlineKeyboardButton(text=BTN_TASKS_MY,  callback_data="tasks_my")],
        [InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data="back_profile")],
    ])


def kb_reminders(tg_id: int):
    u = db_get_user(tg_id)
    remind_label = f"{S_CHECK} Напоминания включены" if u and u['reminders_enabled'] else f"{S_CROSS} Напоминания выключены"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=remind_label, callback_data="toggle_reminders")],
        [InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data="back_profile")],
    ])


def kb_language():
    rows = []
    for i in range(0, len(LANG_OPTIONS), 2):
        row = []
        for code, label in LANG_OPTIONS[i:i + 2]:
            row.append(InlineKeyboardButton(text=label, callback_data=f"lang:{code}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data="back_profile")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_timezone():
    rows = []
    for i in range(0, len(TZ_OPTIONS), 2):
        row = []
        for tz_code, label in TZ_OPTIONS[i:i + 2]:
            row.append(InlineKeyboardButton(text=label, callback_data=f"tz:{tz_code}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data="back_profile")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_today(habits_with_status: list):
    """Inline-кнопки для экрана Сегодня."""
    rows = []
    for h in habits_with_status:
        icon = S_CHECK if h['completed'] else S_CROSS
        label = f"{icon} {h['name']}"
        if h['goal']:
            label += f" / {h['goal']}"
        rows.append([InlineKeyboardButton(
            text=label,
            callback_data=f"toggle:{h['id']}"
        )])
    rows.append([InlineKeyboardButton(text=f"{S_ARROW} Обновить", callback_data="today_refresh")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_categories_manage(categories):
    rows = []
    for cat in categories:
        rows.append([
            InlineKeyboardButton(text=f"{S_CAT} {cat['name']}", callback_data=f"cat_view:{cat['id']}"),
            InlineKeyboardButton(text=S_CROSS,                   callback_data=f"cat_del:{cat['id']}"),
        ])
    rows.append([InlineKeyboardButton(text=f"{S_ADD} Создать категорию", callback_data="cat_create")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_cat_habits(habits, cat_id: int):
    rows = []
    for h in habits:
        goal_str = f" / {h['goal']}" if h['goal'] else ""
        rows.append([
            InlineKeyboardButton(text=f"{S_BULLET} {h['name']}{goal_str}", callback_data=f"noop"),
            InlineKeyboardButton(text=S_CROSS, callback_data=f"habit_del:{h['id']}"),
        ])
    rows.append([InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data="cats_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_choose_category_for_habit(categories):
    rows = []
    for cat in categories:
        rows.append([InlineKeyboardButton(
            text=f"{S_CAT} {cat['name']}",
            callback_data=f"add_habit_cat:{cat['id']}"
        )])
    rows.append([InlineKeyboardButton(text=f"{S_BACK} Отмена", callback_data="add_habit_cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_subscription_plans():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"7 дней — {PRICE_7D}₽",   callback_data="sub_plan:7")],
        [InlineKeyboardButton(text=f"30 дней — {PRICE_30D}₽", callback_data="sub_plan:30")],
        [InlineKeyboardButton(text=f"90 дней — {PRICE_90D}₽", callback_data="sub_plan:90")],
    ])


def kb_pay_method(plan_days: int, amount: int):
    rows = [
        [InlineKeyboardButton(
            text=f"{S_SUB} Банковская карта",
            callback_data=f"pay_bank:{plan_days}:{amount}"
        )],
    ]
    if CRYPTOBOT_TOKEN:
        rows.append([InlineKeyboardButton(
            text=f"{S_STAR} Crypto Bot (USDT)",
            callback_data=f"pay_crypto:{plan_days}:{amount}"
        )])
    rows.append([InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data="sub_plans")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_bank_sent(payment_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{S_CHECK} Я оплатил — отправить чек", callback_data=f"bank_receipt:{payment_id}")],
        [InlineKeyboardButton(text=f"{S_CROSS} Отмена",                    callback_data=f"pay_cancel:{payment_id}")],
    ])


def kb_bank_receipt_cancel(payment_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{S_CROSS} Отмена", callback_data=f"pay_cancel:{payment_id}")],
    ])


def kb_crypto_pay(pay_url: str, payment_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{S_STAR} Оплатить USDT", url=pay_url)],
        [InlineKeyboardButton(text=f"{S_CHECK} Проверить оплату", callback_data=f"crypto_check:{payment_id}")],
        [InlineKeyboardButton(text=f"{S_CROSS} Отмена",           callback_data=f"pay_cancel:{payment_id}")],
    ])


def kb_admin_confirm_payment(payment_id: int, user_db_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=f"{S_CHECK} Подтвердить", callback_data=f"adm_confirm:{payment_id}:{user_db_id}"),
        InlineKeyboardButton(text=f"{S_CROSS} Отклонить",   callback_data=f"adm_reject:{payment_id}:{user_db_id}"),
    ]])


def kb_settings(tg_id: int):
    u = db_get_user(tg_id)
    remind_label = f"{S_CHECK} Напоминания вкл" if u and u['reminders_enabled'] else f"{S_CROSS} Напоминания выкл"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{S_SUB} Управление подпиской", callback_data="sub_plans")],
        [InlineKeyboardButton(text=remind_label,                     callback_data="toggle_reminders")],
        [InlineKeyboardButton(text=f"{S_CAT} Удалить привычку",     callback_data="del_habit_menu")],
        [InlineKeyboardButton(text=f"{S_CHANNEL} Канал", url="https://t.me/dreinnh"),
         InlineKeyboardButton(text=f"{S_SUB} Поддержка", url="https://t.me/ke9ab")],
    ])


def kb_info_links():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{S_CHANNEL} Канал",  url="https://t.me/dreinnh"),
         InlineKeyboardButton(text=f"{S_SUB} Поддержка", url="https://t.me/ke9ab")],
    ])


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def subscription_required(status: str) -> bool:
    return status == "expired"


def build_today_text(habits: list, done: int, total: int) -> str:
    today = date.today()
    day_of_year = today.timetuple().tm_yday

    lines = [
        f"{S_DAY} <b>День: {day_of_year}</b>  {today.strftime('%d.%m.%Y')}",
        S_LINE * 24,
    ]

    if not habits:
        lines.append(f"\n{S_BULLET} Привычек пока нет. Добавь первую!")
    else:
        # Группируем по категориям
        cats: dict[str, list] = {}
        for h in habits:
            cats.setdefault(h['cat_name'], []).append(h)

        for cat_name, cat_habits in cats.items():
            lines.append(f"\n{S_CAT} <b>{cat_name}</b>")
            done_list = [h for h in cat_habits if h['completed']]
            todo_list = [h for h in cat_habits if not h['completed']]

            if done_list:
                lines.append(f"  {S_CHECK} выполнено")
                for h in done_list:
                    goal_str = f" / {h['goal']}" if h['goal'] else ""
                    lines.append(
                        f"    {S_BULLET} {h['name']}{goal_str}  "
                        f"{S_STAR} {h['total']}  {S_STREAK} {h['streak']}"
                    )

            if todo_list:
                lines.append(f"  {S_CROSS} не выполнено")
                for h in todo_list:
                    goal_str = f" / {h['goal']}" if h['goal'] else ""
                    lines.append(
                        f"    {S_BULLET} {h['name']}{goal_str}  "
                        f"{S_STAR} {h['total']}  {S_STREAK} {h['streak']}"
                    )

    lines.append(f"\n{S_LINE * 24}")
    pct = int(done / total * 100) if total else 0
    bar_filled = int(pct / 10)
    bar = "▰" * bar_filled + "▱" * (10 - bar_filled)
    lines.append(f"{S_STATS} выполнено <b>{done}</b> из <b>{total}</b>")
    lines.append(f"{S_PERCENT} {bar} {pct}%")

    return "\n".join(lines)


def build_stats_text(habits: list) -> str:
    if not habits:
        return f"{S_STATS} <b>Статистика</b>\n\n{S_BULLET} Привычек пока нет."

    lines = [f"{S_STATS} <b>Статистика привычек</b>", S_LINE * 24]
    cats: dict[str, list] = {}
    for h in habits:
        stats = db_get_stats(h['user_id'] if 'user_id' in h.keys() else 0, h['id'])
        h_data = {**dict(h), "total": 0, "streak": 0, "best": 0}
        if stats:
            h_data["total"]  = stats['total_count']
            h_data["streak"] = stats['streak']
            h_data["best"]   = stats['best_streak']
        cats.setdefault(h['cat_name'], []).append(h_data)

    for cat_name, cat_habits in cats.items():
        lines.append(f"\n{S_CAT} <b>{cat_name}</b>")
        for h in cat_habits:
            goal_str = f" / {h['goal']}" if h['goal'] else ""
            lines.append(
                f"  {S_BULLET} {h['name']}{goal_str}\n"
                f"     {S_STAR} всего: <b>{h['total']}</b>  "
                f"{S_STREAK} серия: <b>{h['streak']}</b>  "
                f"{S_FIRE} рекорд: <b>{h['best']}</b>"
            )
    return "\n".join(lines)


async def show_today_for_user(message: Message, u, use_edit: bool = False):
    habits, done, total = db_today_summary(u['id'])
    text = build_today_text(habits, done, total)
    if use_edit:
        await safe_edit(message, text, reply_markup=kb_today(habits))
    else:
        await message.answer(text, parse_mode=ParseMode.HTML, reply_markup=kb_today(habits))


def _lang_label(code: str) -> str:
    for c, label in LANG_OPTIONS:
        if c == code:
            return label
    return "🇷🇺 Русский"


def _month_name_ru(month: int) -> str:
    months = [
        "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
        "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
    ]
    return months[month - 1]


def _month_range(year: int, month: int):
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month + 1, 1)
    return start, end


def _tz_offset_minutes(tz: str) -> int:
    if not tz or not tz.startswith("UTC"):
        return 0
    sign = 1
    val = tz.replace("UTC", "")
    if val.startswith("-"):
        sign = -1
        val = val[1:]
    elif val.startswith("+"):
        val = val[1:]
    try:
        hours = int(val)
        return sign * hours * 60
    except Exception:
        return 0


def _month_marks(user_db_id: int, year: int, month: int) -> dict[int, str]:
    start, end = _month_range(year, month)
    with get_db() as c:
        rows = c.execute(
            "SELECT date, SUM(completed) AS done, COUNT(*) AS total "
            "FROM daily_progress WHERE user_id=? AND date>=? AND date<? GROUP BY date",
            (user_db_id, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
        ).fetchall()
    marks = {}
    for r in rows:
        day = int(r["date"][8:10])
        if r["done"] and r["done"] > 0:
            marks[day] = "✓" if r["total"] and r["done"] == r["total"] else "•"
    return marks


def kb_calendar(year: int, month: int, prefix: str, marks: dict[int, str], back_cb: str):
    prev_year, prev_month = (year - 1, 12) if month == 1 else (year, month - 1)
    next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)

    rows = [[
        InlineKeyboardButton(text="◀", callback_data=f"{prefix}:{prev_year}-{prev_month:02d}"),
        InlineKeyboardButton(text=f"{_month_name_ru(month)} {year}", callback_data="noop"),
        InlineKeyboardButton(text="▶", callback_data=f"{prefix}:{next_year}-{next_month:02d}"),
    ]]

    rows.append([InlineKeyboardButton(text=wd, callback_data="noop") for wd in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]])

    cal = calendar.monthcalendar(year, month)
    for week in cal:
        row = []
        for day in week:
            if day == 0:
                row.append(InlineKeyboardButton(text="·", callback_data="noop"))
            else:
                mark = marks.get(day, "")
                label = f"{day}{mark}"
                row.append(InlineKeyboardButton(
                    text=label,
                    callback_data=f"{prefix}_day:{year}-{month:02d}-{day:02d}"
                ))
        rows.append(row)

    rows.append([InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data=back_cb)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_day_back(prefix: str, year: int, month: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data=f"{prefix}:{year}-{month:02d}")]
    ])


def build_profile_text(u, tg_user) -> str:
    sub_label = db_subscription_label(tg_user.id)
    lang = _lang_label(u["language"] if u and "language" in u.keys() else "ru")
    tz = u["timezone"] if u and "timezone" in u.keys() else "UTC+3"
    username = f"@{tg_user.username}" if tg_user.username else "—"
    return (
        f"👤 <b>Мой профиль</b>\n{S_LINE * 22}\n\n"
        f"{S_BULLET} Имя: <b>{tg_user.full_name}</b>\n"
        f"{S_BULLET} Tg: <b>{username}</b>\n"
        f"{S_BULLET} ID: <code>{tg_user.id}</code>\n"
        f"{S_BULLET} Статус: {sub_label}\n"
        f"{S_BULLET} Язык: {lang}\n"
        f"{S_BULLET} Часовой пояс: <b>{tz}</b>"
    )


async def safe_edit(message: Message, text: str, reply_markup=None):
    try:
        await message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=reply_markup)
    except Exception:
        try:
            await message.answer(text, parse_mode=ParseMode.HTML, reply_markup=reply_markup)
        except Exception as e:
            log.error(f"safe_edit failed: {e}")


async def send_profile_message(message: Message, tg_user):
    u = db_get_or_create_user(tg_user.id, tg_user.username or "", tg_user.full_name or "")
    text = build_profile_text(u, tg_user)
    status = db_check_subscription(tg_user.id)
    kb = kb_main() if not subscription_required(status) else kb_main_expired()
    try:
        photos = await message.bot.get_user_profile_photos(tg_user.id, limit=1)
        if photos and photos.total_count > 0 and photos.photos:
            file_id = photos.photos[0][-1].file_id
            await message.answer_photo(
                file_id,
                caption=text,
                parse_mode=ParseMode.HTML,
                reply_markup=kb
            )
            return
    except Exception:
        pass
    await message.answer(text, parse_mode=ParseMode.HTML, reply_markup=kb)


# ─────────────────────────────────────────────
#  ROUTER & HANDLERS
# ─────────────────────────────────────────────
router = Router()


# ── /start ─────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(msg: Message):
    u = db_get_or_create_user(
        msg.from_user.id,
        msg.from_user.username or "",
        msg.from_user.full_name or ""
    )
    status = db_check_subscription(msg.from_user.id)
    await send_profile_message(msg, msg.from_user)
    if subscription_required(status):
        await msg.answer(
            f"{S_LOCK} <b>Пробный период истёк</b>\n\n"
            f"{S_BULLET} Оформи подписку, чтобы продолжить.",
            parse_mode=ParseMode.HTML,
            reply_markup=kb_subscription_plans()
        )


@router.message(F.text == BTN_PROFILE)
async def profile_screen(msg: Message):
    await send_profile_message(msg, msg.from_user)


@router.message(F.text == BTN_AUTOMATION)
async def automation_menu(msg: Message):
    text = (
        f"{S_STAR} <b>Задачи</b>\n{S_LINE * 22}\n\n"
        f"{S_BULLET} Выберите что вас интересует"
    )
    await msg.answer(text, parse_mode=ParseMode.HTML, reply_markup=kb_tasks_menu())


@router.message(F.text == BTN_REMINDERS)
async def reminders_screen(msg: Message):
    u = db_get_or_create_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.full_name or "")
    status = db_check_subscription(msg.from_user.id)
    if subscription_required(status):
        await msg.answer(
            f"{S_LOCK} Подписка истекла. Оформи для доступа.",
            parse_mode=ParseMode.HTML,
            reply_markup=kb_subscription_plans()
        )
        return
    text = (
        f"{S_BULLET} <b>Напоминания</b>\n{S_LINE * 22}\n\n"
        f"{S_BULLET} Статус: <b>{'включены' if u['reminders_enabled'] else 'выключены'}</b>\n"
        f"{S_BULLET} Время: <b>{u['reminder_time']}</b>"
    )
    await msg.answer(text, parse_mode=ParseMode.HTML, reply_markup=kb_reminders(msg.from_user.id))


@router.message(F.text == BTN_REPORTS)
async def reports_calendar_start(msg: Message):
    u = db_get_or_create_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.full_name or "")
    status = db_check_subscription(msg.from_user.id)
    if subscription_required(status):
        await msg.answer(
            f"{S_LOCK} Подписка истекла. Оформи для доступа.",
            parse_mode=ParseMode.HTML,
            reply_markup=kb_subscription_plans()
        )
        return
    today = date.today()
    marks = _month_marks(u['id'], today.year, today.month)
    text = f"{S_BULLET} <b>Календарь индивидуальных отчетов</b>"
    await msg.answer(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=kb_calendar(today.year, today.month, "reports_cal", marks, "back_profile")
    )


@router.message(F.text == BTN_SUBS)
async def subs_screen(msg: Message):
    await msg.answer(
        f"{S_SUB} <b>Подписка</b>\n{S_LINE * 22}\n\n"
        f"{S_BULLET} Выбери подходящий тариф:",
        parse_mode=ParseMode.HTML,
        reply_markup=kb_subscription_plans()
    )


@router.message(F.text == BTN_TZ)
async def tz_screen(msg: Message):
    await msg.answer(
        f"{S_SETTINGS} <b>Выберите ваш часовой пояс:</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=kb_timezone()
    )


@router.message(F.text == BTN_LANG)
async def lang_screen(msg: Message):
    await msg.answer(
        f"{S_SETTINGS} <b>Выберите язык:</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=kb_language()
    )


@router.callback_query(F.data == "back_profile")
async def back_profile(call: CallbackQuery):
    await send_profile_message(call.message, call.from_user)
    await call.answer()


@router.callback_query(F.data == "tasks_calendar")
async def tasks_calendar_start(call: CallbackQuery):
    u = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    status = db_check_subscription(call.from_user.id)
    if subscription_required(status):
        await safe_edit(
            call.message,
            f"{S_LOCK} Подписка истекла. Оформи для доступа.",
            reply_markup=kb_subscription_plans()
        )
        await call.answer()
        return
    today = date.today()
    marks = _month_marks(u['id'], today.year, today.month)
    text = f"{S_BULLET} <b>Календарь задач</b>"
    await safe_edit(
        call.message,
        text,
        reply_markup=kb_calendar(today.year, today.month, "tasks_cal", marks, "back_profile")
    )
    await call.answer()


@router.callback_query(F.data == "tasks_my")
async def tasks_my(call: CallbackQuery):
    u = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    status = db_check_subscription(call.from_user.id)
    if subscription_required(status):
        await safe_edit(
            call.message,
            f"{S_LOCK} Подписка истекла. Оформи для доступа.",
            reply_markup=kb_subscription_plans()
        )
        await call.answer()
        return
    await show_today_for_user(call.message, u, use_edit=True)
    await call.answer()


@router.callback_query(F.data.startswith("tasks_cal:"))
async def tasks_calendar_nav(call: CallbackQuery):
    u = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    status = db_check_subscription(call.from_user.id)
    if subscription_required(status):
        await safe_edit(
            call.message,
            f"{S_LOCK} Подписка истекла. Оформи для доступа.",
            reply_markup=kb_subscription_plans()
        )
        await call.answer()
        return
    ym = call.data.split(":")[1]
    year, month = [int(x) for x in ym.split("-")]
    marks = _month_marks(u['id'], year, month)
    text = f"{S_BULLET} <b>Календарь задач</b>"
    await safe_edit(
        call.message,
        text,
        reply_markup=kb_calendar(year, month, "tasks_cal", marks, "back_profile")
    )
    await call.answer()


@router.callback_query(F.data.startswith("tasks_cal_day:"))
async def tasks_calendar_day(call: CallbackQuery):
    u = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    status = db_check_subscription(call.from_user.id)
    if subscription_required(status):
        await safe_edit(
            call.message,
            f"{S_LOCK} Подписка истекла. Оформи для доступа.",
            reply_markup=kb_subscription_plans()
        )
        await call.answer()
        return
    day_str = call.data.split(":")[1]
    day_dt = datetime.strptime(day_str, "%Y-%m-%d").date()
    habits = db_get_all_user_habits(u['id'])
    lines = [f"{S_BULLET} <b>Задачи на {day_dt.strftime('%d.%m.%Y')}</b>", S_LINE * 22]
    if not habits:
        lines.append(f"{S_BULLET} Задач пока нет.")
    else:
        for h in habits:
            done = db_get_progress(u['id'], h['id'], day_str)
            icon = S_CHECK if done else S_CROSS
            goal_str = f" / {h['goal']}" if h['goal'] else ""
            lines.append(f"{icon} {h['name']}{goal_str}")
    await safe_edit(
        call.message,
        "\n".join(lines),
        reply_markup=kb_day_back("tasks_cal", day_dt.year, day_dt.month)
    )
    await call.answer()


@router.callback_query(F.data.startswith("reports_cal:"))
async def reports_calendar_nav(call: CallbackQuery):
    u = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    status = db_check_subscription(call.from_user.id)
    if subscription_required(status):
        await safe_edit(
            call.message,
            f"{S_LOCK} Подписка истекла. Оформи для доступа.",
            reply_markup=kb_subscription_plans()
        )
        await call.answer()
        return
    ym = call.data.split(":")[1]
    year, month = [int(x) for x in ym.split("-")]
    marks = _month_marks(u['id'], year, month)
    text = f"{S_BULLET} <b>Календарь индивидуальных отчетов</b>"
    await safe_edit(
        call.message,
        text,
        reply_markup=kb_calendar(year, month, "reports_cal", marks, "back_profile")
    )
    await call.answer()


@router.callback_query(F.data.startswith("reports_cal_day:"))
async def reports_calendar_day(call: CallbackQuery):
    u = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    status = db_check_subscription(call.from_user.id)
    if subscription_required(status):
        await safe_edit(
            call.message,
            f"{S_LOCK} Подписка истекла. Оформи для доступа.",
            reply_markup=kb_subscription_plans()
        )
        await call.answer()
        return
    day_str = call.data.split(":")[1]
    day_dt = datetime.strptime(day_str, "%Y-%m-%d").date()
    habits = db_get_all_user_habits(u['id'])
    done_count = 0
    total = len(habits)
    for h in habits:
        if db_get_progress(u['id'], h['id'], day_str):
            done_count += 1
    text = (
        f"{S_STATS} <b>Отчет за {day_dt.strftime('%d.%m.%Y')}</b>\n{S_LINE * 22}\n"
        f"{S_BULLET} Выполнено: <b>{done_count}/{total}</b>"
    )
    await safe_edit(
        call.message,
        text,
        reply_markup=kb_day_back("reports_cal", day_dt.year, day_dt.month)
    )
    await call.answer()


@router.callback_query(F.data.startswith("lang:"))
async def lang_set(call: CallbackQuery):
    code = call.data.split(":")[1]
    with get_db() as c:
        c.execute("UPDATE users SET language=? WHERE telegram_id=?", (code, call.from_user.id))
        c.commit()
    await safe_edit(
        call.message,
        f"{S_CHECK} Язык изменён на {_lang_label(code)}",
        reply_markup=kb_language()
    )
    await call.answer()


@router.callback_query(F.data.startswith("tz:"))
async def tz_set(call: CallbackQuery):
    tz_code = call.data.split(":")[1]
    with get_db() as c:
        c.execute("UPDATE users SET timezone=? WHERE telegram_id=?", (tz_code, call.from_user.id))
        c.commit()
    await safe_edit(
        call.message,
        f"{S_CHECK} Часовой пояс установлен: <b>{tz_code}</b>",
        reply_markup=kb_timezone()
    )
    await call.answer()


# ── Сегодня ────────────────────────────────────
@router.message(F.text == BTN_TODAY)
async def today_screen(msg: Message):
    u      = db_get_or_create_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.full_name or "")
    status = db_check_subscription(msg.from_user.id)
    if subscription_required(status):
        await msg.answer(
            f"{S_LOCK} Подписка истекла. Оформи для доступа.",
            parse_mode=ParseMode.HTML,
            reply_markup=kb_subscription_plans()
        )
        return
    await show_today_for_user(msg, u, use_edit=False)


@router.callback_query(F.data == "today_refresh")
async def today_refresh(call: CallbackQuery):
    u      = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    habits, done, total = db_today_summary(u['id'])
    text = build_today_text(habits, done, total)
    try:
        await call.message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=kb_today(habits))
    except Exception:
        pass
    await call.answer()


@router.callback_query(F.data.startswith("toggle:"))
async def toggle_habit(call: CallbackQuery):
    habit_id = int(call.data.split(":")[1])
    u        = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")

    # Защита от двойных нажатий
    new_status = db_toggle_habit(u['id'], habit_id)

    habits, done, total = db_today_summary(u['id'])
    text = build_today_text(habits, done, total)
    try:
        await call.message.edit_text(text, parse_mode=ParseMode.HTML, reply_markup=kb_today(habits))
    except Exception:
        pass
    label = f"{S_CHECK} выполнено" if new_status else f"{S_CROSS} отменено"
    await call.answer(label)


@router.callback_query(F.data == "noop")
async def noop(call: CallbackQuery):
    await call.answer()


# ── Статистика ─────────────────────────────────
@router.message(F.text == BTN_STATS)
async def stats_screen(msg: Message):
    u      = db_get_or_create_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.full_name or "")
    status = db_check_subscription(msg.from_user.id)
    if subscription_required(status):
        await msg.answer(f"{S_LOCK} Подписка истекла.", parse_mode=ParseMode.HTML,
                         reply_markup=kb_subscription_plans())
        return

    habits = db_get_all_user_habits(u['id'])
    # Добавляем user_id в каждую запись для совместимости с build_stats_text
    enriched = []
    for h in habits:
        row = dict(h)
        row['user_id'] = u['id']
        enriched.append(row)

    text = build_stats_text(enriched)
    await msg.answer(text, parse_mode=ParseMode.HTML)


# ── Добавить привычку ──────────────────────────
@router.message(F.text == BTN_ADD)
async def add_habit_start(msg: Message, state: FSMContext):
    u      = db_get_or_create_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.full_name or "")
    status = db_check_subscription(msg.from_user.id)
    if subscription_required(status):
        await msg.answer(f"{S_LOCK} Подписка истекла.", parse_mode=ParseMode.HTML,
                         reply_markup=kb_subscription_plans())
        return

    cats = db_get_categories(u['id'])
    if not cats:
        await msg.answer(
            f"{S_ADD} <b>Добавить привычку</b>\n\n"
            f"{S_BULLET} Сначала создай хотя бы одну категорию.\n"
            f"{S_BULLET} Нажми «{BTN_CATS}» в меню.",
            parse_mode=ParseMode.HTML
        )
        return

    await state.set_state(AddHabitStates.choose_category)
    await msg.answer(
        f"{S_ADD} <b>Добавить привычку</b>\n\n{S_BULLET} Выбери категорию:",
        parse_mode=ParseMode.HTML,
        reply_markup=kb_choose_category_for_habit(cats)
    )


@router.callback_query(F.data.startswith("add_habit_cat:"))
async def add_habit_cat_chosen(call: CallbackQuery, state: FSMContext):
    cat_id = int(call.data.split(":")[1])
    await state.update_data(cat_id=cat_id)
    await state.set_state(AddHabitStates.enter_name)
    await safe_edit(
        call.message,
        f"{S_ADD} <b>Название привычки</b>\n\n{S_BULLET} Напиши название:",
    )
    await call.answer()


@router.callback_query(F.data == "add_habit_cancel")
async def add_habit_cancel(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_edit(call.message, f"{S_CROSS} Отменено.")
    await call.answer()


@router.message(AddHabitStates.enter_name)
async def add_habit_name(msg: Message, state: FSMContext):
    name = msg.text.strip()
    if len(name) < 1 or len(name) > 100:
        await msg.answer(f"{S_BULLET} Название от 1 до 100 символов."); return
    await state.update_data(habit_name=name)
    await state.set_state(AddHabitStates.enter_goal)
    await msg.answer(
        f"{S_ADD} <b>Цель привычки</b>\n\n"
        f"{S_BULLET} Укажи цель (например: 50 отжиманий, 10 страниц)\n"
        f"{S_BULLET} Или напиши «-» чтобы пропустить:",
        parse_mode=ParseMode.HTML
    )


@router.message(AddHabitStates.enter_goal)
async def add_habit_goal(msg: Message, state: FSMContext):
    u    = db_get_or_create_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.full_name or "")
    data = await state.get_data()
    goal = msg.text.strip()
    if goal == "-":
        goal = ""

    db_create_habit(u['id'], data['cat_id'], data['habit_name'], goal)
    await state.clear()

    goal_str = f" / {goal}" if goal else ""
    await msg.answer(
        f"{S_CHECK} <b>Привычка добавлена!</b>\n\n"
        f"{S_BULLET} {data['habit_name']}{goal_str}\n\n"
        f"{S_TODAY} Открой «Сегодня» чтобы отметить её.",
        parse_mode=ParseMode.HTML,
        reply_markup=kb_main()
    )


# ── Категории ──────────────────────────────────
@router.message(F.text == BTN_CATS)
async def categories_screen(msg: Message):
    u      = db_get_or_create_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.full_name or "")
    status = db_check_subscription(msg.from_user.id)
    if subscription_required(status):
        await msg.answer(f"{S_LOCK} Подписка истекла.", parse_mode=ParseMode.HTML,
                         reply_markup=kb_subscription_plans())
        return

    cats = db_get_categories(u['id'])
    count_str = f"<b>{len(cats)}</b> категорий" if cats else "категорий нет"
    await msg.answer(
        f"{S_CAT} <b>Категории</b> — {count_str}\n{S_LINE * 22}",
        parse_mode=ParseMode.HTML,
        reply_markup=kb_categories_manage(cats)
    )


@router.callback_query(F.data == "cats_back")
async def cats_back(call: CallbackQuery):
    u    = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    cats = db_get_categories(u['id'])
    count_str = f"<b>{len(cats)}</b> категорий" if cats else "категорий нет"
    await safe_edit(
        call.message,
        f"{S_CAT} <b>Категории</b> — {count_str}\n{S_LINE * 22}",
        reply_markup=kb_categories_manage(cats)
    )
    await call.answer()


@router.callback_query(F.data == "cat_create")
async def cat_create_start(call: CallbackQuery, state: FSMContext):
    await state.set_state(AddCategoryStates.enter_name)
    await safe_edit(
        call.message,
        f"{S_ADD} <b>Создать категорию</b>\n\n{S_BULLET} Введи название:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text=f"{S_BACK} Отмена", callback_data="cats_back")
        ]])
    )
    await call.answer()


@router.message(AddCategoryStates.enter_name)
async def cat_create_name(msg: Message, state: FSMContext):
    u    = db_get_or_create_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.full_name or "")
    name = msg.text.strip()
    if not name or len(name) > 50:
        await msg.answer(f"{S_BULLET} Название от 1 до 50 символов."); return
    db_create_category(u['id'], name)
    await state.clear()
    cats = db_get_categories(u['id'])
    await msg.answer(
        f"{S_CHECK} Категория <b>{name}</b> создана!\n\n"
        f"{S_CAT} <b>Категории</b>\n{S_LINE * 22}",
        parse_mode=ParseMode.HTML,
        reply_markup=kb_categories_manage(cats)
    )


@router.callback_query(F.data.startswith("cat_view:"))
async def cat_view(call: CallbackQuery):
    u      = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    cat_id = int(call.data.split(":")[1])
    habits = db_get_habits_by_category(cat_id, u['id'])
    # Get category name
    with get_db() as c:
        cat = c.execute("SELECT * FROM categories WHERE id=? AND user_id=?", (cat_id, u['id'])).fetchone()
    if not cat:
        await call.answer("Категория не найдена", show_alert=True); return
    h_count = len(habits)
    await safe_edit(
        call.message,
        f"{S_CAT} <b>{cat['name']}</b> — {h_count} привычек\n{S_LINE * 22}",
        reply_markup=kb_cat_habits(habits, cat_id)
    )
    await call.answer()


@router.callback_query(F.data.startswith("cat_del:"))
async def cat_delete(call: CallbackQuery):
    u      = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    cat_id = int(call.data.split(":")[1])
    db_delete_category(cat_id, u['id'])
    cats = db_get_categories(u['id'])
    count_str = f"<b>{len(cats)}</b> категорий" if cats else "категорий нет"
    await safe_edit(
        call.message,
        f"{S_CROSS} Категория удалена.\n\n{S_CAT} <b>Категории</b> — {count_str}\n{S_LINE * 22}",
        reply_markup=kb_categories_manage(cats)
    )
    await call.answer(f"{S_CROSS} удалено")


@router.callback_query(F.data.startswith("habit_del:"))
async def habit_delete(call: CallbackQuery):
    u        = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    habit_id = int(call.data.split(":")[1])
    # Get category_id before delete
    with get_db() as c:
        h = c.execute("SELECT * FROM habits WHERE id=? AND user_id=?", (habit_id, u['id'])).fetchone()
    if not h:
        await call.answer("Привычка не найдена", show_alert=True); return
    cat_id = h['category_id']
    db_delete_habit(habit_id, u['id'])
    habits = db_get_habits_by_category(cat_id, u['id'])
    with get_db() as c:
        cat = c.execute("SELECT * FROM categories WHERE id=? AND user_id=?", (cat_id, u['id'])).fetchone()
    cat_name = cat['name'] if cat else "Категория"
    await safe_edit(
        call.message,
        f"{S_CROSS} Привычка удалена.\n\n{S_CAT} <b>{cat_name}</b> — {len(habits)} привычек\n{S_LINE * 22}",
        reply_markup=kb_cat_habits(habits, cat_id)
    )
    await call.answer(f"{S_CROSS} удалено")


# ── Настройки ──────────────────────────────────
@router.message(F.text == BTN_SETTINGS)
async def settings_screen(msg: Message):
    u      = db_get_or_create_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.full_name or "")
    sub    = db_subscription_label(msg.from_user.id)
    status = db_check_subscription(msg.from_user.id)
    await msg.answer(
        f"{S_SETTINGS} <b>Настройки</b>\n{S_LINE * 22}\n\n"
        f"{S_STAR} <b>Streaky</b> — бот для отслеживания привычек и streak-цепочек.\n\n"
        f"{S_BULLET} Статус: {sub}\n"
        f"{S_BULLET} ID: <code>{msg.from_user.id}</code>\n\n"
        f"{S_CHANNEL} Канал: @dreinnh\n"
        f"{S_SUB} Поддержка: @ke9ab",
        parse_mode=ParseMode.HTML,
        reply_markup=kb_settings(msg.from_user.id)
    )


@router.callback_query(F.data == "toggle_reminders")
async def toggle_reminders(call: CallbackQuery):
    u = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    new_val = 0 if u['reminders_enabled'] else 1
    with get_db() as c:
        c.execute("UPDATE users SET reminders_enabled=? WHERE telegram_id=?",
                  (new_val, call.from_user.id))
        c.commit()
    label = f"{S_CHECK} Напоминания включены" if new_val else f"{S_CROSS} Напоминания выключены"
    await call.answer(label, show_alert=False)
    text = call.message.html_text or call.message.text or ""
    if "Напоминания" in text:
        u = db_get_user(call.from_user.id)
        text = (
            f"{S_BULLET} <b>Напоминания</b>\n{S_LINE * 22}\n\n"
            f"{S_BULLET} Статус: <b>{'включены' if u['reminders_enabled'] else 'выключены'}</b>\n"
            f"{S_BULLET} Время: <b>{u['reminder_time']}</b>"
        )
        await safe_edit(call.message, text, reply_markup=kb_reminders(call.from_user.id))
    else:
        await safe_edit(call.message, text, reply_markup=kb_settings(call.from_user.id))


@router.callback_query(F.data == "del_habit_menu")
async def del_habit_menu(call: CallbackQuery):
    u      = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    habits = db_get_all_user_habits(u['id'])
    if not habits:
        await call.answer("Привычек нет", show_alert=True); return
    rows = []
    for h in habits:
        goal_str = f" / {h['goal']}" if h['goal'] else ""
        rows.append([InlineKeyboardButton(
            text=f"{S_CROSS} {h['name']}{goal_str} [{h['cat_name']}]",
            callback_data=f"habit_del_settings:{h['id']}"
        )])
    rows.append([InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data="settings_back")])
    await safe_edit(
        call.message,
        f"{S_CAT} <b>Удалить привычку</b>\n\n{S_BULLET} Выбери что удалить:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await call.answer()


@router.callback_query(F.data.startswith("habit_del_settings:"))
async def habit_del_settings(call: CallbackQuery):
    u        = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    habit_id = int(call.data.split(":")[1])
    db_delete_habit(habit_id, u['id'])
    await call.answer(f"{S_CHECK} Привычка удалена")
    habits = db_get_all_user_habits(u['id'])
    if not habits:
        await safe_edit(call.message, f"{S_CHECK} Все привычки удалены.")
        return
    rows = []
    for h in habits:
        goal_str = f" / {h['goal']}" if h['goal'] else ""
        rows.append([InlineKeyboardButton(
            text=f"{S_CROSS} {h['name']}{goal_str} [{h['cat_name']}]",
            callback_data=f"habit_del_settings:{h['id']}"
        )])
    rows.append([InlineKeyboardButton(text=f"{S_BACK} Назад", callback_data="settings_back")])
    await safe_edit(
        call.message,
        f"{S_CAT} <b>Удалить привычку</b>\n\n{S_BULLET} Выбери что удалить:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )


@router.callback_query(F.data == "settings_back")
async def settings_back(call: CallbackQuery):
    sub = db_subscription_label(call.from_user.id)
    await safe_edit(
        call.message,
        f"{S_SETTINGS} <b>Настройки</b>\n{S_LINE * 22}\n\n"
        f"{S_STAR} <b>Streaky</b> — бот для отслеживания привычек и streak-цепочек.\n\n"
        f"{S_BULLET} Статус: {sub}\n"
        f"{S_BULLET} ID: <code>{call.from_user.id}</code>\n\n"
        f"{S_CHANNEL} Канал: @dreinnh\n"
        f"{S_SUB} Поддержка: @ke9ab",
        reply_markup=kb_settings(call.from_user.id)
    )
    await call.answer()


# ── Подписка — выбор плана ─────────────────────
@router.callback_query(F.data == "sub_plans")
async def sub_plans(call: CallbackQuery):
    status = db_check_subscription(call.from_user.id)
    sub    = db_subscription_label(call.from_user.id)
    await safe_edit(
        call.message,
        f"{S_SUB} <b>Подписка</b>\n{S_LINE * 22}\n\n"
        f"{S_BULLET} Текущий статус: {sub}\n\n"
        f"{S_BULLET} 7 дней  — <b>{PRICE_7D}₽</b>\n"
        f"{S_BULLET} 30 дней — <b>{PRICE_30D}₽</b>\n"
        f"{S_BULLET} 90 дней — <b>{PRICE_90D}₽</b>\n\n"
        f"{S_TODAY} Выбери план:",
        reply_markup=kb_subscription_plans()
    )
    await call.answer()


@router.callback_query(F.data.startswith("sub_plan:"))
async def sub_plan_chosen(call: CallbackQuery):
    days   = int(call.data.split(":")[1])
    prices = {7: PRICE_7D, 30: PRICE_30D, 90: PRICE_90D}
    amount = prices.get(days, PRICE_30D)
    await safe_edit(
        call.message,
        f"{S_SUB} <b>Способ оплаты</b>\n{S_LINE * 22}\n\n"
        f"{S_BULLET} Тариф: <b>{days} дней</b>\n"
        f"{S_BULLET} Стоимость: <b>{amount}₽</b>\n\n"
        f"{S_TODAY} Выбери способ оплаты:",
        reply_markup=kb_pay_method(days, amount)
    )
    await call.answer()


# ── Оплата — банковская карта ──────────────────
@router.callback_query(F.data.startswith("pay_bank:"))
async def pay_bank_start(call: CallbackQuery, state: FSMContext, bot: Bot):
    _, days_str, amount_str = call.data.split(":")
    days   = int(days_str)
    amount = int(amount_str)
    u      = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")

    payment_id = db_create_payment(u['id'], amount, days, "bank")
    await state.update_data(payment_id=payment_id, plan_days=days, amount=amount)
    await state.set_state(PayBankStates.waiting_receipt)

    await safe_edit(
        call.message,
        f"{S_SUB} <b>Оплата по реквизитам</b>\n{S_LINE * 22}\n\n"
        f"{S_BULLET} Банк: <b>{BANK_NAME}</b>\n"
        f"{S_BULLET} Реквизиты: <code>{BANK_CARD}</code>\n"
        f"{S_BULLET} Получатель: <b>{BANK_RECEIVER}</b>\n"
        f"{S_BULLET} Сумма: <b>{amount}₽</b>\n\n"
        f"{S_TODAY} Переведи точную сумму и нажми кнопку ниже.",
        reply_markup=kb_bank_sent(payment_id)
    )
    await call.answer()


@router.callback_query(F.data.startswith("bank_receipt:"))
async def bank_receipt_prompt(call: CallbackQuery, state: FSMContext):
    payment_id = int(call.data.split(":")[1])
    await state.update_data(payment_id=payment_id)
    await state.set_state(PayBankStates.waiting_receipt)
    await safe_edit(
        call.message,
        f"{S_SUB} <b>Подтверждение оплаты</b>\n\n"
        f"{S_BULLET} Пришли скриншот или фото чека.\n"
        f"{S_TODAY} Просто отправь файл в чат:",
        reply_markup=kb_bank_receipt_cancel(payment_id)
    )
    await call.answer()


@router.message(PayBankStates.waiting_receipt, F.photo | F.document)
async def bank_receipt_received(msg: Message, state: FSMContext, bot: Bot):
    data       = await state.get_data()
    payment_id = data.get("payment_id")
    plan_days  = data.get("plan_days", 30)
    amount     = data.get("amount", 0)

    if not payment_id:
        await state.clear()
        await msg.answer(f"{S_WARN} Что-то пошло не так, начни заново.")
        return

    file_id   = msg.photo[-1].file_id if msg.photo else msg.document.file_id
    file_type = "photo" if msg.photo else "document"
    raw       = f"{file_type}:{file_id}"

    with get_db() as c:
        c.execute(
            "UPDATE payments SET status='sent', receipt_file=? WHERE id=? AND status='pending'",
            (raw, payment_id)
        )
        c.commit()

    await state.clear()
    await msg.answer(
        f"{S_CHECK} <b>Чек получен!</b>\n\n"
        f"{S_BULLET} Заявка отправлена на проверку.\n"
        f"{S_BULLET} Подписка будет активирована после подтверждения.",
        parse_mode=ParseMode.HTML,
        reply_markup=kb_main()
    )

    # Уведомляем админа
    u = db_get_user(msg.from_user.id)
    caption = (
        f"{S_STAR} <b>Новая заявка на подписку</b>\n{S_LINE * 22}\n"
        f"{S_TODAY} <a href='tg://user?id={msg.from_user.id}'>{msg.from_user.full_name}</a>\n"
        f"{S_BULLET} ID: <code>{msg.from_user.id}</code>\n"
        f"{S_BULLET} Сумма: <b>{amount}₽</b>\n"
        f"{S_BULLET} Дней: <b>{plan_days}</b>\n"
        f"{S_BULLET} Метод: карта"
    )
    try:
        if msg.photo:
            await bot.send_photo(
                ADMIN_ID,
                msg.photo[-1].file_id,
                caption=caption,
                parse_mode=ParseMode.HTML,
                reply_markup=kb_admin_confirm_payment(payment_id, u['id'])
            )
        else:
            await bot.send_document(
                ADMIN_ID,
                msg.document.file_id,
                caption=caption,
                parse_mode=ParseMode.HTML,
                reply_markup=kb_admin_confirm_payment(payment_id, u['id'])
            )
    except Exception as e:
        log.error(f"Cannot notify admin: {e}")


@router.message(PayBankStates.waiting_receipt)
async def bank_receipt_wrong(msg: Message):
    await msg.answer(
        f"{S_BULLET} Нужно прислать <b>фото</b> или <b>документ</b> (чек оплаты).",
        parse_mode=ParseMode.HTML
    )


# ── Оплата — CryptoBot ─────────────────────────
@router.callback_query(F.data.startswith("pay_crypto:"))
async def pay_crypto_start(call: CallbackQuery):
    _, days_str, amount_str = call.data.split(":")
    days   = int(days_str)
    amount = int(amount_str)

    await call.answer(f"{S_WARN} Создаём счёт…")
    inv = await create_crypto_invoice(float(amount))

    if not inv:
        await safe_edit(
            call.message,
            f"{S_WARN} CryptoBot не настроен. Используй оплату картой.",
            reply_markup=kb_subscription_plans()
        )
        return

    u          = db_get_or_create_user(call.from_user.id, call.from_user.username or "", call.from_user.full_name or "")
    payment_id = db_create_payment(u['id'], amount, days, "crypto", str(inv['invoice_id']))

    await safe_edit(
        call.message,
        f"{S_STAR} <b>Crypto Bot (USDT)</b>\n{S_LINE * 22}\n\n"
        f"{S_BULLET} Тариф: <b>{days} дней</b>\n"
        f"{S_BULLET} Сумма: <b>{amount}₽</b> (~<b>{inv['usdt']} USDT</b>)\n"
        f"{S_BULLET} Курс: {inv['rate']:.2f}₽/USDT\n\n"
        f"{S_TODAY} Оплати и нажми «Проверить».",
        reply_markup=kb_crypto_pay(inv['pay_url'], payment_id)
    )


@router.callback_query(F.data.startswith("crypto_check:"))
async def crypto_check(call: CallbackQuery, bot: Bot):
    payment_id = int(call.data.split(":")[1])
    with get_db() as c:
        pay = c.execute("SELECT * FROM payments WHERE id=?", (payment_id,)).fetchone()

    if not pay:
        await call.answer("Платёж не найден", show_alert=True); return
    if pay['status'] == 'confirmed':
        await call.answer(f"{S_CHECK} Уже зачислено!", show_alert=True); return

    paid = await check_crypto_invoice(str(pay['invoice_id']))
    if paid:
        pay_data = db_confirm_payment(payment_id)
        if pay_data:
            # Найдём telegram_id по user_id в payments
            with get_db() as c:
                u_row = c.execute("SELECT telegram_id FROM users WHERE id=?", (pay['user_id'],)).fetchone()
            if u_row:
                db_activate_subscription(u_row['telegram_id'], pay['plan_days'])
                try:
                    await bot.send_message(
                        u_row['telegram_id'],
                        f"{S_CHECK} <b>Оплата подтверждена!</b>\n\n"
                        f"{S_CROWN} Подписка активирована на <b>{pay['plan_days']} дней</b>.",
                        parse_mode=ParseMode.HTML,
                        reply_markup=kb_main()
                    )
                except Exception:
                    pass
        await safe_edit(
            call.message,
            f"{S_CHECK} <b>Оплата подтверждена!</b>\n\n"
            f"{S_CROWN} Подписка активирована на <b>{pay['plan_days']} дней</b>.",
            reply_markup=None
        )
    else:
        await call.answer(f"{S_WARN} Оплата ещё не найдена. Попробуй через минуту.", show_alert=True)


# ── Отмена платежа ─────────────────────────────
@router.callback_query(F.data.startswith("pay_cancel:"))
async def pay_cancel(call: CallbackQuery, state: FSMContext):
    payment_id = int(call.data.split(":")[1])
    await state.clear()
    db_cancel_payment(payment_id)
    await safe_edit(
        call.message,
        f"{S_CROSS} <b>Отменено.</b>\n\n{S_BULLET} Выбери план заново.",
        reply_markup=kb_subscription_plans()
    )
    await call.answer()


# ── Админ: подтверждение платежа ───────────────
@router.callback_query(F.data.startswith("adm_confirm:"))
async def adm_confirm(call: CallbackQuery, bot: Bot):
    if call.from_user.id != ADMIN_ID:
        await call.answer("Нет доступа", show_alert=True); return

    _, pay_id_str, user_db_id_str = call.data.split(":")
    payment_id  = int(pay_id_str)
    user_db_id  = int(user_db_id_str)

    pay_data = db_confirm_payment(payment_id)
    if not pay_data:
        await call.answer("Платёж не найден или уже обработан", show_alert=True); return

    with get_db() as c:
        u_row = c.execute("SELECT telegram_id, full_name FROM users WHERE id=?", (user_db_id,)).fetchone()

    if u_row:
        db_activate_subscription(u_row['telegram_id'], pay_data['plan_days'])
        try:
            await bot.send_message(
                u_row['telegram_id'],
                f"{S_CHECK} <b>Подписка активирована!</b>\n\n"
                f"{S_CROWN} Тариф: <b>{pay_data['plan_days']} дней</b>\n"
                f"{S_STAR} Добро пожаловать в Streaky!",
                parse_mode=ParseMode.HTML,
                reply_markup=kb_main()
            )
        except Exception as e:
            log.error(f"Cannot notify user: {e}")

    await call.message.edit_reply_markup(reply_markup=None)
    await call.message.answer(
        f"{S_CHECK} <b>Подтверждено</b>\n"
        f"{S_BULLET} Пользователь: {u_row['full_name'] if u_row else user_db_id}\n"
        f"{S_BULLET} Дней: {pay_data['plan_days']}",
        parse_mode=ParseMode.HTML
    )
    await call.answer(f"{S_CHECK} Подтверждено")


@router.callback_query(F.data.startswith("adm_reject:"))
async def adm_reject(call: CallbackQuery, bot: Bot):
    if call.from_user.id != ADMIN_ID:
        await call.answer("Нет доступа", show_alert=True); return

    _, pay_id_str, user_db_id_str = call.data.split(":")
    payment_id = int(pay_id_str)
    user_db_id = int(user_db_id_str)

    db_cancel_payment(payment_id)
    with get_db() as c:
        u_row = c.execute("SELECT telegram_id, full_name FROM users WHERE id=?", (user_db_id,)).fetchone()

    if u_row:
        try:
            await bot.send_message(
                u_row['telegram_id'],
                f"{S_CROSS} <b>Платёж отклонён</b>\n\n"
                f"{S_BULLET} Обратись в поддержку: @ke9ab",
                parse_mode=ParseMode.HTML
            )
        except Exception:
            pass

    await call.message.edit_reply_markup(reply_markup=None)
    await call.message.answer(
        f"{S_CROSS} <b>Отклонено</b>\n"
        f"{S_BULLET} Пользователь: {u_row['full_name'] if u_row else user_db_id}",
        parse_mode=ParseMode.HTML
    )
    await call.answer(f"{S_CROSS} Отклонено")


# ── Админ: рассылка ────────────────────────────
@router.message(Command("admin"))
async def admin_panel(msg: Message):
    if msg.from_user.id != ADMIN_ID:
        return
    with get_db() as c:
        user_count = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active     = c.execute("SELECT COUNT(*) FROM users WHERE subscription_status='active'").fetchone()[0]
        trial      = c.execute("SELECT COUNT(*) FROM users WHERE subscription_status='trial'").fetchone()[0]
        expired    = c.execute("SELECT COUNT(*) FROM users WHERE subscription_status='expired'").fetchone()[0]
    pending = db_get_pending_payments()
    await msg.answer(
        f"{S_STATS} <b>Панель администратора</b>\n{S_LINE * 22}\n\n"
        f"{S_BULLET} Пользователей: <b>{user_count}</b>\n"
        f"{S_CROWN} Активных: <b>{active}</b>\n"
        f"{S_WARN} Пробных: <b>{trial}</b>\n"
        f"{S_CROSS} Истёкших: <b>{expired}</b>\n\n"
        f"{S_SUB} Ожидают подтверждения: <b>{len(pending)}</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{S_SUB} Заявки на оплату", callback_data="adm_pending")],
            [InlineKeyboardButton(text=f"{S_ADD} Рассылка",         callback_data="adm_broadcast")],
        ])
    )


@router.callback_query(F.data == "adm_pending")
async def adm_pending(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID: return
    pending = db_get_pending_payments()
    if not pending:
        await call.answer("Заявок нет", show_alert=True); return
    for p in pending:
        text = (
            f"{S_STAR} <b>Заявка #{p['id']}</b>\n{S_LINE * 22}\n"
            f"{S_TODAY} <a href='tg://user?id={p['telegram_id']}'>{p['full_name']}</a>\n"
            f"{S_BULLET} ID: <code>{p['telegram_id']}</code>\n"
            f"{S_BULLET} Сумма: <b>{p['amount']:.0f}₽</b>  Дней: <b>{p['plan_days']}</b>\n"
            f"{S_BULLET} Метод: {p['method']}\n"
            f"{S_BULLET} Дата: {p['created_at'][:16]}"
        )
        with get_db() as c:
            u_row = c.execute("SELECT id FROM users WHERE telegram_id=?", (p['telegram_id'],)).fetchone()
        user_db_id = u_row['id'] if u_row else 0
        receipt = p["receipt_file"] or ""
        if receipt and ":" in receipt:
            r_type, r_id = receipt.split(":", 1)
            if r_type == "photo":
                await call.message.answer_photo(
                    r_id,
                    caption=text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=kb_admin_confirm_payment(p['id'], user_db_id)
                )
            else:
                await call.message.answer_document(
                    r_id,
                    caption=text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=kb_admin_confirm_payment(p['id'], user_db_id)
                )
        else:
            await call.message.answer(
                text, parse_mode=ParseMode.HTML,
                reply_markup=kb_admin_confirm_payment(p['id'], user_db_id)
            )
    await call.answer()


@router.callback_query(F.data == "adm_broadcast")
async def adm_broadcast_start(call: CallbackQuery, state: FSMContext):
    if call.from_user.id != ADMIN_ID: return
    await state.set_state(AdminStates.broadcast)
    await call.message.answer(
        f"{S_ADD} <b>Рассылка</b>\n\n{S_BULLET} Напиши текст сообщения:",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text=f"{S_BACK} Отмена", callback_data="adm_broadcast_cancel")
        ]])
    )
    await call.answer()


@router.callback_query(F.data == "adm_broadcast_cancel")
async def adm_broadcast_cancel(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.answer("Отменено")


@router.message(AdminStates.broadcast)
async def adm_broadcast_send(msg: Message, state: FSMContext, bot: Bot):
    if msg.from_user.id != ADMIN_ID: return
    await state.clear()
    with get_db() as c:
        users = c.execute("SELECT telegram_id FROM users").fetchall()
    sent, failed = 0, 0
    for u in users:
        try:
            await bot.send_message(u['telegram_id'], msg.html_text, parse_mode=ParseMode.HTML)
            sent += 1
        except Exception:
            failed += 1
    await msg.answer(
        f"{S_CHECK} <b>Рассылка завершена</b>\n\n"
        f"{S_BULLET} Доставлено: <b>{sent}</b>\n"
        f"{S_BULLET} Ошибок: <b>{failed}</b>",
        parse_mode=ParseMode.HTML
    )


# ─────────────────────────────────────────────
#  ЕЖЕДНЕВНЫЕ НАПОМИНАНИЯ
# ─────────────────────────────────────────────
async def daily_reminder_task(bot: Bot):
    """Отправляет напоминания раз в сутки по локальному времени пользователя."""
    while True:
        now_utc = datetime.utcnow()
        with get_db() as c:
            users = c.execute(
                "SELECT telegram_id, reminder_time, timezone, last_reminder_date "
                "FROM users WHERE reminders_enabled=1"
            ).fetchall()

        for u in users:
            status = db_check_subscription(u['telegram_id'])
            if subscription_required(status):
                continue

            tz_offset = _tz_offset_minutes(u["timezone"] or "UTC+3")
            local_now = now_utc + timedelta(minutes=tz_offset)
            local_date = local_now.strftime("%Y-%m-%d")
            if u["last_reminder_date"] == local_date:
                continue

            reminder_time = (u["reminder_time"] or "09:00")[:5]
            if local_now.strftime("%H:%M") != reminder_time:
                continue

            user_row = db_get_user(u['telegram_id'])
            if not user_row:
                continue
            habits, done, total = db_today_summary(user_row['id'])
            if total == 0:
                continue
            todo = total - done
            text = (
                f"{S_TODAY} <b>Streaky — напоминание</b>\n{S_LINE * 22}\n\n"
                f"{S_BULLET} Сегодня выполнено: <b>{done}/{total}</b>\n"
                f"{S_CROSS} Осталось: <b>{todo}</b>\n\n"
                f"{S_FIRE} Не прерывай серию!"
            )
            try:
                await bot.send_message(u['telegram_id'], text, parse_mode=ParseMode.HTML)
                with get_db() as c:
                    c.execute(
                        "UPDATE users SET last_reminder_date=? WHERE telegram_id=?",
                        (local_date, u["telegram_id"])
                    )
                    c.commit()
            except Exception:
                pass

        await asyncio.sleep(60)


# ─────────────────────────────────────────────
#  ENTRYPOINT
# ─────────────────────────────────────────────
async def main():
    init_db()
    log.info("Database ready")

    bot = Bot(token=BOT_TOKEN)
    dp  = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    await bot.set_my_commands(
        [BotCommand(command="start", description="Главное меню")],
        scope=BotCommandScopeDefault()
    )
    if ADMIN_ID:
        try:
            await bot.set_my_commands(
                [
                    BotCommand(command="start", description="Главное меню"),
                    BotCommand(command="admin", description="Панель администратора"),
                ],
                scope=BotCommandScopeChat(chat_id=ADMIN_ID)
            )
        except Exception as e:
            log.warning(f"Admin commands error: {e}")

    # Запускаем задачу напоминаний в фоне
    asyncio.create_task(daily_reminder_task(bot))

    log.info("Streaky bot started")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    asyncio.run(main())
