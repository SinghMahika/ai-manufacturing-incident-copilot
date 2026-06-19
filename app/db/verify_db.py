"""Quick sanity check for the Incident Copilot database.

Connects to the SQLite database, prints the total number of incidents, and
prints the first 5 incidents.

Usage:
    python -m app.db.verify_db
    python -m app.db.verify_db --db data/incidents.db
"""

import argparse
import sqlite3
from pathlib import Path

from app.db.init_db import DEFAULT_DB_PATH


def verify_db(db_path: Path) -> None:
    if not db_path.exists():
        raise SystemExit(
            f"Database not found at {db_path}. "
            f"Run `python -m app.db.init_db` and `python -m app.db.load_data` first."
        )

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row

        total = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
        print(f"Total incidents: {total}")

        rows = conn.execute(
            """
            SELECT id, machine_id, description, resolution
            FROM incidents
            ORDER BY id
            LIMIT 5
            """
        ).fetchall()

    print("\nFirst 5 incidents:")
    if not rows:
        print("  (none)")
        return

    for row in rows:
        print(
            f"  [{row['id']}] {row['machine_id']}: {row['description']} "
            f"-> {row['resolution']}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify the Incident Copilot database.")
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=f"Path to the SQLite database file (default: {DEFAULT_DB_PATH}).",
    )
    args = parser.parse_args()

    verify_db(args.db)


if __name__ == "__main__":
    main()
