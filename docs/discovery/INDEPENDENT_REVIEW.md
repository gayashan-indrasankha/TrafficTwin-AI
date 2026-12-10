# TrafficTwin AI — Independent Review of Stage 01 (Product Discovery)

**Date:** 2026-12-09 · **Reviewer:** Claude Code (fresh session, no prior context), at Gayashan's request
**Scope:** `PROJECT_CONTEXT.md` v1.0, `PRODUCT_DISCOVERY.md`, `FEASIBILITY_AND_DATA.md`, `spikes/`, Git state at `2d8c573`
**Status:** Review findings for team consideration. No project document was modified; nothing was committed.

> **Independence caveat.** The discovery documents were also drafted with Claude Code. A fresh session removes shared conversation context, but it does not remove shared model blind spots. Agreement between agents is not evidence. Each owning member should still review the findings in their own area.

**Verdict: APPROVE WITH CONDITIONS.** Two corrections must be made in the approval record at sign-off (B1, B2). One time-critical text change belongs in the idea sheet before the 10 December deadline (U1). Nothing requires rework of the discovery itself.

---

## 1. What holds up

- Claims are labelled honestly as verified, extrapolated or unverified. Measured, simulated and predicted values are kept apart, and fallbacks are explicit.
- The licence diligence is sound. I re-checked it and it holds (E5). Excluding AGPL dependencies is consistent with publishing a public, permissively licensed repository.
- The six-node fallback, the separate workspaces and the separate ML protocols are all correct design choices.
- The spikes are small, reproducible and relevant. Neither the commit history nor the files contain AI co-author trailers. The "Prepared by: Claude Code with Gayashan" disclosure is accurate and should be kept.

## 2. Verification performed (2026-12-09, Gayashan's laptop, SUMO 1.29.0)

| # | Check | Result |
|---|---|---|
| E1 | Re-ran `pilot.py` twice (1400 veh/h, seed 1, both closure states) | All metrics **identical** across runs (runtime excluded). Determinism holds on the **same machine and version only**. Runtime this time was 0.37–0.64 s, compared with 0.18–0.37 s logged. |
| E2 | Read `departDelay` from the pilot's tripinfo | Closure at 1400 veh/h: **mean 42.2 s, max 106.6 s** insertion delay. Open: mean 1.8 s. Neither time loss nor journey time includes this delay (see H1). |
| E3 | Fetched the D4 feed listing and newest file | 7 files (01:45–02:15 PT), so **~35 min retention is confirmed**. The file has a **timestamp header line** (Pacific local) plus 3,905 rows of 11 fields. Column profile: col 2 is integer and consistent with flow per 5 min; col 3 occupancy; col 4 and col 7 speed in mph (equal in 99%); col 5/col 6 consistent with VMT/VHT; col 8 always empty; col 11 is 0–100 (median 66.7), consistent with "% observed". **41% of rows have no speed and 18% no flow.** These readings are inferences, not a confirmed mapping. |
| E4 | PyPI `eclipse-sumo` 1.29.0 wheels | win_amd64, manylinux x86_64/aarch64, and **macOS 15 arm64 only**. An Intel Mac, or macOS older than 15, cannot `pip install` it. |
| E5 | Licences via the GitHub API and the RF-DETR README | `supervision` **MIT**; `rfdetr` **Apache-2.0** for the N/S/M/L detection models. Atto/Femto/Pico/XL/2XL come in `rfdetr[plus]` under **PML 1.0**. |
| E6 | Calendar | Day 1 = Thu 10 Dec. Feature freeze (Day 11) = Sun 20 Dec. Day 14 = Wed 23 Dec. |
| E7 | Repo state | Clean tree on `discovery/stage-01`. GitHub repo is **public**, has **no licence** and **`main` is not protected** (`PROJECT_CONTEXT` §13 requires protection). |
| E8 | Idea-text word count | 141 words. Confirmed. |

## 3. Findings

Severity levels:
- **B:** must be resolved at sign-off.
- **U:** time-critical.
- **H:** resolve by Day 2–3, before the spec or benchmark freeze.
- **M:** resolve during Stage 02–03.
- **L:** minor.

