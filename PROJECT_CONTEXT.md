# TrafficTwin AI — Final Master Project Context

**File:** `PROJECT_CONTEXT.md`  
**Version:** 1.4 — task ownership updated (agreed by the team, reported by Gayashan, 2026-12-24)  
**Context date:** 2026-12-24 (Asia/Colombo); sections not listed in §18 for this version are unchanged since 2026-12-11  
**Project owner:** Five-member university team  
**Current ADLC stage:** Stage 01 — Product Discovery (approved with conditions; signed by all five members, 2026-12-11)  
**Development target:** 2026-12-10 to 2027-01-17 (feature freeze); release candidate 2027-01-21; then fixes, report and rehearsal only  
**Project deadline:** 2027-01-25 (tentative in the assignment brief)  
**Status:** Final consolidated context for planning; not a claim of completed implementation, approved detailed architecture, or measured performance.

> Read this file before discovery, specification, planning, coding or review. It supersedes the earlier startup-oriented and narrow MVP context. The team wants to build the strongest feasible end-to-end TrafficTwin AI product during the assignment, using five developers and AI coding agents. The development timebox runs part-time from 10 December 2026 to the feature freeze on 17 January 2027, for the 25 January deadline. Active development ends at academic completion; there is no planned startup, commercialization, post-assignment roadmap or ongoing service operation. All advanced modules below belong to the target release, with explicitly defined minimum viable implementations and evidence-based fallback behavior. Do not confuse a target with a guarantee.

## 1. Project identity and purpose

**Product name:** TrafficTwin AI  
**Working title:** TrafficTwin AI: An AI-Powered Traffic Simulation, Short-Term Forecasting and What-If Scenario Analysis Platform  
**Domain:** Intelligent transportation systems, applied machine learning, computer vision, geospatial computing, traffic simulation and software engineering.  
**Product category:** Offline/replay-capable traffic decision-support and research application with a production-oriented web interface.

**Vision:** Help users understand observed traffic, forecast near-future conditions and evaluate hypothetical road interventions virtually before considering real-world action.

**Final goal:** Deliver a complete, tested, reproducible academic software project that demonstrates substantive ML and full-stack engineering skills and is suitable for each member's CV and GitHub portfolio. Build with professional engineering standards, but do not pursue business operations. The platform is inspired by digital twins; describe it as a simulation-based digital twin prototype unless an actual physical network, synchronized observation feed and validated calibration have been demonstrated.

**Development philosophy:** Build it like a real product. Deliver it as an academic project. Showcase it as a professional portfolio project.

### 1.1 Academic assignment requirements

The supplied Applied Machine Learning assignment requires a working software product addressing a clear user need, with a meaningful ML component and an appropriate evaluation. Creativity is encouraged; scope should be ambitious but achievable with available data, tools and compute. Groups may have up to five students. The idea sheet deadline is 10 December 2026; title and idea description (maximum 150 words) have separate columns. Tentative final presentation/submission: 25 January 2027. The idea was submitted as Group 11, and Gayashan has updated the sheet (reported 2026-12-10); the text is in §1.2. The lecturer allows any AI coding tools and agents for the whole project, allows a public repository, and gives one mark to the whole group (reported by Gayashan, 2026-12-10). The final rubric and exact deadlines are not yet confirmed; they are tracked in `docs/discovery/APPROVAL_RECORD.md`. The original assignment encourages mixed UCSC/Faculty of Science teams where possible; actual membership affiliation beyond the known five students is unconfirmed.

