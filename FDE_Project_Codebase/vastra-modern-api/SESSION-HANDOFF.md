# Vastra Modern APIs — Session Handoff

Updated: 2026-12-04

## Week 2 automated tests

The root README documents the Week 2 test runner:
`FDE_Project_Codebase/tools/run_week2_tests.ps1`. Run it from the repository root in Windows
PowerShell. It runs pytest for the modern APIs, data platform, and ML P2 packages, saving
timestamped logs and a summary under the root `Test results` folder. The legacy characterization
suite is run separately from its project directory.

Latest verified totals: modern APIs **31 passed**, data platform **19 passed**, ML P2 **8 passed**,
and legacy **8 passed**. The result logs are local test output under `Test results`.

## Goal and current state

The workspace contains the legacy ecommerce lab, the original modern API v1, and a separately
deployable router-based API v2. Both modern APIs share the same SQLite database and partner stub,
but v2 is isolated under `/router-v2/` so v1 paths and behavior remain intact. The root Compose
stack now has five services: partner stub, legacy monolith, API v1, router API v2, and NGINX gateway.
The landing page is served by API v1 at `/` and links to the legacy UI, v1 workbench/docs, v2 docs
and planner page, modernization summary, health status, and test command.

The Kubernetes manifests still deploy the original four-service stack (gateway, legacy, partners,
API v1); Router API v2 has not yet been added to Kubernetes. The comprehensive run instructions
are in the root [README](../../README.md), and API details are in [README.md](./README.md).

The comprehensive setup and architecture guide is in [README.md](./README.md).

## Local service addresses

When the local services are running:

| Service | Address |
|---|---|
| NGINX gateway | `http://127.0.0.1:8080` |
| Demo hub / landing page through gateway | `http://127.0.0.1:8080/` |
| Modern API workbench (through gateway) | `http://127.0.0.1:8080/ui/` |
| Modern API docs (through gateway) | `http://127.0.0.1:8080/docs` |
| Router API v2 docs (through gateway) | `http://127.0.0.1:8080/router-v2/docs` |
| Router API v2 planner page (through gateway) | `http://127.0.0.1:8080/router-v2/v1/planner/page` |
| Legacy test page (through gateway) | `http://127.0.0.1:8080/legacy/test-ui/` |
| Partner stubs | `http://127.0.0.1:8100` |
| Legacy monolith | `http://127.0.0.1:8000` |
| Legacy browser test page | `http://127.0.0.1:8000/test-ui/` |
| Modern API | `http://127.0.0.1:8200` |
| Demo hub / landing page (direct) | `http://127.0.0.1:8200/` |
| Modern API workbench | `http://127.0.0.1:8200/ui/` |
| Modern OpenAPI docs | `http://127.0.0.1:8200/docs` |
| Router API v2 | `http://127.0.0.1:8300` |
| Router API v2 docs (direct) | `http://127.0.0.1:8300/router-v2/docs` |
| Router API v2 planner page (direct) | `http://127.0.0.1:8300/router-v2/v1/planner/page` |

Start all five Compose services from the repository root with
`docker --context default compose up --build -d`; stop them with
`docker --context default compose down`. SQLite data is retained in named volumes.

## Implementation map

