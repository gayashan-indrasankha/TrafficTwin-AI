# 2. Introduction

Gayashan read this section on 2 January 2027.

## The problem

Closing a road for repairs or an event changes the traffic around it. It is better to test such a plan before drivers feel the
effect. A traffic simulation can do this, but it needs setup time and expert knowledge. The other information that could help is
often spread over different sources, such as road video, taxi GPS and freeway sensors.

This is our starting idea, not a proven gap in the market. We did not interview planners. We wanted to see if one application can
bring these parts together and still show clearly where every number comes from.

## Who it is for

| User | Goal | Pages |
|---|---|---|
| Traffic planner or engineer | Compare an open and a closed road before acting | Scenario Simulator |
| Operations analyst | See the expected speed or flow at a sensor | Forecasting, GPS & Sensors |
| Researcher or student | Look at the data, the models and their errors | Dataset Explorer, Model Evaluation |

## What we built

TrafficTwin AI is a web application that does three things:

1. It shows recorded traffic from road video, taxi GPS and freeway sensors.
2. It forecasts speed and flow 15, 30 and 60 minutes ahead at a sensor.
3. It answers "what if this road is closed?" with the SUMO simulator or with a fast estimate from a trained model.

Every number has one of five labels: `observed`, `simulated`, `ml_estimate`, `forecast_replay` or `synthetic`. All data is recorded.
The application has no live feed, and we never call its data live.

The parts do not form one city. The forecasts and the calibration use a freeway in San José (USA), the taxi trips are from Porto
(Portugal), and the road video is from Colombo (Sri Lanka). We keep these places separate and never combine their results.

## How the project meets the assignment

| The assignment asks for | What we made | Section |
|---|---|---|
| A working product for a clear user need | A web application with nine pages that starts with one command | 4 |
| A meaningful machine learning part | Five experiments, one led by each member, and a calibration study | 7 to 12 |
| Understanding of machine learning | Splits without leakage, simple baselines, one test run and an error analysis for each experiment | 6 to 14 |
| Accessible resources | Public datasets, our own simulation runs and our own video | 5 |
| A clear way to measure performance | Held-out test data and fixed measures | 6, 13 |

## Research questions

| No. | Question | Member |
|---|---|---|
| RQ1 | Can a trained model estimate the result of a SUMO run better than simple methods, and faster than SUMO? | Lasal |
| RQ2 | How well can we forecast speed 15, 30 and 60 minutes ahead? | Yasith |
| RQ3 | How well can a detector and a tracker count vehicles by direction and type, and does training on our own frames help? | Gayashan |
| RQ4 | Does fitting the demand make the simulation closer to recorded counts? | Hesara |
| RQ5 | How well can we forecast vehicle flow 15, 30 and 60 minutes ahead? | Hesara |
| RQ6 | Can we predict the time of a taxi trip from what is known at its start? | Pasindu |

RQ4 fits settings to data. It is not supervised learning like the other five.
