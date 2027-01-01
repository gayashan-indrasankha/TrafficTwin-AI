"""Replay the TT-028 synthetic smoke cases with real SUMO."""

from backend.app.settings import Settings
from simulation.calibration.hour import simulate_hour


def check(data, out):
    counts = []
    for multiplier, split in [(1, 0), (1.5, 0), (1, 0.1)]:
        h = simulate_hour(data=data, output_root=out, base_vph=600, multiplier=multiplier, route_split=split, seed=17)
        counts.append(h["counts"])
        print(multiplier, split, h["result"]["run_id"], h["result"]["run_status"], h["counts"], flush=True)
    if not all(counts[1][k] > v for k, v in counts[0].items()) or counts[2]["404452"] >= counts[0]["404452"]:
        raise ValueError("Inspect detector response")
    return counts


if __name__ == "__main__":
    data = Settings().data_dir
    if data is None:
        raise SystemExit("Set TT_DATA_DIR")
    check(data, data / "calibration-check")
