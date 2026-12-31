# TT-026 · SR-87 northbound (bay-area)

[ADR-006](../../docs/decisions/ADR-006-corridor.md) defines the bounds. The
road data and derived corridor.json database are © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Geometry is observed mapping, not measured traffic. OD demand is synthetic.
Run results are simulated, with no claim of calibration.

## Import

With Python 3.11, eclipse-sumo 1.29.0 and a fresh external TT_DATA_DIR, use
the archived roads.osm.xml if available. To obtain a new extract instead:

```sh
mkdir -p "$TT_DATA_DIR/sr87"
curl -fsSL -G --data-urlencode 'data=[out:xml][timeout:60];way["highway"](37.263,-121.888,37.311,-121.853)->.r;(.r;rel(bw.r)["type"="restriction"];);(._;>;);out body;' https://overpass-api.de/api/interpreter -o "$TT_DATA_DIR/sr87/roads.osm.xml"
python -m simulation.osm.build
python -m simulation.osm.check
TT_SR87_TEST_DATA="$TT_DATA_DIR" python -m pytest -q tests/test_osm_corridor.py
```

The [OSM dataset manifest](../../data/manifests/sr87-osm.json) records both file checksums.

Source timestamp 2026-12-30T18:40:35Z. Original XML SHA-256
`96fed0f06086a7afabb979ff3009976dcdbd2e487be90ea119ce3e3f3cabf060`.
OSM changes. The API checks the network hash (LF lines, excluding the
netconvert timestamp header). If it differs, use the archived network or
revalidate and version a new import before serving. Never overwrite the
published version with a different network. Docker needs the prepared sr87
folder in its external /data mount.

build.py keeps passenger roads and both directions, omits U-turns, joins
junctions and signals, guesses signals and exports plain geographic XML.
Review build.log. Some lane counts and turn relations were ambiguous. Signal
timing and turning rules are approximations. The first import without
junction and signal joining caused 14 teleports in an early bypass trial.
Only the final joined network is supported.

The API exposes the 173 directed edges used by the selected routes. It
retains SUMO IDs and longitude/latitude LineStrings. Dijkstra minimises
free-flow edge time over connected passenger lanes from 1320823687 to
28433570, ignoring internal junction time. Each closure removes one mainline
edge from the search and disallows all traffic on its lanes for the entire
run. Trips follow the fixed route. A bypass flow ID marks detour arrivals.

## API and evidence

GET /api/v1/networks or /api/v1/networks/sr87-n. POST the following to
/api/v1/simulations. Poll /api/v1/jobs/{job_id} and use the result_ref at
/api/v1/simulations/{result_ref}.

```json
{"schema_version":"1.0","label":"synthetic","network_id":"sr87-n","network_version":"sr87-n-v1","closed_edges":["28379297"],"route_policy":"fastest","seed":42,"demand_vph":300,"sim_end_s":3600}
```

Use [] for normal traffic. Only one listed closure is allowed. Supported
demand is 100–1200 veh/h over the first 900 s, rounded to a whole vehicle
count. Horizon 1800 or 3600 s. Invalid closures and disconnected selections
return 422 before enqueueing. Missing or mismatched network returns 503.
Check unfinished, run_status and teleports before interpreting trip means.

Simulated smoke results at 300 veh/h, seed 42, 3600 s. All eight runs had
75/75 arrivals and zero teleports. Seven edge closures produced four
distinct bypass routes. Adjacent edges can share the same exit and re-entry.

| Closed edge | Detour arrivals | Mean journey (s) |
|---|---:|---:|
| Open | 0 | 198.01 |
| 849818316 | 75 | 288.51 |
| 24167676 | 75 | 288.51 |
| 24167679 | 75 | 288.51 |
| 28379297 | 75 | 1271.27 |
| 30959011 | 75 | 247.71 |
| 28433667 | 75 | 247.71 |
| 28433666#1 | 75 | 1162.33 |

At 600 veh/h and 1800 s the 28379297 and 28433666#1 cases were partial
(41/150 and 42/150 arrived). These are capacity-sensitive detours.
Do not extrapolate the smoke completion rate to heavier demand.
