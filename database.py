import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "app.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            syllabus_text TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            completed_lessons INTEGER DEFAULT 0,
            UNIQUE(user_id, course_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course_id INTEGER,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL
        )
    """)

    # जर courses रिकामे असतील तर 1 sample course टाका
    cur.execute("SELECT COUNT(*) FROM courses")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO courses (title, description, syllabus_text) VALUES (?, ?, ?)",
            (
                "Machine Learning Basics",
                "Supervised learning, overfitting आणि underfitting ची मूलभूत माहिती.",
                "Supervised Learning uses labeled data. Overfitting happens when a model learns noise. Underfitting happens when a model is too simple."
            ),
        )

    conn.commit()
    conn.close()