import sqlite3
from datetime import datetime, timezone, timedelta
from scheduler import create_new_card, process_review
import os
import sqlite3
from datetime import datetime, timezone, date
from scheduler import create_new_card, process_review

STORAGE_DIR = os.getenv("FLET_APP_STORAGE_DATA", ".")
os.makedirs(STORAGE_DIR, exist_ok=True)
DB_NAME = os.path.join(STORAGE_DIR, "manki.db")


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT NOT NULL COLLATE NOCASE,
                translation TEXT NOT NULL,
                lang TEXT NOT NULL DEFAULT 'en-ru',
                due_date TEXT NOT NULL,
                fsrs_data TEXT NOT NULL,
                UNIQUE(word, lang)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_lang_due ON cards(lang, due_date)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)


def add_word(word: str, translation: str, lang: str = "en-ru") -> bool:
    clean_w = word.strip()
    clean_t = translation.strip()
    if not clean_w or not clean_t:
        return False

    card_info = create_new_card()
    try:
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute(
                "INSERT INTO cards (word, translation, lang, due_date, fsrs_data) VALUES (?, ?, ?, ?, ?)",
                (clean_w, clean_t, lang, card_info["due_date"], card_info["fsrs_data"])
            )
        return True
    except sqlite3.IntegrityError:
        return False

def add_words_bulk(pairs: list[tuple[str, str]], lang: str = "en-ru") -> tuple[int, int]:
    if not pairs:
        return 0, 0

    added_count = 0
    skipped_count = 0

    with sqlite3.connect(DB_NAME) as conn:
        for word, translation in pairs:
            clean_w = word.strip()
            clean_t = translation.strip()
            if not clean_w or not clean_t:
                continue

            card_info = create_new_card()
            try:
                conn.execute(
                    "INSERT INTO cards (word, translation, lang, due_date, fsrs_data) VALUES (?, ?, ?, ?, ?)",
                    (clean_w, clean_t, lang, card_info["due_date"], card_info["fsrs_data"])
                )
                added_count += 1
            except sqlite3.IntegrityError:
                skipped_count += 1

    return added_count, skipped_count

def get_due_cards(lang: str = "en-ru") -> list[dict]:
    horizon_str = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            "SELECT * FROM cards WHERE lang = ? AND due_date <= ? ORDER BY due_date ASC",
            (lang, horizon_str)
        )
        return [dict(row) for row in cursor.fetchall()]

def get_all_cards(lang: str = "en-ru") -> list[dict]:
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            "SELECT * FROM cards WHERE lang = ? ORDER BY due_date ASC",
            (lang,)
        )
        return [dict(row) for row in cursor.fetchall()]

def review_word(card_id: int, rating_number: int, retention: float = 0.90):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute("SELECT fsrs_data FROM cards WHERE id = ?", (card_id,))
        row = cursor.fetchone()
        if not row:
            return

        updated = process_review(row[0], rating_number, retention)
        conn.execute(
            "UPDATE cards SET due_date = ?, fsrs_data = ? WHERE id = ?",
            (updated["due_date"], updated["fsrs_data"], card_id)
        )

def get_stats(lang: str = "en-ru") -> dict:
    now_str = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_NAME) as conn:
        total = conn.execute("SELECT COUNT(*) FROM cards WHERE lang = ?", (lang,)).fetchone()[0]
        due = conn.execute("SELECT COUNT(*) FROM cards WHERE lang = ? AND due_date <= ?", (lang, now_str)).fetchone()[0]
        return {"total": total, "due": due}

def delete_word(card_id: int):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))

def delete_all_words_in_lang(lang: str = "en-ru"):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM cards WHERE lang = ?", (lang,))

def get_streak_info() -> dict:
    today = date.today()
    yesterday = today - timedelta(days=1)

    with sqlite3.connect(DB_NAME) as conn:
        row_streak = conn.execute("SELECT value FROM user_meta WHERE key = 'streak_days'").fetchone()
        row_date = conn.execute("SELECT value FROM user_meta WHERE key = 'last_study_date'").fetchone()

        streak = int(row_streak[0]) if row_streak else 0
        last_date_str = row_date[0] if row_date else ""

        if not last_date_str:
            return {"days": 0, "active_today": False}

        last_date = date.fromisoformat(last_date_str)
        if last_date == today:
            return {"days": streak, "active_today": True}
        elif last_date == yesterday:
            return {"days": streak, "active_today": False}
        else:
            return {"days": 0, "active_today": False}

def register_study_activity() -> dict:
    today = date.today()
    info = get_streak_info()

    if info["active_today"]:
        return info

    new_days = info["days"] + 1
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO user_meta (key, value) VALUES ('streak_days', ?)",
            (str(new_days),)
        )
        conn.execute(
            "INSERT OR REPLACE INTO user_meta (key, value) VALUES ('last_study_date', ?)",
            (today.isoformat(),)
        )

    return {"days": new_days, "active_today": True}

