# RQ2 final test error analysis

**Label: `forecast_replay`. All error values are km/h unless stated otherwise.**

These tables are derived only from the saved once-only `test_results.json` reports. No source test observations or models were reopened to prepare this document. N is the common eligible-pair count for every method in its row; overlapping diagnostic groups must not be summed. R2 and all unrounded values remain in the JSON and EvaluationArtifacts.

## Fixed method

- Protocol and synthetic-tested evaluator were pushed as `1e02fe752ba0ce262ad5d0b8ce014eb2ce38f209` before the TT-034 evaluations. Each split has one completed run ledger in external TT_DATA_DIR.
- RF and GBM are the frozen per-horizon validation selections. Persistence and seasonal target-minus-2016-UTC-steps baselines use exactly the same rows. No test-based selection, retraining or revised exclusions.
- Peak groups use the Pacific target timestamp on Monday-Friday [06:00,10:00). All other targets are off-peak, including weekends; weekday holidays remain weekdays.
- Near-missing means the same sensor has missing data within the inclusive target +/-2-hour interval. It is retrospective and never enters features, predictions or eligibility.
- Both schemes retain all eleven sensors for primary scoring, and the predeclared secondary table removes only sensor 404452 scoring targets. Training still included that sensor.

## Findings and limits

RF has lower overall MAE and RMSE than both baselines at every horizon on both schemes. This is a descriptive comparison of the frozen candidates, not a new selection rule or a claim of statistical significance. GBM has higher overall MAE than RF throughout, but slightly lower RMSE at 15 minutes on 70/10/20 (4.8421 versus 4.8442 km/h). The validation-selected primary model remains RF; this test comparison does not trigger a switch.

The average hides the hard morning regime. At 60 minutes RF MAE is 11.2169 for peak versus 2.2705 off-peak on 70/15/15; the corresponding 70/10/20 values are 11.1184 and 2.2889. The peak definition came from training, was confirmed after validation, and was fixed before these scores were calculated.

The seasonal baseline wins at sensor 404452 at all horizons on both schemes, with zero test MAE/RMSE. This matches the repetitive-series concern recorded before testing. Cause remains unconfirmed; no new exclusion or alternative model was selected from this outcome. The secondary table is a scoring sensitivity, not retraining without the sensor.

Each near-missing subgroup has only 385 eligible pairs. Its lower conditional errors do not show that missing data helps prediction or prove resilience to outages: missing targets, incomplete features and missing baseline references are excluded by the original mask. Serially correlated readings and a single missing reading per sensor do not provide hundreds of independent outage experiments. The overlapping schemes are not independent replications.

Memorial Day (29 May 2017) lies in the standard test period and is treated as an ordinary weekday. The shared morning rule also leaves sensor 404453 evening slowdown off-peak. These are known limitations, not reasons to redefine groups after test.

## 70-15-15

Target window: `2017-06-04T03:35:00Z/2017-07-01T07:00:00Z`, end exclusive. Metadata and unrounded metrics: [test results](../../artifacts/forecast_speed/70-15-15/tt034/test_results.json).

### Primary and fixed sensor sensitivity

| Group | Horizon (min) | N pairs | Persistence MAE / RMSE | Seasonal MAE / RMSE | RF MAE / RMSE | GBM MAE / RMSE |
|---|---:|---:|---:|---:|---:|---:|
| overall | 15 | 85822 | 2.3133 / 5.7289 | 3.8417 / 10.7356 | 2.0271 / 4.7831 | 2.0544 / 4.7925 |
| overall | 30 | 85822 | 3.2888 / 8.5810 | 3.8418 / 10.7356 | 2.7160 / 6.5749 | 2.7931 / 6.6683 |
| overall | 60 | 85822 | 4.8371 / 12.2791 | 3.8421 / 10.7357 | 3.3713 / 7.9070 | 3.4769 / 8.0139 |
| without_404452 | 15 | 78020 | 2.4820 / 5.9981 | 4.2258 / 11.2596 | 2.1709 / 5.0079 | 2.1960 / 5.0164 |
| without_404452 | 30 | 78020 | 3.5186 / 8.9828 | 4.2260 / 11.2596 | 2.9022 / 6.8827 | 2.9720 / 6.9747 |
| without_404452 | 60 | 78020 | 5.1598 / 12.8480 | 4.2263 / 11.2597 | 3.5922 / 8.2731 | 3.6733 / 8.3688 |

