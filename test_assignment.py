import sqlite3
import threading

import pytest

import q1_books
import q2_scores
import q3_csv_import
from mock_scores_api import make_server


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")
    yield connection
    connection.close()


@pytest.fixture
def scores_url():
    server = make_server(port=0)  # any free port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/scores"
    server.shutdown()
    server.server_close()


def test_book_without_author_or_year():
    book = q1_books.parse_book({"key": "/works/1", "title": "Untitled"})
    assert (book["author"], book["year"]) == ("Unknown", None)


def test_saving_books_twice_updates_them(db):
    book = {"api_key": "/works/1", "title": "Old", "author": "A", "year": 2001}
    q1_books.save_books(db, [book])
    q1_books.save_books(db, [{**book, "title": "New"}])
    assert q1_books.load_books(db) == [("New", "A", 2001)]


def test_averages_over_http(scores_url, tmp_path):
    per_student, overall = q2_scores.averages(q2_scores.fetch_scores(scores_url))
    assert per_student["Asha"] == 84
    assert per_student["Kabir"] == 49.5  # two scores, the missed test is not a zero
    assert overall == pytest.approx(1044 / 14)
    chart = tmp_path / "chart.png"
    q2_scores.draw_chart(per_student, overall, chart)
    assert chart.read_bytes().startswith(b"\x89PNG")


def test_no_scores_is_an_error():
    with pytest.raises(ValueError):
        q2_scores.averages([])


def test_csv_import(db):
    users, problems = q3_csv_import.read_users("users.csv")
    assert problems == [(6, "name is empty"), (7, "email is not valid")]
    assert q3_csv_import.save_users(db, users) == 4  # rohan.das is in the file twice
    assert q3_csv_import.save_users(db, users) == 0
    names = [name for (name,) in db.execute("SELECT name FROM users ORDER BY id")]
    assert names == ["Asha Verma", "Rohan Das", "Iyer, Meena", "Robert'); DROP TABLE users;--"]


def test_csv_without_email_column(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("name\nAsha\n")
    with pytest.raises(ValueError, match="email"):
        q3_csv_import.read_users(path)
