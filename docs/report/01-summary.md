# 1. Summary

All members checked it and agreed on 2 January 2027 (reported by Gayashan).

TrafficTwin AI is a web application for studying road traffic. It shows recorded data from road video, taxi GPS and freeway sensors. It
forecasts speed and flow up to 60 minutes ahead. It also answers the question "what if this road is closed?" with the SUMO simulator or with a
fast estimate from a trained model. Five students built it. Each of us led one machine learning experiment, and we also made one
calibration study.

Every experiment used held-out test data and simple baselines. The main results are:

| Exp. | Task | Main test result |
|---|---|---|
| RQ1 | Estimate a SUMO run | A simple method was better on the first dataset. With more inputs, the trained models had about one third less error inside the trained range |
| RQ2 | Forecast speed | 12% to 18% less error than the best baseline, but large errors in the morning peak |
| RQ3 | Count vehicles in our own video | Training on our own frames cut the error by type from 7.31 to 1.75. The total did not improve. The test was a later part of the same clip, not a new road |
| RQ4 | Calibrate the simulation | 26% less error, but it is still large, and two stations became worse |
| RQ5 | Forecast vehicle flow | 26% to 41% less error than the best baseline |
| RQ6 | Predict taxi trip time | 12% less error than the best baseline, but weak for long trips |

"Error" is the mean absolute error (MAE). The rows have different units, places and tasks, so they must not be compared with each other. Sections 7 to 12
give the labels and the files of all results.

The application uses only recorded and simulated data. It is not live, and it is not ready for real traffic decisions. Its main value is that
every number shows where it comes from, and that weak results are shown as clearly as good ones.
