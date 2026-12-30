# RQ3 evaluation: how well does the detector count vehicles? (TT-052)

Owner: Gayashan. The counting rules and manual counts are in [RQ3_COUNTING.md](RQ3_COUNTING.md).
Sections 1 to 4 were written and committed before any tuning run.

## 1. Question and data

How accurately does a pretrained detector with a tracker count vehicles per direction, and how much does
tuning its settings help? Fine-tuning is a later step (TT-053).

| Section of `pettah-a` | Seconds | Manual count (`observed`) | Use |
|---|---|---:|---|
| Validation | 90-165 | 111 vehicles, by Gayashan | Choosing settings |
| Test | 180-300 | 155 vehicles, agreed by Hesara and Yasith | One final measurement |

Known before these rules were written: with the default settings, Nano counted 63 and Small 79 vehicles in the
validation section (TT-050). Nobody has run the detector on the test section.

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
