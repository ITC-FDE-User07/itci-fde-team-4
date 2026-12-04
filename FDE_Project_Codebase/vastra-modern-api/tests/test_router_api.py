from fastapi.testclient import TestClient

from router_app import app


def _client():
    return TestClient(app)


def test_router_api_has_separate_docs_and_health_routes():
    with _client() as client:
        assert client.get("/router-v2/health").json() == {
            "status": "ok",
            "service": "vastra-router-api",
            "version": "2.0",
        }
        assert client.get("/router-v2/docs").status_code == 200
        assert client.get("/router-v2/openapi.json").status_code == 200


def test_router_api_reads_catalogue_using_existing_demo_key():
    with _client() as client:
        response = client.get(
            "/router-v2/v1/products/SKU00003",
            headers={"X-API-Key": "vastra-web"},
        )

    assert response.status_code == 200
    assert response.json()["sku"] == "SKU00003"
    assert response.headers["etag"]


def test_router_api_rejects_catalogue_requests_without_key():
    with _client() as client:
        response = client.get("/router-v2/v1/products/SKU00003")

    assert response.status_code == 401


def test_router_checkout_replays_idempotent_response(monkeypatch):
    calls = {"charge": 0}

    async def courier_promise(pincode: str):
        return {"pincode": pincode, "delivery_days": 3, "estimated": False}

    async def charge(key: str, order_id: str, amount: int):
        calls["charge"] += 1
        return {"status": "success", "charge_id": "test-charge"}

    monkeypatch.setattr("routers.checkout.partners.courier_promise", courier_promise)
    monkeypatch.setattr("routers.checkout.partners.charge", charge)
    headers = {"X-API-Key": "vastra-web", "Idempotency-Key": "router-checkout-0001"}
    payload = {"sku": "SKU00003", "qty": 1, "channel": "web"}

    with _client() as client:
        first = client.post("/router-v2/v1/checkout", headers=headers, json=payload)
        replay = client.post("/router-v2/v1/checkout", headers=headers, json=payload)

    assert first.status_code == 201
    assert replay.status_code == 201
    assert replay.json()["idempotent_replay"] is True
    assert calls["charge"] == 1


def test_router_stock_events_ignore_duplicate_references():
    headers = {"X-API-Key": "vastra-warehouse"}
    payload = [{"sku": "SKU00003", "kind": "receipt", "qty": 2, "ref": "receipt-001"}]

    with _client() as client:
        first = client.post("/router-v2/v1/stock/events", headers=headers, json=payload)
        duplicate = client.post("/router-v2/v1/stock/events", headers=headers, json=payload)

    assert first.status_code == 202
    assert first.json()["applied"] == 1
    assert duplicate.json()["duplicates_ignored"] == 1


def test_router_price_override_is_audited_and_applied():
    headers = {"X-API-Key": "vastra-pos", "X-User": "store-manager"}

    with _client() as client:
        created = client.post(
            "/router-v2/v1/admin/price-overrides",
            headers=headers,
            json={"sku": "SKU00003", "store": "ST001", "price": 1800, "reason": "local match"},
        )
        quote = client.get(
            "/router-v2/v1/prices/SKU00003?store=ST001",
            headers={"X-API-Key": "vastra-web"},
        )
        audit = client.get("/router-v2/v1/admin/audit?entity=SKU00003", headers=headers)

    assert created.status_code == 201
    assert quote.status_code == 200
    assert quote.json()["unit_price"] == 1800
    assert audit.status_code == 200
    assert audit.json()[0]["detail"]["new_price"] == 1800