### Blocking at sign-off

**B1. The approval gate and the agent workflow still require Codex.** The team has decided to use Claude Code throughout, but the documents still name Codex in these places:
- `PRODUCT_DISCOVERY` header and §8 ("A Codex review is recorded")
- `PROJECT_CONTEXT` §2, §10, §11, §16, plus the `AGENTS.md`/`CLAUDE.md` split

As written, the gate cannot be met. Under `PROJECT_CONTEXT` §10, Lasal, Yasith, Hesara and Pasindu currently have **Codex only**, so their Claude Code access, and its cost, are unconfirmed.

*Correction:*
1. Record the tooling decision (date, rationale) in the approval record.
2. Redefine the gate as "fresh-session Claude Code review **plus** human review by the owning members". Treat this document as that review.
3. Confirm each member's Claude Code access on Day 1. If someone has no access, decide now what they use, and disclose it.
4. At Stage 05, keep one instruction file that Claude Code loads, `CLAUDE.md`, and import any shared rules from it rather than duplicating them.
5. Keep commits free of co-author trailers. Record AI assistance in a short running log (`docs/AI_USE.md`: stage, tool, what was produced, who verified it), so the academic disclosure stays accurate without relying on Git metadata.

**B2. The calibration data timeline is wrong.** `FEASIBILITY` §5 says "about 7 fit days plus 3 held-out days … by about Dec 20" and recommends weekday-only intervals. With collection starting 10 Dec, the Pacific weekdays are 10, 11, 14, 15, 16, 17 and 18 Dec. That means:
- 7 weekdays exist only by 18 Dec PT, which is about Day 10 in Colombo, with **no held-out weekdays left before the freeze**.
- 3 held-out weekdays (21–23 Dec) complete only on Day 15.
- 21 Dec – 1 Jan is holiday traffic and is not typical.

Calibration is scheduled for Days 8–9, when only about 5 weekdays exist. The plan approved under §6/RQ4 is not achievable as written.

*Correction:*
- **In-sprint protocol:** fit on 10–16 Dec PT weekdays and hold out 17–18 Dec PT. This data is complete around midday Colombo time on 19 Dec (Day 10). Add a spatial hold-out of at least one detector that is not used in fitting.
- **Extension window:** keep the collector running until 15 Jan. Optionally re-evaluate on the post-holiday weekdays 5–8 Jan 2027 as a second held-out set.
- Build the calibration pipeline on Days 8–9 against early data, or against synthetic recovery, and run it on real data once the held-out days exist.

### Time-critical

**U1. The idea-sheet text over-commits on calibration.** "…and the simulation is calibrated against matching sensor observations" commits to an outcome that depends on an unconfirmed feed mapping (H3) and a tight data window (B2). Suggested replacement for that clause (146 words in total, under the 150 limit): "…, and a calibration workflow fits the simulation to matching sensor observations where data permits." Gayashan makes the sheet edit manually.

### High

**H1. Surrogate targets miss congestion delay.** Time loss and journey time cover only the time after insertion. In the 1400-veh/h closure run, the 42 s mean insertion delay is invisible. That is about 26% on top of the 163 s reported time loss. The bias grows with demand, so it distorts exactly the congested closure cases.

*Fix in the ML protocol before benchmark freeze:*
- Include `departDelay` in delay and journey targets, or add it as an explicit target.
- Enable `--tripinfo-output.write-unfinished`.
- Define completion = arrived/loaded, keeping "requested" as the nominal rate.

**H2. RQ1 is academically thin, and its goals are trivially met.** The surrogate has 2 inputs and 24 unique points, and both test levels lie inside the training range. Interpolation is near-optimal in that setting. On the pilot data, a **constant mean per closure state already reaches a speed MAE of about 2.6 km/h**, comfortably inside the proposed ≤5 km/h goal.

