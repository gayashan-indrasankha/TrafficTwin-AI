# TT-020 — six-node pilot (simulated)

Frozen versions **six-node-v1** and **pilot-v1** implement the RQ1 protocol
approved at `7a92834cc1acb5e1f1fe15c209076037ab0d8561` (PR #14, merged
as `6c9e6ca`). The pilot is separate from
the 240 benchmark runs. Never use these rows for training or scoring. Keep
the December 9 CSV unchanged. Its journey time excludes entry wait.

## Reproduce

From the repository root with Python 3.11 and a platform supported by the
SUMO wheels, install the simulator in a temporary environment. No change to
the application's dependencies is required.

```sh
work=$(mktemp -d)
python3.11 -m venv "$work/env"
"$work/env/bin/python" -m pip install eclipse-sumo==1.29.0 sumo-data==1.29.0
for run in base repeat short; do
  end=1800
  if [ "$run" = short ]; then end=1200; fi
  "$work/env/bin/python" spikes/sumo_six_node/pilot.py --out "$work/$run" --end-s "$end"
done
PATH="$work/env/bin:$PATH" .venv/bin/python -m pytest -q tests/test_six_node_pilot.py
```

Use fresh output directories. Keep XML and logs locally. Compare the two
1,800 s CSVs without runtime. The 1,200 s sensitivity check changes only
the observation horizon. It measures how many late trips are censored.

## Versioned settings

- `six-node-v1` uses the metre coordinates in `pilot.py` (NODES and EDGES).
  One lane per edge, priority junctions, no turnarounds. SA, AB and BT
  use 13.89 m/s. AC, CD and DB use 8.33 m/s. Remove AB with netconvert
  for a closure. Route from SA to BT. A length above 1,600 m distinguishes
  the detour only on this network.
- `pilot-v1` uses SUMO 1.29.0, passenger cars, best departure lane, maximum
  departure speed and exponential interarrival times at nominal 300, 800
  and 1,400 veh/h. Pair both closure states with seeds 1 and 2. Generate
  for 900 s, step by 1 s, allow 300 s before teleport, stop at 1,800 s.
  Record the actual horizon in each row. Only the 1,800 s run is the base.
- The flow has no fixed requested count. Record nominal demand separately
  from realised loaded vehicles. SUMO inserted is reported as departed.
  Check loaded = departed + waiting and departed = arrived + running.
  Reject teleports and inconsistent counts. Completion is arrived / loaded.
- Average over arrivals only, excluding arrival = -1. Total delay adds
  departDelay to timeLoss. Journey time adds departDelay to duration.
  Speed averages each arrival's 3.6 × routeLength / duration. Null means
  indicate no arrivals. Interpret these metrics alongside completion.

## Pilot decision and evidence (simulated)

[Base CSV](results/pilot_v1_sumo1.29.0.csv) records 12 runs. All counts
reconciled, no teleports occurred and every closure arrival used the detour.
A second run of all 12 matched every column except runtime. At 1,400 veh/h,
seed 2, closing AB reduced mean speed from 38.13 to 19.57 km/h and increased
mean total delay from 43.74 to 275.74 s, including 97.37 s of entry wait
in the closed case. Both primary outcomes vary, so retain the original
speeds and lanes.

Completion was 1 for every base case. Do not infer predictive skill from
a constant target or report a numeric R² for it. With the 1,200 s horizon,
only the two 1,400 veh/h closures were partial (264/321 and 260/346
arrivals). Seed 2 mean delay fell to 242.71 s among arrivals, excluding
86 unfinished trips. Retain 1,800 s to avoid this censoring. The versioned
settings above are frozen for v1.
These synthetic-network findings do not establish real-road performance.

Report completion as a constant (1.0 in the base pilot). Do not train a
completion model. Continue recording completion per run to detect departures
from this pattern. TT-023 owns the 0% versus 20% truck comparison before v2
generation. Match seeds, demand, speed limits and closures and check class
speeds, insertion queues, counts and completion under §9.1.
