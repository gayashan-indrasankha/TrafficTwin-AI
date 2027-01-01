# Backend (FastAPI)

## Run it

From the repository root, with Docker: `docker compose up api`

Or without Docker, after the Python setup in the main README (on macOS use `.venv/bin/python`):

```powershell
.venv\Scripts\python -m uvicorn backend.app.main:create_app --factory --reload
```

Then open <http://127.0.0.1:8000/docs> to see and try every route.

Run only one server at a time: at startup it marks unfinished jobs in its database as failed.

## Build your route

Your routes are already in `app/routers/` and answer 501 `not_built_yet`. Replace that line with your code.

```python
@router.post("/simulations", status_code=202)
def start_simulation(scenario: Scenario, runner: JobRunnerDep, database: DatabaseDep) -> JobStatus:
    # Scenario is your own Pydantic model of contracts/ScenarioSpec.schema.json.
    def work(job: JobContext) -> str:
        result = run_sumo(scenario, job.report_progress)  # your slow function
        database.save_run(job.job_id, job.job_id, scenario.model_dump(), result)
        return job.job_id  # becomes result_ref in the job status

    return runner.submit("simulation", "simulated", work)
```

- **Shared objects:** `app/dependencies.py` has `JobRunnerDep`, `DatabaseDep`, `ArtifactsDep` and `SettingsDep`.
- **Errors:** raise `ApiError(422, "unsupported_domain", "...")` in a route and `JobFailed("code", "...")` in a job. Never put file paths in a message.
- **Contracts:** test your responses with `contract_problems("SimulationResult", response.json()) == []`.
- **Evaluation results:** `GET /api/v1/evaluations` returns a JSON array of saved `EvaluationArtifact` documents, unchanged, from `TT_ARTIFACTS_DIR` (default `artifacts/`). Save them as `evaluation*.json` anywhere under that folder, including split/run subfolders. Files are read on each request in path order; missing folders return `[]`. Files that cannot be read or do not match the contract are left out and logged. This route does not run models or evaluations.
- **Dataset manifests:** `GET /api/v1/datasets` returns a JSON array of unchanged `DatasetManifest` documents from `TT_MANIFESTS_DIR/*.json` (default `data/manifests/`). `GET /api/v1/datasets/{dataset_id}` returns one manifest by its exact `dataset_id`, not its filename; URL-encode the ID. Both reread files on each request, validate the contract, and log/skip invalid files. Missing folders return an empty list; unknown or invalid-manifest IDs return 404 `dataset_not_found`. Duplicate valid IDs remain visible in the list, but detail returns 500 `dataset_manifest_conflict` instead of choosing one silently. Neither route reads raw data, generates sample rows or computes split counts.
- **Not finished yet?** Keep the 501 answer. Never return example data.

`GET /api/v1/datasets/{dataset_id}/sample` serves only the existing
`pems-bay-corridor-synthetic-v1` CSV fixture, when its manifest is synthetic and
its checksum matches. It returns `text/csv` with `X-Data-Label: synthetic`.
Other datasets return 404 `dataset_sample_unavailable`; the endpoint never
reads `TT_DATA_DIR` or arbitrary paths. The browser displays at most five rows
in source format (mph and Pacific local timestamps), without cleaning or filling.

## Recorded sensors and flow forecasts

- `GET /api/v1/observations/options` lists the SR-87 stations and the separate LargeST and PEMS-BAY periods.
- `GET /api/v1/observations` accepts `workspace=bay-area`, `location_id`, `metric` (flow or speed), `start_utc` and `end_utc`. Use five-minute UTC boundaries and a half-open window of up to 24 hours. Missing readings remain null and suspect zeros remain numeric.
- `GET /api/v1/forecasts/options?metric=flow` returns the LargeST replay bounds. Send a ForecastRequest to `POST /api/v1/forecasts` with `metric=flow` and `source_id=largest` to replay the 15/30/60-minute predictions.

Point `TT_DATA_DIR` to the TT-040 Parquet exports under `sensors/` and the three frozen TT-042 models under `forecast_flow/tt042/`. Deploy only trusted release manifests and weights. The API verifies the frozen selection and model checksums before loading the weights. It uses readings through the origin and the known target calendar. Missing history returns an error, and forecasts use vehicles per five-minute interval.

## Saved SR-87 calibration

- `GET /api/v1/calibrations/sr87-hourly-2019` returns the contract-validated TT-043 CalibrationResult.
- `GET /api/v1/calibrations/sr87-hourly-2019/evidence` returns mapped detector positions, holdout size and pooled lane-mismatch MAE derived from the saved aggregates.

Both routes read the committed JSON files in `artifacts/calibration/`. They use the saved evidence without running SUMO or reading the LargeST series.

## Vehicle counting (`/video`)

- Needs the `cv` and `cv-model` packages, FFmpeg on the PATH, and `TT_DATA_DIR` with the approved clip and our model. Docker and GitHub have no detector: there `/video/clips` says `can_count: false`, and the saved test results still work.
- The approved clips are the ones with a configuration in `cv/configs/`. A new clip needs counting lines and a manual count first.
- Only the validation section can be counted. The test section was used once for the final result and is never run here.
- `POST /video/live` plays the same section and detects the vehicles in every frame right before it is sent, so the boxes and counts on the page follow the video. It is a recording, never a live camera. Nothing is saved. When the computer is too slow, the clip plays slower and no frame is skipped (`cv/live.py`). The detector stays in memory (about 4 GB) after the first start, and counting uses the same one. Playing and counting never run at the same time. When the memory is almost full, the video can also stop with "could not be decoded": check the free memory if that happens again.
- One clip is counted at a time. The results go to `TT_DATA_DIR/team-cctv/analyses/web/`, outside the repository. If the server stops during a count, the next start marks the job as failed and deletes its files. If that is not possible, the log names the folder: check it and delete it by hand. Older folders, whose names end with only 8 characters of the job ID, are never deleted automatically. **The replays can show faces and number plates: never commit or share them.**
