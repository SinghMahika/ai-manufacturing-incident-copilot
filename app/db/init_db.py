"""Initialize the Incident Copilot SQLite database.

Creates the database file and applies schema.sql. This is idempotent: the
schema uses CREATE TABLE/INDEX IF NOT EXISTS, so re-running it is safe and
will not drop or overwrite existing data.

Loading sample incidents is a separate task and is intentionally not done here.

Usage:
    python -m app.db.init_db
    python -m app.db.init_db --db data/incidents.db
"""

import argparse
import sqlite3
from pathlib import Path

# app/db/init_db.py -> repo root is two levels up from this file's directory.
REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
DEFAULT_DB_PATH = REPO_ROOT / "data" / "incidents.db"


def init_db(db_path: Path, schema_path: Path = SCHEMA_PATH) -> None:
    """Create `db_path` (and parent dirs) and apply the schema."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = schema_path.read_text()

    with sqlite3.connect(db_path) as conn:
        # Enforce foreign keys for any future schema additions.
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize the Incident Copilot database.")
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=f"Path to the SQLite database file (default: {DEFAULT_DB_PATH}).",
    )
    args = parser.parse_args()

    init_db(args.db)
    print(f"Initialized database at {args.db} using {SCHEMA_PATH}")


if __name__ == "__main__":
    main()
