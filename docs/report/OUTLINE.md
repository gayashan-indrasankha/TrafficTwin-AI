# TT-098 · Final report outline

**Draft.** Owner: Gayashan. This is the plan for the report. It is not the report text.

## 1. Rules for every section

- Take result numbers only from section 3 of the release manifest
  ([70](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/70)) or from the saved result files.
- Next to each result, write its limits from section 4 of the manifest.
- Write the label of each number: `observed`, `simulated`, `ml_estimate`, `forecast_replay` or `synthetic`.
- Results from different places are never combined or compared as one network.
- Recorded data is never called live. Do not say that a method is new.
- Write weak results as clearly as good ones.
- Write your own section in your own words. If an AI tool drafts it, read and correct it, and say so in section 15. Cite a source only after you have read the part that you use.
- No student index numbers, secrets, CCTV images, faces or number plates in the repository.

**Format.** The assignment gives no template, page limit or reference style, and the lecturer lets us choose (reported by Gayashan
on 1 January 2027). We use one PDF, simple English and IEEE references. The assignment also says that more details about the
evaluation will come in the lectures. If they come, we check the report against them.

## 2. Sections

| No. | Section | Writer | Main sources in the repository |
|---:|---|---|---|
| 1 | Summary | Gayashan | Release manifest |
| 2 | Introduction: problem, users, goals, research questions | Gayashan | [Product discovery](../discovery/PRODUCT_DISCOVERY.md), [PRD](../requirements/PRD.md) |
| 3 | Related work | Gayashan, each member checks their topic | Section 4 of this outline |
| 4 | System: architecture, pages, contracts, tests, Docker | Gayashan, Hesara and Pasindu check | [Architecture](../architecture/ARCHITECTURE.md), [test records](../testing/) |
| 5 | Data: sources, licences, periods, splits | Gayashan, each data owner checks | [Dataset manifests](../../data/manifests/) |
| 6 | Shared method: splits, baselines, one test run, peer reviews | Gayashan, Yasith checks | [ML protocol](../research/ML_PROTOCOL.md) |
| 7 | RQ1: can ML replace a SUMO run? | Lasal | [Model card](../research/RQ1_MODEL_CARD.md) |
| 8 | RQ2: speed forecast | Yasith | [Model card](../research/RQ2_MODEL_CARD.md) |
| 9 | RQ3: vehicle counting | Gayashan | [Model card](../research/RQ3_MODEL_CARD.md) |
| 10 | RQ4: calibration of the SR-87 simulation | Hesara | [Report](../research/RQ4_CALIBRATION.md) |
| 11 | RQ5: flow forecast | Hesara | [Model card](../research/RQ5_MODEL_CARD.md) |
| 12 | RQ6: taxi travel time | Pasindu | [Model card](../research/RQ6_MODEL_CARD.md) |
| 13 | All results together, and what they mean | Gayashan, all check | Release manifest |
| 14 | Limitations | Gayashan, all check | Release manifest |
| 15 | How we used AI | Gayashan, all check | [AI log](../AI_USE.md) |
| 16 | Contributions | Each member writes their own statement | Merged pull requests |
| 17 | Conclusion | Gayashan | |
| 18 | References | Gayashan | [Reference list](18-references.md) |

The task names five experiments. These are the five ML experiments: RQ1, RQ2, RQ3, RQ5 and RQ6. The calibration (RQ4) is not
supervised learning, so it is a separate study. The report includes all six.

**Every experiment section (7 to 12) answers the same questions in this order:** question, data and split, method, baselines,
how the settings were chosen, test result, where it fails, limits, what the writer learned.

## 3. Figures

| Section | Figure | State |
|---|---|---|
| System | Architecture diagram | [Ready](figures/architecture.png) |
| System | Screenshots of the pages | To make after the Dashboard fix (TA-77). Not of the CCTV replay |
| RQ1 | [v1 test](../research/rq1_test.png), [v2 in range](../research/rq1_v2_in_range.png), [v2 high demand](../research/rq1_v2_high_demand.png) | Ready |
| RQ2 | [Daily profile](../research/figures/rq2/daily_profile.png), [peak periods](../research/figures/rq2/peak_periods.png), [weekday and weekend](../research/figures/rq2/weekday_weekend.png), [sensor correlation](../research/figures/rq2/sensor_correlation.png) | Ready. They show the data, not the test results |
| RQ3 | Count error by vehicle type, before and after fine-tuning | [Ready](figures/rq3-error-by-type.png) |
| RQ4 | Error before and after calibration, by hour | [Ready](figures/rq4-error-by-hour.png) |
| RQ5 | [Flow forecast](../research/rq5-flow.png) | Ready |
| RQ6 | Error by trip length and time of day, model against baseline | [Ready](figures/rq6-error-by-group.png) |
| Results | Model error as a share of the best baseline error, for every experiment | [Ready](figures/results-overview.png) |

