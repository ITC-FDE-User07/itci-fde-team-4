template first:
# Vastra Modernization and Data Solution

This repository contains the Vastra legacy-commerce modernization demo and its Week 2 data and ML
workstreams. It is a synthetic local learning solution: SQLite and demo API keys are used in place
of production database and identity services.

## What the solution does

- **Demo hub and modern APIs:** The landing page links the legacy browser demo, API v1 workbench,
  Router API v2 docs and planner, service health, and the all-project test command. API v1 provides
  shared catalogue and pricing, stock events, audited overrides, idempotent checkout, and outbox events.
- **Legacy comparison:** A runnable monolith and browser UI preserve the original product, pricing,
	and checkout behavior so the modernization can be compared against it.
- **Data platform:** A contract-checked ingestion workflow builds raw, clean, and ready datasets,
	records failed rows, applies governance controls, and calculates data-fitness scores.
- **P2 stock-out risk:** A rule and decision-tree model are compared with a fairness/acceptance gate,
	explanations, a model card, and a planner-facing daily list.
- **Discovery evidence:** Synthetic tickets, incidents, requests, access reviews, and database logs
	support the problem-discovery work.

The landing page at `/` is the demo hub: it introduces the three service surfaces (legacy,
API v1, Router API v2), offers direct demo/docs links, shows API v1 health, summarizes modernization
changes, and provides a copyable test command. When API v1 is opened directly on port 8200, the
legacy and Router API v2 cards point to ports 8000 and 8300; through the gateway they stay under
the same origin.

## Solution structure

```text
.
|-- docker-compose.yml                  # Five services: gateway, legacy, partners, API v1, API v2
|-- README.md                           # Solution overview and run guide
|-- .env.example                        # Local service defaults
|-- FDE_Project_Codebase/
|   |-- gateway/nginx.conf               # Routes legacy, API v1, and API v2
|   |-- kubernetes/                      # Local Kubernetes manifests and image loader
|   |-- S1_Discovery_Logs_Aug-Oct_2026/  # Synthetic discovery evidence
|   |-- tools/run_week2_tests.ps1        # Modern API, data, and ML test runner
|   |-- vastra-legacy-lab/               # Monolith, partner stubs, legacy UI, and tests
|   |-- vastra-modern-api/
|   |   |-- app/                         # API v1, demo hub, and workbench
|   |   |-- routers/                     # Router API v2 endpoint groups
|   |   |-- vastra_api/                  # Shared DB, auth, pricing, stock, and partner adapters
|   |   `-- router_app.py                # Separate API v2 entrypoint
|   |-- vastra-data-platform/            # Contracts, ingestion, governance, and scorecard
|   `-- vastra-ml-p2/                    # Stock-out-risk workflows, notebook, and tests
`-- Test results/                        # Timestamped test logs and summaries
```

Key implementation areas:

| Area | Key paths | Purpose |
|---|---|---|
| Gateway and deployment | `docker-compose.yml`, `FDE_Project_Codebase/gateway/`, `FDE_Project_Codebase/kubernetes/` | Route and run the local services |
| Legacy service | `FDE_Project_Codebase/vastra-legacy-lab/app/` | Original monolith, browser test UI, and partner APIs |
| Modern APIs | `FDE_Project_Codebase/vastra-modern-api/app/`, `routers/`, `vastra_api/`, `tests/` | Existing API v1 plus separately deployed router API v2 |
| Data platform | `FDE_Project_Codebase/vastra-data-platform/vastra_data/`, `contracts/`, `sql/` | Load, validate, clean, publish, and govern data |
| ML P2 | `FDE_Project_Codebase/vastra-ml-p2/vastra_p2/`, `notebooks/` | Compare stock-out-risk approaches and produce planner lists |
| Discovery inputs | `FDE_Project_Codebase/S1_Discovery_Logs_Aug-Oct_2026/` | Synthetic business and system evidence |
| Test orchestration | `FDE_Project_Codebase/tools/run_week2_tests.ps1` | Run and collect logs for the three Week 2 suites |

## Run the demo with Docker Compose

This is the recommended way to run the integrated stack. Install and start Docker Desktop first.
From the repository root, optionally create the local environment file, then start the services:

```powershell
Copy-Item .env.example .env
docker --context default compose up --build -d
```

The stack starts the legacy monolith, partner stubs, modern API v1, router API v2, and NGINX gateway. The legacy
SQLite database is initialized on first startup; the legacy and modern databases persist in named
Docker volumes. If `.env` already exists, do not overwrite local settings with the copy command.

| Destination | URL |
|---|---|
| Demo hub / landing page | http://127.0.0.1:8080/ |
| Modern API workbench | http://127.0.0.1:8080/ui/ |
| OpenAPI docs | http://127.0.0.1:8080/docs |
| Router API v2 docs | http://127.0.0.1:8080/router-v2/docs |
| Router API v2 planner page | http://127.0.0.1:8080/router-v2/v1/planner/page |
| Modern API health | http://127.0.0.1:8080/v1/health |
| Legacy test UI | http://127.0.0.1:8080/legacy/test-ui/ |
| Gateway health | http://127.0.0.1:8080/health |

Stop the stack with `docker --context default compose down`. This retains database volumes;
`docker --context default compose down -v` also deletes them. If `8080` refuses connections,
check that Docker Desktop is running and that the gateway container is healthy:

```powershell
docker --context default compose ps
docker --context default compose logs gateway
```

The gateway URL is only available while the Compose or Kubernetes gateway is running.

## Run the services directly without Docker

Use this option if Docker is unavailable. From the repository root, create a shared environment and
install the service dependencies. The `.env` file supplies partner settings and the optional legacy
database path used by the modern API.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
pip install -r FDE_Project_Codebase\vastra-legacy-lab\requirements.txt
pip install -r FDE_Project_Codebase\vastra-modern-api\requirements.txt
```

