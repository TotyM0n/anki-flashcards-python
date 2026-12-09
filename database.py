import sqlite3
from datetime import datetime, timezone
from scheduler import create_new_card, process_review

DB_NAME = "manki.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT NOT NULL UNIQUE COLLATE NOCASE,
                translation TEXT NOT NULL,
                due_date TEXT NOT NULL,
                fsrs_data TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_due_date ON cards(due_date)")

def add_word(word: str, translation: str) -> bool:
    clean_w = word.strip()
    clean_t = translation.strip()
    if not clean_w or not clean_t:
        return False

    card_info = create_new_card()
    try:
        with sqlite3.connect(DB_NAME) as conn:
            conn.execute(
                "INSERT INTO cards (word, translation, due_date, fsrs_data) VALUES (?, ?, ?, ?)",
                (clean_w, clean_t, card_info["due_date"], card_info["fsrs_data"])
            )
        return True
    except sqlite3.IntegrityError:
        # Слово с таким написанием уже существует в базе
        return False

def get_due_cards() -> list[dict]:
    now_str = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            "SELECT * FROM cards WHERE due_date <= ? ORDER BY due_date ASC",
            (now_str,)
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

def get_all_cards() -> list[dict]:
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT * FROM cards ORDER BY due_date ASC")
        return [dict(row) for row in cursor.fetchall()]

def get_stats() -> dict:
    now_str = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_NAME) as conn:
        total = conn.execute("SELECT COUNT(*) FROM cards").fetchone()[0]
        due = conn.execute("SELECT COUNT(*) FROM cards WHERE due_date <= ?", (now_str,)).fetchone()[0]
        return {"total": total, "due": due}


def add_words_bulk(pairs: list[tuple[str, str]]) -> tuple[int, int]:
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
                    "INSERT INTO cards (word, translation, due_date, fsrs_data) VALUES (?, ?, ?, ?)",
                    (clean_w, clean_t, card_info["due_date"], card_info["fsrs_data"])
                )
                added_count += 1
            except sqlite3.IntegrityError:
                skipped_count += 1

    return added_count, skipped_count

