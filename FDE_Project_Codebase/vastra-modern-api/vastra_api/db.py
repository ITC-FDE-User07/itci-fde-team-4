from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from app import db as app_db


def connect():
    return app_db.connect()


def init_db(legacy_db: str | None = None) -> None:
    app_db.init_db(legacy_db)
    con = connect()
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS idempotency (
            key TEXT PRIMARY KEY,
            client TEXT NOT NULL,
            request_hash TEXT NOT NULL,
            status_code INTEGER,
            response TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_by TEXT NOT NULL,
            updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS planner_decisions (
            decision_id INTEGER PRIMARY KEY AUTOINCREMENT,
            row_id TEXT NOT NULL,
            list_date TEXT NOT NULL,
            method TEXT NOT NULL,
            action TEXT NOT NULL,
            reason_code TEXT,
            note TEXT,
            qty INTEGER NOT NULL,
            decided_by TEXT NOT NULL,
            decided_at TEXT NOT NULL
        );
        """
    )
    con.commit()
    con.close()


@contextmanager
def tx() -> Iterator:
    con = connect()
    try:
        con.execute("BEGIN IMMEDIATE")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()