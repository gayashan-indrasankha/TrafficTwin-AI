# TrafficTwin v1 contracts

Each Draft 2020-12 schema has a matching fictional example in [fixtures](fixtures/).
Examples illustrate wire formats only. Their labels describe the payload being
modelled. No example is a measurement, benchmark or dataset for training.

Load the schemas by their `$id` in an offline registry and enable format checking.
The example domain identifies resources locally. See [the tests](../tests/test_contracts.py)
for a Python example. Run `python -m pytest tests/test_contracts.py` in the project environment.

## Proposed conventions for owner review

- Lasal — ScenarioSpec accepts either demand_vph or a numeric factors object.
  SurrogateRequest and SimulationResult reuse ScenarioSpec. Network geometry
  uses longitude then latitude. Rates are fractions from 0 to 1.
- Hesara and Yasith — Forecast values correspond in order to 15, 30 and 60 minutes.
  History uses the result's unit. Observation uses null for missing data and
  preserves measured zero. All UTC timestamps end in Z. Periods exclude the end.
- Hesara — Calibration uses hourly counts for GEH. Job progress is a fraction.
  DatasetManifest permits a null period or cadence for non-time-series data.
  Split descriptions can record a pending split before preprocessing.
- Gayashan — Video line endpoints are pixel pairs. Count intervals start at
  offsets in seconds from the beginning of the clip.
  Use `ml_estimate` for detector counts and their video jobs, and `observed`
  for manual counts. `clip_fps` describes the recording. `processing_fps` measures
  throughput. Keep thresholds in [0, 1] and optional nonnegative integer
  parameters such as `lost_track_buffer` (frames) in `tracker_settings`.
- Pasindu — Porto inputs use cells and departure time. Public aggregates omit
  raw coordinates and trajectories.
- Yasith — Baselines and model scores use the same metric fields. Group and
  horizon are optional for experiments where they do not apply.

Services must check chronological ordering, valid network edges, compatible
model versions, supported domains, split boundaries and count arithmetic.
These checks require comparisons or data beyond JSON Schema.
