# ADR-006 — San José corridor for forecasting and road closures

**Status: accepted on 25 December 2026.** Proposed by Lasal for TT-007 (TA-16), D6 / Q5. Yasith and Hesara confirmed the sensor list.

## Decision

Use **SR-87 northbound** from south of Capitol Expressway to just south of Alma Avenue. The [study area](https://www.openstreetmap.org/#map=13/37.2870/-121.8705) contains 11 northbound mainline IDs in both datasets and a surface-road bypass. The US-101 alternative has eight shared IDs. Both exceed the five-sensor minimum. SR-87 gives three extra candidate locations if quality checks exclude some sites.

Use the following WGS84 bounds in **west, south, east, north** order. Apply the route and direction filters as well as the box. The map must retain the connecting streets and ramps in both directions.

| Candidate | Bounds | Mainline IDs present in both sources, south to north |
|---|---|---|
| SR-87 N (chosen) | `[-121.888, 37.263, -121.853, 37.311]` | 401129, 401957, 404451, 400178, 401567, 404452, 401597, 400418, 400654, 400664, 404453 |
| US-101 N (alternative) | `[-121.870, 37.327, -121.837, 37.356]` | 402359, 401908, 400804, 402361, 400400, 401890, 400996, 400668 |

## How to reproduce the shortlist

1. In [PEMS-BAY-META.csv](https://zenodo.org/records/5146275) (2017 speed, CC BY 4.0), select District 4, Fwy 87 or 101, Dir N, Type ML. Filter Latitude and Longitude against the corresponding box.
2. In [LargeST ca_meta.csv](https://www.kaggle.com/datasets/liuxu77/largest) (Xu et al., 2019 flow, CC BY-NC 4.0), select District 4, Fwy SR87-N or US101-N, Direction N, Type Mainline. Apply the same bounds to Lat and Lng. Use ID as the station key, as documented in the [LargeST manifest](../../data/manifests/largest.md).
3. Compare distinct sensor_id and ID values. The sets agree within each box. The two years represent separate observation periods. Check each year's positions when mapping stations to edges. For example, station 401129 has latitude 37.266722 in PEMS-BAY and 37.265284 in LargeST. Use its 2019 LargeST position for flow calibration. Data quality and lane configuration still require review.

## Detour evidence

OSRM driving routes on © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) used identical endpoints per pair. A waypoint forced the surface route. Distances refer to these paths only.

| Candidate | Direct route | Surface route | Freeway section bypassed |
|---|---|---|---|
| SR-87 N | [5.51 km](https://router.project-osrm.org/route/v1/driving/-121.8587,37.263878;-121.882456,37.309181?overview=false) | [7.43 km via Capitol Expressway and Almaden Expressway](https://router.project-osrm.org/route/v1/driving/-121.8587,37.263878;-121.88283,37.285911;-121.882456,37.309181?overview=false&continue_straight=true) | Exit near 37.27324, rejoin near 37.30443, bypassing Curtner Avenue |
| US-101 N | [3.58 km](https://router.project-osrm.org/route/v1/driving/-121.8421,37.32973;-121.86697,37.35512?overview=false&bearings=315,40;315,40) | [4.57 km via Story Road, South King Road and Alum Rock Avenue](https://router.project-osrm.org/route/v1/driving/-121.8421,37.32973;-121.84557,37.342489;-121.86697,37.35512?overview=false&bearings=315,40;325,45;315,40&continue_straight=true) | Exit near 37.33273, rejoin near 37.35492 |

All four route geometries fit their respective boxes. TT-026 must verify the imported SUMO network, including ramp connectivity, at least five eligible edges and rerouting with each selected edge closed. These route checks establish connectivity only.

## Confirmations

- [x] Yasith confirmed the 11 IDs against the PEMS-BAY speed columns ([comment](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/11#issuecomment-8059422658), 25 December 2026). Checking the speed series itself is part of TT-030.
- [x] Hesara confirmed the 11 IDs against the LargeST flow columns ([comment](https://github.com/gayashan-indrasankha/TrafficTwin-AI/pull/11#issuecomment-8059427007), 25 December 2026). Verify the northbound edge before mapping counts.
