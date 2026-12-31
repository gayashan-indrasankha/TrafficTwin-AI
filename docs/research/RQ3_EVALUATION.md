# RQ3 evaluation: how well does the detector count vehicles? (TT-052)

Owner: Gayashan. The counting rules and manual counts are in [RQ3_COUNTING.md](RQ3_COUNTING.md).
Short summary of the final model: [RQ3_MODEL_CARD.md](RQ3_MODEL_CARD.md).
Sections 1 to 4 were written and committed before any tuning run.

## 1. Question and data

How accurately does a pretrained detector with a tracker count vehicles per direction, and how much does
tuning its settings help? The model that we trained later on our own frames (TT-053) is compared in section 9.

| Section of `pettah-a` | Seconds | Manual count (`observed`) | Use |
|---|---|---:|---|
| Validation | 90-165 | 111 vehicles, by Gayashan | Choosing settings |
| Test | 180-300 | 155 vehicles, agreed by Hesara and Yasith | One final measurement |

Known before these rules were written: with the default settings, Nano counted 63 and Small 79 vehicles in the
validation section (TT-050). At that time (30 December 2026, before the test), nobody had run the detector on the
test section. Section 6 has the result of the single test run made later that day.

## 2. What is compared

- **Default:** RF-DETR Nano with the settings in `cv/configs/pettah-a.json`.
- **Tuned:** the settings chosen on the validation section with the rules below.

The counting lines do not move, because the manual counts were made on them.

| Setting | Default | Values to try |
|---|---|---|
| Detector size | Nano | Nano, Small |
| `confidence`: lowest detector score that is used | 0.5 | 0.2, 0.3, 0.4, 0.5, 0.6 |
| `track_high_confidence`: score for the first matching step | 0.6 | 0.3, 0.4, 0.5, 0.6 |
| `track_activation`: score to start a track | 0.7 | 0.3, 0.4, 0.5, 0.6, 0.7 |
| `margin_px`: distance from the line | 4 | 2, 4, 8, 12 |
| `confirm_frames`: frames in a row on the far side | 3 | 1, 3, 5 |

Only combinations with `confidence` <= `track_high_confidence` <= `track_activation` are used: 1,056 in total.
All other settings stay at their defaults.

## 3. Scores

A cell is one 15-second interval, one line and one direction.

- **Count MAE:** the mean absolute difference between the detector's and the manual count per cell.
  The headline uses the two usual directions (left road away, right road towards). A count in an opposite
  direction, where people counted nothing, is reported separately.
- **Count MAE by type:** the same for each vehicle type.
- **Relative error:** |detector total - manual total| / manual total, for the whole section. It is left out when
  the manual total is 0.
- **Same vehicles found:** detector and manual crossings are paired with the rule from RQ3_COUNTING.md (same line
  and direction, at most 1 second apart). Precision is the share of detector crossings that are paired, recall the
  share of manual crossings that are paired, and F1 combines them. This shows misses and false counts that cancel
  out in the totals.
- **Speed:** processed frames per second on Gayashan's laptop (RTX 4050, plugged in), without drawing the replay.

The pretrained detector has no `three_wheeler` type, so its error for that type is large whatever the settings.
The settings are therefore chosen on all types together.

## 4. How the settings are chosen, and the test

1. The lowest count MAE on the validation section over **all** cells wins, opposite directions included, so false
   counts there also cost.
2. A tie goes to the highest F1, then to the fewest settings changed from the default, then to the first
   in the order of the table.
3. The validation section has only 5 intervals, so the choice may be partly luck. To check this, the choice is
   repeated 5 times, each time without one interval, and scored on the interval left out.
4. The chosen settings, the code and the manual counts are frozen with checksums before the test.
5. The test runs once: default Nano and the tuned version. If the tuned version uses Small, default Small runs too,
   to separate the effect of size from the effect of the other settings. The result is reported even if tuning
   does not help. No setting is changed afterwards.
6. The fine-tuned model of TT-053 gets its own single test run later. All its choices are made on training and
   validation data. Detailed error analysis uses the validation section only.

## 5. Results on the validation section (`ml_estimate`, against `observed` manual counts)

These numbers chose the settings, so they are better than what to expect on new video. All 1,056 combinations are in
`artifacts/cctv_counting/trials_validation.json`.

**Chosen:** Small, `confidence` 0.3, `track_high_confidence` 0.3, `track_activation` 0.4, `margin_px` 2, `confirm_frames` 1.