New figures use only saved results. No model is run again for a figure. To draw them again, run
`python docs/report/figures/make_figures.py` from the repository root.

## 4. Sources for related work

Title, authors and year of each paper were checked in the Crossref, DataCite, arXiv or publisher record. The papers were not
read in full. The writer must read a source before the report says what it found.

| Topic | Source | Use |
|---|---|---|
| Simulation | Lopez et al., [Microscopic Traffic Simulation using SUMO](https://doi.org/10.1109/ITSC.2018.8569938), 2018 | The simulator we use |
| RQ1 | Osorio and Chong, [simulation-based optimization for large-scale urban transportation problems](https://doi.org/10.1287/trsc.2014.0550), 2015 | Why people replace slow simulations |
| RQ1 | Gora et al., [neural networks and gradient boosting that approximate traffic simulations](https://arxiv.org/abs/1812.00401), 2018 | Earlier ML models of a simulation |
| RQ1 | Cantatore et al., [Traffic Simulator AI-Based Surrogate for an Urban Road Network](https://doi.org/10.1109/ITSC58415.2024.10919938), 2024 | Recent surrogate for a road network |
| RQ2 | Li et al., [Diffusion Convolutional Recurrent Neural Network](https://arxiv.org/abs/1707.01926), 2017 | Known method on PEMS-BAY. Our subset is different, so the errors cannot be compared directly |
| RQ2 | Yu et al., [Spatio-Temporal Graph Convolutional Networks](https://doi.org/10.24963/ijcai.2018/505), 2018 | Another graph method for forecasting |
| RQ3 | Robinson et al., [RF-DETR](https://arxiv.org/abs/2511.09554), 2025 | The detector we use |
| RQ3 | Zhang et al., [ByteTrack](https://doi.org/10.1007/978-3-031-20047-2_1), 2022 | The tracking method we use |
| RQ3 | Abeyrathne and Sivakumar, [vehicle classification and directional counting with YOLOv11](https://doi.org/10.4038/jsalt.v6i1.139), 2026 | Counting in Sri Lanka, with three-wheelers |
| RQ3 | Chauhan et al., [vehicle classification and counting in non-laned road traffic](https://arxiv.org/abs/1901.06358), 2019 | Counting in mixed traffic in Delhi |
| RQ4 | FHWA, [Traffic Analysis Toolbox Volume III](https://ops.fhwa.dot.gov/trafficanalysistools/tat_vol3/sect5.htm), and its [2019 update](https://ops.fhwa.dot.gov/publications/fhwahop18036/foreword.htm) | Guide for calibration and the GEH measure |
| RQ4 | Wang et al., [Calibrating microscopic traffic models with macroscopic data](https://arxiv.org/abs/2409.19090), 2024 | Calibration with sensor data |
| RQ5 | Liu et al., [LargeST](https://arxiv.org/abs/2306.08259), 2023 | The flow data we use |
| RQ6 | Moreira-Matias, [Taxi Service Trajectory, ECML PKDD 2015](https://doi.org/10.24432/C55W25) | The taxi data we use |
| RQ6 | Lam et al., [(Blue) Taxi Destination and Trip Time Prediction](https://arxiv.org/abs/1509.05257), 2015 | Earlier trip time prediction on this data |
| Methods | Breiman, [Random Forests](https://doi.org/10.1023/A:1010933404324), 2001 | For sections that use random forest |
| Methods | Friedman, [Greedy function approximation](https://doi.org/10.1214/aos/1013203451), 2001 | For sections that use gradient boosting |
| Methods | Pedregosa et al., [Scikit-learn](https://jmlr.org/papers/v12/pedregosa11a.html), 2011 | The ML library we use |

The full list with the PEMS-BAY data, COCO, OpenStreetMap and other traffic software is in [section 18](18-references.md).

## 5. How the text is made

1. Each section is one Markdown file in `docs/report/`, so two members never edit the same file.
   The forms for sections 7 to 12 and 16 are ready there, with the checked numbers filled in.
   Sections 2 to 6, 13 to 15 and 18 are first drafts. Sections 1 and 17 are written last.
2. Members send their section to Gayashan or push it to the branch `tt-098-final-report`.
3. Gayashan checks names, units, labels and every number, and puts the sections together.
4. One PDF is made from these files. All five members read it, and their answers are recorded.
5. The PDF is published with the release (TT-099).

## 6. Open before the report can be final

| Point | Owner |
|---|---|
| New details about the evaluation, if the lecturer gives them | Gayashan |
| The speed forecast page is tested with the real files | Yasith, Gayashan |
| Dashboard fix (TA-77), needed for the screenshots | Pasindu |
| Human review of the rows in the AI log that are still open | Every member |
| Personal walkthrough of RQ2 | Yasith |
| The release manifest is reviewed | Lasal |
