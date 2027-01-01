# RQ3 vehicle counting model card (TT-055)

Owner: Gayashan. Model: `rf-detr-nano-pettah-A` ("Fine-tuned Nano"). Workspace: `team-cctv`. Tested once, on 31 December 2026.
It counts vehicles by direction and type in a recorded road clip. Its counts are `ml_estimate`. Counts made by people are `observed`.

**Result in one sentence:** training on our own frames cut the count error by type from 7.31 to 1.75 vehicles per 15 seconds and
direction, but only a later section of the same clip was tested, and the total count did not get better.

## Model

| Part | What is used |
|---|---|
| Detector | RF-DETR Nano, pretrained on COCO and trained further on our frames (run A, seed 1) |
| Tracker | ByteTrack: follows each vehicle from frame to frame |
| Counting | Two fixed lines, one per road. A vehicle counts once, when the lowest edge of its box crosses the line. The small movement of the handheld camera is corrected first |
| Types | `car`, `three_wheeler`, `motorcycle`, `bus`, `truck`, `other` |
| Model file | `TT_DATA_DIR/models/rfdetr/finetuned/A.pth`, not published |
| SHA-256 of the file | `8fa057a9abf04c86ad996d84fa4188ca52e0d048d76352001985f6c58ff2dfc5` |

## Use

- **Made for:** counting vehicles in the approved, recorded clip `pettah-a`, for this project.
- **Not made for:** live traffic, police or safety decisions, following one vehicle or person, or other roads.
- A new clip needs its own counting lines and a manual count before its numbers can be trusted.

## Licences

