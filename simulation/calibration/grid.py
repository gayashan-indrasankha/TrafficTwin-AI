"""TT-028 simulated pre-fit check. No observed traffic or hold-out scoring."""

import json
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from backend.app.settings import Settings
from simulation import runner
from simulation.calibration.hour import simulate_hour

GRID = tuple(product((0.5, 0.75, 1, 1.25, 1.5), (0, 0.025, 0.05), (17, 18, 19)))


def inspect_run(data, case):
    multiplier, share, seed = case
    row = {"label": "simulated", "multiplier": multiplier, "bypass": share, "seed": seed}
    with TemporaryDirectory() as tmp:
        try:
            h = simulate_hour(
                data=data, output_root=Path(tmp), base_vph=3000, multiplier=multiplier, route_split=share, seed=seed
            )
            r = h["result"]
            q = ET.parse(Path(tmp) / r["run_id"] / "queues.xml")
            final = next(t for t in q.iter("data") if float(t.attrib["timestep"]) == 3599)
            row.update(
                {
                    k: r[k]
                    for k in (
                        "requested",
                        "loaded",
                        "departed",
                        "unfinished",
                        "teleport_count",
                        "trips_via_detour",
                        "sumo_version",
                    )
                }
            )
            row.update(
                waiting=r["loaded"] - r["departed"],
                counts=h["counts"],
                queues_m={lane.attrib["id"]: float(lane.attrib["queueing_length"]) for lane in final.iter("lane")},
            )
        except (runner.RunFailed, ValueError, ET.ParseError, OSError, KeyError, StopIteration) as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
            for path in Path(tmp).glob("*/result.json"):
                row["failure"] = json.loads(path.read_bytes())
    return row


def check_grid(data, output):
    failed = 0
    with output.open("x", encoding="utf-8") as log, ThreadPoolExecutor(max_workers=3) as pool:
        for row in pool.map(lambda case: inspect_run(data, case), GRID):
            print(json.dumps(row, allow_nan=False), file=log, flush=True)
            failed += int("error" in row)
    if failed:
        raise ValueError(f"{failed} failures. Inspect {output} before fitting.")


if __name__ == "__main__":
    root = Settings().data_dir
    if root is None:
        raise SystemExit("Set TT_DATA_DIR")
    check_grid(root, root / "tt028-grid.jsonl")