Seed the legacy database **only on first setup**. This command recreates its tables and data, so do
not rerun it if you need to preserve local database contents:

```powershell
Set-Location FDE_Project_Codebase\vastra-legacy-lab
python -m app.db
```

Start each service in a separate PowerShell terminal. The partner stub is needed for checkout
flows; the monolith serves the direct legacy UI; and the modern API serves the hub and workbench.

```powershell
# Terminal 1: partner APIs
Set-Location FDE_Project_Codebase\vastra-legacy-lab
..\..\.venv\Scripts\python.exe -m uvicorn app.partners.stubs:app --host 127.0.0.1 --port 8100 --env-file ..\..\.env
```

```powershell
# Terminal 2: legacy monolith
Set-Location FDE_Project_Codebase\vastra-legacy-lab
..\..\.venv\Scripts\python.exe -m uvicorn app.monolith:app --host 127.0.0.1 --port 8000 --env-file ..\..\.env
```

```powershell
# Terminal 3: modern API and demo hub
Set-Location FDE_Project_Codebase\vastra-modern-api
..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8200 --env-file ..\..\.env
```

```powershell
# Terminal 4: router-based API v2
Set-Location FDE_Project_Codebase\vastra-modern-api
..\..\.venv\Scripts\python.exe -m uvicorn router_app:app --host 127.0.0.1 --port 8300 --env-file ..\..\.env
```

Open the hub at http://127.0.0.1:8200/. In direct mode, its Legacy Test UI link targets
http://127.0.0.1:8000/test-ui/. The direct workbench and docs are at
http://127.0.0.1:8200/ui/ and http://127.0.0.1:8200/docs. The router API v2 docs are at
http://127.0.0.1:8300/router-v2/docs. In gateway mode, use the Compose URLs above; the legacy route
is `/legacy/test-ui/` on port 8080 and the router API is under `/router-v2/`.

## Run the data and ML workstreams

The data platform can be run independently from its project directory. Install its package and run
the stages in order:

```powershell
Set-Location FDE_Project_Codebase\vastra-data-platform
..\..\.venv\Scripts\python.exe -m pip install -e .
..\..\.venv\Scripts\python.exe -m vastra_data init
..\..\.venv\Scripts\python.exe -m vastra_data simulate
..\..\.venv\Scripts\python.exe -m vastra_data load --source all
..\..\.venv\Scripts\python.exe -m vastra_data clean
..\..\.venv\Scripts\python.exe -m vastra_data ready
..\..\.venv\Scripts\python.exe -m vastra_data scorecard
```

The P2 package installs the data platform dependency from the neighboring directory. Its contest
and approval workflow is:

```powershell
Set-Location FDE_Project_Codebase\vastra-ml-p2
..\..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\..\.venv\Scripts\python.exe -m vastra_p2 contest
..\..\.venv\Scripts\python.exe -m vastra_p2 sign --by "<planner or model owner>"
..\..\.venv\Scripts\python.exe -m vastra_p2 daily-list
```

Use `python -m vastra_p2 explain <row_id>` to inspect a row, or open
`FDE_Project_Codebase/vastra-ml-p2/notebooks/P2_rule_vs_model.ipynb` for the notebook workflow.
Additional commands and project-specific details are in each subproject README.

## Run tests

From the repository root, run the three main Week 2 suites:

```powershell
.\FDE_Project_Codebase\tools\run_week2_tests.ps1
```

The script runs pytest in `vastra-modern-api`, `vastra-data-platform`, and `vastra-ml-p2`,
continues after an individual suite fails, and returns a non-zero exit code if any suite fails. It
stores a log per suite and `summary.txt` in a timestamped folder under `Test results`. It selects a
project `.venv`, then `FDE_Project_Codebase\.venv`, the repository `.venv`, or Python on `PATH`.
Install each project's dependencies before running the script.

The modern suite includes router-v2 registration, health/docs, auth, catalogue, idempotent checkout,
stock-event deduplication, and audited override tests in `vastra-modern-api/tests/test_router_api.py`.
The legacy characterization suite is separate:

```powershell
Set-Location FDE_Project_Codebase\vastra-legacy-lab
..\..\.venv\Scripts\python.exe -m pytest -q
```

## Deploy to local Kubernetes

With a local Kubernetes cluster enabled and `kubectl` configured, build/import the images, apply
the manifests, wait for the services, and forward the gateway:

```powershell
.\FDE_Project_Codebase\kubernetes\load-images.ps1
kubectl apply -f FDE_Project_Codebase\kubernetes\local-stack.yaml
kubectl rollout status deployment/partners -n vastra
kubectl rollout status deployment/legacy -n vastra
kubectl rollout status deployment/modern-api -n vastra
kubectl rollout status deployment/gateway -n vastra
kubectl port-forward -n vastra service/gateway 8081:8080
```

Use http://127.0.0.1:8081/ for the hub,
http://127.0.0.1:8081/legacy/test-ui/ for the legacy UI, and
http://127.0.0.1:8081/ui/ for the modern workbench. The API deployments are fixed at one replica
because the demo uses SQLite. Inspect resources with `kubectl get pods,services,pvc -n vastra`.
The current Kubernetes manifests do not yet deploy router API v2; it is available in the Compose
stack and direct-local setup described above. Use Compose or direct-local mode for the Router API v2
link in the landing page.
Removing the manifest also removes the namespace resources and PVC-backed local demo data:

```powershell
kubectl delete -f FDE_Project_Codebase\kubernetes\local-stack.yaml
```

## Further documentation

- [Modern API, architecture, and endpoint reference](FDE_Project_Codebase/vastra-modern-api/README.md)
- [Modern API session handoff](FDE_Project_Codebase/vastra-modern-api/SESSION-HANDOFF.md)
- [Legacy lab and evidence workflow](FDE_Project_Codebase/vastra-legacy-lab/README.md)
- [Data platform workflow](FDE_Project_Codebase/vastra-data-platform/README.md)
- [P2 model workflow](FDE_Project_Codebase/vastra-ml-p2/README.md)
- [Discovery evidence notes](FDE_Project_Codebase/S1_Discovery_Logs_Aug-Oct_2026/README.md)
