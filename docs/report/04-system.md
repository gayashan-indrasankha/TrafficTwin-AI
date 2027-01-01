# 4. System

All members checked it and agreed on 2 January 2027 (reported by Gayashan). The results of the third integration round were added after that: TO CONFIRM.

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
| Dashboard | See the four places, the model results and the source of every page | No |
| Scenario Simulator | Close a road and compare the results | For the estimate and SR-87 simulations |
| Forecasting | See speed and flow 15, 30 and 60 minutes ahead | Yes |
| GPS & Sensors | See taxi speeds, estimate a trip, see sensor readings | Yes |
| CCTV Analytics | See the counting results and count vehicles in our own clip | For a new count |
| SUMO & Calibration | Compare the simulation before and after calibration | No |
| Model Evaluation | Compare the saved results of RQ1, RQ2, RQ3, RQ5 and RQ6 with their baselines | No |
| Dataset Explorer | See source, licence, splits and limits of each dataset | No |
| About & Reports | Open the documents and model cards | No |

If a file is missing, the page shows an error message. It never shows an invented number.

### Screenshots

The screenshots were made on 2 January 2027 with the final design and the real saved results. The application ran on a laptop without Docker. The video of the CCTV
page is not shown, because people and number plates can be visible in it.

![Dashboard](figures/pages/dashboard.png)

_Top of the dashboard. Each of the four places has its own sign, and every chart has its label. Data: LargeST (CC BY-NC 4.0), UCI Porto taxi data (CC BY 4.0) and
our own video._

![Scenario Simulator](figures/pages/scenario.png)

_Scenario Simulator with the road A-B closed. The estimate is an `ml_estimate`. The page says openly that a simple baseline was more accurate._

![Flow forecast](figures/pages/flow-forecast.png)

_Flow forecast for one sensor on 5 November 2019, 14:00 UTC (`forecast_replay`). This is one example and not a measure of accuracy. Data: LargeST,
CC BY-NC 4.0._

![GPS page](figures/pages/gps.png)

_Recorded taxi speeds in Porto by area for one hour (`observed`), and an estimated trip time (`ml_estimate`). Data: UCI Porto taxi data, CC BY 4.0. Map: ©
OpenStreetMap contributors._

![CCTV Analytics](figures/pages/cctv.png)

_CCTV Analytics, saved counts, before a count is started. The table shows the final test of RQ3 (`ml_estimate` compared with `observed` counts)._

![SUMO and Calibration](figures/pages/calibration.png)

_SUMO & Calibration with the results of RQ4 (`simulated` compared with `observed` counts). The page also shows the two stations that became worse. Data: LargeST,
CC BY-NC 4.0._

![Model Evaluation](figures/pages/evaluation.png)

_Model Evaluation. Each row compares the error of a model with the best simple baseline of the same test. Orange rows are tests where the baseline was
better. Do not compare the rows with each other, because the units, places and tasks are different._

### Design

The design comes from road signs. Green means an action or an open road, and orange means a closed road or a result that is worse than the baseline. Each
place has its own sign, so the reader can see that the data is not from one network. Each data label has one colour on every page. The website has a light and a
dark theme and also works on a phone.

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
| Python tests on 1 January 2027 | 750 passed, 19 skipped. The skipped tests need SUMO or external files |
| Website tests with the final design | 113 unit tests and 13 browser tests passed |
| GitHub checks on `main` | Python tests, website tests, and a Docker build with one real SUMO closure. All passed |
| Integration review, three rounds | All nine pages tested in Docker with the real data files, the last time on 2 January 2027 with the final design. The CCTV count was tested with the real model only outside Docker |
| Problems found in the integration review | 9 in total, all fixed. The last two corrections were tested again in Docker on 1 January 2027 |

The tests show that the software works. They do not show how accurate a model is. Section 13 does this.

## Speed

Measured on 1 January 2027 on one laptop with Windows 11, through the website and without Docker, if the table does not say something else:

| Action | Goal | Measured |
|---|---:|---:|
| Estimate for a closure | under 200 ms | median 37 to 46 ms, slowest 82 ms |
| Page load, nine pages, final design | under 3 s | median 429 ms, slowest 1,394 ms |
| Flow forecast | under 1 s | median 97 ms, slowest 384 ms |
| Speed forecast | under 1 s | median 352 ms, slowest 466 ms, in Docker |

Page load was measured on 2 January 2027, three times for each page with an empty browser cache. It ends at the load event of the browser. Data that a page asks for later is not included. In Docker, the flow forecast took
292 ms (median) and 407 ms (slowest).

The CCTV page can also count while the clip plays. On 2 January 2027, 75 seconds of video took 81 seconds on the same laptop, so it was a little slower than
real time.

## What we left out

Closing several roads at once, or closing a road only for some time, was an extra goal. The team decided on 31 December 2026 not to
build it. Live data, traffic signal control and public hosting were never part of the plan.
