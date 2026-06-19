"""SQLite connection helpers for the Incident Copilot API.

Provides a single place to open connections to the database, with the row
factory configured so query results behave like dictionaries.
"""

import sqlite3
from pathlib import Path

from app.db.init_db import DEFAULT_DB_PATH


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection with dict-like rows."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def get_db():
    """FastAPI dependency that yields a connection and closes it afterwards."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
