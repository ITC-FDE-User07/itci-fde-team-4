from __future__ import annotations

import datetime as dt
import json
import uuid

from vastra_api import db
from vastra_api.security import Principal


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def active_override(con, sku: str, store: str | None):
    if not store:
        return None
    return con.execute(
        "SELECT price FROM price_overrides WHERE sku=? AND store_id=? AND expires_at>? "
        "ORDER BY id DESC LIMIT 1",
        (sku, store, _now()),
    ).fetchone()


def record(con, who: Principal, action: str, entity: str, detail: dict, request_id: str) -> None:
    sku, _, store = entity.partition("@")
    con.execute(
        "INSERT INTO audit_log (actor, action, sku, store_id, reason, request_id, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (who.actor, action, sku or None, store or None, json.dumps(detail), request_id, _now()),
    )


def emit(con, event_type: str, payload: dict, actor: str = "system") -> None:
    con.execute(
        "INSERT INTO outbox (event_id, event_type, payload, published, created_at) VALUES (?, ?, ?, 0, ?)",
        (str(uuid.uuid4()), event_type, json.dumps({**payload, "actor": actor}), _now()),
    )