- `vastra-legacy-lab/app/monolith.py`: legacy endpoints and JSON landing route.
- `vastra-legacy-lab/app/static/index.html`: test page for legacy product page, app price, and checkout.
- `vastra-legacy-lab/tests/test_legacy_characterisation.py`: legacy characterization and UI checks.
- `vastra-modern-api/app/main.py`: modern API routes, pricing, access roles, stock movements, overrides, outbox, checkout.
- `vastra-modern-api/app/db.py`: API schema and initial read-only bootstrap from legacy SQLite.
- `vastra-modern-api/app/static/portal.html`: demo hub with legacy, API v1, and Router API v2 navigation, health status, change summary, and test command.
- `vastra-modern-api/router_app.py`: separate Router API v2 FastAPI entrypoint, docs, request context, and startup.
- `vastra-modern-api/routers/`: catalogue/pricing, checkout, planner, stock/admin, audit, and integration route groups.
- `vastra-modern-api/vastra_api/`: compatibility adapters that bind router handlers to the existing SQLite schema, demo auth keys, pricing, stock, audit, and partner stubs.
- `vastra-modern-api/tests/test_router_api.py`: Router API v2 route, auth, checkout idempotency, stock deduplication, and override/audit tests.
- `vastra-modern-api/app/static/index.html`: modern browser test workbench and smoke tests.
- `docker-compose.yml`: local five-service container stack, health checks, shared modern database, and persistent volumes.
- `kubernetes/local-stack.yaml`: namespace-scoped deployments, services, health probes, config maps, and persistent claims for a local Kubernetes cluster.
- `kubernetes/load-images.ps1`: builds the local app images and imports them into Docker Desktop Kubernetes containerd.
- `vastra-legacy-lab/Dockerfile`, `vastra-modern-api/Dockerfile`: images for the legacy/partner services and both modern APIs.
- `gateway/nginx.conf`: NGINX routes `/legacy/`, `/v1/`, `/ui/`, and `/router-v2/`, plus docs and health.
- `.env.example` and root `.gitignore`: local partner tuning template and exclusion of local environment/bytecode files.
- `vastra-modern-api/tests/conftest.py`: shared isolated product/database fixture for focused API tests.
- `vastra-modern-api/tests/test_*.py`: separate test programs for health, UI, catalogue, pricing, stock, overrides, outbox, and checkout.
- `vastra-modern-api/demo.py`: sample quote and idempotent retry client.
- `vastra-modern-api/README.md`: full local setup, architecture, API contracts, examples, tests and limitations.
- `vastra-modern-api/LEGACY-VS-MODERN.md`: compact old/new comparison with code snippets.
- `vastra-modern-api/MIGRATION.md`: proposed migration and rollback sequence.

## Validation completed

- Latest full run: modern API and Router API v2 **31 passed**, data platform **19 passed**, ML P2 **8 passed**, and legacy characterization **8 passed**.
- Router-specific coverage includes docs/health, catalogue auth and response, idempotent checkout replay, stock-event deduplication, and audited store override pricing.
- Direct browser preview confirmed the demo hub at `http://127.0.0.1:8200/`, its Router API v2 card targeting port 8300, and Swagger at `http://127.0.0.1:8300/router-v2/docs`.
- The direct legacy UI at `http://127.0.0.1:8000/test-ui/` and partner stub at port 8100 were also running during local preview.
- `docker compose config --quiet` and `git diff --check` passed.
- Docker's Linux engine named pipe was unavailable during the latest session, so the five-service Compose stack and gateway route on port 8080 were not live-tested in this session. The direct services were started instead.
- Kubernetes manifests currently deploy the original four-service stack only; Router API v2 has not been added to the Kubernetes deployment.

## Design section 2.3: pricing example and proof

The document example uses base ₹2,000, active sale ₹1,600, coupon 10%, and member discount 10%.
Expected legacy outputs are website ₹1,296, app ₹1,440, and POS ₹1,600. The modern pricing policy
returns ₹1,296 for web, app, and POS by applying coupon to sale price first, then the member
discount: ₹1,600 → ₹1,440 → ₹1,296.

Automated proof uses a fixed test product with those prices and a future sale expiry:

```powershell
cd FDE_Project_Codebase\vastra-legacy-lab
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_legacy_characterisation.py -k "three_pricing_copies or sale_ends_later"

cd ..\vastra-modern-api
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_pricing_policy.py -k documented_price
```

The legacy assertions check the exact channel totals and the app's late sale-end behavior. The
modern parameterized test calls `/v1/prices/SKU00003` with each of `vastra-web`, `vastra-app`, and
`vastra-pos`, then verifies the same ₹1,296 and the sale/coupon/member breakdown. The locally
seeded SKU can have different price data, so it is not the fixture for proving the document's
exact numbers. More detail is in [LEGACY-VS-MODERN.md](./LEGACY-VS-MODERN.md).

## Known limitations to address before production

1. Demo API keys are hard-coded; use a real identity provider and managed secret storage.
2. The API uses SQLite; migrate to PostgreSQL and verify concurrency/locking semantics.
3. Crashed in-progress checkouts are rejected for manual reconciliation; no automatic recovery
   workflow exists for reservations or ambiguous payment results.
