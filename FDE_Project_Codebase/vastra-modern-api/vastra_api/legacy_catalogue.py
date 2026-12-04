from __future__ import annotations

import sqlite3

from pydantic import BaseModel

from vastra_api import db


class LegacyUnavailable(Exception):
    pass


class Product(BaseModel):
    sku: str
    name: str
    category: str | None = None
    base_price: int
    sale_price: int | None = None
    sale_ends_utc: str | None = None
    member_discount_pct: int = 0


def get_product(sku: str) -> Product | None:
    con = db.connect()
    try:
        row = con.execute("SELECT * FROM products WHERE sku=?", (sku,)).fetchone()
    except sqlite3.Error as error:
        raise LegacyUnavailable("product catalogue is unavailable") from error
    finally:
        con.close()
    return Product.model_validate(dict(row)) if row else None


def list_products(category: str | None, limit: int, offset: int) -> list[Product]:
    con = db.connect()
    try:
        if category:
            rows = con.execute(
                "SELECT * FROM products WHERE category=? ORDER BY sku LIMIT ? OFFSET ?",
                (category, limit, offset),
            ).fetchall()
        else:
            rows = con.execute("SELECT * FROM products ORDER BY sku LIMIT ? OFFSET ?", (limit, offset)).fetchall()
    except sqlite3.Error as error:
        raise LegacyUnavailable("product catalogue is unavailable") from error
    finally:
        con.close()
    return [Product.model_validate(dict(row)) for row in rows]