| | Default Nano | Default Small | Tuned Small |
|---|---:|---:|---:|
| Vehicles counted (manual: 111) | 63 | 79 | 112 |
| Count MAE per 15 s, usual directions | 4.80 | 3.20 | 0.50 |
| Count MAE, left road away | 3.20 | 2.40 | 0.20 |
| Count MAE, right road towards | 6.40 | 4.00 | 0.80 |
| Count MAE, all cells (used to choose) | 2.40 | 1.60 | 0.25 |
| Relative error of the total | 43.2% | 28.8% | 0.9% |
| Counts in an opposite direction | 0 | 0 | 0 |
| Precision | 88.9% | 91.1% | 85.7% |
| Recall | 50.5% | 64.9% | 86.5% |
| F1 | 64.4% | 75.8% | 86.1% |

By type:

| Type | Manual | Default Nano | Default Small | Tuned Small | MAE Default Nano | MAE Default Small | MAE Tuned Small |
|---|---:|---:|---:|---:|---:|---:|---:|
| `car` | 17 | 32 | 48 | 66 | 1.50 | 3.10 | 4.90 |
| `three_wheeler` | 51 | 0 | 0 | 0 | 5.10 | 5.10 | 5.10 |
| `motorcycle` | 18 | 1 | 6 | 19 | 1.70 | 1.20 | 0.30 |
| `bus` | 23 | 24 | 24 | 24 | 0.50 | 0.30 | 0.50 |
| `truck` | 0 | 6 | 1 | 2 | 0.60 | 0.10 | 0.20 |
| `other` | 2 | 0 | 0 | 1 | 0.20 | 0.20 | 0.10 |

What this shows:

- Tuning finds many more vehicles (recall 50.5% to 86.5%). The total of 112 looks nearly perfect only because
  misses and false counts cancel out: 15 vehicles are missed and 16 counts have no matching vehicle.
- **Types are still wrong for three-wheelers.** Tuned Small finds 43 of 51, and calls 36 of them car, 4 motorcycle and 3 bus.
  So the car count is worse after tuning (66 against 17 real cars). Only fine-tuning can fix this (TT-053).
- **Is the choice luck?** Choosing without one interval picked 5 different settings, two of them with Nano. On the intervals left out, those
  choices were wrong by 11 vehicles in total and the default by 48. That is a count MAE of 1.1 against 4.8. So tuning helps clearly,
  but 1.1 is a more realistic error than 0.5, and the exact settings are uncertain.
- 11 combinations tie at the lowest count error. F1 decided between them, and `margin_px` 2 and `confirm_frames` 1 are the
  smallest values that were tried.
- The full pipeline was run once with the chosen settings. It gave exactly the same 112 crossings as the replay used for
  tuning, at 15.2 frames per second. TT-050 measured 17.5 (Nano) and 16.2 (Small) with the default settings. The clip has
  about 30 frames per second, so this laptop cannot count live video at full frame rate.

## 6. Final results on the test section (`ml_estimate`, against `observed` manual counts)

Run once on 30 December 2026, after the settings were frozen in commit `2b87313`. No setting was changed afterwards.

| | Default Nano | Default Small | Tuned Small |
|---|---:|---:|---:|
| Vehicles counted (manual: 155) | 88 | 115 | 153 |
| **Count MAE per 15 s, usual directions** | **4.19** | **2.50** | **0.88** |
| Count MAE, left road away | 3.13 | 2.00 | 0.75 |
| Count MAE, right road towards | 5.25 | 3.00 | 1.00 |
| Count MAE, all cells | 2.09 | 1.25 | 0.44 |
| Relative error of the total | 43.2% | 25.8% | 1.3% |
| Relative error, left road away | 37.3% | 23.9% | 0.0% |
| Relative error, right road towards | 47.7% | 27.3% | 2.3% |
| Counts in an opposite direction | 0 | 0 | 0 |
| Precision | 86.4% | 84.3% | 83.7% |
| Recall | 49.0% | 62.6% | 82.6% |
| F1 | 62.6% | 71.9% | 83.1% |
| Speed, frames per second | 18.1 | 18.0 | 17.4 |

By type:

| Type | Manual | Default Nano | Default Small | Tuned Small | MAE Default Nano | MAE Default Small | MAE Tuned Small |
|---|---:|---:|---:|---:|---:|---:|---:|
| `car` | 32 | 47 | 71 | 94 | 1.06 | 2.44 | 3.88 |
| `three_wheeler` | 68 | 0 | 0 | 0 | 4.25 | 4.25 | 4.25 |
| `motorcycle` | 32 | 14 | 18 | 32 | 1.13 | 0.88 | 0.00 |
| `bus` | 22 | 22 | 23 | 24 | 0.50 | 0.44 | 0.50 |
| `truck` | 1 | 5 | 3 | 3 | 0.38 | 0.25 | 0.25 |
| `other` | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 |

