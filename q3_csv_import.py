"""Import users (name, email) from a CSV file into SQLite.

    python q3_csv_import.py users.csv

Bad rows are skipped and reported by line number. Importing the same file twice adds nothing new.
"""

import argparse
import csv
import re
import sqlite3
import sys
from contextlib import closing

# A sanity check only. The real proof that an address works is a confirmation mail.
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
)
"""


def read_users(path):
    """Return (users, problems). A user is (name, email), a problem is (line number, reason)."""
    users, problems = [], []
    # utf-8-sig also accepts the invisible marker that Excel puts at the start of a CSV file.
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = {"name", "email"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"missing column(s): {', '.join(sorted(missing))}")
        for row in reader:
            name = (row["name"] or "").strip()
            email = (row["email"] or "").strip().lower()
            if not name:
                problems.append((reader.line_num, "name is empty"))
            elif not EMAIL.fullmatch(email):
                problems.append((reader.line_num, "email is not valid"))
            else:
                users.append((name, email))
    return users, problems


def save_users(connection, users):
    """Insert all users in one transaction and return how many were new."""
    with connection:
        connection.execute(SCHEMA)
        before = connection.total_changes
        # Placeholders, never string formatting: a CSV file is untrusted input.
        connection.executemany(
            "INSERT INTO users (name, email) VALUES (?, ?) ON CONFLICT (email) DO NOTHING", users
        )
        return connection.total_changes - before


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv_file")
    parser.add_argument("--db", default="users.db")
    args = parser.parse_args()

    try:
        users, problems = read_users(args.csv_file)
    except (OSError, ValueError) as error:
        sys.exit(f"Could not read {args.csv_file}: {error}")

    with closing(sqlite3.connect(args.db)) as connection:
        added = save_users(connection, users)

    print(f"Added {added}, already present {len(users) - added}, skipped {len(problems)}")
    for line, reason in problems:
        print(f"  line {line}: {reason}")


if __name__ == "__main__":
    main()
