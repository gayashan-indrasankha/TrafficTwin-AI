# RQ1 — Six-node simulation surrogate

**TT-017 / TA-24 · Lasal · Draft for review with Yasith.** Integrate this section into
`ML_PROTOCOL.md` after TT-012. The v2 ranges, sample budget, seeds and scoring
choices below are proposals. Freeze them before generation. H1 and H2 remain open.

Can a regression model predict held-out SUMO speed, delay, journey time and
completion more accurately than simple baselines and faster than running SUMO?
Use the six-node workspace only. Keep OSM closures and sensor calibration separate.

## Data and targets (H1)

Use SUMO tripinfo and run counters from a single versioned configuration.
Write unfinished trips with `--tripinfo-output.write-unfinished`. Compute each
trip metric before averaging over arrivals, with one vote per arrived vehicle.

| Trip quantity | Definition | SimulationResult field |
|---|---|---|
| Entry wait | `entry_wait_s = departDelay` | `mean_entry_wait_s` |
| In-network loss | `time_loss_s = timeLoss` | `mean_time_loss_s` |
| Total delay | `total_delay_s = entry_wait_s + time_loss_s` | `mean_total_delay_s` |
| Total journey time | `total_journey_time_s = entry_wait_s + duration` | `mean_journey_time_s` |
| Speed | `3.6 × routeLength / duration` in km/h, for positive duration | `mean_speed_kmh` |

Entry wait occurs before insertion. Adding it once captures queuing outside
the network. Keep the contract name `mean_journey_time_s` for the full journey.
An illustrative trip with 12 s entry wait, 7 s loss and 100 s duration contributes
19 s delay and 112 s journey time. These are arithmetic examples.

**Completion** is `arrived / loaded` per run, a fraction in [0, 1]. Keep nominal
demand in veh/h separate from the realised loaded count. With zero loaded,
completion is null. With vehicles loaded and none arrived, completion is zero
and trip means are null. Flag invalid durations and inconsistent counts for
investigation. Never replace missing values with zero.

Keep requested, loaded, departed, arrived, unfinished, teleport count, seed,
run status, runtime, network/config versions and SUMO version in the run record.
Report vehicles waiting for insertion separately from those still travelling.
Keep partial runs with valid targets and report their counts. Arrival-only means
can favour short trips under congestion, so always show completion alongside them.
Retain failed and no-route runs in the audit counts and exclude them from regression.
Use the same eligible rows per target for every model and baseline.

## Splits and leakage checks (H2)

### v1 — reproducible fallback

Use the frozen TT-020 network. Pair AB open and closed at each demand and seed.
Proposed SUMO seeds 1–10. Keep every demand level in exactly one split.

| Split | Demand (veh/h) | Runs |
|---|---|---:|
| Train | 300, 400, 700, 800, 900, 1200, 1300, 1400 | 160 |
| Validation | 500, 1000 | 40 |
| Test | 600, 1100 | 40 |

The 240 runs represent 24 distinct scenarios. The two test demands measure
interpolation only. Report this limitation even if test scores are strong.

### v2 — proposed region hold-out, subject to the 3 January gate

| Factor | Proposed range or levels | Implementation |
|---|---|---|
| Demand | [300, 1500) veh/h | Total nominal inflow |
| Detour speed | [20, 50) km/h | Apply to AC, CD and DB in m/s by dividing by 3.6 |
| Heavy-vehicle share | [0, 0.20) | Fraction of total inflow assigned to the fixed truck type |
| AB closure | Open, closed | Pair both states at every sampled point |

Draw 120 Latin hypercube points over the first three factors. Use independent
permutations of integers 0–119, one per column in table order, using one Python 3.11 `random.Random(17)` instance.
Call `rng.sample(range(120), 120)` once per column. For each column use stratum midpoints `u = (i + 0.5) / 120`
and scale linearly to its range. Keep full precision. Cross with both closure
states and SUMO seeds 1–5, giving **1,200 planned runs**. Freeze vehicle type
parameters, routing, time horizon and network version before sampling.
Use the ScenarioSpec `factors` object for all three numeric inputs and
`closed_edges` for AB. Omit the top-level `demand_vph` when factors are supplied.

Assign splits using the zero-based demand stratum before running SUMO.

- Test all 20 strata with demand ≥ 1300 veh/h (200 runs).
- Of the remaining 100 strata, validate where `i % 5 == 2` (200 runs).
- Train on the other 80 strata (800 runs).

This tests high-demand extrapolation. Keep all seeds and both closure states
together. Save the design, split labels, Python version, seeds and configuration
checksum in the manifest. Check unique run keys, complete pairs and disjoint
point IDs. Use only pre-run factors as predictors. Fit preprocessing on train,
select on validation and evaluate the frozen choices once on test. Keep v1 and
v2 experiments separate. A held-out score does not extend the API's supported domain.

## Baselines, tuning and goals

For each target fit the training mean, the training mean per closure state and
piecewise linear interpolation of training means by demand within each state.
Clamp outside the training range to the nearest endpoint. This demand-only
baseline ignores detour speed and vehicle mix in v2. Compare linear regression
with a demand × closure interaction and a random forest. Try 100 and 300 trees
with minimum leaf sizes 1 and 5, random state 17. Choose the lowest validation
MAE model and strongest validation baseline separately per target.

Report MAE, RMSE and R² overall and by closure state using TT-012. Mark R²
undefined for constant targets or fewer than two observations. Inspect residuals
by demand and closure, predicted versus simulated values and paired closure
effects. Keep the seed out of the predictors.

For each target and fixed scenario including closure state, compute the sample
standard deviation across valid seeds (denominator n−1). Report the number of
groups with fewer than two valid seeds separately. For comparable groups report
the square root of the mean within-scenario variance as a noise reference in
target units. Compare it to run-level RMSE on those groups. It describes seed
variability and is not a guaranteed lower bound for a finite test sample.

- Aim for lower MAE than the selected baseline and RMSE near seed variability.
  Report baseline MAE minus model MAE and RMSE divided by the noise reference.
  For zero noise report the absolute RMSE gap instead. Report losses and ties.
- Time matched scenarios on the same hardware. Report median SUMO time, warm
  prediction time and their ratio. Record startup, API overhead and training
  separately. Check the FR-SIM-2 warm API target of under 200 ms separately.

No benchmark, training or test-set evaluation has been run for this draft.
Before closing H1/H2, agree the design and metric handling with Yasith, integrate
the reviewed RQ1 section and verify its merge in the shared protocol.
