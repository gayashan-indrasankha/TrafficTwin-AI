# RQ3 fine-tuning: training the detector on our own frames (TT-053)

Owner: Gayashan. The counting rules are in [RQ3_COUNTING.md](RQ3_COUNTING.md) and the results of the pretrained
detector in [RQ3_EVALUATION.md](RQ3_EVALUATION.md). Short summary of the final model: [RQ3_MODEL_CARD.md](RQ3_MODEL_CARD.md).
Sections 1 to 5 were written before any model was trained. The first version (commit `8f264a7`) said that one person labels all
frames. On 30 Dec 2026, after Gayashan had labelled 20 frames and still before any training, the work was shared between all five members.
Nothing else in the rules changed.

## 1. Question

Does training on our own frames improve the vehicle counts? The main weakness of the pretrained detector is the
vehicle type: it has no three-wheeler, and calls most of them cars.

## 2. Frames

| Part | Video | Frames | Use |
|---|---|---:|---|
| Training | `pettah-a` 0-75 s, one per second | 75 | Learning |
| Training | `pettah-b` 0-97 s, one every 2 seconds | 49 | Learning |
| Validation | `pettah-a` 90-165 s, one every 5 seconds | 15 | Choosing the best moment of a training run |
| Test | `pettah-a` 180-300 s | 0 | Never labelled. `cv/annotate.py` refuses it |

The frames can show faces and number plates. They stay in `TT_DATA_DIR/team-cctv/labels/`, are shared only
between the five members, and are never uploaded to a website. Only the positions and types of the boxes are committed.

## 3. Labelling guide

The five members share the 139 frames. The parts differ in the number of frames but have nearly the same number of drawn boxes.
Every part is checked by another member:

| Labels | Frames | Drawn boxes | Which frames | Checked by |
|---|---:|---:|---|---|
| Gayashan | 21 | 300 | `pettah-a` 0-20 s | Pasindu |
| Lasal | 26 | 311 | `pettah-a` 21-46 s | Gayashan |
| Yasith | 31 | 306 | `pettah-a` 47-74 s, `pettah-b` 0-4 s | Lasal |
| Hesara | 34 | 310 | `pettah-b` 6-72 s | Yasith |
| Pasindu | 27 | 301 | `pettah-b` 74-96 s, and all 15 validation frames | Hesara |

1. Unzip your folder first. Then open its `label.html` in Chrome or Edge. Keep it next to its `images` folder.
2. The detector has already drawn boxes. **They contain mistakes.** Check every box and look for vehicles without one.
3. Click a box and press a key for its type:

| Key | Type | Includes |
|---|---|---|
| 1 | car | Cars, jeeps and vans |
| 2 | three-wheeler | Three-wheelers |
| 3 | motorcycle | Motorcycles and scooters |
| 4 | bus | Buses of any size, including minibuses |
| 5 | truck | Lorries, pickups and small trucks |
| 6 | other | Bicycles, handcarts, tractors and anything else |

4. Drag on an empty place to draw a new box. Drag a red point to change a box. Press **D** to delete the chosen box.
5. Press **F** when the frame is finished. The next frame opens. A red box has no type yet.
6. Press **Save file** at the end, and also now and then. The page keeps a backup in the same browser on the same computer.
7. Send the saved file, for example `labels-lasal.json`, to Gayashan. The saved file holds no pictures.

Rules for the boxes:

- Label **every vehicle whose longest side is about 30 pixels or more**, also parked ones and both roads. For size: a far
  car with a box of 42 x 40 pixels is still labelled. The script leaves out boxes that are smaller.
- Draw the box around the part you can see. If another vehicle hides a part, do not guess that part.
- The **lowest edge matters most**, because counting uses it. Put it where the wheels touch the road.
- For a motorcycle, draw the box around the motorcycle and not around the rider.
- One vehicle has one box. If you cannot see what a vehicle is, choose the most likely type.

The person who checks gets a new page with the labels of the other member, for example `checked-lasal.zip`. In this page no frame
is finished yet and doubtful boxes are red: they lost their type. The checker looks at **every box of every frame** and for missing
vehicles, gives each red box a type or deletes it, presses **F** in each frame and sends the saved file `checked-lasal.json`.

