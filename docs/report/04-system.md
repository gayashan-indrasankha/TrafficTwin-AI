# 4. System

Draft for Gayashan to edit. Hesara and Pasindu check their parts: TO CONFIRM.

## Overview

The application has a website and an API. Training happens offline. The API only loads finished models and saved results.

| Part | Technology | Task |
|---|---|---|
| Website | Next.js, TypeScript, MapLibre, Recharts | Nine pages with maps, charts and tables |
| API | Python 3.11, FastAPI | Checks every request, starts jobs and returns results |
| Storage | SQLite and files | Jobs, simulation runs, saved results |
| Simulation | SUMO 1.29.0 | Runs open and closed roads |
| Machine learning | scikit-learn [21], RF-DETR [11], ByteTrack [12] | Estimates, forecasts and vehicle counts |
| Delivery | Docker Compose, GitHub Actions | Starts the application and tests every change |

![Parts of the system](figures/architecture.png)

_Parts of the system. Training happens before the application starts. Saved files that are large or private stay outside the repository_

**How a simulation runs.** The user chooses a demand and a road to close. The API checks the values and starts a job in the
background. SUMO simulates the traffic with the road open and with the road closed. The page then compares
both results. A finished run stays available after a restart.

## Shared data contracts

Five people worked at the same time. For this reason we first agreed on the shape of the data between the parts. These contracts are
JSON Schemas. Units are part of the field names, for example `_kmh` and `_s`, and times are stored in UTC. Missing values stay missing
and are never replaced with zero.

## Pages

| Page | What the user can do | Needs extra data files |
|---|---|---|
| Dashboard | See all modules with source, period and label | No |
| Scenario Simulator | Close a road and compare the results | For the estimate and SR-87 simulations |
| Forecasting | See speed and flow 15, 30 and 60 minutes ahead | Yes |
| GPS & Sensors | See taxi speeds, estimate a trip, see sensor readings | Yes |
| CCTV Analytics | See the counting results and count vehicles in our own clip | For a new count |
| SUMO & Calibration | Compare the simulation before and after calibration | No |
| Model Evaluation | Compare the saved results of RQ1, RQ2, RQ3, RQ5 and RQ6 with their baselines | No |
| Dataset Explorer | See source, licence, splits and limits of each dataset | No |
| About & Reports | Open the documents and model cards | No |

If a file is missing, the page shows an error message. It never shows an invented number.

<!-- FIGURE: screenshots of the pages, after TA-77. No screenshot of the CCTV replay -->

## Safety and privacy

- SUMO is started with a fixed list of arguments, never with text from the user in a shell command.
- Video uploads are limited to 200 MB and 5 minutes. Only approved clips are counted.
- Raw data, videos and model files are outside the repository.
- The application does not read number plates or recognise faces. Both can be visible in our clips, so the clips are not shared, and
  the browser is told not to store the replay.
- The application has no login. It is made for a local demonstration and not for the public internet.

## Testing

| Check | Result |
|---|---|
| Python tests on 1 January 2027 | 735 passed, 19 skipped. 18 of these need SUMO and one needs an external file |
| GitHub checks on `main` | Python tests, website tests, and a Docker build with one real SUMO closure. All passed |
| Integration review, two rounds | All nine pages tested in Docker. The speed forecast was **not tested with its real files** |
| Problems found in the integration review | 9 in total: 7 fixed, 2 open (TO CONFIRM before the final version) |

The tests show that the software works. They do not show how accurate a model is. Section 13 does this.

## Speed

Measured on 1 January 2027 on one laptop with Windows 11, through the website and without Docker:

| Action | Goal | Measured |
|---|---:|---:|
| Estimate for a closure | under 200 ms | median 37 to 46 ms, slowest 82 ms |
| Page load, nine pages | under 3 s | 19 to 163 ms |
| Flow forecast | under 1 s | median 97 ms, slowest 384 ms |
| Speed forecast | under 1 s | Not measured |

Page load ends at the load event of the browser. Data that a page asks for later is not included. In Docker, the flow forecast took
292 ms (median) and 407 ms (slowest).

## What we left out

Closing several roads at once, or closing a road only for some time, was an extra goal. The team decided on 31 December 2026 not to
build it. Live data, traffic signal control and public hosting were never part of the plan.
