# 6. Shared method

Draft for Gayashan to edit. All members checked it and agreed on 1 January 2027 (reported by Gayashan).

All experiments follow one written protocol. All five members confirmed on 25 December 2026 that they read it.

## The rules

1. **Split first.** Data is split by time or by group, so that very similar examples are not in both training and test.
2. **Learn only from training data.** This includes averages and other preparation steps.
3. **Choose on validation data.** Models, settings and limits are fixed before the test.
4. **Test once.** The final model is tested one time. We do not change it afterwards to get a better number.
5. **Compare with simple methods.** Each model is compared with its baselines on the same data.
6. **Report everything.** A result stays in the report when the baseline wins.
7. **Repeatable.** Random seeds, versions, settings and checksums are saved.

For RQ3, each version has one test run. The pretrained versions were tested on 30 December 2026 and the fine-tuned model on
31 December 2026, on the same part of the clip.

## Measures

| Measure | Meaning |
|---|---|
| MAE | The average size of the error, in the unit of the result. Lower is better |
| RMSE | Like MAE, but large errors count more |
| R² | 1 is perfect. 0 is as good as always saying the average of the test data. It can be negative |
| F1 | For RQ3: how well the counted vehicles match the vehicles that people counted, one by one |
| GEH | For RQ4: the difference between a simulated and a recorded traffic count. Lower is better |

Our main measure is MAE, because it is easy to understand: "the forecast is wrong by 2 km/h on average".

## Baselines

A baseline is a simple method without machine learning, or a model before our changes. It shows if the extra work is useful.

| Experiment | Baselines |
|---|---|
| RQ1 | Average of all runs, average for an open or closed road, interpolation, nearest training point (v2) |
| RQ2 | The last speed (persistence), the same time last week |
| RQ3 | The pretrained detector with default settings and with tuned settings |
| RQ4 | The simulation before calibration |
| RQ5 | The last flow (persistence), two averages by time of day |
| RQ6 | Average by hour, distance with the median speed, average and median by distance |

## Checks between members

Each ML experiment was reviewed by another member with the same eight questions, for example about leakage, baselines and
the single test run. All five reviews are finished, and none found a problem that stops the release.

| Experiment | Author | Reviewer |
|---|---|---|
| RQ1 | Lasal | Gayashan |
| RQ2 | Yasith | Hesara |
| RQ3 | Gayashan | Pasindu |
| RQ5 | Hesara | Yasith |
| RQ6 | Pasindu | Lasal |

Members also used AI assistants for these reviews. Section 15 gives more details.
