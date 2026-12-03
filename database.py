import sqlite3
from pathlib import Path

DB_NAME = "learner.db"

def connect (db_path=DB_NAME):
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
            (record["learner_id"], record["name"], record["programme"], record["quiz_mark"], record["learner_type"], record["registration_date"], record["follow_up_date"]))
        
def get_learner(learner_id, db_path=DB_NAME):
    with connect(db_path) as conn:
        row = conn.execute("SELECT * FROM learners WHERE learner_id=?", (learner_id,)).fetchone()
    return row_to_dict(row) if row else None
        