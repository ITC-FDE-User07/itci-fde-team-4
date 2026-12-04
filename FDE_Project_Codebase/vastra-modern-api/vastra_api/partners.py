from __future__ import annotations

import os

import httpx


PARTNERS_URL = os.getenv("VASTRA_PARTNERS_URL", "http://127.0.0.1:8100")


async def courier_promise(pincode: str) -> dict:
    try:
        async with httpx.AsyncClient(base_url=PARTNERS_URL, timeout=httpx.Timeout(0.8)) as client:
            response = await client.get("/courier/promise", params={"pincode": pincode})
            response.raise_for_status()
            return {**response.json(), "estimated": False}
    except httpx.HTTPError:
        return {"pincode": pincode, "delivery_days": 5, "estimated": True}


async def charge(key: str, order_id: str, amount: int) -> dict:
    try:
        async with httpx.AsyncClient(base_url=PARTNERS_URL, timeout=httpx.Timeout(3.0)) as client:
            response = await client.post(
                "/payment/charge",
                json={"order_ref": order_id, "amount": amount},
                headers={"Idempotency-Key": key},
            )
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError:
        return {"status": "failed", "reason": "gateway_timeout"}