4. The local payment stub ignores the forwarded idempotency key; validate provider behavior before
   enabling automated payment retries.
5. Courier and payment are sequential; consider parallel orchestration only if business
   dependencies and payment/reservation semantics allow it.
6. Outbox events are readable by polling, but there is no publisher/acknowledgment process.
7. Legacy-to-modern product/stock import is an initial copy only. Define reconciliation and a
   single-writer cutover policy before migrating live traffic.
8. Coupon/member discount order is the current demonstration policy and needs pricing approval.
9. Browser checkout controls are state-changing and should only be used with local test services.

## Suggested next continuation steps

- Decide whether Router API v2 should also be added to Kubernetes; Compose and direct-local modes already include it.
- Keep the API v1 and Router API v2 schemas, auth grants, and persistence behavior aligned as the v2 route groups evolve.
- Re-run the root test runner and separate legacy suite after changes; current totals are recorded above.
- Define and implement an operator reconciliation workflow for persisted in-progress checkouts.
- Decide and verify the real payment provider's idempotency and payment-status lookup behavior
  before attempting automated recovery.
- Replace `on_event("startup")` with a FastAPI lifespan handler to clear the current deprecation warning.
- Review the checkout example/UI: the modern API requires a `coupon_pct` and member value; keep the
  pricing and checkout inputs clearly synchronized.
- Confirm production pricing policy, stock ownership, operational rollback, and monitoring requirements.
- Revisit `MIGRATION.md` stage gates and traffic percentages with the Vastra teams before treating
  the plan as committed delivery dates.
- For Kubernetes hands-on use, build the local images and apply
  `FDE_Project_Codebase/kubernetes/local-stack.yaml` using the steps in the README; keep the
  SQLite-backed APIs at one replica. Re-run the image helper if the Docker Desktop cluster resets.

## Test programs and commands

The modern tests are separate, independently runnable programs. They share the clean temporary
database and product fixture in `tests/conftest.py`; external services are mocked where checkout
needs them. The legacy suite is separate and checks the old behavior (including its intentional
defects).

| Program | Cases covered |
|---|---|
| `test_service_health.py` | Health endpoint returns service status |
| `test_api_workbench.py` | Landing page and browser test workbench are served; demo links are present |
| `test_catalogue_api.py` | API-key requirement, product response, ETag and cache headers |
| `test_pricing_policy.py` | Exact documented sale/coupon/member breakdown is consistent for web/app/POS; quantity total; price role |
| `test_stock_ledger.py` | Stock update, duplicate event retry, negative inventory rejection, role enforcement |
| `test_price_overrides.py` | Named audit, store-scoped override, default price unaffected, role enforcement |
| `test_outbox_events.py` | Stock update produces integration event; ERP role required |
| `test_checkout.py` | Idempotency key validation, completed retry, concurrent retry rejection, restart persistence, mismatched/stale key rejection, oversell rejection, successful order outbox event, payment failure stock release, courier fallback |
| `test_router_api.py` | Router-v2 docs/health, catalogue auth, checkout idempotency, stock deduplication, store override and audit |
| Legacy `test_legacy_characterisation.py` | Legacy channel pricing differences and timezone defect, root/test-page routes, sequential checkout trace, stale stock copy and duplicate payment behavior |

Run the complete modern suite or an individual test program from the repository root, using the
existing `.venv`:

```powershell
cd FDE_Project_Codebase\vastra-modern-api
..\..\.venv\Scripts\python.exe -m pytest -q tests
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_service_health.py
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_api_workbench.py
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_router_api.py
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_catalogue_api.py
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_pricing_policy.py
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_stock_ledger.py
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_price_overrides.py
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_outbox_events.py
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_checkout.py

cd ..\vastra-legacy-lab
..\..\.venv\Scripts\python.exe -m pytest -q tests\test_legacy_characterisation.py
```

Most recently verified totals: modern APIs **31 passed**, data platform **19 passed**, ML P2 **8 passed**,
and legacy **8 passed**. Pytest reports existing FastAPI/Starlette and pandas deprecation warnings;
they do not fail the tests.