*Fix (highest value per hour):*
- Set goals relative to the baselines and to the seed-noise floor (the per-scenario standard deviation across seeds).
- At Stage 02, add a "benchmark v2" sampled by Latin hypercube over 4–6 controllable factors, for example demand, detour speed or lanes, heavy-vehicle share, closure location and the signal at B. Hold out whole regions of parameter space for testing.
- At 0.2–0.6 s per run, about 2,000 runs should take tens of minutes on one core (extrapolated).
- Keep the 240-run v1 as the protected fallback.

**H3. The feed mapping and data quality are unresolved.** See E3. Calibration needs flow, speed and a quality flag per station.

*Fix (F-02, Day 1–2):*
- Confirm the mapping against official documentation or `vds_config.xml`.
- Parse the header timestamp as Pacific local time.
- Filter stations by observed percentage.
- Make station health, ramp-detector coverage and speed availability explicit criteria for choosing the corridor (Q5).

**H4. The collector is a single point of failure, and the lost history cannot be recovered.**
- `collect.py` skips any file that already exists, so a truncated download is kept forever.
- Nothing checks completeness, which should be 288 files per day.
- The "always-on" bridge machine is not identified.

*Fix:*
- Accept a file only if it has the header plus about 3,905 rows. Re-fetch while the file is still listed.
- Write a daily completeness report.
- Run a second, independent collector.
- **Start the bridge now rather than on Day 1.** It is currently early 9 Dec PT, a weekday, so that day can still be captured as an extra fit day.

**H5. Workload and compression.**
- Stages 02–04 (PRD, architecture and contracts, task plan) all fall on Day 2.
- Yasith owns two ML studies, the literature pass and the calibration protocol.
- Pasindu alone owns about 10 screens.
- Hesara owns the API, jobs, two adapters, collector operations, CI and deployment.
- Gayashan owns CV, architecture, integration, reviews and lecturer contact.

*Fix:*
- Merge Stages 02–04 into one compact Spec & Contracts pack, signed off by the end of Day 3. Members keep running their F-0x spikes meanwhile.
- Cap the UI at 5–6 pages, merging pages as `PROJECT_CONTEXT` §8 allows.
- Keep GPS to its minimum depth, with no map matching.
- Set a named Day-7 cut trigger for each P1 module, for example "no confirmed flow mapping by Day 7 → LargeST or synthetic calibration".

**H6. Academic policy is still open, and the repository is already public.** The AI-assistance rules (Q2) are unknown, yet the whole workflow is agent-driven. A public repository before grading may also conflict with academic-integrity rules.

*Fix:*
- Send the lecturer one message on Day 1 covering the rubric, the AI policy and disclosure format, whether a public repository is allowed before grading, and a heads-up about the scope expansion. That heads-up also removes the conflict between `PROJECT_CONTEXT` §1.2 ("confirm … if required") and `PRODUCT_DISCOVERY` §1 ("not required").
- Get an answer before Stage 06. Until then, consider making the repository private.

### Medium

**M1. The D1 corridor is untested in SUMO.** Nobody has yet tried the OSM import, a detour, sensor-to-edge mapping or arterial demand. With mainline-only counts, ramp demand is under-determined. If counts are used to build demand (for example with `routeSampler`), evaluating count error on the same counts is circular.

*Fix:*
- The F-03 output should state what is fitted and what is evaluated. For example: fit counts on fit days, then evaluate counts and speeds on held-out days and stations.
- Name a fallback if no corridor passes by Day 2, for example a small arterial area in the same region, with calibration reduced to mainline or synthetic data.

**M2. Forecasting and simulation are not actually linked.** PEMS-BAY is speed-only, so forecasts cannot drive SUMO demand, yet the primary journey reads as one chain.

*Fix:*
- State that forecasting and simulation are linked by geography only. Flow forecasting from LargeST is a stretch option.
- For portfolio value, also report results on the standard PEMS-BAY split (70/10/20, as in DCRNN, arXiv:1707.01926), so the numbers can be compared with published work. The planned 70/15/15 corridor subset is not comparable.

