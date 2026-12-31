# TT-023 preflight • simulated

Run `python -m simulation.benchmark.truck_pilot` from the repository root with
TT_DATA_DIR set to an external directory and SUMO 1.29.0 installed. Use a fresh
tt023-truck-pilot output path. The CSV and per-run logs stay outside Git.

Exploratory design on d03d7f7, separate from the v2 sample. Use the v1 passenger
car and RQ1 §9.1 truck, fixed detour speed 29.988 km/h, shortest routing,
900 s exponential demand, 1800 s horizon, seeds 1–5, AB open and closed.
Compare 800 and 1400 veh/h to cover moderate and heavy inflow. The 20% share
is a pilot endpoint. SUMO draws types from the same flow. Loaded counts matched
between mixes in all 20 pairs. All 40 completed, with no waiting vehicles
at the end and every loaded vehicle arriving.

Each speed (km/h) and entry wait (s) is a mean of five run means. Counts are
sums across seeds for the mixed runs. Arrows run from 0% to 20% trucks.

| Demand | AB | Trucks / loaded | Speed | Mixed car / truck speed | Entry wait | Faster pairs |
|---|---|---|---|---|---|---|
| 800 | open | 233 / 1027 | 42.111 → 42.265 | 42.275 / 42.218 | 0.802 → 1.023 | 2/5 |
| 800 | closed | 233 / 1027 | 27.807 → 27.378 | 27.385 / 27.338 | 0.806 → 0.999 | 1/5 |
| 1400 | open | 381 / 1752 | 39.386 → 39.767 | 39.706 / 40.001 | 5.423 → 11.239 | 4/5 |
| 1400 | closed | 381 / 1752 | 20.813 → 20.731 | 20.724 / 20.752 | 68.952 → 126.454 | 2/5 |

The open-road mean increased slightly at both demands. Unfinished-trip
selection cannot explain this result here. Speed excludes the higher entry
wait. Delayed insertion may change spacing and which vehicles lead platoons.
Keep the preregistered truck parameters unchanged.

## Departure and journey check (simulated)

From each tripinfo.xml, sort actual departures and average consecutive gaps.
Journey time includes departure delay plus duration. Class delay includes
departure delay plus SUMO timeLoss, which uses each vehicle's own ideal speed.
All values below are seconds, averaged across five seed means. Arrows show
0% to 20% trucks. The last column reports only the mixed runs.

| Demand (veh/h) | AB | Departure gap | Journey | Car delay | Truck delay |
|---|---|---|---|---|---|
| 800 | open | 4.385 → 4.391 | 129.534 → 128.820 | 20.462 → 19.660 | 9.008 |
| 800 | closed | 4.385 → 4.389 | 273.249 → 277.204 | 66.093 → 69.758 | 49.776 |
| 1400 | open | 2.586 → 2.633 | 142.749 → 146.952 | 33.634 → 38.331 | 25.663 |
| 1400 | closed | 3.125 → 3.478 | 435.704 → 493.679 | 228.498 → 288.166 | 259.666 |

At 1400 veh/h with AB open, mean speed rose but journeys took 4.2 s longer
including entry wait. At 800 veh/h with AB open, journeys were 0.7 s shorter.
These exploratory comparisons do not establish why speed increased.
No v2 sampling, model selection or scoring has occurred.

## Decision before drawing points

Retain the pilot passenger type and the specified truck type. All loaded
vehicles arrived. Increased queueing is visible in the wait and journey
metrics, while speed omits that wait. The small speed change varies across
seeds. Changing the truck to force a slowdown would bias this experiment.
Freeze six-node-v2, shortest routing, 900 s exponential inflow and an 1800 s
horizon with SUMO 1.29.0. Use full-precision input rates and 12 decimals for
netconvert output to preserve the variable speed limits. Apply the constant
completion rule based on training data before any model evaluation.
