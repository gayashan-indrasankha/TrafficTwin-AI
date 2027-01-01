# TrafficTwin AI

![TrafficTwin AI: a phone closes road A–B and the cars take the detour, while the CCTV page detects and counts vehicles in a recorded clip](docs/branding/traffictwin-cover.webp)

_The video is our own recorded clip, not a live camera. The boxes and the count come from our trained model (`ml_estimate`)._

A web app that shows recorded traffic, forecasts speed and flow 15, 30 and 60 minutes ahead, and tests road closures with the SUMO simulator and a trained ML surrogate. It is a university Applied Machine Learning group project by Gayashan, Lasal, Yasith, Hesara and Pasindu.

**Status:** version 1.0.0, a research prototype. The app starts with one command, and all pages are built. Recorded data is replayed and is never live.

![Dashboard: recorded traffic on SR-87, the six-node test network, taxi speeds in Porto and vehicle counts in Pettah](docs/report/figures/pages/dashboard.png)

_Dashboard with recorded data from separate places. The places are never joined. Data: LargeST (CC BY-NC 4.0), UCI Porto taxi data (CC BY 4.0) and our own video._

![Scenario Simulator with road A-B closed and a model estimate](docs/report/figures/pages/scenario.png)

_Scenario Simulator with road A–B closed. The estimate comes from a trained model (`ml_estimate`), and the page says that a simple baseline was more accurate._

| Page | What works on `main` | Extra files in `TT_DATA_DIR` |
|---|---|---|
| Dashboard, About & Reports | Yes | None |
| Scenario Simulator | Run and compare open and closed roads in SUMO | None for the six-node network. The ML estimate and running SR-87 simulations require [extra files](docs/TT027.md) |
| Forecasting | Speed and flow forecasts for SR-87 | Prepared sensor data and trained models for [speed](ml/forecast_speed/README.md) and [flow](backend/README.md#recorded-sensors-and-flow-forecasts) |
| GPS & Sensors | Taxi speeds and travel time in Porto, and recorded sensor readings from SR-87 | Porto speeds, the [travel-time model](docs/research/RQ6_MODEL_CARD.md) and the prepared [sensor data](ingestion/sensors/README.md) |
| CCTV Analytics | Saved test results, and vehicle counting in our own clip | None for the saved results. [Counting](backend/README.md#vehicle-counting-video) needs the clip, the model and a detector that is not in Docker |
| SUMO & Calibration | Saved results of the SR-87 [calibration](docs/research/RQ4_CALIBRATION.md) | None |
| Model Evaluation | Saved results of RQ1, RQ2, RQ3, RQ5 and RQ6 next to their baselines | None |
| Dataset Explorer | The source, licence, splits and limits of every dataset | None |

Without the extra files, the parts that need them show an error message and no made-up numbers. Some of the files are not public.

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

All tests should pass. Tests that need SUMO are skipped when it is not installed. To run them too, install it with `.venv\Scripts\python -m pip install eclipse-sumo==1.29.0`, and put `@pytest.mark.sumo` above every new test that starts SUMO. The `python` check on GitHub skips these tests, so run them yourself before a pull request that changes the simulation.

To run vehicle counting with the real detector (Gayashan's laptop, NVIDIA GPU, several GB of disk space), also install:

```powershell
.venv\Scripts\python -m pip install torch==2.16.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cu135
.venv\Scripts\python -m pip install -e ".[dev,cv,cv-model]"
```

Then copy `.env.example` to `.env` and set `TT_DATA_DIR` to a folder outside the repository. Raw data never goes into Git.

### Frontend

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
4. Run `ruff check .` and `pytest`, and the frontend commands above if you changed `frontend/`. Then open a pull request. It needs one approval. Three CI checks run: `python`, `frontend` and `docker`. All three should pass. GitHub blocks the merge only for the first two.

## Documents

- [Product requirements](docs/requirements/PRD.md)
- [Architecture and contracts](docs/architecture/ARCHITECTURE.md)
- [Implementation plan](docs/planning/IMPLEMENTATION_PLAN.md)
- [Project context](PROJECT_CONTEXT.md)
- Model cards with our ML results: [RQ1 scenarios](docs/research/RQ1_MODEL_CARD.md), [RQ2 speed](docs/research/RQ2_MODEL_CARD.md), [RQ3 vehicle counting](docs/research/RQ3_MODEL_CARD.md), [RQ5 flow](docs/research/RQ5_MODEL_CARD.md), [RQ6 travel time](docs/research/RQ6_MODEL_CARD.md)
- [Final report](docs/report/01-summary.md): one file for each section. The PDF is in the release
- [Release manifest](docs/testing/RELEASE_MANIFEST.md): what works, our results and their limits
- [AI assistance log](docs/AI_USE.md)

## Licence

Copyright 2026 Gayashan, Lasal, Yasith, Hesara and Pasindu (the TrafficTwin AI team).

Our source code is licensed under the [Apache License 2.0](LICENSE). Datasets and third-party software keep their own licences. The reasons are in [ADR-004](docs/decisions/ADR-004-apache-2.0-licence.md).