### Peak and missingness diagnostics

| Group | Horizon (min) | N pairs | Persistence MAE / RMSE | Seasonal MAE / RMSE | RF MAE / RMSE | GBM MAE / RMSE |
|---|---:|---:|---:|---:|---:|---:|
| peak | 15 | 10560 | 6.2492 / 11.2131 | 13.3662 / 23.3953 | 5.3743 / 9.3196 | 5.4487 / 9.3438 |
| peak | 30 | 10560 | 10.0652 / 17.3908 | 13.3662 / 23.3953 | 8.2598 / 13.2977 | 8.4906 / 13.4780 |
| peak | 60 | 10560 | 16.9232 / 26.0634 | 13.3662 / 23.3953 | 11.2169 / 16.5694 | 11.7391 / 16.8593 |
| off_peak | 15 | 75262 | 1.7610 / 4.4479 | 2.5053 / 7.3910 | 1.5575 / 3.7285 | 1.5781 / 3.7338 |
| off_peak | 30 | 75262 | 2.3380 / 6.4444 | 2.5054 / 7.3910 | 1.9382 / 4.9481 | 1.9937 / 5.0216 |
| off_peak | 60 | 75262 | 3.1413 / 8.7532 | 2.5058 / 7.3911 | 2.2705 / 5.7246 | 2.3176 / 5.7752 |
| near_missing | 15 | 385 | 0.8076 / 1.1435 | 0.7658 / 1.1209 | 0.6762 / 0.9322 | 0.7102 / 0.9842 |
| near_missing | 30 | 385 | 0.9234 / 1.2503 | 0.7934 / 1.1722 | 0.7535 / 1.0158 | 0.7929 / 1.0872 |
| near_missing | 60 | 385 | 1.0831 / 1.3970 | 0.8607 / 1.2804 | 0.8041 / 1.0697 | 0.8852 / 1.1597 |
| not_near_missing | 15 | 85437 | 2.3200 / 5.7413 | 3.8555 / 10.7595 | 2.0332 / 4.7935 | 2.0605 / 4.8028 |
| not_near_missing | 30 | 85437 | 3.2995 / 8.5999 | 3.8555 / 10.7595 | 2.7248 / 6.5893 | 2.8021 / 6.6829 |
| not_near_missing | 60 | 85437 | 4.8540 / 12.3063 | 3.8555 / 10.7595 | 3.3829 / 7.9245 | 3.4886 / 8.0316 |

### Per-sensor errors

