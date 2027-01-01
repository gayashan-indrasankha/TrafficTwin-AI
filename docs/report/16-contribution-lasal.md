# 16. Contribution of Lasal

First draft by Gayashan with Claude Code, from the project records. Lasal corrected it, read it and confirmed on 1 January 2027 that it is true.

## Work of Lasal

**Simulation and surrogate (RQ1).** Lasal was responsible for the six-node experiment. This covers the delay metrics, the SUMO runs, two datasets
(240 and 1,200 simulated runs), the trained models, the test and the model card.

**SR-87 network.** Lasal proposed the SR-87 corridor and was responsible for its network in SUMO with seven possible closures. This network is also the base
of the calibration in RQ4.

**Scenario Simulator.** Lasal was responsible for this page and its API. The page compares open-road and closure runs
in SUMO at the same demand and seed. It offers a separate ML estimate for six-node v1.

## Work with the others

Gayashan reviewed the RQ1 experiment and the pull requests. Lasal prepared the hourly SR-87 simulation that Hesara used for calibration.
Lasal also reviewed the README and posted the [RQ6 peer review](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/59#issuecomment-8254777036)
of Pasindu’s Porto travel-time model. For the counting experiment, Lasal filmed the two clips, labelled 26 frames and checked the 31 frames of Yasith.

## Use of AI, and checks

Lasal used Codex. Before this report edit, the AI log contained 26 entries for his work. Codex helped with the simulation code, the datasets, the training, the tests, the
documents and the page.

The log records that Lasal personally went through the SUMO runner, the v2 dataset, the training and the choice of models, the SR-87 closures, the final
evaluation and the Scenario Simulator. In 11 rows, a human check is still open or partly open.

## What Lasal can explain

I can explain how we generated the SUMO datasets, trained and evaluated the surrogate models, compared them against simple baselines, and why random
forests struggle with high-demand scenarios.

## Records on GitHub, 1 January 2027

The person who opened a pull request did not always do all of the work in it.

**Opened and merged (14):**

- [11](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/11) TT-007: Propose SR-87 northbound for the shared San José corridor
- [14](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/14) TT-017 (TA-24) Define RQ1 delay metrics and six-node benchmark evaluation
- [27](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/27) TT-020 (TA-26) Re-pilot six-node SUMO delay metrics and document v1 settings
- [34](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/34) TT-017 (TA-24) Close H1/H2 and record RQ1 reviews and split limitations
- [35](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/35) TT-021 (TA-27) Run six-node SUMO scenarios and validate simulation metrics
- [42](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/42) TT-022 (TA-28) Generate and validate 240 six-node SUMO benchmark v1 runs
- [46](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/46) TT-023 (TA-29) Generate the 1,200-run SUMO v2 benchmark and report seed noise
- [47](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/47) TT-024 (TA-40) Train and validate six-node surrogate models on v1 and v2
- [48](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/48) TT-026 (TA-41) SR-87 corridor NetworkSpec and SUMO closures
- [50](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/50) TT-028 (TA-43) Hourly SR-87 calibration hooks and RQ4 protocol
- [53](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/53) TT-027 (TA-42) Scenario Simulator, v1 estimates and paired SUMO comparison
- [57](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/57) TT-025 (TA-55) Evaluate frozen RQ1 surrogates and publish the model card
- [65](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/65) TT-064 clarify the RQ6 split manifest’s test history
- [72](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/72) TT-025 clarify where the piecewise baseline wins on v2 with AB open

**README approvals on merged pull requests (2)** — [#71](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/71#pullrequestreview-6582175654) and [#77](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/77#pullrequestreview-6583053172).

**Other work recorded in the repository:**

- Filmed the two clips
- Labelled 26 frames and checked the 31 frames of Yasith