**M3. CV domain mismatch.** COCO-pretrained classes have no three-wheeler class, and three-wheelers are common on Sri Lankan roads, so per-class counts will be systematically biased.

*Fix:*
- Use total vehicles per direction as the primary metric. Report per-class results on a coarse mapping, with the three-wheeler confusion shown.
- Pin `rfdetr` **without** `[plus]`.
- Because Q3 (filming permission) blocks recording, build the pipeline on an openly licensed clip until the team's own clip exists.

**M4. macOS setup path.** See E4. Check whether the Mac is Apple Silicon on macOS 15 or later. If not, use Homebrew or Docker on Linux. The criterion "install on a clean macOS machine" must name the supported path.

**M5. Fix the wording of the success criteria.**
- GEH is defined on hourly flows, so aggregate the 5-minute counts first.
- "Reproduces exactly" should be scoped to the same OS, SUMO version and machine class.
- Completion should be defined as in H1.
- Accuracy goals should be relative to baselines (H2).

**M6. Licensing a public repository.**
- There is no `LICENSE` yet, so the default is all rights reserved. All five members must agree on one, because they are joint authors.
- Data licences differ from the code licence:
  - OSM-derived `.net.xml` files are ODbL, which requires attribution and share-alike.
  - LargeST is CC BY-NC, so its derivatives must not be committed under a permissive licence.
  - PEMS-BAY is CC BY, which requires attribution.
- Add a data `NOTICE`.
- Protect `main`.

### Low

- **L1.** The existing-solutions table is uncited; the Yasith Day-2 literature pass covers this. Surrogate modelling of traffic simulation is an established research area, so avoid novelty claims.
- **L2.** The 15 Jan hard stop is missing from the `PROJECT_CONTEXT` header. Define what the extension may contain: calibration evaluation, the report, presentation and fixes, but no new modules. Report and presentation work is not scheduled after Day 13.
- **L3.** `.gitignore` does not cover archived feed files (`*.gz`) if `--out` is pointed inside the repository. `README.md` is empty.
- **L4.** `PROJECT_CONTEXT.md` is 61 KB. At Stage 05, give agents a short `CLAUDE.md` summary that links to it.

## 4. Conditions

| When | Condition | Owner |
|---|---|---|
| At sign-off | B1: amend the gate and tooling, record the decision, start the AI-use log | Gayashan + team |
| At sign-off | B2: correct the calibration timeline and hold-out protocol (§5, §6 RQ4) | Lasal + Yasith |
| Before the 10 Dec sheet deadline | U1: hedge the calibration clause | Gayashan (manual) |
| Now or Day 1 | H4: start the bridge collector with integrity checks; add a second collector | Hesara |
| Day 1 | H6: lecturer message. Q6/E4: machine survey, including the Mac architecture and OS | Gayashan; all |
| Day 2 | H3: feed mapping. M1: corridor choice with explicit criteria and a fallback | Hesara; Lasal + Yasith |
| Day 3 (spec freeze) | H1, H2, M5: ML protocol fixes. H5: merged spec pack, page cap, cut triggers. M6: licence | Yasith; Gayashan + team |

## 5. Verdict

**APPROVE WITH CONDITIONS.** The discovery is evidence-based, honest about uncertainty, and has a working protected fallback. Approval depends on B1 and B2 being corrected in the approval record, and on U1 being applied before the idea-sheet deadline. The H-level items must close before the Stage 02 freeze (Day 3).

<details><summary>Reproduce E1–E4</summary>

```bash
python spikes/sumo_six_node/pilot.py --out <dirA> --demands 1400 --seeds 1
python spikes/sumo_six_node/pilot.py --out <dirB> --demands 1400 --seeds 1   # diff CSVs excluding runtime_s
# E2: mean/max of the departDelay attribute in <dirA>/d1400_c1_s1.tripinfo.xml
curl -s https://pems.dot.ca.gov/feeds/D4/Data/5min/            # E3: listing; then fetch newest 5minagg_*.txt
curl -s https://pypi.org/pypi/eclipse-sumo/json                 # E4: releases["1.29.0"] filenames
```
</details>