The doubtful boxes were found on 30 Dec 2026 by an AI assistant (Claude Code), which compared the labels with the detector's boxes
and with the next frame, and looked at pictures of the differences. It chose no type. It made 49 boxes in 37 frames
red: 40 labelled boxes lost their type, and 9 detector boxes that a member had deleted were put back. Five more boxes are red
because their labeller gave them no type. The page does not show the earlier type to the checkers.

When the checked files came back, 34 frames were not marked as finished (33 of Hesara's part and `pettah-a-026s`), some red boxes were still
unclear and many vehicles had no box. On 30 Dec 2026, still before any training, Gayashan asked the AI assistant to correct the rest.
It searched for missing vehicles with the pretrained Small detector on enlarged pictures, and looked at enlarged pictures itself. **It chose
these boxes and types, not a person.** It changed 112 frames:

| Change by the AI assistant | Boxes |
|---|---:|
| Missing vehicle added | 234 |
| Type chosen or changed | 8 |
| Box removed | 6 |
| Box moved or resized | 12 |

These frames have `"corrected_by": "AI assistant"` in the label files. The 34 unfinished frames also have
`"checked_by": "AI assistant"`, because nobody of the team finished checking them.

**Check by a person after the test.** On 31 Dec 2026 Pasindu checked 11 frames with these labels: `pettah-a-026s` and `pettah-b-010s`, `024s`, `038s`,
`052s`, `060s` and `072s` from training, and `pettah-a-095s`, `115s`, `125s` and `145s` from validation. Pasindu had labelled the four validation frames
before the AI corrected them.

- Pasindu found no wrong type and no missing vehicle of the labelled size.
- Pasindu first took five boxes for duplicates: `pettah-b-010s` box 16, `024s` box 10, `038s` box 14, `052s` box 15 and `060s` box 17. In
  close-ups, the AI assistant saw a second vehicle, partly hidden behind the first one, in all five. Pasindu looked at the original pictures
  again, found this plausible and withdrew the five (comment in pull request 49, 31 Dec 2026).
- One small mistake, seen by the AI assistant: box 17 of `pettah-b-060s` leaves out a part of the left side of its bus.

No label was changed after this check, because the model was already trained and tested. The corrections in the other 101
frames have not been reviewed by a person. These include 27 of the 34 frames that only the AI checked, and 11 of the 15 validation frames.
The 11 checked frames were not chosen at random, so they do not give an error rate for all labels.

Gayashan then joins the five checked files, once for each section:

```
.venv\Scripts\python -m cv.annotate check --section train --part checked-lasal.json Lasal Gayashan --part ... --part ...
```

It refuses the files when a frame is missing, not finished or finished by two people, a box has no type or is outside the picture, or one
vehicle has two boxes. The checked labels go to `data/ground_truth/team-cctv/boxes_train.json` and `boxes_validation.json`.

The page is VGG Image Annotator 2.0.12 (BSD-2-Clause) with our own key bar. Its Google Analytics script is removed, so
the page sends nothing.

## 4. Training runs

Every run starts from the pretrained RF-DETR weights and makes the same number of training steps (about 930, with 4 frames
per step). After each pass over the frames, the 15 validation frames are scored and the best moment is kept (mAP 50-95).

| Run | Size | What is different |
|---|---|---|
| A | Nano | Standard settings: 124 frames, 30 passes, learning rate 0.0001 |
| B | Nano | Half the learning rate, also for the image encoder |
| C | Nano | Each frame also as a copy with other light, contrast, blur and noise; 15 passes |
| D | Nano | Every second labelled frame only; 60 passes |
| E | Small | The settings of the best Nano run |

All runs use seed 1. Then the best run is repeated with seeds 2 and 3. The repeats only show how much luck matters. They
cannot become the final model. Every run is logged with its settings, seed, time and result, also when it fails.

## 5. How the final model is chosen and tested

1. Each trained model counts the validation section with every combination of counting settings from
   [RQ3_EVALUATION.md](RQ3_EVALUATION.md) section 2, for its own size.
2. The best combination has the **lowest count error by type**: the number of wrong vehicles, added over every interval,
   line, direction and type. When types are right, the totals are right too. Ties are decided as in TT-052: F1, then the
   fewest changed settings, then the order of the table.
3. The run with the lowest error by type wins. Validation results of all runs are reported.
4. The winner, its settings and the code are frozen with checksums and committed.
5. The winner runs **once** on the test section, even when its validation result is weak. It is compared with the saved test
   results of TT-052, which are not run again. Both the error by type and the error of all vehicles together are reported.

Nothing is changed after the test.

TT-053 changes three files that TT-052 had frozen or used (`cv/pipeline.py`, `cv/counting.py`, `cv/tune.py`), so the checksums in
`artifacts/cctv_counting/freeze.json` no longer match the newest code. The TT-052 result stays valid: it can be repeated from
commit `2b87313`, and the new code gives the same validation scores for all three pretrained versions.

Known before these rules were written: all validation and test results of TT-052. These are the test results to beat
(`ml_estimate`, wrong vehicles per 15 s and direction):

| Pretrained version | All vehicles together | By type |
|---|---:|---:|
| Default Nano | 4.19 | **7.31** |
| Default Small | 2.50 | 8.25 |
| Tuned Small | **0.88** | 8.88 |

"By type" adds the count MAE of the six types, so a car counted instead of a three-wheeler gives two errors. Tuning made this
worse, because the extra vehicles it finds are mostly three-wheelers called cars. The fine-tuned model is better by type only
if it beats 7.31, the best of the three.

## 6. Limits known in advance

- Most training frames, the validation section and the test section show the same road, camera view and morning. A good
  result does not show that the model works on another road.
- Neighbouring frames show the same vehicles, so 124 frames are far fewer than 124 independent examples.
- Five people label, so small differences in how they draw boxes are possible. The guide and the check reduce them.
- The person who labels sees the detector's boxes first, which can influence the labels.
- An AI assistant made the last corrections, and 34 training frames were checked only by it before the
  training. Pasindu checked 7 of them after the test (section 3). The AI searched partly with the detector that is trained here, so the
  labels can agree with that detector too much. The test section is not affected: people counted it.
- Some labels are still incomplete: small, pale buses far away can have no box, and most handcarts have no box.
- The validation section is used for three choices: the moment in a run, the counting settings and the best run. Its results are
  therefore too optimistic. Only the test result is a fair measurement.

## 7. Validation results (written before the test)

Trained and counted on 30 Dec 2026 on an RTX 4050 laptop (6 GB). Detector values are `ml_estimate`; the 111 vehicles they are compared with are
`observed` (hand count). MAE is wrong vehicles per 15 s and direction. F1 says how many single vehicles match the hand count.

| Run | Best mAP 50-95 | Wrong by type | MAE by type | MAE all together | Counted | F1 | Training time |
|---|---:|---:|---:|---:|---:|---:|---:|
| **A** (Nano, standard) | 0.407 | **16** | **1.6** | 0.6 | 109 | 0.845 | 8 min |
| B (half learning rate) | 0.394 | 17 | 1.7 | 0.9 | 110 | 0.833 | 8 min |
| C (changed copies) | 0.373 | 18 | 1.8 | 0.6 | 109 | 0.845 | 7 min |
| D (every second frame) | 0.401 | 16 | 1.6 | 0.6 | 111 | 0.838 | 9 min |
| E (Small, settings of A) | 0.486 | 20 | 2.0 | 0.8 | 107 | 0.844 | 9 min |
| A again, seed 2 | 0.395 | 16 | 1.6 | 0.8 | 109 | 0.836 | 8 min |
| A again, seed 3 | 0.375 | 21 | 2.1 | 0.7 | 108 | 0.840 | 8 min |
| Default Nano, not trained | - | 96 | 9.6 | 4.8 | 63 | 0.644 | - |
| Default Small, not trained | - | 100 | 10.0 | 3.2 | 79 | 0.758 | - |
| Tuned Small, not trained | - | 111 | 11.1 | **0.5** | 112 | **0.861** | - |

- **Run A is the final model.** A and D have the same error by type, and A has the higher F1.
- **The gain is in the types.** The hand count has 51 three-wheelers. The pretrained versions do not know this type and count 0; the trained runs count 51 to 53.
- **Training did not improve the total.** The tuned pretrained Small model is slightly better for all vehicles together and in F1.
- **The runs cannot be ranked with confidence.** The same settings with another seed gave 16 to 21 wrong vehicles, as wide as the
  difference between all five runs (16 to 20). The larger model has the best mAP but not the best counts.
- No trained run found the 2 vehicles of type `other`. There is no truck in this section, so nothing is known about trucks.
- One start of run A failed after 0 seconds, before any training, because the data folder was not set. It stays in the log.

All settings, seeds and scores after each pass are in `artifacts/cctv_counting/finetuned/runs.json`, and all tried counting settings in
`trials_<run>.json`. The test section has not been used for any of these runs.

## 8. Test result (run once)

Run A was tested once on 31 Dec 2026, after it was frozen in commit `0c584ac`. Nothing was changed afterwards. The pretrained results are the saved
ones of TT-052. Detector values are `ml_estimate`; the 155 vehicles counted by people are `observed`.

| | Default Nano | Default Small | Tuned Small | **Fine-tuned Nano (A)** |
|---|---:|---:|---:|---:|
| **MAE by type** (question of this page) | 7.31 | 8.25 | 8.88 | **1.75** |
| MAE, all vehicles together | 4.19 | 2.50 | 0.88 | 0.88 |
| MAE, left road away | 3.13 | 2.00 | 0.75 | 0.63 |
| MAE, right road towards | 5.25 | 3.00 | 1.00 | 1.13 |
| Vehicles counted (manual: 155) | 88 | 115 | 153 | 155 |
| Precision | 86.4% | 84.3% | 83.7% | 83.9% |
| Recall | 49.0% | 62.6% | 82.6% | 83.9% |
| F1 | 62.6% | 71.9% | 83.1% | 83.9% |
| Speed, frames per second | 18.1 | 18.0 | 17.4 | 18.4 |

By type:

| Type | Manual | Tuned Small counted | Fine-tuned counted | MAE Tuned Small | MAE Fine-tuned |
|---|---:|---:|---:|---:|---:|
| `car` | 32 | 94 | 29 | 3.88 | 0.44 |
| `three_wheeler` | 68 | 0 | 70 | 4.25 | 0.63 |
| `motorcycle` | 32 | 32 | 32 | 0.00 | 0.13 |
| `bus` | 22 | 24 | 24 | 0.50 | 0.50 |
| `truck` | 1 | 3 | 0 | 0.25 | 0.06 |
| `other` | 0 | 0 | 0 | 0.00 | 0.00 |

- **Fine-tuning improves the counts by type clearly.** The error falls from 7.31, the best pretrained version, to 1.75. On validation it was 1.6.
- **It does not improve the total.** The count error for all vehicles together is the same as for the tuned pretrained Small model (0.88).
- **Types are right for 123 of the 130 vehicles (94.6%)** that both the detector and the people have at the same time. For Tuned Small it was 68 of 128 (53.1%).
- **155 against 155 does not mean that every count is right.** 25 manual crossings have no detector crossing within 1 second, and 25 detector
  crossings have no manual one. As in TT-052, a crossing counted earlier or later is such an error too.
- **Trucks and `other` stay unknown.** The one truck was called a car, and there is no `other` vehicle.
- The seeds in section 7 changed the validation error by type from 1.6 to 2.1, so small differences mean nothing. The gain over 7.31 is much larger than that.
- Only run A was tested. The other runs, and other places, light and weather, were not.

**Deviation from the plan (found by Pasindu in the review of this result).** TT-053 step 1 says to split by clip and never use frames from the
test clip. That was not possible as planned, because the team filmed two clips instead of three. 75 of the 124 training frames are from
`pettah-a` 0-75 s, and the test is `pettah-a` 180-300 s. No frame is in both, and 105 seconds lie between them, but it is the same clip. The split by
time was fixed on 29 Dec 2026, before any training ([team-cctv.md](../../data/manifests/team-cctv.md)). So the conclusion is limited:
**fine-tuning improved the counts by type on a later section of the same clip.** It is not a result for a new clip or another road.
