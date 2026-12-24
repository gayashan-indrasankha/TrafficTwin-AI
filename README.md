# TrafficTwin AI

A web app that shows recorded traffic, forecasts speed and flow 15, 30 and 60 minutes ahead, and tests road closures with the SUMO simulator and a trained ML surrogate. It is a university Applied Machine Learning group project by Gayashan, Lasal, Yasith, Hesara and Pasindu.

**Status:** in development. The repository has the planning documents, two feasibility spikes and the project setup. The app is not built yet.

## Set up

You need Git and **Python 3.11** (other versions are refused). The frontend will need **Node 24** from task TT-015.

### Windows (PowerShell)

```powershell
git clone https://github.com/gayashan-indrasankha/TrafficTwin-AI.git
cd TrafficTwin-AI
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
```

### macOS

```bash
git clone https://github.com/gayashan-indrasankha/TrafficTwin-AI.git
cd TrafficTwin-AI
python3.11 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest
```

All tests should pass. Then copy `.env.example` to `.env` and set `TT_DATA_DIR` to a folder outside the repository. Raw data never goes into Git.

## Work on a task

1. Pick your task in Jira (project TA) and read it in the [implementation plan](docs/planning/IMPLEMENTATION_PLAN.md).
2. Create a branch from the latest `main`, named like `tt-012-evaluation-module`.
3. Follow [AGENTS.md](AGENTS.md). It applies to people and AI agents.
4. Run `ruff check .` and `pytest`, then open a pull request. It needs one approval and passing CI.

## Documents

- [Product requirements](docs/requirements/PRD.md)
- [Architecture and contracts](docs/architecture/ARCHITECTURE.md)
- [Implementation plan](docs/planning/IMPLEMENTATION_PLAN.md)
- [Project context](PROJECT_CONTEXT.md)
- [AI assistance log](docs/AI_USE.md)

## Licence

Copyright 2026 Gayashan, Lasal, Yasith, Hesara and Pasindu (the TrafficTwin AI team).

Our source code is licensed under the [Apache License 2.0](LICENSE). Datasets and third-party software keep their own licences. The reasons are in [ADR-004](docs/decisions/ADR-004-apache-2.0-licence.md).
