"""SQLite helpers for the local trading journal.

This module intentionally uses only Python's standard library. That keeps the
first version portable: one folder, one database file, no cloud dependency.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "trading_journal.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def connect() -> sqlite3.Connection:
    """Open the journal database and return rows as dictionary-like objects.

    Beginner explanation:
    SQLite returns each row as a tuple by default, like ``row[0]`` and
    ``row[1]``. Setting ``row_factory`` lets the rest of the app read values by
    column name, like ``row["ticker"]``. That is easier to understand and less
    likely to break if the SELECT column order changes.
    """
    DATA_DIR.mkdir(exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    """Create database tables if they do not already exist.

    Technical term:
    This is called applying a database schema. The schema is the blueprint for
    tables, columns, constraints, and relationships.
    """
    with connect() as connection:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def fetch_all(query: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    """Run a SELECT query and return all rows."""
    with connect() as connection:
        return connection.execute(query, params).fetchall()


def fetch_one(query: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
    """Run a SELECT query and return one row, or None if there is no match."""
    with connect() as connection:
        return connection.execute(query, params).fetchone()


def execute(query: str, params: tuple[Any, ...] = ()) -> int:
    """Run an INSERT/UPDATE/DELETE query and return the affected row id.

    Important habit:
    Values go through ``params`` instead of being pasted into the SQL string.
    That pattern is called a parameterized query. It prevents messy quoting bugs
    and is the standard defense against SQL injection.
    """
    with connect() as connection:
        cursor = connection.execute(query, params)
        connection.commit()
        return int(cursor.lastrowid)