Idea sheet: link available to team members on request (not published, because the sheet lists other students' index numbers).

### 1.2 Working academic description

Proposed replacement (146 words) for the submitted Group 11 description, entered manually by Gayashan. The expanded scope extends the submitted idea rather than replacing it, so the team does not require lecturer approval for it. Calibration is promised only where suitable matching data exists.

> TrafficTwin AI is a traffic decision-support platform combining machine learning, computer vision and SUMO traffic simulation to help planners evaluate road interventions before real-world implementation. Supervised regression models trained on reproducible SUMO experiments act as fast surrogates, estimating speed, delay, journey time and completion rate under varying demand and road closures. Users select roads to close on a real OpenStreetMap network and compare simulated outcomes. Separate time-series models forecast traffic 15, 30 and 60 minutes ahead using recorded freeway sensor data, and a calibration workflow fits the simulation to matching sensor observations where data permits. A pretrained detector and tracker count vehicles in recorded road video, while recorded GPS trajectories provide travel-speed analytics. An interactive web application visualises road networks, observations, forecasts and scenario comparisons. Models are evaluated against simple baselines using MAE, RMSE, R², vehicle-counting error and runtime, clearly distinguishing measured, simulated and predicted results.

## 2. Context authority and agent behavior

- **Established:** five members (Gayashan, Lasal, Yasith, Hesara and Pasindu); Gayashan uses Claude Code and Lasal, Yasith, Hesara and Pasindu use Codex (confirmed 2026-12-09); team uses a human-led, hybrid AI-assisted ADLC; target includes all advanced modules in Section 4; development target of 17 January 2027 for the 25 January deadline; no continuation after academic completion.
- **Retained planning baseline:** original six-node benchmark, 240 planned runs, regression surrogates and held-out testing. Retain this as a guaranteed design fallback, not as a guaranteed successful experiment.
- **Proposed:** specific stack, dataset candidates, roles beyond tool access, numerical targets, UI and schedules. Validate and approve via discovery/architecture; do not ask again about known team size or project objective.
- **Unverified:** repository state, dataset access, compute resources, actual availability, live feeds, calibrated network, measured model performance and university policy. Do not invent any of these.
- Academic instructions and human-approved specifications take precedence. Record material changes using a decision log and update affected contracts. This file is the shared context, not a replacement for PRD, data contracts, evaluation protocols or task acceptance tests.
- AI assistance accelerates implementation, not scientific validation. Every member must understand and defend their work. Never fabricate research, measurements, screenshots, test execution, dataset access or deployment status.

## 3. Problem, target users and core workflow

Traffic planners, road project managers and researchers need to compare traffic conditions and proposed interventions without disrupting real roads. Repeated detailed simulations may cost time and resources; observed traffic sources may be fragmented. The project investigates whether a unified workflow and ML estimates add practical value. These are problem hypotheses, not verified market gaps.

Representative users: traffic engineers, urban planning analysts, road construction planners, researchers and students. Immediate audiences are the university evaluation panel and portfolio reviewers. Research existing traffic software and academic methods to establish useful differentiation; no market sizing, monetization, customer acquisition, fundraising or procurement research is required.

Three distinct learning/analysis tasks must not be conflated:

1. **Observation:** derive counts and other available measurements from recorded video, GPS and traffic sensors.
2. **Forecasting:** predict future traffic speed or flow at a known location using historical observations; horizons 15/30/60 minutes.
3. **What-if analysis:** run SUMO or use a compatible regression surrogate to estimate scenario outcomes under specified demand and closures. Forecasting models do not automatically establish causal road-closure effects.

Primary user journey: select a supported network or dataset → inspect observations and provenance → view short-term forecasts → configure normal and road-closure scenarios → compare estimated and simulated outcomes → review uncertainty, model evaluation and reports. If datasets refer to different places, use explicit separate workspaces or labels; never visually merge unrelated observations as one synchronized network.

## 4. Final release target and minimum viable depth

All eight modules are targeted in the plan to 25 January (§12). P0/P1 indicate dependency and risk priority, not permission to omit a module silently. Depth is bounded to enable a coherent product. When external access blocks a real-data feature, provide the closest truthful working alternative and report the unmet requirement in the final release manifest. A UI placeholder is not a completed module.

| Module | Minimum working target for final release | Stretch depth only if validated |
|---|---|---|
| P0 — SUMO simulation | Reproducible six-node benchmark, headless runs, valid routes, metrics, failure handling and one visual replay or SUMO-GUI demo. | Larger bounded OSM network, richer demand/vehicle mix. |
| P0 — ML surrogate | Train and compare regression baselines, Random Forest and optionally XGBoost; serve scenario estimates for supported network/configuration; SUMO verification. | Additional closure/network features and a separately evaluated surrogate for the imported network. |
| P0 — Scenario lab / road closures | Choose eligible edges in at least one imported bounded OSM network; recompute routes, simulate normal/closure and compare. Preserve six-node fallback. | Multiple closures, timed closures, supported signal changes. |
| P0 — Full-stack application | Functional dashboard, data views, scenario controls, job status, forecasting, evaluation, persistence and reproducible setup. | Additional UI polish, report formats, optional authentication for hosted multi-user demo. |
| P1 — CCTV computer vision | Process authorized recorded traffic footage with pretrained detector and tracker; count line crossings by class and direction where feasible; render annotated replay and aggregate counts; evaluate against manual/annotated labels. | Live authorized stream. Detector fine-tuning on team-annotated frames is planned work for Gayashan (TT-053). |
| P1 — GPS integration | Import recorded timestamped GPS data, clean trajectories, compute valid segment speeds/travel times and display aggregates with provenance. | Map matching to compatible road network and external live GPS adapter; trip travel-time regression (Pasindu's experiment, feasibility-dependent). |
| P1 — Sensor integration and forecasting | Import real historical detector data or a lawful equivalent; visualize time series; train and evaluate 15/30/60-minute forecasts; serve recorded/replay predictions. | Additional locations, spatial models or authorized live sensor adapter. |
| P1 — Simulation calibration & validation | Implement reproducible parameter-fitting workflow; use matching real-world counts/speeds for one bounded network if obtainable; evaluate held-out observations. | Multiple sites, richer calibration, independently measured travel times. |

**Critical condition:** If same-location, same-period real observations cannot be obtained, demonstrate the calibration algorithm with a clearly labeled synthetic reference and retain real-world calibration as unverified. Do not claim it was achieved. If a particular external dataset cannot be acquired, try an alternative lawful recorded dataset promptly; use clearly labeled fixture data only for interface tests or a synthetic demonstration. Actual forecasting, CV and GPS evidence must identify what data was used. No live access is assumed.

**Out of scope:** unlimited citywide coverage, arbitrary global roads, autonomous signal control, emergency routing guarantees, public-road interventions, commercial subscriptions, billing, customer pilots, ongoing hosting/maintenance, speculative features after the assignment. Do not introduce advanced algorithms just for CV keywords. Optional LSTM/GNN/RL are not required by the expanded target.

## 5. Original benchmark simulation (retain)

Six directed nodes and six edges, one lane per edge initially, passenger cars initially:

```text
S ---> A ---> B ---> T
       |      ^
       v      |
       C ---> D
```

Main route: S→A→B→T. Detour: S→A→C→D→B→T. Normal = A→B open; closure = A→B unavailable before simulation. Ensure routing and permissions actually prevent use of a closed edge. Document nominal speeds (initial proposal: 50 km/h for main/shared edges, 30 km/h for detour-specific edges), lengths, junction rules, departure distribution, routing and vehicle parameters. Run a pilot before freezing these choices.

| Parameter | Initial planned value |
|---|---|
| Demand | 300–1400 vehicles/hour, increment 100 (12 levels) |
| Closure flag | 0=open, 1=closed |
| Repetitions | 10 seeds per demand/closure combination |
| Demand period | 15 simulated minutes |
| Run limit | Initially 30 simulated minutes including drain |
| Step | 1 simulated second |
| Benchmark | 12 × 2 × 10 = 240 planned runs; 24 unique scenarios |
| Pilot | Approximately 12 representative runs, check low/medium/high demand and both closure states |

Demand rate is requested, not necessarily actual entered or arrived count. Validate connectivity, departure attempts, queueing, output parsing, teleports, unfinished trips and reproducibility. If outcomes do not vary meaningfully, revise the network before dataset freeze. Keep the configured seed, version, raw outputs and execution logs for every run. Distinguish simulation failure from valid congestion. Do not drop congested runs to improve metrics.

### 5.1 Imported road network and selectable closures

Use a small OSM extract converted using SUMO netconvert or OSM Web Wizard. Start with a bounded corridor or junction cluster, not the whole of Colombo. Prefer a network compatible with available real observations if calibration is attempted. Validate edge directions, lane restrictions, turn connectivity, signal assumptions and detour existence. Preserve SUMO edge IDs in GeoJSON/map features; a geographic street may consist of several directed edges. Allow selection only of supported eligible edges or edge groups; reject invalid closures, show disconnected/no-route conditions and report unserved demand. The first implementation may close an edge for the full simulation; do not imply timed closures unless supported.

For a larger network, compute demand/routing and run SUMO for exact scenario-specific simulation outputs. The original two-feature surrogate cannot predict arbitrary road closures or unseen network topologies. To serve ML estimates for the imported network, generate a separate dataset with appropriate closure identity/topology descriptors, demand and network/configuration version, train a compatible model and evaluate held-out closure scenarios/demand levels. If evidence or time is insufficient, use SUMO-only estimates on the imported network while keeping ML surrogate functionality on the benchmark. Show this distinction in the UI.

## 6. Data acquisition and integration strategy

### 6.1 Resource candidates and verification

The following source pages were identified on 9 December 2026; they establish candidate resources, not completed downloads or approved licenses. The team must verify actual file access, metadata, redistribution rights, location, date, required fields, size and compute in the first week. Select small usable subsets before building complex integrations.

| Data need | Candidate source / reference | Intended use and caveat |
|---|---|---|
| Synthetic simulation | [Eclipse SUMO documentation](https://sumo.dlr.de/docs/) | Generate benchmark data locally; reproducible and independent of external traffic feeds. |
| Road geography | [OpenStreetMap](https://www.openstreetmap.org/), [SUMO OSM import](https://sumo.dlr.de/docs/Tools/Import/OSM.html), [OSM Web Wizard](https://sumo.dlr.de/docs/Tutorials/OSMWebWizard.html) | Bounded road geometry; geography alone does not establish traffic demand or accuracy. Verify attribution and tile/data terms. |
| CCTV vehicle counting | [AI City Challenge 2021 data and evaluation](https://www.aicitychallenge.org/2021-data-and-evaluation/) | Candidate recorded vehicle-counting benchmark; verify access terms and annotation availability. Alternative: permitted local footage with manual counting ground truth. |
| GPS trajectories | [UCI Porto Taxi Trajectory dataset](https://doi.org/10.24432/c55w25), [Microsoft T-Drive sample](https://www.microsoft.com/en-us/research/publication/t-drive-trajectory-data-sample/) | Recorded trajectory analytics; not Sri Lankan traffic and not representative of all vehicles. Check timestamps, sampling and licenses. |
| Sensor data and forecasting | [Caltrans PeMS](https://pems.dot.ca.gov/), [California Traffic Network Datasets record](https://doi.org/10.21227/j49q-ch56) | Candidate historical detector series; verify access, interval and target variable. METR-LA/PEMS-BAY speed or PEMS04/08 flow are candidate benchmarks. Use a bounded sensor subset. |
| Calibration | [SUMO Calibrator](https://eclipse.dev/sumo/docs/Simulation/Calibrator.html), [SUMO route sampling from counts](https://sumo.dlr.de/userdoc/Tools/Turns.html) | Method references; actual calibration needs matched observed traffic and network/time metadata. |
| Local observations | Authorized local traffic video or manual vehicle counts at a bounded site; lawful institutional data if readily available | Prefer matched local observations for a small demonstrator; no confirmed permission or live access. Do not collect identifiable GPS/video without authorization. |

Do not combine US sensor data, Portuguese taxi data and Sri Lankan video into a single supposed real-world calibrated Colombo network. Cross-location modules can be demonstrated separately inside a coherent platform. If needed, use a same-site small recorded observation set for calibration, e.g. split authorized manual counts at a mapped road segment into calibration and held-out intervals; only claim metrics supported by that observation design. No fake observations or licensing bypasses.

### 6.2 Shared data layer

Every dataset and run requires a manifest: source name/URL, geography, time zone, observation period, collection type, license/access conditions, version/checksum, extraction method, units, sampling interval, limitations and split metadata. Core observation schema proposed: `source_id`, `network_id` (nullable if unmatched), `location_id`, `timestamp_utc`, `interval_seconds`, `metric`, `value`, `unit`, `quality_flag`, `provenance`, `dataset_version`. For replay, show recorded event time separately from system time; do not label historical samples live.

Ingest video-derived counts, GPS aggregates and sensor observations through typed adapters; validate missing/duplicate timestamps, ranges, units and location mapping. Keep raw restricted data outside Git; publish permitted derived aggregates or synthetic fixtures and documented download/setup steps. Use UTC internally and explicitly display the source/local time zone. Record missingness; never silently replace unknown observations with zero. Avoid publishing identifiers, plates or faces. Use aggregates and authorized/redacted footage for public demos.

## 7. Machine learning specification and experiments

The main academic contribution is independently trained and evaluated ML, not merely calling a pretrained model. Keep separate protocols and model cards for surrogate regression, temporal forecasting and computer vision, and, where run, flow forecasting and GPS travel-time prediction. Each member owns one such experiment (§10). Model selection and hyperparameter tuning must not use final test labels. Avoid leakage from shared scenarios, overlapping time windows or adjacent video frames across splits. Report negative results and uncertainty honestly.

### 7.1 Scenario-conditioned surrogate regression

Research question: Can supervised models estimate held-out SUMO scenario outcomes with useful accuracy and lower marginal latency than repeated simulation, outperforming simple alternatives where possible?

Inputs for original benchmark: `vehicle_demand_vph`, `road_closure_flag`. Primary numerical targets: `mean_speed_kmh`, `mean_total_delay_s`. Additional target outcomes: `mean_total_journey_time_s`, `completion_rate` (0–1); `mean_entry_wait_s` and `mean_time_loss_s` are reported as components. One run per row. Metadata such as seed/run ID/config hash/runtime and post-simulation diagnostics are not default predictors. Predict expected scenario outcome across random seeds, not an exact realization.

Run schema: `run_id`, `network_version`, `config_version`, `sumo_version`, `seed`, `vehicle_demand_vph`, `road_closure_flag`, target metrics, `requested_count`, `departed_count`, `arrived_count`, `unfinished_count`, `uninserted_count`, `teleport_count`, `runtime_s`, `run_status`, `split`. Define speed weighting and consistent units. If journey duration/time loss are completed-trip means, state that and report completion alongside them. Do not conflate entry waiting time, time loss and journey duration. Per vehicle: `entry_wait_s` = SUMO `departDelay` (time waiting to enter the network); `total_delay_s` = `entry_wait_s` + `timeLoss`; `total_journey_time_s` = `entry_wait_s` + `duration` (desired departure to arrival). Write unfinished trips (`--tripinfo-output.write-unfinished`). Completion rate = arrived/loaded, with requested kept as the nominal rate and an explicit zero-demand policy. The pilot showed why: under closure at 1400 veh/h, mean entry wait was 42.2 s, invisible in time loss (162.9 s). Final definitions live in `docs/research/ML_PROTOCOL.md`.

| Split | Demand levels (veh/h) | Runs planned |
|---|---|---:|
| Train | 300, 400, 700, 800, 900, 1200, 1300, 1400 | 160 |
| Validation | 500, 1000 | 40 |
| Test | 600, 1100 | 40 |

Hold entire demand levels together (both closure states and all seeds). Grouped validation may supplement this protocol; preserve untouched test. Only 24 distinct combinations exist despite 240 repeated runs; the test has two distinct demand levels. Discuss limited generalization. Expanded network requires a distinct split protocol and appropriate feature representation. Record all revisions before inspecting final test results.

**Benchmark v2 (planned).** The 240-run v1 above stays as the reproducible fallback. With 2 inputs, 24 distinct scenarios and test levels inside the training range, simple baselines are near-optimal: on the pilot, a constant per closure state already gives about 2.6 km/h in-sample speed MAE. A richer v2 samples 4–6 controllable factors (for example demand, detour speed or lanes, heavy-vehicle share, closure location, signal at B) by Latin hypercube and holds out whole regions of factor space for testing. Goals are set relative to the baselines and to the seed-noise floor (per-scenario spread across seeds). The design is fixed in the planning package; v2 is generated only if its 3 January gate passes (§12.1).

Compare Dummy mean regressor, training-only piecewise linear interpolation by closure state (non-ML baseline), Linear Regression (consider demand × closure interaction), Random Forest, and optional XGBoost. Fit separate target models or justify multi-output design. Report MAE, RMSE, R² per target and per closure group, predicted vs observed scatter, residual plots and relative closure impact. Interpolation might outperform trees; report fairly. Initial absolute goals (not measured or binding; to be replaced by baseline- and noise-relative goals before benchmark freeze): speed MAE ≤5 km/h, time-loss MAE ≤20 s, completion MAE ≤0.10 fraction, warm inference ≤200 ms and speedup ≥10× if measurements support them. Adjust goals on validation/pilot evidence, not final test. Benchmark wall-clock simulation and inference on the same hardware, distinguish cold start, API overhead, offline generation/training and per-query time. Never claim 10× or any accuracy without results.

### 7.2 Short-term forecasting (15, 30, 60 minutes)

Use a timestamped real sensor dataset (speed and/or flow) with verified interval, location and missingness. The 240 run-level dataset is not a temporal forecasting dataset. Forecasting and simulation share a geography (the PeMS corridor) but are not chained: PEMS-BAY is speed-only, so forecasts do not drive SUMO demand. Also report results on the standard PEMS-BAY chronological 70/10/20 split for comparability with published work. Start with one or a small number of detector locations to deliver real evaluated forecasts in time. If the chosen data has 5-minute intervals, horizons are +3, +6 and +12 steps. For other sampling intervals, derive exact horizon mapping; reject unsupported intervals or resample with documented semantics.

- Baselines: last-observation persistence and, if sufficient regular history exists, daily/weekly seasonal persistence or historical mean.
- Candidate ML: lag features, past rolling averages, hour/day/calendar encoding; fit direct horizon-specific Random Forest or gradient-boosted regressors. LSTM is optional only after a strong baseline and justified compute/time; no requirement for GNN.
- Use chronological train/validation/test separation, initially 70/15/15 by time; ensure forecast target timestamps stay inside their partition, fit preprocessing only on training data and do not use future observations in features. Use a gap/purge where necessary. Prior history genuinely available at prediction time may be used; document the protocol.
- Evaluate MAE/RMSE by horizon and sensor, optionally robust percentage/scale-free metric where suitable; R² where interpretable. Plot actual vs predicted and quantify comparison with persistence. Evaluate peak vs off-peak and missing-data behavior. Do not assume all horizons beat baseline.
- Serve a forecast for a specified source/location, forecast origin and horizon. Display model/version, target metric and data recency. Replay historic data when no live source is available; visibly label replay. Do not forecast the current time with an old dataset or present arbitrary scenario estimates as time-series forecasts.

**Flow forecasting on the archived feed (Hesara, feasibility-dependent).** The archived Dec 2026 feed contains flow, which PEMS-BAY lacks. Once the column mapping is verified, forecast 15/30/60-min flow for corridor stations with the same protocol and shared code as the speed models: train on the December fit days, validate on the last fit day (18 Dec PT), test on the January hold-out (5–8 Jan PT). With about six weekdays of history, seasonal baselines are limited; state this. LargeST flow is the longer-history alternative. If neither is usable, Hesara runs a forecasting variant on PEMS-BAY agreed with Yasith.

### 7.3 CCTV computer vision and counting

Use a licensed pretrained vehicle detector (YOLO-family or suitable alternative, exact model and redistribution terms to verify) and a tracker such as ByteTrack or equivalent. Use a bounded clip (e.g., 30–120 seconds) for first demonstration. Detect relevant classes supported by the model, assign temporary track IDs, count each valid direction-specific line crossing once, and aggregate timestamped counts. Show an overlay, class/count summary, and replay. Handle duplicate crossings, occlusions, track loss, frame timestamps and processing failures. Do not infer reliable speed from pixel displacement without camera calibration and scale; do not implement license plate recognition or facial identification.

Evaluate with manually counted held-out clip intervals or existing count annotations: per-class/direction count MAE, absolute/relative count error where denominator is valid, and processing FPS/runtime. If bounding-box annotations are available, optionally report precision/recall/mAP; do not claim detection metrics without annotations. Report occlusion and class limitations. The primary CV metric is total vehicles per direction; per-class counts use a coarse class mapping and report three-wheeler confusion, because COCO classes have no three-wheeler. Pin `rfdetr` without the `[plus]` extra. A pretrained detector alone is not the assignment's main ML contribution; forecasting and surrogate training are substantive independent work. Respect licenses for model weights and video redistribution; public UI assets must be permitted.

**Detector adaptation (Gayashan).** Sample frames from the team clips, annotate boxes (including a three-wheeler class) with an open-source tool, and split by clip or time block so adjacent frames never cross splits. Tune confidence and line-zone parameters on a validation segment and, if feasible on Gayashan's GPU, fine-tune an Apache-2.0 RF-DETR size on the training frames; compare pretrained and adapted models on the held-out segment (count error; mAP only where boxes are annotated). If fine-tuning is impractical by the 3 January gate, Gayashan instead runs a separately evaluated surrogate for the OSM corridor with Lasal (§4 stretch).

### 7.4 GPS and sensor analytics

GPS adapter: parse ordered positions and timestamps, remove invalid/duplicate points, compute great-circle segment distance and elapsed time, flag unrealistic speeds or large time gaps, aggregate valid speeds/travel times by route or time bucket. If map matching is implemented, document algorithm and unmatched points; do not imply lane-level accuracy or total flow from taxi sample counts. Validate with hand-calculated fixture trajectories and sampled real records. Display trajectories only when lawful and non-identifying; prefer aggregate visualization.

**GPS travel-time prediction (Pasindu, feasibility-dependent).** Predict trip travel time from features known at trip start (for example origin cell, time of day, day of week, call type; state exactly which). Porto trips are sampled every 15 s, so duration follows from the point count; exclude trips flagged with missing data. Use a chronological split, baselines (mean by hour; distance divided by median speed where distance is known) and LR plus RF or gradient boosting; report MAE/RMSE by trip length and time of day. If the data proves unsuitable, Pasindu runs a surrogate-target experiment agreed with Lasal.

Sensor adapter: import timestamped detector observations with sensor ID, speed/flow/occupancy if present, units and quality; deduplicate, align intervals and expose missingness. Data playback is acceptable. Verify aggregates against source samples and fixture tests. Ingestion is data engineering; forecasting is the actual supervised learning task on these observations. Sensor anomaly detection is not planned as an ML experiment: without ground-truth anomaly labels it cannot be evaluated honestly, so data-quality rules stay in ingestion.

### 7.5 Calibration and validation

Select a bounded network and matching observation sites/time windows. Create observation-to-edge mappings, observed counts/speeds and fit/holdout windows. Fit a small set of interpretable parameters (e.g., demand multiplier, route proportions; speed parameters only when supported). Start with grid search or an equivalent reproducible optimization of simulated versus observed metrics. Preserve search space, seeds, candidate scores and selected configuration. Compare uncalibrated baseline against calibrated results on held-out time intervals/sites when feasible. Use count MAE/RMSE, speed MAE where measured, optionally GEH with documented interpretation and valid comparable count intervals. Distinguish simulator verification from real-world validation. If only synthetic reference is available, test parameter recovery with separate synthetic truth and clearly label it synthetic calibration demonstration. No real-world validity claim is warranted by synthetic recovery or by using geographically unrelated data.

**Calibration data window (revised 2026-12-10).** Fit on the Pacific weekdays 11 and 14–18 Dec 2026 (at least 4 must pass the threshold); hold out 5–8 Jan 2027 (at least 2 must pass; 11–13 Jan replace failed days) and at least one detector not used in fitting. The January hold-out is complete at 13:30 Colombo on 9 Jan. The partial 9 and 10 Dec archives are below the day threshold and are used only for pipeline testing. If the January hold-out fails the threshold, fit on 11–16 Dec and hold out 17–18 Dec instead. Build the pipeline on fit days or synthetic data before 9 Jan. Traffic on 21 Dec–1 Jan is atypical and is not used; report any shift between December and January traffic. State what is fitted and what is evaluated; evaluating count error on the same counts used to build demand is circular. GEH is computed on hourly flows. No calibration claim is made until the feed column mapping is verified and the completeness threshold in `docs/discovery/FEASIBILITY_AND_DATA.md` §5 is met.

## 8. Target UI and product functionality

Use a cohesive professional navy/blue design with accessible typography, clear units, legends, and provenance labels. Previous generated images are design mockups, not implemented screenshots or measured results. The expanded design should support these pages; combine related views if necessary to reduce UI work.

| Screen | Functional content |
|---|---|
| Dashboard | Network/workspace selector; latest available recorded/simulated observations; scenario summary; forecasting snapshot; status/source and links to modules. |
| Traffic Data / CCTV Analytics | Video upload or approved sample playback, annotated detections, line count setup, vehicle counts/classes, interval chart, source and evaluation. |
| GPS & Sensors | Dataset selectors, GPS aggregate/map visualization, sensor time series, quality/missingness and import status. May be tabs of Traffic Data. |
| Forecasting | Location, metric, forecast origin, 15/30/60-minute outputs, history/forecast chart and model evaluation. |
| Scenario Simulator | Benchmark/OSM selection, demand input, eligible closure selection on map, routing view, ML prediction for compatible configurations and SUMO job run/replay. |
| Scenario Comparison | Same demand normal versus closure, matched seed/configuration, speed/time-loss/journey/completion comparison, detour/route status and source-specific metrics. |
| SUMO & Calibration | Reference run results, simulation job status, visualization, calibrated vs uncalibrated comparison, observation mapping and validation evidence. |
| Model Evaluation | Separate surrogate, forecast and CV results; measured baseline comparisons, per-target/horizon metrics, runtime, residuals, limits and dataset split. |
| Dataset Explorer | Manifest, split counts, schemas, filters, sample records, distributions and source metadata. |
| About / Reports | Purpose, architecture/methodology, team contributions, limitations, links to evidence; export a small CSV or report where useful. |

Show loading, failure and unsupported-model states. Do not display placeholder values as computed outcomes. Separate actual observation, SUMO simulation, ML estimate, historical forecast and design-preview labels. Use charts with consistent units or separate axes, not misleading mixed-unit bars. Map closures and route colors must match actual simulation configuration. Do not render a congestion heatmap from aggregate-only results unless edge-level measurements exist.

## 9. Architecture and candidate technology stack

Prefer a modular monorepo with a production-oriented web application, reusable Python domain modules and small, independently testable interfaces. Avoid unnecessary microservices or extensive platform setup. The following is a recommended direction, not a ratified architecture decision; choose compatible versions and document installation commands during Stage 03.

| Layer | Recommended initial technology |
|---|---|
| Web frontend | Next.js, TypeScript, Tailwind CSS, accessible components (e.g., shadcn/ui) |
| Mapping / charts | MapLibre GL JS, GeoJSON, Plotly or Recharts (choose one primary chart library) |
| API | Python, FastAPI, Pydantic, OpenAPI |
| Data / persistence | pandas, NumPy, versioned CSV/Parquet and artifact manifests; PostgreSQL and PostGIS if required for saved runs or spatial queries |
| Simulation | Eclipse SUMO, netconvert, headless subprocess; TraCI/libsumo only where justified |
| ML training/inference | scikit-learn, joblib (trusted artifacts only), optional XGBoost |
| CV | OpenCV, compatible licensed pretrained detector and tracker |
| Job execution | Bounded background worker with persisted job state; Redis/Celery if the team needs durable queued execution and can run it reliably |
| Tests | Pytest, frontend unit/component tests, Playwright smoke/end-to-end tests |
| Packaging / CI | Git, GitHub, Docker Compose, GitHub Actions |
| Hosting | Local reproducible deployment first; affordable hosted demo if practical and allowed. Avoid mandatory paid infrastructure or indefinite hosting. |

Preserve a minimal CLI/local research harness regardless of frontend choice. A Streamlit fallback can be used only if the web frontend becomes a critical blocker; do not build two full UIs. Do not introduce PostGIS, Redis, authentication, MLflow, DVC, Kubernetes or additional services solely to increase stack size. Pin versions after testing them. Prefer simple versioned dataset/model manifests over dedicated MLOps infrastructure for a finite project.

### 9.1 Logical architecture

```text
                         OFFLINE / RECORDED DATA SOURCES
              CCTV clips             GPS trajectories          Sensor records
                  |                         |                       |
           Detection/tracking       Trajectory processing       Sensor ingestion
                  +-------------------------+-----------------------+
                                            |
                           Provenance-aware observation store
                                  |                       |
                            Forecast training        Matching observations
                                  |                       |
                            Forecast inference       Calibration workflow
                                                          |
   Network configs / OSM --> SUMO runner <--------- calibrated parameters
                                 |
                   Raw output + metric extraction
                                 |
              Scenario dataset -> surrogate training/evaluation
                                 |                   |
                                 |            model artifacts
                                 |                   |
                           Simulation API      Surrogate inference
                                 +-------------------+
                                            |
                       FastAPI service / job and artifact orchestration
                                            |
                            Next.js dashboard and scenario lab
```

Data stores, queues and modules can run on the same machine. Separate offline training from online inference. Independent observation datasets may be served in separate workspaces; do not implicitly join them. Each prediction artifact must bind its feature schema, data/configuration/network version and supported domain. A changed network must not use the old surrogate without compatibility and evaluation checks.

### 9.2 Shared contracts (finalize before parallel implementation)

| Contract | Required content |
|---|---|
| `NetworkSpec` | Network ID/version, synthetic vs OSM, edge IDs/geometry, valid closure IDs, coordinate reference, attribution. |
| `ScenarioSpec` | Network/config version, requested demand and units, closure edges, run time, seed, route policy, validation status. |
| `SimulationResult` | Scenario/run ID, requested/departed/arrived/unfinished counts, named metrics/units, run status, diagnostic metadata and wall-clock runtime. |
| `Observation` | Source/location/time/metric/value/units, quality and provenance, compatible network association if verified. |
| `ForecastRequest/Result` | Source/location, origin, metric, horizon, model ID/version, values and supported-domain/error metadata. |
| `SurrogateRequest/Result` | Compatible scenario inputs, model ID/version, predicted metrics and units, support/validation information. |
| `CalibrationResult` | Observation mapping, fit/holdout windows, configuration versions, actual error comparisons and data provenance. |
| `JobStatus` | ID, type, queued/running/succeeded/failed/canceled state, progress if meaningful, errors, result reference and timestamps. |
| `EvaluationArtifact` | Dataset/split/model identifiers, per-target/horizon metrics, baselines, benchmark environment, actual evidence and limitations. |

Candidate routes: `/networks`, `/scenarios`, `/predictions/scenario`, `/simulations`, `/jobs/{id}`, `/observations`, `/video/analyses`, `/forecasts`, `/calibrations`, `/evaluations`, `/datasets`. These are conceptual API groups, not finalized URLs. Establish OpenAPI schemas and example fixtures, consistent units, errors and input limits before frontend and backend diverge. Frontend mock data is permissible only for isolated development and must be replaced or labeled in the integrated release.

### 9.3 Engineering, security and reliability

- No arbitrary user-supplied shell commands or unrestricted filesystem paths; validate uploaded content, cap video size/duration and simulation time/concurrency, isolate worker files, use safe subprocess argument lists and clean temporary artifacts.
- Restrict public demo data to authorized artifacts; protect secrets through environment variables; avoid exposing raw location trajectories, identifiable video, server filesystem or model serialization endpoints. Check licenses for datasets, maps, libraries and pretrained weights.
- Use typed service boundaries, explicit errors, structured logging, deterministic seeds, reproducible scripts, dependency locks and meaningful tests. Handle model/network incompatibility and unsupported data explicitly.
- Authentication is needed only if exposure or actual multi-user requirements warrant it; do not claim secure production operation just because an auth screen exists.
- Provide clear README setup, example configuration, no-cost local demo path and CI commands. Avoid any permanent dependence on private agent accounts or paid APIs to execute the finished application.

## 10. Five-member team and ADLC tool allocation

The team has five students (Gayashan, Lasal, Yasith, Hesara and Pasindu), following a human-led, hybrid AI-assisted ADLC. AI tools (Gayashan's decision, 2026-12-09, recorded in `docs/discovery/APPROVAL_RECORD.md` §1a): Gayashan uses Claude Code; Lasal, Yasith, Hesara and Pasindu use Codex. Claude Code mainly supports product discovery, requirements, system architecture, implementation planning, Gayashan's development tasks and system integration. Codex supports Lasal, Yasith, Hesara and Pasindu's development, testing, debugging and peer reviews. Reviews may use Claude Code, Codex or both, followed by human verification and approval by the responsible members. There is no claim that any agent is infallible. Team members remain accountable for their code, experiments and decisions. The following responsibility allocation is proposed pending confirmation of actual skills and availability; it intentionally gives Gayashan implementation ownership as well as planning responsibilities to cover all advanced modules in parallel. Workload rebalancing is decided in the Stage 02–04 planning package; the proposed changes are in `docs/discovery/APPROVAL_RECORD.md` §5. The allocation below was revised on 2026-12-09 so that every member gains practical ML experience; it was updated on 2026-12-24 to match the workload changes agreed by all five members (reported by Gayashan), which are recorded in `docs/planning/IMPLEMENTATION_PLAN.md`. Team hardware: four Windows machines (including Gayashan) and one macOS machine.

| Member | Ownership (task owners: `docs/planning/IMPLEMENTATION_PLAN.md`) | Concrete outputs |
|---|---|---|
| Gayashan — CV, backend server and coordination | Claude Code; CCTV detection, tracking, classification and counting; threshold tuning and fine-tuning on team-annotated frames; CV API, page and tests; backend server (API skeleton, jobs, persistence) and CI; all organising work (planning, learning sessions, integration review, claims check, report compilation, slides and release) | Annotated frames and splits; pretrained vs adapted evaluation; CV model card; runnable backend; integration review records; release manifest, report and release |
| Lasal — Simulation and surrogate ML | Codex; SUMO runner, six-node v1 (240 runs) and v2 datasets, OSM import and closures; surrogate regression training, tuning and evaluation; calibration protocol; scenario API, page and tests | Reproducible configs and datasets; surrogate model card and results; closure comparison; calibration protocol |
| Yasith — Traffic forecasting | Codex; PEMS-BAY preparation, EDA, features and 15/30/60-min speed forecasting with temporal validation and baselines; ML protocol template and shared evaluation module; forecasting API, view and tests; Model Evaluation and Dataset Explorer pages | Forecasting model card and results on both splits; shared evaluation code; ML protocol |
| Hesara — Sensor data, calibration, contracts and deployment | Codex; feed collector, ingestion and data quality; flow forecasting on the archived feed (feasibility-dependent, reusing Yasith's code); calibration parameter search and evaluation on Lasal's runner; shared data contracts; first vertical slice; Docker deployment and security checks; sensor API, page and tests | Verified feed mapping and completeness reports; flow forecasting results; calibration evidence; contracts and fixtures; deployment |
| Pasindu — GPS ML and frontend foundation | Codex; Porto preparation, trajectory cleaning and geospatial features; trip travel-time regression (feasibility-dependent); frontend foundation (app shell, map and chart components, end-to-end test harness); GPS API, view and tests | GPS manifest and fixtures; travel-time model card and results; frontend shell and shared components; end-to-end tests |

Every member owns one trained and evaluated ML experiment end to end (problem framing, dataset understanding, EDA, preprocessing and features, baseline, training, evaluation and error analysis, integration and tests, documentation) and explains it at the viva. Pretrained inference, data ingestion or UI work alone does not count as a member's ML experiment. Gayashan builds the shared backend foundation and Pasindu the frontend foundation; each member implements the API endpoints, UI components and tests of their own module against the agreed contracts. Gayashan coordinates architecture and integration but is not the sole reviewer or merge gate: ML peer reviews run Gayashan→Lasal, Lasal→Pasindu, Pasindu→Gayashan and Yasith↔Hesara, and three learning sessions (TT-095, TT-100, TT-101) cover each method. Lasal/Yasith jointly own metric definitions and Hesara/Pasindu jointly own API/UI contracts. If workload proves unequal, shift tasks rather than leave members idle or overload anyone. All members contribute to presentation and final documentation.

## 11. ADLC workflow and approval gates

The team's working ADLC is human-led, hybrid AI-assisted (Claude Code for Gayashan, Codex for Lasal, Yasith, Hesara and Pasindu) and iterative. It is not a universally standardized process. Keep planning lightweight enough to fit part-time work before the 17 January feature freeze. Discovery/specification/architecture may overlap with authorized feasibility spikes and scaffold setup; do not wait for a large document set before running critical data and SUMO tests. Do not parallelize incompatible implementations before shared contracts are approved.

| Stage | Required output and gate |
|---|---|
| 01 Product Discovery | Problem, representative users, existing solutions, ML questions, data availability, scope for the 25 January deadline, constraints, risks, non-goals. Confirm idea submission. Verify critical resources through small feasibility tests. Team approves scope and fallback. |
| 02 Product Specification | Concise PRD/SRS, page workflows, prioritized user stories, measurable acceptance criteria, ML experiment design. Requirements traceable and testable. |
| 03 System Architecture | Stack decision, module boundaries, typed data/API contracts, model applicability, job handling, security, deployment approach. Owners sign off affected interfaces. |
| 04 Implementation Planning | Task IDs, dependencies, ownership, estimates, integration checkpoints, tests, release gates, feature cut decisions. |
| 05 Environment Setup | Shared repo, version locks, `.env.example`, reproducible commands, CI, `AGENTS.md` (shared agent rules) and a short `CLAUDE.md` that references it, small fixture data. Everyone can run starter tests. |
| 06 Agentic Development | Small reviewable PRs, real tests, artifacts and documentation. Parallel module development under contracts. |
| 07 Integration | Continuous integration from first vertical slice; real UI-to-API-to-engine paths, not only mocks. |
| 08 Verification & Validation | Held-out ML results, data quality, calibration evidence, CV counts, simulation correctness, security checks and end-to-end evidence. |
| 09 Deployment & Academic Release | Versioned final app, reproducible setup, actual screenshots, report, demo, presentation and contribution evidence. |
| 10 Closure | Tag final release; archive permitted data/artifacts, document limitations and contributions; stop unnecessary hosted resources and active development at assignment completion. No post-assignment roadmap. |

Planning and review workflow: Claude Code (with Gayashan) reads shared context, identifies unresolved questions, proposes decisions and concise specs; Codex supports Lasal, Yasith, Hesara and Pasindu's development, testing, debugging and peer reviews. Critical reviews may use Claude Code, Codex or both, in a session with no prior context, against assignment, feasibility, interfaces, evidence and security. The responsible members then verify the findings themselves, and Gayashan with the affected members approves decisions. The Stage 01 discovery review (a fresh Claude Code session, `docs/discovery/INDEPENDENT_REVIEW.md`) stands as completed review evidence with its independence caveat and is not repeated. Record accepted, deferred and rejected findings with rationale in an approval record. Agent agreement does not prove correctness, and a fresh session still shares the model's blind spots. Use agents for planning, implementation, testing and review, but require human ownership and actual execution evidence. Every student must be able to explain the ML concepts and code they contributed. Log AI assistance in `docs/AI_USE.md`; never add AI tools as Git co-authors. Verify allowed AI use and disclose it as required by the lecturer.

Stages 02–04 run as one coordinated planning package on 14–20 December: separate PRD, architecture/contracts and implementation-plan deliverables, each with its own approval gate, drafted in parallel while feasibility spikes continue.

## 12. Execution plan to 25 January 2027

> **Superseded (2026-12-24):** for current dates, tasks and owners use `docs/planning/IMPLEMENTATION_PLAN.md`. The schedule below is kept as the Stage 01 record.

This is a delivery target, not a measured velocity or guarantee. The earlier 14-day sprint (10–23 December, with a 15 January hard stop) assumed a December deadline and is replaced. The project deadline is **Mon 25 January 2027** (tentative in the assignment brief). Work runs part-time from Thu 10 December; the availability reported by Gayashan, Hesara and Yasith is 1–2 hours a day, up to 2–3 when necessary. The full target scope is unchanged. Development ends at the feature freeze on **Sun 17 January**; the last week is for fixes, evidence, the report and rehearsal.

| Dates | Gayashan CV / integration | Lasal Simulation / surrogate | Yasith Forecasting | Hesara Sensors / calibration / backend | Pasindu GPS / frontend |
|---|---|---|---|---|---|
| 10–13 Dec | Discovery sign-off; filming check | Machine report; SUMO install; OSM candidates | PEMS-BAY dataset understanding; split and metric protocol | VM and backup collectors; feed mapping research | Porto download and dataset understanding; UI setup |
| 14–20 Dec | Coordinate the Stage 02–04 planning package (sign-off 20 Dec); CV spike on a licensed clip; contracts | Re-pilot with entry-wait metrics; network revision; OSM import spike; corridor choice with Yasith; v2 design | EDA; corridor sensors with Lasal; ML protocol template | Verified column mapping; daily completeness report; backend design | Porto subset, cleaning and fixtures; wireframes; frontend design |
| 21–27 Dec | Agent instruction files and repository setup; record clip; counting pipeline; annotate sampled frames | Freeze v1, generate 240 runs; surrogate EDA and baselines | Features; persistence and seasonal baselines on validation; shared evaluation module | Backend skeleton and CI; sensor ingestion and QA; flow EDA on archived days | Frontend shell; GPS EDA and features; travel-time baselines |
| 28 Dec – 3 Jan | Pretrained baseline and threshold tuning; fine-tuning pilot; midpoint review on 3 Jan | LR/RF on v1; v2 generation; closures on the OSM network | Direct RF/GBM per horizon; tuning on validation | Job runner and persistence; flow baselines and models on fit days | GPS models and tuning; map and chart components |
| **Sun 3 Jan: gates** | CV gate: fine-tuning go/no-go (else surrogate experiment with Lasal) | Gates: v1, v2, OSM, surrogate validation | Gate: validation results | Gates: mapping, ≥4 fit days, flow baseline | Gate: GPS baselines and model on validation |
| 4–10 Jan | Adapted vs pretrained on the held-out segment; error analysis; CV API, page and tests | Test evaluation and error analysis; scenario API, page and tests; calibration pipeline with Hesara on fit days | Test evaluation on both splits; error analysis; forecasting API and view | Calibration parameter search with Lasal; sensor API and page; Docker deployment | Test evaluation and error analysis; GPS API and view; end-to-end smoke tests |
| 11–17 Jan | Full product integration review; prioritize defects; **feature freeze 17 Jan** | Calibration on the January hold-out with Hesara; reproducibility tests | Model card; latency and residuals | Flow test and calibration evaluation on the January hold-out; integration, CI and security checks | Complete integrated workflows, dataset explorer; accessibility polish |
| 18–21 Jan | Fix release blockers; verify claims; compile report and contributions; **release candidate 21 Jan** | Fix simulation issues; model card; handoff configs | Verify metrics and reproducible training | Clean setup and deployment verification; model card | Fix UI and integration defects; model card; screenshots |
| 22–24 Jan | Rehearse pitch, demo and viva; tag the final release | Explain simulation and surrogate methods | Explain forecasting methods | Explain flow forecasting and calibration methods | Explain GPS method; demo walkthrough |
| **Mon 25 Jan** | Presentation and submission (tentative date) | ← | ← | ← | ← |

### 12.1 Dependency and feasibility checkpoints

- **Sun 13 Dec:** identify actual downloadable/authorized datasets, compute and member availability. Primary and backup collectors running. No paid accounts or data permissions assumed.
- **Sun 20 Dec:** working small SUMO pilot, CV inference spike, usable timestamped series and GPS sample, agreed metric and API contracts; planning package signed off. If external dataset access fails, use alternative lawful sources, prioritize small subsets, record blocker.
- **Sun 27 Dec:** working simulator dataset pipeline, first baselines for each experiment, at least one real-data adapter and a UI/API skeleton. Add complexity only after these foundations.
- **Sun 3 Jan (feasibility gates):** normal and closure simulation, model inference, and at least one observation-to-forecast path demonstrable. Review capacity honestly; cut optional model complexity, rich reports, live connectors and multi-network generalization before required ML evidence. Each advanced module has a named gate with a fallback (`docs/discovery/APPROVAL_RECORD.md` §4); a failed gate changes that module's depth, not the overall target.
- **Wed 13 Jan:** all target modules should have an integrated minimal implementation or an explicitly documented unmet requirement; no pretend success. Preserve benchmark and offline replay as a reliable demo path.
- **Sun 17 Jan:** feature freeze. Remaining time is for defects, evaluation, reproduction, the report and presentation, not adding new major modules.

### 12.2 Scope reduction order under pressure

1. Omit optional LSTM/GNN/RL, fine-tuning, multiple cities, arbitrary timed/multi-edge closure combinations, elaborate reports, authentication and cloud hosting if not necessary.
2. Limit forecasting to a single sensor, CV to a small authorized video clip, GPS to a small recorded subset, OSM to one bounded area, and calibration to a few fitted parameters. Maintain real evaluation for each implemented ML task.
3. If external real data are inaccessible, use alternate recorded datasets and clearly mark independent locations/replay. Synthetic fixtures are not real-data evidence. If imported-network surrogate is unsupported, use SUMO there and benchmark ML on six nodes.
4. If unavoidable, declare incomplete modules in the final report rather than ship nonfunctional screens. Protect original working academic core: real SUMO experiments, trained/evaluated regression models, scenario comparison and reproducible UI. Do not sacrifice assessment integrity to meet a feature-count promise.

## 13. Repository and agent instructions

Suggested monorepo structure, to be adapted to the architecture. Create only files with useful content and avoid empty future scaffolding.

```text
TrafficTwin-AI/
├── PROJECT_CONTEXT.md
├── README.md
├── AGENTS.md
├── CLAUDE.md
├── .env.example
├── docs/
│   ├── discovery/
│   ├── requirements/
│   ├── architecture/
│   ├── research/              # dataset and ML protocols, results/model cards
│   ├── planning/              # tasks and ownership
│   ├── testing/               # actual verification evidence
│   └── decisions/             # concise ADRs and product decisions
├── contracts/                 # OpenAPI/schema and examples as appropriate
├── frontend/
├── backend/
├── simulation/                # networks, runner, calibration, metrics
├── ml/                        # surrogates, forecasting, inference/evaluation
├── ingestion/                 # video, GPS, sensors and quality checks
├── data/                      # small permitted fixtures and manifests only
├── artifacts/                 # metadata; large/restricted files excluded
├── tests/
└── infrastructure/           # compose, CI or deployment configuration
```

Prepared in Stage 05: `AGENTS.md` is the authoritative shared instruction file (engineering conventions, testing requirements, architecture constraints and agent behaviour rules), used by Codex and Claude Code alike. `CLAUDE.md` holds only Claude Code-specific instructions and references `AGENTS.md`. Neither file duplicates the other or this context, and they must not conflict. Keep raw and archived observation data outside the repository. Keep approved specs in version control. Do not copy unrelated README or personal CV files into the project. Never commit keys, personal data, unlicensed videos or large raw datasets. Use protected `main`, short-lived task branches and PRs, with `develop` only if useful. Small frequent integrations reduce conflicts. Use CI and at least one human reviewer for significant changes. Shared interfaces cannot change without owner review.

### 13.1 Agent-ready task format

Every task includes ID, owner, release/priority, objective, linked requirement, relevant files/contracts, dependencies, input/output schema, scope boundaries, testable acceptance criteria, test commands and required evidence. The agent must inspect current repo state, propose a concise implementation approach, implement only the task, run actual tests, report changes/results/blockers and update documentation. No broad unrelated refactors, destructive changes, unapproved dependencies, fabricated tests or unauthorized contract changes. Tests that could not run must be listed as not run.

Example task: `TT-CV-001` — implement recorded video line-crossing counting. Given a permitted clip and valid line config, emit per-direction track-deduplicated counts, interval timestamps and annotated frames/replay, handle corrupt input and invalid config, evaluate against held-out manual labels, expose metadata and actual runtime, and include unit and integration tests. Do not identify people or read plates. Do not call recorded playback live.

## 14. Definition of done and acceptance evidence

A module is complete only when its real workflow runs, supported inputs and failures are handled, relevant tests pass, results are traceable and limitations are documented. A generated UI or a passing mock alone does not satisfy completion. The release manifest should list each feature as implemented and verified, implemented with limitations, not implemented, or blocked; include evidence references and owner.

| Area | Final acceptance evidence |
|---|---|
| Original benchmark | Versioned six-node network, valid routing/closure, actual pilot and full dataset or documented deviations; reproducible metrics and seeds. |
| Surrogate | Fitted models, split manifest, held-out scores and simple baselines, prediction/verification workflow and measured latency. |
| Road closure | Valid bounded OSM network with supported selectable edges; normal vs closure run; no-route case; clear model support status. |
| Video | At least one authorized recorded clip processed end to end; overlay, deduplicated counts, provenance and manual/annotated evaluation. |
| GPS | At least one real authorized recorded subset imported and aggregated; traceable timestamp/units/quality and validation examples. |
| Sensors | Actual recorded detector series imported with interval, quality and source; no fabricated live feed. |
| Forecasting | Actual trained model, persistence comparison, chronological test metrics for 15/30/60 minutes and working replay view. |
| Calibration | Reproducible parameter fitting and held-out evaluation against matching observed data when available; otherwise explicit synthetic demonstration and unmet real-data gate. |
| Software | UI/API integration, actual tests, error handling, reproducible installation or container deployment, versioned release. |
| Research & academic | Honest methods/results, negative findings, limitations, assignment-aligned report, demo and presentation. |
| Portfolio | README with project purpose, actual architecture/stack, screenshots from running app, demo video if feasible, reproducibility instructions, actual contribution record and measured achievements. |

No claim of production readiness, real-world prediction accuracy, live traffic monitoring, successful field calibration, model superiority or specific runtime speedup without appropriate evidence. Report synthetic, recorded, simulated and measured values distinctly. Academic evaluation, project learning and portfolio evidence are the success criteria; commercial launch is not one.

## 15. Risk register and unresolved decisions

| Risk | Mitigation / decision |
|---|---|
| Scope ambitious for part-time work (1–2 h/day reported); agent speed unknown | Parallel owners, contract-first integration, weekly checkpoints, strict feature freeze, small working slices and documented fallbacks. |
| Access/license/compute for CV, GPS or sensor data | Confirm in the first week; use lawful small recorded subsets, CPU-friendly detector, limited sensors; avoid assumed live feeds and private APIs. |
| Cross-location data mismatch | Explicit independent source workspaces; calibrate only with same-site/time observations. |
| Weak benchmark signal, only 24 scenarios | Pilot, valid metrics, grouped split, simple baselines and justified expansion before final test. |
| Forecast leakage | Chronological splits by target time, past-only features, persistence baseline, source manifests. |
| Incorrect closures or non-representative map | Verify topology/edge permissions and route outcomes, document invalid/no-route cases. |
| Unsupported ML on new networks | Compatibility checks; separate training/evaluation or SUMO-only imported-network predictions. |
| Agent-generated insecure/incompatible implementation | Contract review, human ownership, actual integration tests, dependency and input checks. |
| Gayashan overloaded or unavailable | Peer reviews, delegated module decisions, shared task tracking, Hesara/Yasith support on ingestion/ML. |
| Missing actual evidence at submission | Freeze early, preserve runs/configs, capture actual results, document failures and individual contributions. |
| Rubric / final deadline unverified | Confirm when shared in lectures; follow submission requirements. AI tools are allowed (§1.1); keep `docs/AI_USE.md`. |

Open decisions for discovery: actual submission/title status; assignment rubric; exact kickoff and availability; machine RAM/CPU/GPU/OS; approved data licenses/downloads and matched calibration site; bounded OSM selection; stack versions; model and detector license; exact target labels and acceptance thresholds; hosting cost cap; repository access and contribution policy; code licence (agreed by all five members) and data notices. Do not ask again whether the team has five members, which AI tool the team uses, whether AI tools or a public repository are allowed, whether the goal is a startup, or whether advanced features are targeted; those are settled context. Ask only consequential unanswered questions, in manageable groups.

## 16. Stage 01 instructions to Claude Code

Read this entire file and inspect actual repository contents. Start with a short understanding of the project, identifying critical uncertainties and contradictions. Conduct focused Product Discovery, prioritizing the December 10 submission, data/compute access and feasibility before 25 January. Use credible official sources and research literature for new claims; verify actual dataset downloads/licenses and never fabricate citations. Keep the discovery phase concise (target 10–13 December); create the following compact artifacts, merging documents where useful:

- `docs/discovery/PRODUCT_DISCOVERY.md`: user problem, relevant existing solutions, research questions, scope/non-goals, evidence and assumptions.
- `docs/discovery/FEASIBILITY_AND_DATA.md`: verified resource inventory, small feasibility spikes, matched data plan, risks and fallback decisions.
- `docs/requirements/PRD.md`: after discovery approval, priorities, workflows and testable acceptance criteria.
- `docs/architecture/ARCHITECTURE.md` and shared contracts: after specification review; stack and interface decisions with reasons.
- `docs/research/ML_PROTOCOL.md`: pilot/config, data schemas/splits, separate surrogate/forecast/CV/calibration methodology, baselines and evidence plan.
- `docs/planning/IMPLEMENTATION_PLAN.md`: concrete schedule to 25 January 2027, task packages, ownership, checkpoints, feature freeze and release gates.
- `docs/discovery/APPROVAL_RECORD.md`: review findings traced to decisions, corrections, actions, owners and conditions.
- `docs/AI_USE.md`: running log of AI assistance for academic disclosure.
- `AGENTS.md`, `CLAUDE.md`, `README.md`: shared agent rules, Claude Code-specific instructions and actual setup, prepared in Stage 05.

Do not create lengthy redundant documentation or launch broad parallel coding before relevant requirements/contracts are approved. Small authorized feasibility experiments are encouraged immediately. Claude Code (with Gayashan) drafts plans; reviews by Claude Code, Codex or both critique assumptions and contracts; the responsible members verify the findings, and Gayashan and the team approve material decisions. Start parallel implementation as soon as the affected contracts and acceptance criteria are agreed; iterate on decisions based on real evidence.

**First action:** Verify idea submission and deadline, inspect repo, delegate the first feasibility work, identify the minimum usable data for all target modules, and propose a short discovery execution plan and decision questions. Do not ask Gayashan to choose between the original basic MVP and expanded vision: the expanded target is established, the original benchmark is the protected fallback, and feature depth must be decided by evidence.

## 17. Final closure and portfolio handover

At academic completion, release/tag the stable application, archive permitted experiment artifacts and evidence, and stop active development. Public repository and demo publication are subject to university rules and third-party licensing; a reproducible local setup is sufficient if permanent hosting is impractical. Remove credentials, stop unnecessary paid cloud resources, record known defects and limitations, and do not promise maintenance. Prepare individual CV bullets only after verifying who actually implemented/reviewed which work and what metrics were measured. Unimplemented extensions may appear as limitations, not commitments to future work.

## 18. Revision history and status

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-09 | Original benchmark and then-proposed commercial roadmap consolidated in discussion. |
| 0.2 | 2026-12-09 | Commercial continuation explicitly removed; academic/portfolio completion became final goal. |
| 1.4 | 2026-12-24 | Task ownership updated to the agreed workload changes (§4 CCTV row, §10): Gayashan takes the backend server, CI and all organising work; Hesara keeps contracts and deployment and runs the first vertical slice; Yasith takes the Dataset Explorer page; detector fine-tuning is planned work. §12 marked as superseded by the implementation plan. |
| 1.3 (update) | 2026-12-11 | Stage 01 approved with conditions: all five sign-offs recorded and the new timeline agreed. No scope change. |
| 1.3 | 2026-12-10 | Timeline corrected: the project deadline is 25 January 2027, so the 14-day sprint and 15 January hard stop are replaced by a part-time plan with gates on 3 January, feature freeze on 17 January and a release candidate on 21 January (§12). Calibration fit and hold-out windows moved after collector gaps on 9–10 December (§7.5). Scope, owners, research questions and fallbacks unchanged. |
| 1.2 (update) | 2026-12-10 | Lecturer's answers recorded: AI tools and a public repository allowed, one mark for the whole group; rubric still open. No scope change. |
| 1.2 | 2026-12-09 | AI-tool allocation corrected: Gayashan Claude Code, Lasal, Yasith, Hesara and Pasindu Codex; hybrid ADLC; `AGENTS.md` (shared) plus `CLAUDE.md` (Claude Code-specific) in Stage 05; reviews by Claude Code, Codex or both plus human verification. Workload redesigned so each member owns one trained ML experiment plus their module's API, UI and tests (proposal, `APPROVAL_RECORD.md` §5); GPS moves to Pasindu end to end; flow forecasting (Hesara) and GPS travel-time regression (Pasindu) added as feasibility-dependent experiments with fallbacks; sensor anomaly detection not adopted. Scope, technical decisions, deadlines and fallbacks otherwise unchanged. |
| 1.1 | 2026-12-09 | Stage 01 review resolution (pending team sign-off): Claude Code for all members with fresh-session plus human review; calibration window and hold-out; conditional calibration wording; entry-wait delay metrics; benchmark v2 plan; consolidated Stage 02–04 package; Day-7 gates; 15 Jan hard stop. Hardware corrected (4 Windows incl. Gayashan, 1 macOS); GPS split: Hesara prepares the data, Pasindu builds the adapter and view (proposed). |
| 1.0 | 2026-12-09 | Expanded two-week target: real recorded CCTV/GPS/sensors, temporal forecasting, selectable closures, calibration, full-stack UI and original evaluated ML surrogate. Added minimum depth, data candidates, parallel owners, 14-day checkpoints, evidence and closure requirements. |

This is a consolidated context reconstructed from the conversation and the previous documented plan; no repository inspection, dataset download, model training, simulation run, test execution or deployment has been performed as part of creating this file. Actual implementation progress is unknown. Maintain approved decisions and revise this context when necessary; preserve historical evidence rather than rewriting plans as achievements.
