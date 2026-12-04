from __future__ import annotations

import os
import uuid
import datetime as dt

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse

from routers import catalogue, checkout, planner, stock_admin
from vastra_api.db import init_db


API_PREFIX = "/router-v2"
app = FastAPI(
    title="Vastra Router API v2",
    version="2.0",
    docs_url=f"{API_PREFIX}/docs",
    redoc_url=f"{API_PREFIX}/redoc",
    openapi_url=f"{API_PREFIX}/openapi.json",
)

for router in (catalogue.router, checkout.router, planner.router, stock_admin.router):
    app.include_router(router, prefix=API_PREFIX)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    request.state.request_id = request_id
    started = dt.datetime.now(dt.timezone.utc)
    response = await call_next(request)
    elapsed = (dt.datetime.now(dt.timezone.utc) - started).total_seconds() * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["Server-Timing"] = f"router-v2;dur={elapsed:.1f}"
    return response


@app.get(f"{API_PREFIX}/", include_in_schema=False)
def home():
    return RedirectResponse(url=f"{API_PREFIX}/docs")


@app.get(f"{API_PREFIX}/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "vastra-router-api", "version": "2.0"}


@app.on_event("startup")
def startup() -> None:
    init_db(os.getenv("VASTRA_LEGACY_DB"))