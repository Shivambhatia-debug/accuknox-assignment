"""Fetch books from a REST API, store them in SQLite and print what was stored.

    python q1_books.py --query "computer security" --limit 10
"""

import argparse
import sqlite3
import sys
from contextlib import closing

import requests

API_URL = "https://openlibrary.org/search.json"

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    api_key TEXT PRIMARY KEY,
    title   TEXT NOT NULL,
    author  TEXT NOT NULL,
    year    INTEGER
)
"""

# Running the script twice updates a book instead of adding it again.
UPSERT = """
INSERT INTO books (api_key, title, author, year)
VALUES (:api_key, :title, :author, :year)
ON CONFLICT (api_key) DO UPDATE SET
    title = excluded.title, author = excluded.author, year = excluded.year
"""


def fetch_books(query, limit, url=API_URL):
    params = {"q": query, "limit": limit, "fields": "key,title,author_name,first_publish_year"}
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    items = response.json()["docs"]
    return [parse_book(item) for item in items if item.get("key") and item.get("title")]


def parse_book(item):
    return {
        "api_key": item["key"],
        "title": item["title"],
        "author": ", ".join(item.get("author_name") or ["Unknown"]),
        "year": item.get("first_publish_year"),  # stays NULL when the API has no year
    }


def save_books(connection, books):
    with connection:  # one transaction: all books or none
        connection.execute(SCHEMA)
        connection.executemany(UPSERT, books)


def load_books(connection):
    query = "SELECT title, author, year FROM books ORDER BY year, title"
    return connection.execute(query).fetchall()


def shorten(text, width):
    return text if len(text) <= width else text[: width - 3] + "..."


def print_books(rows):
    print(f"{'Year':<6}{'Title':<46}Author")
    print("-" * 84)
    for title, author, year in rows:
        print(f"{year or '-':<6}{shorten(title, 44):<46}{shorten(author, 32)}")
    print(f"\n{len(rows)} books in the database")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--query", default="computer security")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--db", default="books.db")
    args = parser.parse_args()

    try:
        books = fetch_books(args.query, args.limit)
    except requests.RequestException as error:
        sys.exit(f"Could not fetch books: {error}")

    with closing(sqlite3.connect(args.db)) as connection:
        save_books(connection, books)
        print_books(load_books(connection))


if __name__ == "__main__":
    main()