| Group | Horizon (min) | N pairs | Persistence MAE / RMSE | Seasonal MAE / RMSE | RF MAE / RMSE | GBM MAE / RMSE |
|---|---:|---:|---:|---:|---:|---:|
| sensor:401129 | 15 | 7802 | 1.7205 / 4.6307 | 3.3234 / 10.1424 | 1.5431 / 4.0819 | 1.5991 / 4.2129 |
| sensor:401129 | 30 | 7802 | 2.3685 / 6.8964 | 3.3234 / 10.1424 | 2.0952 / 5.7986 | 2.1466 / 5.8788 |
| sensor:401129 | 60 | 7802 | 3.3239 / 9.5531 | 3.3234 / 10.1424 | 2.6596 / 7.0131 | 2.6966 / 6.9643 |
| sensor:401957 | 15 | 7802 | 2.3861 / 5.8418 | 4.2786 / 12.3115 | 2.0784 / 5.0294 | 2.1034 / 5.1139 |
| sensor:401957 | 30 | 7802 | 3.1936 / 8.6179 | 4.2783 / 12.3114 | 2.7067 / 7.0442 | 2.7316 / 7.1947 |
| sensor:401957 | 60 | 7802 | 4.3567 / 11.9042 | 4.2794 / 12.3117 | 3.4043 / 8.7149 | 3.3772 / 8.5848 |
| sensor:404451 | 15 | 7802 | 1.7788 / 4.5094 | 3.2508 / 9.6494 | 1.6071 / 3.8618 | 1.6473 / 3.9072 |
| sensor:404451 | 30 | 7802 | 2.4598 / 6.8291 | 3.2508 / 9.6494 | 2.2636 / 5.5492 | 2.3336 / 5.6938 |
| sensor:404451 | 60 | 7802 | 3.4168 / 9.5669 | 3.2509 / 9.6494 | 2.9080 / 6.8325 | 3.0353 / 7.0611 |
| sensor:400178 | 15 | 7802 | 2.4337 / 6.0752 | 4.2425 / 11.8771 | 2.1784 / 5.3728 | 2.1927 / 5.3685 |
| sensor:400178 | 30 | 7802 | 3.3664 / 8.8546 | 4.2428 / 11.8771 | 2.8319 / 7.0942 | 2.8421 / 7.0494 |
| sensor:400178 | 60 | 7802 | 4.9463 / 12.7495 | 4.2428 / 11.8771 | 3.4128 / 8.3174 | 3.3941 / 8.2308 |
| sensor:401567 | 15 | 7802 | 1.9149 / 5.2390 | 3.5442 / 10.3822 | 1.6983 / 4.5372 | 1.7279 / 4.5174 |
| sensor:401567 | 30 | 7802 | 2.7311 / 7.6465 | 3.5441 / 10.3822 | 2.2412 / 5.9014 | 2.2952 / 5.7942 |
| sensor:401567 | 60 | 7802 | 4.1448 / 11.2903 | 3.5441 / 10.3822 | 2.8475 / 6.9665 | 2.9993 / 6.9730 |
| sensor:404452 | 15 | 7802 | 0.6255 / 1.1170 | 0.0000 / 0.0000 | 0.5895 / 0.9344 | 0.6381 / 1.0018 |
| sensor:404452 | 30 | 7802 | 0.9910 / 1.7516 | 0.0000 / 0.0000 | 0.8543 / 1.3440 | 1.0039 / 1.6316 |
| sensor:404452 | 60 | 7802 | 1.6100 / 2.7969 | 0.0000 / 0.0000 | 1.1623 / 1.8121 | 1.5128 / 2.4677 |
| sensor:401597 | 15 | 7802 | 2.4438 / 5.5596 | 3.6490 / 9.3130 | 2.1043 / 4.4984 | 2.0902 / 4.3974 |
| sensor:401597 | 30 | 7802 | 3.5359 / 8.5524 | 3.6492 / 9.3130 | 2.7574 / 6.1506 | 2.8267 / 6.1125 |
| sensor:401597 | 60 | 7802 | 5.3694 / 12.6414 | 3.6494 / 9.3130 | 3.2651 / 7.2149 | 3.3539 / 7.2123 |
| sensor:400418 | 15 | 7802 | 2.8553 / 6.8567 | 4.3533 / 11.7589 | 2.3632 / 5.2552 | 2.3281 / 5.1683 |
| sensor:400418 | 30 | 7802 | 4.2085 / 10.7495 | 4.3536 / 11.7590 | 3.2512 / 7.4347 | 3.1941 / 7.3812 |
| sensor:400418 | 60 | 7802 | 6.4785 / 15.8372 | 4.3543 / 11.7591 | 3.7857 / 8.4027 | 3.7830 / 8.4595 |
| sensor:400654 | 15 | 7802 | 3.0739 / 7.6943 | 4.8934 / 13.7365 | 2.5014 / 5.8143 | 2.5155 / 5.8035 |
| sensor:400654 | 30 | 7802 | 4.4875 / 11.7122 | 4.8940 / 13.7366 | 3.4607 / 8.0843 | 3.5068 / 8.2506 |
| sensor:400654 | 60 | 7802 | 6.9111 / 16.9758 | 4.8948 / 13.7367 | 4.3919 / 10.0085 | 4.3994 / 10.1019 |
| sensor:400664 | 15 | 7802 | 3.0532 / 6.7373 | 5.7105 / 11.9612 | 2.7631 / 5.6900 | 2.8136 / 5.7247 |
| sensor:400664 | 30 | 7802 | 4.4062 / 9.9601 | 5.7106 / 11.9612 | 3.7200 / 7.8323 | 3.9440 / 8.2150 |
| sensor:400664 | 60 | 7802 | 6.6177 / 14.4729 | 5.7107 / 11.9612 | 4.8059 / 10.0411 | 5.0311 / 10.5707 |
| sensor:404453 | 15 | 7802 | 3.1600 / 6.0828 | 5.0129 / 10.7054 | 2.8717 / 5.5162 | 2.9424 / 5.5452 |
| sensor:404453 | 30 | 7802 | 4.4282 / 8.7460 | 5.0130 / 10.7055 | 3.6940 / 7.3968 | 3.8993 / 7.5528 |
| sensor:404453 | 60 | 7802 | 6.0332 / 11.3101 | 5.0135 / 10.7055 | 4.4414 / 8.4415 | 4.6632 / 8.6350 |

