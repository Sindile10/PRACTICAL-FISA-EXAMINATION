"""SQLite persistence layer."""
import sqlite3
from pathlib import Path

DB_NAME = "learner.db"


def connect(db_path=DB_NAME):
    return sqlite3.connect(db_path)


def initialise_database(db_path=DB_NAME):
    with connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS learners (
                learner_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                programme TEXT NOT NULL,
                quiz_mark INTEGER NOT NULL CHECK(quiz_mark BETWEEN 0 AND 100),
                learner_type TEXT NOT NULL CHECK(learner_type IN ('Standard','Funded')),
                registration_date TEXT NOT NULL,
                follow_up_date TEXT NOT NULL
            )
        """)


def insert_learner(record, db_path=DB_NAME):
    with connect(db_path) as conn:
        conn.execute("""INSERT INTO learners
            (learner_id,name,programme,quiz_mark,learner_type,registration_date,follow_up_date)
            VALUES (?,?,?,?,?,?,?)""",
            (record["learner_id"], record["name"], record["programme"],
             record["quiz_mark"], record["learner_type"],
             record["registration_date"], record["follow_up_date"]))


def get_learner(learner_id, db_path=DB_NAME):
    with connect(db_path) as conn:
        row = conn.execute("SELECT * FROM learners WHERE learner_id=?", (learner_id,)).fetchone()
    return row_to_dict(row) if row else None


def get_all_learners(db_path=DB_NAME):
    with connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM learners ORDER BY name COLLATE NOCASE").fetchall()
    return [row_to_dict(row) for row in rows]


def update_mark(learner_id, mark, db_path=DB_NAME):
    with connect(db_path) as conn:
        cursor = conn.execute("UPDATE learners SET quiz_mark=? WHERE learner_id=?",
                              (mark, learner_id))
        return cursor.rowcount


def delete_learner(learner_id, db_path=DB_NAME):
    with connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM learners WHERE learner_id=?", (learner_id,))
        return cursor.rowcount


def import_once(records, db_path=DB_NAME):
    """INSERT OR IGNORE prevents duplicate starter records on repeated launches."""
    with connect(db_path) as conn:
        for r in records:
            conn.execute("""INSERT OR IGNORE INTO learners
                (learner_id,name,programme,quiz_mark,learner_type,registration_date,follow_up_date)
                VALUES (?,?,?,?,?,?,?)""",
                (r["learner_id"], r["name"], r["programme"], r["quiz_mark"],
                 r["learner_type"], r["registration_date"], r["follow_up_date"]))


def demonstrate_rollback(db_path=DB_NAME):
    """Demonstrate rollback using an intentionally invalid mark; database remains unchanged."""
    conn = connect(db_path)
    try:
        conn.execute("BEGIN")
        conn.execute("""INSERT INTO learners
            (learner_id,name,programme,quiz_mark,learner_type,registration_date,follow_up_date)
            VALUES (?,?,?,?,?,?,?)""",
            ("__ROLLBACK_TEST__", "Rollback test", "Test", 999, "Standard",
             "2026-01-01", "2026-01-15"))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        return "Intentional invalid insert rejected; transaction rolled back."
    finally:
        conn.close()


def row_to_dict(row):
    keys = ("learner_id", "name", "programme", "quiz_mark", "learner_type",
            "registration_date", "follow_up_date")
    return dict(zip(keys, row)).
