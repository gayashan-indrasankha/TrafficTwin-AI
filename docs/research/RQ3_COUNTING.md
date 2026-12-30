# Manual vehicle counts for RQ3 (TT-051)

The manual counts are the truth that the detector is compared with. Read this before counting.

## Who counts what

| Section of `pettah-a` | Counter | Use |
|---|---|---|
| Validation, 90-165 s | Gayashan | Choosing settings (TT-052) |
| Test, 180-300 s | Hesara and, separately, Yasith | Final result (TT-052) |

- Do not look at detector results for the test section before both counts are finished.
- The two counters do not talk about the test section or share files until both are finished.
- Gayashan saw detector results for the validation section before counting it. This is a known
  weakness of the validation count. Nobody has run the detector on the test section.

## What counts

1. Count a vehicle when its **wheels** cross the yellow line. For a large bus, use the middle of its lowest visible edge.
2. Count each vehicle **once** per line, even if it stops on the line or rolls back.
3. A vehicle that never crosses the line is not counted. This includes parked vehicles.
4. A vehicle already past the line when the section starts is not counted.
5. A vehicle that passes beside the end of the line is not counted.
6. If another vehicle hides the crossing, count it when you see the vehicle on the other side.
7. Pushed or towed vehicles count. People walking do not.

## Types

| Key | Type | Includes |
|---|---|---|
| 1 | `car` | Cars, jeeps and vans |
| 2 | `three_wheeler` | Three-wheelers |
| 3 | `motorcycle` | Motorcycles and scooters |
| 4 | `bus` | Buses of any size, including minibuses |
| 5 | `truck` | Lorries, pickups and small trucks |
| 6 | `other` | Bicycles, handcarts, tractors and anything else |

The pretrained detector has no `three_wheeler` type. It is counted separately here so that the
report can show how much this costs, and whether fine-tuning (TT-053) helps.

## Steps

1. Make the counting files. This does not run the detector.

   ```powershell
   $env:TT_DATA_DIR = "D:\TrafficTwin-data"
   .venv\Scripts\python -m cv.counting_page cv/configs/pettah-a.json validation test
   ```

2. Open `count-validation.html` or `count-test.html` from `TT_DATA_DIR/team-cctv/counting/` in Chrome or Edge.
3. Enter your name. Count the **left road** from start to end, then the **right road**. Half speed works well.
4. Press **Save CSV** and keep the file. Counts are stored to the 15-second intervals by the time of the key press.
5. Compare the two test counts. Files with the same key-press times are refused, because they are not two counts:

   ```powershell
   .venv\Scripts\python -m cv.ground_truth compare data/ground_truth/team-cctv/test_hesara.csv data/ground_truth/team-cctv/test_yasith.csv
   ```

6. Settle the differences together. This makes `review-test.html` next to the counting page. Open it, watch
   each difference, choose the answer and save `test_final.csv`:

   ```powershell
   .venv\Scripts\python -m cv.ground_truth review data/ground_truth/team-cctv/test_hesara.csv data/ground_truth/team-cctv/test_yasith.csv --page D:\TrafficTwin-data\team-cctv\counting\count-test.html
   ```

   Keep both first counts unchanged, because the agreement is reported from them.

The videos show people and number plates. Share them only inside the team, never on GitHub.

## Files and results

Finished counts go in `data/ground_truth/team-cctv/`: one row per vehicle with time, line, direction
and type, and nothing that identifies a person or vehicle.

### Agreement on the test section, before settling differences

Counted by hand on 29 December 2026. Two key presses are the same vehicle when they are on the same line and
direction and at most 1 second apart. When several could match, pairs of the same type come first, then the
closest times.

| Type | Hesara | Yasith |
|---|---:|---:|
| `car` | 31 | 32 |
| `three_wheeler` | 67 | 65 |
| `motorcycle` | 32 | 32 |
| `bus` | 24 | 23 |
| `truck` | 1 | 0 |
| `other` | 0 | 0 |
| **Total** | **155** | **152** |

- Vehicles seen by both: 144 of 163 (88.3%).
- Same type when seen by both: 141 of 144 (97.9%).
- Mean difference per 15-second interval, direction and type: 0.057 vehicles (11 / 192). The 192 cells are
  8 intervals x 2 lines x 2 directions x 6 types, including the opposite directions, where nobody counted a vehicle.
  Over the 96 cells of the two usual directions it is 0.115.
- 22 differences to settle. Some look like one vehicle with key presses more than 1 second apart.

### Agreed count of the test section

Hesara and Yasith settled the 22 differences together (reported by Gayashan on 30 December 2026).
12 were counted as one vehicle, 1 was two different vehicles and 9 were dropped. The other 141 vehicles are
the ones both had already counted with the same type, at the middle of the two times. `test_final.csv` is the
truth for the test section in TT-052.

On 30 December they looked again at three vehicles on the right road, before any detector result for this section
existed. Their answers, reported by Gayashan, were put into `test_final.csv` by hand:

- 233.66 s and 267.42 s: no vehicle there, so both were removed.
- 266.67 s: two vehicles in different lanes. Now a motorcycle at 266.35 s (Hesara's key press) and a car at
  266.99 s (Yasith's key press). The three-wheeler that both had counted at 266.60 s stays.

The agreement figures above come from the first counts and did not change.

| Type | Left road, away | Right road, towards | Total |
|---|---:|---:|---:|
| `car` | 14 | 18 | 32 |
| `three_wheeler` | 28 | 40 | 68 |
| `motorcycle` | 12 | 20 | 32 |
| `bus` | 12 | 10 | 22 |
| `truck` | 1 | 0 | 1 |
| `other` | 0 | 0 | 0 |
| **Total** | **67** | **88** | **155** |

- All numbers are `observed`: people counted them from the recorded clip.
- There is only 1 truck and no `other`, so the test section says almost nothing about those types.
- A vehicle that both people missed is not in the count.

The validation section has one counter (Gayashan, 111 vehicles), so it has no agreement figure.