### Disjoint exclusions

| Horizon (min) | Candidate targets | Missing truth | Incomplete features, valid truth | Missing baseline, valid truth/features | Scored |
|---|---:|---:|---:|---:|---:|
| 15 | 85987 | 11 | 143 | 11 | 85822 |
| 30 | 85987 | 11 | 143 | 11 | 85822 |
| 60 | 85987 | 11 | 143 | 11 | 85822 |

Every per-sensor exclusion and scored-key checksum is retained in the JSON. Predictions stay outside Git; all later analysis must use those saved caches.

## 70-10-20

Target window: `2017-05-26T02:25:00Z/2017-07-01T07:00:00Z`, end exclusive. Metadata and unrounded metrics: [test results](../../artifacts/forecast_speed/70-10-20/tt034/test_results.json).

### Primary and fixed sensor sensitivity

| Group | Horizon (min) | N pairs | Persistence MAE / RMSE | Seasonal MAE / RMSE | RF MAE / RMSE | GBM MAE / RMSE |
|---|---:|---:|---:|---:|---:|---:|
| overall | 15 | 114488 | 2.3171 / 5.8046 | 3.9497 / 11.0420 | 2.0214 / 4.8442 | 2.0445 / 4.8421 |
| overall | 30 | 114488 | 3.2781 / 8.6389 | 3.9498 / 11.0420 | 2.7040 / 6.6152 | 2.7754 / 6.7014 |
| overall | 60 | 114488 | 4.7280 / 12.0758 | 3.9500 / 11.0421 | 3.3476 / 7.8610 | 3.4453 / 7.9675 |
| without_404452 | 15 | 104080 | 2.4869 / 6.0779 | 4.3447 / 11.5810 | 2.1652 / 5.0723 | 2.1858 / 5.0688 |
| without_404452 | 30 | 104080 | 3.5078 / 9.0440 | 4.3448 / 11.5810 | 2.8902 / 6.9254 | 2.9538 / 7.0101 |
| without_404452 | 60 | 104080 | 5.0410 / 12.6347 | 4.3450 / 11.5810 | 3.5679 / 8.2251 | 3.6405 / 8.3209 |

### Peak and missingness diagnostics