| Part | Licence |
|---|---|
| Our code | Apache-2.0 ([ADR-004](../decisions/ADR-004-apache-2.0-licence.md)) |
| `rfdetr` 1.14.2 and the pretrained Nano model | Apache-2.0. The `[plus]` sizes have another licence and are not used |
| `trackers` 2.7.1 (ByteTrack) | Apache-2.0 |
| `supervision` 0.34.3 | MIT |
| COCO, the data behind the pretrained model | Annotations CC BY 4.0. The images follow the Flickr terms ([COCO terms of use](https://cocodataset.org/#termsofuse), read on 31 December 2026). We do not share COCO data |
| Our clips, frames and trained model | Not published, except about six seconds and one frame, partly blurred, in the README covers ([animated](../branding/traffictwin-cover.webp), [still](../branding/traffictwin-cover-still.webp)) and the same frame in the [README](../images/vehicle-detection.webp). They are not covered by the licence of this repository |

## Settings

Fixed before the test. The first five were chosen on the validation section from 528 combinations for this model. The others were never changed.

| Setting | Value | Meaning |
|---|---:|---|
| `confidence` | 0.3 | Lowest detector score that is used |
| `track_high_confidence` | 0.3 | Score for the first matching step of the tracker |
| `track_activation` | 0.4 | Score needed to start following a vehicle |
| `margin_px` | 8 | Distance a vehicle must be past the line, in pixels |
| `confirm_frames` | 3 | Tracked positions in a row past the margin before it counts. A frame where the vehicle is not detected does not restart this, so they need not be neighbouring video frames |
| `nms_iou` | 0.7 | When two boxes overlap more than this, the one with the lower score is removed. They can still be two vehicles |
| `track_iou` | 0.1 | Lowest overlap to match a box with a followed vehicle |
| `lost_track_buffer` | 30 | Frames for which a hidden vehicle is remembered |
| `minimum_consecutive_frames` | 2 | Frames in a row before a followed vehicle is used |

The lines and settings are in [pettah-a-finetuned.json](../../cv/configs/pettah-a-finetuned.json).

## Data

Two clips filmed by the team in Pettah, Colombo, on the morning of 28 December 2026 ([team-cctv.md](../../data/manifests/team-cctv.md)).

| Part | Video | Labelled frames | Vehicles crossing the lines (`observed`) |
|---|---|---:|---:|
| Training | `pettah-a` 0-75 s and `pettah-b` 0-97 s | 124 | Not counted |
| Validation | `pettah-a` 90-165 s | 15 | 111 |
| Test | `pettah-a` 180-300 s | 0 | 155 |

- The five members labelled and checked the frames. An AI assistant then corrected 112 of the 139 frames, and no person has reviewed 101 of these.
- People made the manual counts: Gayashan for validation, and Hesara and Yasith for the test.
- The training frames have few vehicles of some types: 23 boxes of trucks and 1 of `other`.

## Test result

One run on the test section after everything was fixed. The pretrained versions are the saved results of their own single test. MAE is the
number of wrong vehicles per 15 seconds and direction. "By type" adds the errors of the six types, so a car counted instead of a
three-wheeler gives two errors.

| `ml_estimate` | Default Nano | Default Small | Tuned Small | Fine-tuned Nano |
|---|---:|---:|---:|---:|
| MAE by type | 7.31 | 8.25 | 8.88 | **1.75** |
| MAE, all vehicles together | 4.19 | 2.50 | 0.88 | 0.88 |
| Vehicles counted (people: 155) | 88 | 115 | 153 | 155 |
| F1, same vehicles found | 62.6% | 71.9% | 83.1% | 83.9% |
| Speed, frames per second | 18.1 | 18.0 | 17.4 | 18.4 |

| Type | People (`observed`) | Fine-tuned Nano (`ml_estimate`) | MAE |
|---|---:|---:|---:|
| `car` | 32 | 29 | 0.44 |
| `three_wheeler` | 68 | 70 | 0.63 |
| `motorcycle` | 32 | 32 | 0.13 |
| `bus` | 22 | 24 | 0.50 |
| `truck` | 1 | 0 | 0.06 |
| `other` | 0 | 0 | 0.00 |

- **The gain is in the types.** The pretrained versions do not know three-wheelers and call most of them cars.
- **The total did not improve.** Tuned Small has the same error for all vehicles together.
- **155 against 155 is partly luck.** 25 vehicles counted by people have no match within 1 second, and 25 counted by the model have none.
  Many of these can be the same vehicle, counted a little earlier or later.
- **Speed** is how fast an RTX 4050 laptop works, without drawing the replay. The clip has 30 frames per second, so this is slower than real time.

## Limits

- **Same clip.** Training and test are different parts of one clip, 105 seconds apart. The result holds only for a later section of
  this clip. It is not a result for a new clip or another road.
- **One road, one morning.** Night, rain, other light and other camera views were not tested.
- **Small test.** Two minutes of video, so a few vehicles can change the result.
- **Luck in training.** Only another random seed changed the validation error by type from 1.6 to 2.1. Small differences mean nothing.
- **Trucks and `other` are unknown.** The test has one truck, which the model called a car, and no `other`.
- **Labels.** The AI assistant searched partly with a pretrained RF-DETR detector, so labels and model can share the same mistakes.
- **No vehicle speed.** The model does not estimate how fast vehicles drive. "Frames per second" is only the speed of the computer.
- **No number plates and no faces.** The model does not read plates or recognise people. Both can still be visible in the clips
  and replays, so these stay outside the repository and are not shared.

## Evidence

| What | Where |
|---|---|
| Test result with all numbers | [evaluation_test.json](../../artifacts/cctv_counting/finetuned/evaluation_test.json) |
| Checksums fixed before the test, and the record of the reported single test run | [freeze.json](../../artifacts/cctv_counting/finetuned/freeze.json), [test_run.json](../../artifacts/cctv_counting/finetuned/test_run.json) |
| Model and training settings | [model_manifest.json](../../artifacts/cctv_counting/finetuned/model_manifest.json), [runs.json](../../artifacts/cctv_counting/finetuned/runs.json) |
| Training, labels and how the model was chosen | [RQ3_FINETUNING.md](RQ3_FINETUNING.md) |
| Pretrained versions, scores and causes of errors | [RQ3_EVALUATION.md](RQ3_EVALUATION.md) |
| Counting rules and manual counts | [RQ3_COUNTING.md](RQ3_COUNTING.md) |

With the clip and the model file, this repeats the count of the validation section:

```powershell
.venv\Scripts\python -m cv.pipeline cv/configs/pettah-a-finetuned.json --section validation
```

The test section was used once for this model and must not be run again.
