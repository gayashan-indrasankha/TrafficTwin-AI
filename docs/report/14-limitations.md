# 14. Limitations

Draft for Gayashan to edit. All members check it: TO CONFIRM.

## The whole project

- **Not a digital twin.** A digital twin follows a real road network with live data. We have only recorded data, and our simulation is not
  close enough to the real traffic.
- **No live data.** Every forecast is a replay of the past.
- **Separate places.** The results come from three countries and one artificial network. They say nothing about one common city.
- **No user study.** We did not test the application with traffic planners.
- **Small periods.** Each experiment uses one corridor, one city or one clip. We cannot promise the same errors elsewhere.
- **Different tests of certainty.** Only RQ1 and RQ5 have confidence intervals. For the other experiments, a small difference can be luck.

## Each experiment

| Experiment | Main limits |
|---|---|
| RQ1 | The network is artificial. At high demand with a closed road, the model shows an effect on journey time that is about 75 s too small. SUMO should be used for these cases |
| RQ2 | One corridor and half a year. The errors are much larger in the morning peak. One sensor repeats its values, and we do not know why. The two test periods overlap |
| RQ3 | Training and test come from the same clip on one morning. Most labels were corrected by an AI assistant without a human review. Trucks could not really be tested, because the test has only one |
| RQ4 | The errors are still large. The simulation starts empty and has no traffic from ramps. Two stations became worse. The best share of leaving traffic is at the edge of what we tried |
| RQ5 | The test is only two months and has Thanksgiving and Christmas, which were not in the training data. The cause of long periods with zero flow is not known. The hour that repeats when the clocks change in autumn is not resolved |
| RQ6 | The user must give the destination. The model does not know the route or the traffic, so long trips have large errors. The data is from two months in 2013 |

## The application

- The closures on the SR-87 map use artificial demand. They do not use the calibrated settings from RQ4.
- Counting vehicles needs a graphics card and files that we do not publish. It does not work in the Docker version.
- The speed forecast was not tested with its real files in the integration review: TO CONFIRM before the final version.
- The Dataset Explorer shows sample rows only for the artificial dataset.
- The accessibility was checked, but this was not a full audit.
- Some data and model files are not public. A reader can start the application, but cannot repeat every result without them.