| Group | Horizon (min) | N pairs | Persistence MAE / RMSE | Seasonal MAE / RMSE | RF MAE / RMSE | GBM MAE / RMSE |
|---|---:|---:|---:|---:|---:|---:|
| peak | 15 | 13728 | 6.2056 / 11.2894 | 14.0983 / 24.4545 | 5.2501 / 9.2660 | 5.3141 / 9.2937 |
| peak | 30 | 13728 | 9.9761 / 17.5028 | 14.0983 / 24.4545 | 8.1040 / 13.2041 | 8.3311 / 13.4092 |
| peak | 60 | 13728 | 16.6396 / 25.9292 | 14.0983 / 24.4545 | 11.1184 / 16.4077 | 11.6188 / 16.7208 |
| off_peak | 15 | 100760 | 1.7873 / 4.5737 | 2.5670 / 7.5539 | 1.5815 / 3.8686 | 1.5990 / 3.8565 |
| off_peak | 30 | 100760 | 2.3656 / 6.5620 | 2.5671 / 7.5539 | 1.9683 / 5.0959 | 2.0185 / 5.1508 |
| off_peak | 60 | 100760 | 3.1051 / 8.6077 | 2.5674 / 7.5540 | 2.2889 / 5.7910 | 2.3317 / 5.8342 |
| near_missing | 15 | 385 | 0.8076 / 1.1435 | 0.7658 / 1.1209 | 0.6762 / 0.9322 | 0.7102 / 0.9842 |
| near_missing | 30 | 385 | 0.9234 / 1.2503 | 0.7934 / 1.1722 | 0.7535 / 1.0158 | 0.7929 / 1.0872 |
| near_missing | 60 | 385 | 1.0831 / 1.3970 | 0.8607 / 1.2804 | 0.8041 / 1.0697 | 0.8852 / 1.1597 |
| not_near_missing | 15 | 114103 | 2.3222 / 5.8140 | 3.9604 / 11.0604 | 2.0259 / 4.8521 | 2.0490 / 4.8499 |
| not_near_missing | 30 | 114103 | 3.2861 / 8.6532 | 3.9604 / 11.0604 | 2.7106 / 6.6260 | 2.7821 / 6.7124 |
| not_near_missing | 60 | 114103 | 4.7403 / 12.0959 | 3.9604 / 11.0604 | 3.3562 / 7.8740 | 3.4539 / 7.9806 |

### Per-sensor errors

