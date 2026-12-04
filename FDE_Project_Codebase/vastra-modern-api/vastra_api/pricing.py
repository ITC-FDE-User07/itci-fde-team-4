from __future__ import annotations

import datetime as dt

from pydantic import BaseModel

from vastra_api.legacy_catalogue import Product


class PriceStep(BaseModel):
    step: str
    amount: int
    pct: int | None = None


class Quote(BaseModel):
    sku: str
    unit_price: int
    currency: str = "INR"
    breakdown: list[PriceStep]
    policy_version: str = "v2-router"


def quote(product: Product, coupon_pct: int, member: bool, override=None) -> Quote:
    unit = product.base_price
    breakdown: list[PriceStep] = []
    if product.sale_price is not None and product.sale_ends_utc:
        try:
            sale_end = dt.datetime.fromisoformat(product.sale_ends_utc)
            if sale_end.tzinfo is None:
                sale_end = sale_end.replace(tzinfo=dt.timezone.utc)
            if dt.datetime.now(dt.timezone.utc) < sale_end:
                unit = product.sale_price
                breakdown.append(PriceStep(step="sale", amount=unit))
        except ValueError:
            pass
    if coupon_pct:
        unit = round(unit * (100 - coupon_pct) / 100)
        breakdown.append(PriceStep(step="coupon", amount=unit, pct=coupon_pct))
    if member:
        unit = round(unit * (100 - product.member_discount_pct) / 100)
        breakdown.append(PriceStep(step="member", amount=unit, pct=product.member_discount_pct))
    if override:
        unit = int(override["price"])
        breakdown.append(PriceStep(step="store_override", amount=unit))
    return Quote(sku=product.sku, unit_price=unit, breakdown=breakdown)