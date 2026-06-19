"""Load incidents from a CSV file into the SQLite database.

Reads data/incidents.csv (columns: id, machine_id, description, resolution)
and inserts the rows into the `incidents` table.

The CSV's explicit `id` is preserved so the relational record keeps a stable,
traceable identifier. Loading is idempotent: rows are upserted by id via
INSERT OR REPLACE, so re-running won't create duplicates.

The database schema is ensured first (via init_db), so this can be run on a
fresh checkout. Embedding/vector-store population is a separate task and is
intentionally not done here.

Usage:
    python -m app.db.load_data
    python -m app.db.load_data --csv data/incidents.csv --db data/incidents.db
"""

import argparse
import csv
import sqlite3
from pathlib import Path

from app.db.init_db import DEFAULT_DB_PATH, REPO_ROOT, init_db

DEFAULT_CSV_PATH = REPO_ROOT / "data" / "incidents.csv"

REQUIRED_COLUMNS = {"id", "machine_id", "description", "resolution"}


def load_data(csv_path: Path, db_path: Path) -> int:
    """Load incidents from `csv_path` into `db_path`. Returns rows loaded."""
    # Make sure the schema exists before loading.
    init_db(db_path)

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(
                f"{csv_path} is missing required column(s): {sorted(missing)}"
            )

        rows = [
            (
                int(row["id"]),
                row["machine_id"].strip(),
                row["description"].strip(),
                row["resolution"].strip(),
            )
            for row in reader
        ]

    with sqlite3.connect(db_path) as conn:
        conn.executemany(
            """
            INSERT OR REPLACE INTO incidents (id, machine_id, description, resolution)
            VALUES (?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()

    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Load incidents CSV into SQLite.")
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV_PATH,
        help=f"Path to the incidents CSV (default: {DEFAULT_CSV_PATH}).",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=f"Path to the SQLite database file (default: {DEFAULT_DB_PATH}).",
    )
    args = parser.parse_args()

    count = load_data(args.csv, args.db)
    print(f"Loaded {count} incident(s) from {args.csv} into {args.db}")


if __name__ == "__main__":
    main()