| Group | Horizon (min) | N pairs | Persistence MAE / RMSE | Seasonal MAE / RMSE | RF MAE / RMSE | GBM MAE / RMSE |
|---|---:|---:|---:|---:|---:|---:|
| sensor:401129 | 15 | 10408 | 1.7200 / 4.6698 | 3.1020 / 9.4252 | 1.5378 / 4.0572 | 1.5862 / 4.1559 |
| sensor:401129 | 30 | 10408 | 2.3462 / 6.8231 | 3.1020 / 9.4252 | 2.0715 / 5.6387 | 2.1261 / 5.7322 |
| sensor:401129 | 60 | 10408 | 3.1967 / 9.1431 | 3.1020 / 9.4252 | 2.5952 / 6.7124 | 2.6272 / 6.6478 |
| sensor:401957 | 15 | 10408 | 2.3809 / 5.8883 | 4.0511 / 11.5941 | 2.0822 / 5.0654 | 2.1041 / 5.1483 |
| sensor:401957 | 30 | 10408 | 3.1661 / 8.5745 | 4.0509 / 11.5940 | 2.6911 / 6.9704 | 2.7238 / 7.1342 |
| sensor:401957 | 60 | 10408 | 4.2008 / 11.4572 | 4.0517 / 11.5942 | 3.3257 / 8.3916 | 3.2966 / 8.2634 |
| sensor:404451 | 15 | 10408 | 1.7672 / 4.5707 | 3.0601 / 9.0644 | 1.5741 / 3.8049 | 1.6212 / 3.8842 |
| sensor:404451 | 30 | 10408 | 2.4112 / 6.8264 | 3.0602 / 9.0644 | 2.2081 / 5.3986 | 2.2834 / 5.5632 |
| sensor:404451 | 60 | 10408 | 3.2931 / 9.3242 | 3.0602 / 9.0644 | 2.8684 / 6.6572 | 2.9767 / 6.8606 |
| sensor:400178 | 15 | 10408 | 2.3594 / 5.9899 | 4.2814 / 12.3399 | 2.0820 / 5.1728 | 2.0863 / 5.1453 |
| sensor:400178 | 30 | 10408 | 3.2731 / 8.8927 | 4.2817 / 12.3399 | 2.7065 / 6.9428 | 2.7076 / 6.8873 |
| sensor:400178 | 60 | 10408 | 4.7985 / 12.7319 | 4.2817 / 12.3399 | 3.3025 / 8.1504 | 3.2870 / 8.1068 |
| sensor:401567 | 15 | 10408 | 1.8464 / 5.1047 | 3.5535 / 10.5583 | 1.6207 / 4.3647 | 1.6480 / 4.3282 |
| sensor:401567 | 30 | 10408 | 2.6388 / 7.5668 | 3.5535 / 10.5583 | 2.1566 / 5.7778 | 2.2074 / 5.6710 |
| sensor:401567 | 60 | 10408 | 3.9801 / 11.0678 | 3.5534 / 10.5583 | 2.7868 / 6.8593 | 2.9207 / 6.8534 |
| sensor:404452 | 15 | 10408 | 0.6192 / 1.1004 | 0.0000 / 0.0000 | 0.5833 / 0.9233 | 0.6314 / 0.9884 |
| sensor:404452 | 30 | 10408 | 0.9812 / 1.7298 | 0.0000 / 0.0000 | 0.8420 / 1.3250 | 0.9918 / 1.6089 |
| sensor:404452 | 60 | 10408 | 1.5985 / 2.7783 | 0.0000 / 0.0000 | 1.1450 / 1.7921 | 1.4935 / 2.4328 |
| sensor:401597 | 15 | 10408 | 2.4183 / 5.5152 | 3.9777 / 10.2426 | 2.0739 / 4.4827 | 2.0611 / 4.3889 |
| sensor:401597 | 30 | 10408 | 3.4399 / 8.3656 | 3.9778 / 10.2426 | 2.7016 / 6.0679 | 2.7675 / 6.0233 |
| sensor:401597 | 60 | 10408 | 5.1191 / 12.1437 | 3.9779 / 10.2426 | 3.2084 / 7.0217 | 3.3052 / 7.0369 |
| sensor:400418 | 15 | 10408 | 2.8706 / 6.9376 | 4.7781 / 12.9994 | 2.3668 / 5.4138 | 2.3316 / 5.3213 |
| sensor:400418 | 30 | 10408 | 4.1781 / 10.7257 | 4.7784 / 12.9995 | 3.2264 / 7.5512 | 3.1708 / 7.5027 |
| sensor:400418 | 60 | 10408 | 6.2468 / 15.4050 | 4.7789 / 12.9996 | 3.7749 / 8.4719 | 3.7451 / 8.4967 |
| sensor:400654 | 15 | 10408 | 3.1313 / 7.9417 | 5.3359 / 14.8600 | 2.5647 / 6.2096 | 2.5599 / 6.1545 |
| sensor:400654 | 30 | 10408 | 4.5237 / 11.8790 | 5.3363 / 14.8600 | 3.5234 / 8.4464 | 3.5390 / 8.5414 |
| sensor:400654 | 60 | 10408 | 6.7613 / 16.7027 | 5.3369 / 14.8601 | 4.3999 / 10.1144 | 4.3918 / 10.1879 |
| sensor:400664 | 15 | 10408 | 3.1650 / 7.0391 | 6.1218 / 12.5949 | 2.8665 / 5.9818 | 2.9187 / 6.0227 |
| sensor:400664 | 30 | 10408 | 4.5949 / 10.4276 | 6.1219 / 12.5949 | 3.8850 / 8.2445 | 4.1042 / 8.6384 |
| sensor:400664 | 60 | 10408 | 6.7529 / 14.7306 | 6.1220 / 12.5949 | 4.9375 / 10.3499 | 5.1913 / 10.9630 |
| sensor:404453 | 15 | 10408 | 3.2094 / 6.2399 | 5.1848 / 10.8938 | 2.8833 / 5.5795 | 2.9406 / 5.5795 |
| sensor:404453 | 30 | 10408 | 4.5063 / 8.9478 | 5.1850 / 10.8938 | 3.7321 / 7.4393 | 3.9080 / 7.5476 |
| sensor:404453 | 60 | 10408 | 6.0605 / 11.3670 | 5.1853 / 10.8938 | 4.4796 / 8.5299 | 4.6629 / 8.6280 |

### Disjoint exclusions

| Horizon (min) | Candidate targets | Missing truth | Incomplete features, valid truth | Missing baseline, valid truth/features | Scored |
|---|---:|---:|---:|---:|---:|
| 15 | 114653 | 11 | 143 | 11 | 114488 |
| 30 | 114653 | 11 | 143 | 11 | 114488 |
| 60 | 114653 | 11 | 143 | 11 | 114488 |

Every per-sensor exclusion and scored-key checksum is retained in the JSON. Predictions stay outside Git; all later analysis must use those saved caches.
