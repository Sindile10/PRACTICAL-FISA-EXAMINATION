import sqlite3

import database


def _error(exc):
    return {"error": str(exc)}


def get_learner_api(learner_id):
    """Retrieve one learner by learner ID from the local database."""
    try:
        return database.get_learner(learner_id)
    except (sqlite3.Error, OSError) as exc:
        return _error(exc)


def post_learner_api(record):
    """Create a learner from a database-compatible record dictionary."""
    try:
        database.insert_learner(record)
        return database.get_learner(record["learner_id"])
    except (sqlite3.Error, OSError, KeyError, TypeError) as exc:
        return _error(exc)


def put_learner_api(learner_id, record):
    """Update an existing learner's quiz mark by learner ID."""
    try:
        mark = record["quiz_mark"]
        updated = database.update_mark(learner_id, mark)
        return database.get_learner(learner_id) if updated else None
    except (sqlite3.Error, OSError, KeyError, TypeError) as exc:
        return _error(exc)


def delete_learner_api(learner_id):
    """Delete a learner by ID; return whether a row was removed."""
    try:
        return database.delete_learner(learner_id) > 0
    except (sqlite3.Error, OSError) as exc:
        return _error(exc).
