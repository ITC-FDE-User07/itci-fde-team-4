from __future__ import annotations

import datetime as dt
import json
import sqlite3

from vastra_api import config, db
from vastra_api.audit import emit


class OutOfStock(Exception):
    pass


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def get(sku: str) -> dict | None:
    con = db.connect()
    try:
        row = con.execute("SELECT sku, qty, updated_at FROM stock WHERE sku=?", (sku,)).fetchone()
    finally:
        con.close()
    return {"sku": row["sku"], "available": row["qty"], "updated_at": row["updated_at"]} if row else None


def reserve(con, sku: str, qty: int) -> None:
    row = con.execute("SELECT qty FROM stock WHERE sku=?", (sku,)).fetchone()
    if row is None or row["qty"] < qty:
        raise OutOfStock(sku)
    con.execute("UPDATE stock SET qty=?, updated_at=? WHERE sku=?", (row["qty"] - qty, _now(), sku))


def release(sku: str, qty: int) -> None:
    with db.tx() as con:
        con.execute("UPDATE stock SET qty=qty+?, updated_at=? WHERE sku=?", (qty, _now(), sku))


def commit_sale(con, sku: str, qty: int, order_id: str, actor: str) -> None:
    con.execute(
        "INSERT OR IGNORE INTO stock_events (event_id, sku, delta, reason, actor, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (f"sale:{order_id}", sku, -qty, "checkout", actor, _now()),
    )


def apply_event(sku: str, delta: int, kind: str, client: str, ref: str, actor: str, location: str | None):
    event_id = f"{client}:{ref}"
    with db.tx() as con:
        existing = con.execute("SELECT 1 FROM stock_events WHERE event_id=?", (event_id,)).fetchone()
        if existing:
            return {"applied": False}
        row = con.execute("SELECT qty FROM stock WHERE sku=?", (sku,)).fetchone()
        if row is None:
            return {"applied": False, "unknown_sku": True}
        qty = row["qty"] + delta
        if qty < 0:
            raise OutOfStock(sku)
        con.execute("UPDATE stock SET qty=?, updated_at=? WHERE sku=?", (qty, _now(), sku))
        con.execute(
            "INSERT INTO stock_events (event_id, sku, delta, reason, actor, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (event_id, sku, delta, json.dumps({"kind": kind, "location": location, "reference": ref}), actor, _now()),
        )
        emit(con, "stock.changed", {"sku": sku, "qty": qty, "event_id": event_id}, actor)
    return {"applied": True}


def bootstrap_from_legacy() -> int:
    legacy_path = __import__("os").getenv("VASTRA_LEGACY_DB")
    if not legacy_path:
        return 0
    try:
        legacy = sqlite3.connect(f"file:{legacy_path}?mode=ro", uri=True)
        rows = legacy.execute("SELECT sku, qty FROM stock_copy").fetchall()
    except sqlite3.Error as error:
        raise RuntimeError("legacy stock copy is unavailable") from error
    finally:
        if "legacy" in locals():
            legacy.close()
    with db.tx() as con:
        existing = con.execute("SELECT COUNT(*) FROM stock").fetchone()[0]
        if existing:
            return 0
        con.executemany(
            "INSERT OR IGNORE INTO stock (sku, qty, updated_at) VALUES (?, ?, ?)",
            [(sku, qty, _now()) for sku, qty in rows],
        )
    return len(rows)