What this shows:

- **Tuning helps on new video of the same road.** The count MAE falls from 4.19 (default Nano) to 0.88. Using Small instead of
  Nano gives part of this (2.50); the other settings give the rest. The check in section 5 suggested about 1.1.
- **The total hides errors.** 153 against 155 looks nearly perfect, but 27 manual crossings have no detector crossing within
  1 second, and 25 detector crossings have no manual one.
- **Many of these are the same bus at another time.** Tuned Small has a bus 1.3 to 3.5 seconds after each of the 12 manual buses on
  the left road. There the lowest edge of the box is the back of the bus, which reaches the line later than the front. The 1-second rule was
  fixed before the test and was not changed, so precision, recall and F1 are too low for buses.
- **Three-wheelers are found but named wrongly.** Tuned Small finds 54 of 68 and calls 48 of them car, 4 bus and 2 truck.
  So it reports 94 cars where people counted 32, and its car error is larger than that of the default. Counts by type are not usable for cars
  and three-wheelers before fine-tuning (TT-053).
- **Motorcycles match in every interval** (32 of 32). This was checked again from the raw crossings. On the validation section
  it called 5 motorcycles something else and missed 1, so do not expect a perfect result elsewhere.
- **Speed** is 17 to 18 frames per second on a clip with about 30, so recorded video only.

## 7. Why the errors happen (validation section)

Gayashan watched the 31 errors of Tuned Small in the replay with boxes on 30 December 2026 and chose one main reason for each
(`data/ground_truth/team-cctv/validation_errors.csv`). This was done after the settings were frozen and did not change them.

| Reason | Missed (15) | Extra (16) |
|---|---:|---:|
| Counted more than 1 second earlier or later | 14 | 14 |
| Hidden by another vehicle | 1 | - |
| No vehicle crossed the line | - | 1 |
| Real vehicle that Gayashan had not counted | - | 1 |

- **Most errors are about time, not about finding the vehicle.** The person watches the wheels, the detector uses the lowest edge of
  the box, and in dense traffic the pairing can also join the wrong neighbours. So precision, recall and F1 in sections 5 and 6 are
  lower than the real ability to find vehicles. A vehicle counted late can still land in the wrong 15-second interval.
- **Hidden vehicles** explain only 1 of the 15 misses here. Both roads are seen from above, which helps.
- **The wrong type is the main problem left**, mostly for three-wheelers (section 5). That is the goal of TT-053.
- The car that Gayashan had not counted (106.94 s) was not added to the validation count, because that count had already been
  used to choose the settings.
- One person chose the reasons while seeing the detector's boxes, so they are a judgement and not a measurement.

## 8. Limits

- One handheld clip of one road, 2 minutes long, with 16 cells in the headline score. A few vehicles can change the result.
- Validation and test are separate parts of the same clip, with the same camera view, light and traffic. Other places may be much worse.
- **Night, rain and other light were not tested.** Both clips were filmed in morning daylight.
- The test section has 1 truck and no `other`, so there is no useful result for these types.
- People also make mistakes: Hesara and Yasith first agreed on 88.3% of the vehicles.

## 9. Comparison with the fine-tuned model (TT-053)

A Nano model trained on 124 labelled frames of our own clips was tested once on the same test section on 31 December 2026. The pretrained
versions were not run again. Detector values are `ml_estimate`, against the same 155 vehicles counted by people (`observed`).

| | Default Nano | Default Small | Tuned Small | Fine-tuned Nano |
|---|---:|---:|---:|---:|
| Count MAE per 15 s, all vehicles together | 4.19 | 2.50 | 0.88 | 0.88 |
| Count MAE per 15 s, by type (sum of the six types) | 7.31 | 8.25 | 8.88 | **1.75** |
| Three-wheelers counted (manual: 68) | 0 | 0 | 0 | 70 |
| Cars counted (manual: 32) | 47 | 71 | 94 | 29 |
| F1 | 62.6% | 71.9% | 83.1% | 83.9% |

- **Fine-tuning solves most of the type problem.** Three-wheelers get their own type, and the car count is close to the manual one.
- **The total is not better** than with the tuned pretrained Small model.
- **This holds only for a later section of the same clip.** 75 of the 124 training frames are from `pettah-a` 0-75 s, and the test is `pettah-a`
  180-300 s. The plan asked for a split by clip, so this is a deviation from it. A new clip or another place was not tested.

Training, labels, all runs and limits: [RQ3_FINETUNING.md](RQ3_FINETUNING.md).
