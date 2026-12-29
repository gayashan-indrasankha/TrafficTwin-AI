# TrafficTwin AI

A web app that shows recorded traffic, forecasts speed and flow 15, 30 and 60 minutes ahead, and tests road closures with the SUMO simulator and a trained ML surrogate. It is a university Applied Machine Learning group project by Gayashan, Lasal, Yasith, Hesara and Pasindu.

**Status:** in development. The frontend shell and the backend skeleton are available; the modules are still being built.

## Set up

You need Git, **Python 3.11** (other versions are refused) and **Node 24** for the frontend.

### Windows (PowerShell)

```powershell
git clone https://github.com/gayashan-indrasankha/TrafficTwin-AI.git
cd TrafficTwin-AI
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev,cv]"
.venv\Scripts\python -m pytest
```

### macOS

```bash
git clone https://github.com/gayashan-indrasankha/TrafficTwin-AI.git
cd TrafficTwin-AI
python3.11 -m venv .venv
.venv/bin/python -m pip install -e ".[dev,cv]"
.venv/bin/python -m pytest
```

All tests should pass. Tests that need SUMO are skipped when it is not installed. To run them too, install it with `.venv\Scripts\python -m pip install eclipse-sumo==1.29.0`, and put `@pytest.mark.sumo` above every new test that starts SUMO. GitHub skips these tests, so run them yourself before a pull request that changes the simulation.

To run vehicle counting with the real detector (Gayashan's laptop, NVIDIA GPU, several GB of disk space), also install:

```powershell
.venv\Scripts\python -m pip install torch==2.16.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cu135
.venv\Scripts\python -m pip install -e ".[dev,cv,cv-model]"
```

Then copy `.env.example` to `.env` and set `TT_DATA_DIR` to a folder outside the repository. Raw data never goes into Git.

### Frontend shell

After the Python setup, run these from `frontend/` with Node 24:

```powershell
npm ci
npm run typecheck
npm test
npm run build
npm run dev
```

Open `http://localhost:3000`. The shell checks the backend `/api/v1/health`
endpoint through a same-origin proxy. Until the backend is available, it shows
"API unavailable". See [frontend/README.md](frontend/README.md) for Docker and
component usage.

### Start the full app with Docker

With Docker Desktop running and a recent Docker Compose supporting `include`,
run this from the repository root. A fresh clone needs no .env or datasets.

```sh
docker compose up
```

Open [the website](http://127.0.0.1:3000) and check
[API health through the web service](http://127.0.0.1:3000/api/v1/health).
The first build downloads both images and dependencies. Use
`docker compose up --build` after changing code. Stop with Ctrl+C and
`docker compose down`. The database volume survives shutdown.

The API reads `artifacts/` and a separate data volume read-only. To use
local inputs, set `TT_DATA_DIR` in the root .env to an absolute external
directory before starting. Use forward slashes on Windows. Only mount data
you intend to share with the API. See [deployment checks](docs/testing/TT-094.md).

### Backend only

```powershell
docker compose up api
```

Then open <http://127.0.0.1:8000/docs>. See [backend/README.md](backend/README.md) to run it without Docker or to add a route.

## Work on a task

1. Pick your task in Jira (project TA) and read it in the [implementation plan](docs/planning/IMPLEMENTATION_PLAN.md).
2. Create a branch from the latest `main`, named like `tt-012-evaluation-module`.
3. Follow [AGENTS.md](AGENTS.md). It applies to people and AI agents.
4. Run `ruff check .` and `pytest`, and the frontend commands above if you changed `frontend/`. Then open a pull request. It needs one approval, and both CI checks (`python` and `frontend`) must pass.

## Documents

- [Product requirements](docs/requirements/PRD.md)
- [Architecture and contracts](docs/architecture/ARCHITECTURE.md)
- [Implementation plan](docs/planning/IMPLEMENTATION_PLAN.md)
- [Project context](PROJECT_CONTEXT.md)
- [AI assistance log](docs/AI_USE.md)

## Licence

Copyright 2026 Gayashan, Lasal, Yasith, Hesara and Pasindu (the TrafficTwin AI team).

Our source code is licensed under the [Apache License 2.0](LICENSE). Datasets and third-party software keep their own licences. The reasons are in [ADR-004](docs/decisions/ADR-004-apache-2.0-licence.md).
