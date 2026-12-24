# Porto taxi bounded subset (TT-060)

Source: [UCI Taxi Service Trajectory — Prediction Challenge, ECML PKDD 2015](https://archive.ics.uci.edu/dataset/339/taxi+service+trajectory+prediction+challenge+ecml+pkdd+2015), DOI [10.24432/C55W25](https://doi.org/10.24432/C55W25). Credit Luis Moreira-Matias, Michel Ferreira, Joao Mendes-Moreira and the other dataset creators listed by UCI. UCI labels the dataset [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This project selected a date window and excluded incomplete GPS streams; it did not alter the remaining trip records.

The downloaded UCI archive and extracted `train.csv.zip` belong in `TT_DATA_DIR/porto/`, outside this repository. The reproducible selector is `ingestion/gps/porto_subset.py`. Run it from the repository root after setting `TT_DATA_DIR` to the external folder:

```powershell
.venv\Scripts\python -m ingestion.gps.porto_subset --source "$env:TT_DATA_DIR\porto\train.csv.zip" --output "$env:TT_DATA_DIR\porto\porto_2013_07_08.csv" --start 2013-07-01 --end 2013-09-01
```

The date window is half-open in UTC: 1 July through 31 August 2013. `TIMESTAMP` is a Unix trip-start time in seconds. `MISSING_DATA=True` trips are excluded after date filtering; the subset otherwise retains source columns. The subset has no train, validation or test split yet. That chronological split belongs to the later GPS preparation and evaluation tasks.

## Measured selection on 24 December 2026

| Count | Rows | Label |
|---|---:|---|
| Source `train.csv` data rows | 1,710,670 | observed |
| Trips starting in the selected UTC window | 271,501 | observed |
| Selected-window trips with `MISSING_DATA=True` | 2 | observed |
| Retained subset trips | 271,499 | observed |

The source `train.csv.zip` SHA-256 is `210dd0a20da66a8fc2de3440aecd84670921bc257591f8365a4475e31453c5ea`. The retained CSV SHA-256 is `8967fecccce647c3af69018af0dffcdeeb9fb72a6302a2a341ac584acfd64d52`, recorded in [porto.json](porto.json). Both files are in `TT_DATA_DIR/porto/`. The checksums identify this exact extraction and CSV output. The source count is the data-row count read from the ZIP, excluding the CSV header; it differs from the total instance count displayed on UCI's dataset page.

`data/fixtures/porto_trips_synthetic.csv` is an invented shape-and-boundary fixture, not a source sample or evaluation data. Real trajectories and taxi identifiers are not committed or exposed by the public application.

Limitations: the data describe Porto taxis, not general traffic or Sri Lankan roads. UCI states that `DAYTYPE` was calculated incorrectly, so later work should not use it as a trusted holiday indicator. Each `POLYLINE` point represents a 15-second sample. Trip cleaning, speed aggregation and travel-time modelling are later tasks.
