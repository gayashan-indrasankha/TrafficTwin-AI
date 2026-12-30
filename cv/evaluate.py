"""Score detector counts against the manual counts, and run the test section once (TT-052).

    .venv\\Scripts\\python -m cv.evaluate freeze cv/configs/pettah-a.json cv/configs/pettah-a-tuned.json
    .venv\\Scripts\\python -m cv.evaluate test

The rules are in docs/research/RQ3_EVALUATION.md.
"""

import argparse
import hashlib
import json
import os
import platform
from collections import Counter
from importlib.metadata import version
from pathlib import Path

from cv import pipeline
from cv.ground_truth import CLASSES, ManualCount, interval_counts, match, read_count
from ml.common.evaluation import regression_metrics, write_evaluation_artifact

ROOT = Path(__file__).resolve().parents[1]
TRUTH = ROOT / "data/ground_truth/team-cctv"
OUTPUT = ROOT / "artifacts/cctv_counting"
FROZEN_CODE = (
    "ml/common/evaluation.py",
    "cv/pipeline.py",
    "cv/counting.py",
    "cv/steady.py",
    "cv/ground_truth.py",
    "cv/evaluate.py",
)


def usual_routes(config: dict) -> set[tuple[str, str]]:
    return {(line["id"], line["usual"]) for line in config["lines"]}


def cells(count: ManualCount) -> Counter:
    """Vehicles per (interval start, line, direction), all types together."""
    totals = Counter()
    for (start, line, direction, _), number in interval_counts(count).items():
        totals[start, line, direction] += number
    return totals


def score(truth: ManualCount, found: ManualCount, usual: set[tuple[str, str]]) -> dict:
    """Every score of RQ3_EVALUATION.md section 3. `found` is the detector's count of the same section."""
    if (truth.clip_id, truth.section) != (found.clip_id, found.section):
        raise ValueError("The two counts are for different clips or sections")
    real, seen = cells(truth), cells(found)
    real_type, seen_type = interval_counts(truth), interval_counts(found)

    def mae(a, b, keys):
        return regression_metrics([a[k] for k in keys], [b[k] for k in keys])["MAE"]

    def total(kind, count):
        return sum(c.vehicle_class == kind for c in count.crossings)

    def relative(a, b):
        return abs(b - a) / a if a else None

    pairs, missed, extra = match(truth, found)
    both = len(pairs)
    routes = {}
    for route in sorted(usual):
        keys = [k for k in real if k[1:] == route]
        a, b = sum(real[k] for k in keys), sum(seen[k] for k in keys)
        routes[" ".join(route)] = {
            "manual": a,
            "detector": b,
            "mae": mae(real, seen, keys),
            "relative_error": relative(a, b),
        }
    types = {}
    for kind in CLASSES:
        keys = [k for k in real_type if k[1:3] in usual and k[3] == kind]
        a, b = total(kind, truth), total(kind, found)
        types[kind] = {
            "manual": a,
            "detector": b,
            "mae": mae(real_type, seen_type, keys),
            "relative_error": relative(a, b),
            "missed": sum(c.vehicle_class == kind for c in missed),
            "extra": sum(c.vehicle_class == kind for c in extra),
        }
    a, b = len(truth.crossings), len(found.crossings)
    return {
        "manual": a,
        "detector": b,
        "relative_error": relative(a, b),
        "mae": mae(real, seen, [k for k in real if k[1:] in usual]),
        "mae_all_cells": mae(real, seen, list(real)),
        "opposite_direction": sum((c.line_id, c.direction) not in usual for c in found.crossings),
        "found_both": both,
        "precision": both / b if b else 0.0,
        "recall": both / a if a else 0.0,
        "f1": 2 * both / (a + b) if a + b else 0.0,
        "routes": routes,
        "types": types,
        # Which type the detector gave to the vehicles that both have: {manual type: {detector type: number}}
        "called": {
            kind: dict(sorted(Counter(y.vehicle_class for x, y in pairs if x.vehicle_class == kind).items()))
            for kind in CLASSES
            if any(x.vehicle_class == kind for x, _ in pairs)
        },
    }


def metric_rows(result: dict, processing_fps: float | None) -> list[dict]:
    """EvaluationArtifact metric records. Undefined relative errors are left out, never set to 0."""
    unit, target = "vehicles per 15 s", "vehicle_count"
    rows = [
        {"target": target, "metric": "MAE", "value": result["mae"], "unit": unit},
        {"target": target, "metric": "MAE", "value": result["mae_all_cells"], "unit": unit, "group": "all cells"},
    ]
    groups = [(None, result)]
    groups += [(f"direction:{name}", part) for name, part in result["routes"].items()]
    groups += [(f"type:{name}", part) for name, part in result["types"].items()]
    for group, part in groups:
        where = {"group": group} if group else {}
        if group:
            rows.append({"target": target, "metric": "MAE", "value": part["mae"], "unit": unit} | where)
        for name in ("manual", "detector"):
            row = {"target": target, "metric": f"{name}_total", "value": part[name], "unit": "vehicles"}
            rows.append(row | where)
        if part["relative_error"] is not None:
            row = {"target": target, "metric": "relative_error", "value": part["relative_error"], "unit": "fraction"}
            rows.append(row | where)
    rows += [
        {"target": "same_vehicles", "metric": name, "value": result[name], "unit": "fraction"}
        for name in ("precision", "recall", "f1")
    ]
    if processing_fps is not None:
        rows.append({"target": "speed", "metric": "processing_fps", "value": processing_fps, "unit": "frames/s"})
    return rows


def environment(**more: str) -> dict[str, str]:
    names = ("rfdetr", "trackers", "supervision", "opencv-python", "torch")
    return {
        "python": platform.python_version(),
        **{name: version(name) for name in names},
        "hardware": "NVIDIA GeForce RTX 4050 Laptop GPU, plugged in",
        "workspace": "team-cctv",
        "protocol": "docs/research/RQ3_EVALUATION.md",
        **more,
    }


def run_name(config: dict, default: dict) -> str:
    same = {k: v for k, v in config.items() if k != "detector"} == {k: v for k, v in default.items() if k != "detector"}
    return f"rf-detr-{config['detector']}-{'default' if same else 'tuned'}"


def planned_runs(default: dict, tuned: dict) -> dict[str, dict]:
    """Default Nano, the tuned version and, when the tuned size is not the default one, that size at default."""
    if default["thresholds"].keys() != tuned["thresholds"].keys() or any(
        default[key] != tuned[key] for key in default.keys() - {"detector", "thresholds", "tracker_settings"}
    ):
        raise ValueError("The tuned config may only change the detector size, thresholds and tracker settings")
    if tuned == default:
        raise ValueError("The tuned settings are the default settings, so there is nothing to compare")
    configs = [default, default | {"detector": tuned["detector"]}, tuned]
    return {run_name(config, default): config for config in configs}


def relative_to_root(path: Path) -> str:
    return Path(path).resolve().relative_to(ROOT).as_posix()


def freeze(default_path: Path, tuned_path: Path, output: Path = OUTPUT) -> dict:
    """Record what the test will run, with checksums. Commit the file before the test."""
    if (output / "test_run.json").exists():
        raise PermissionError("The test section was already used")
    runs = planned_runs(pipeline.load_config(default_path), pipeline.load_config(tuned_path))
    files = [*FROZEN_CODE, "docs/research/RQ3_COUNTING.md", relative_to_root(TRUTH / "test_final.csv")]
    files += [relative_to_root(default_path), relative_to_root(tuned_path)]
    # Text is hashed with \n line ends, so Windows and Linux checkouts give the same checksum.
    record = {
        "default": relative_to_root(default_path),
        "tuned": relative_to_root(tuned_path),
        "runs": list(runs),
        "files": {name: text_checksum(ROOT / name) for name in files},
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "freeze.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return record


def text_checksum(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def check_freeze(output: Path = OUTPUT) -> dict:
    record = json.loads((output / "freeze.json").read_text(encoding="utf-8"))
    changed = [name for name, expected in record["files"].items() if text_checksum(ROOT / name) != expected]
    if changed:
        raise PermissionError(f"Changed after the freeze: {', '.join(changed)}")
    return record


def run_test(clip: Path, analyses: Path, make_detector=pipeline.RfDetr, output: Path = OUTPUT) -> dict:
    """Run every frozen version once on the test section. A second call is refused, also after a crash."""
    record = check_freeze(output)
    default = pipeline.load_config(ROOT / record["default"])
    runs = planned_runs(default, pipeline.load_config(ROOT / record["tuned"]))
    if pipeline.sha256(clip) != default["sha256"]:
        raise pipeline.ClipError("The clip is not the one in the config")
    truth = read_count(TRUTH / "test_final.csv")
    marker = output / "test_run.json"
    with marker.open("x", encoding="utf-8") as file:  # fails when the test was started before
        json.dump({"status": "started", "runs": list(runs)}, file, indent=2)
    results = {}
    for name, config in runs.items():
        section = pipeline.choose_section(config, "test", final_test=True)
        analysis = pipeline.analyse(config, clip, section, analyses, make_detector(config["detector"]))
        found = read_count(analyses / f"{analysis['analysis_id']}-crossings.csv")
        results[name] = score(truth, found, usual_routes(config)) | {
            "analysis_id": analysis["analysis_id"],
            "processing_fps": analysis["processing_fps"],
        }
    marker.write_text(json.dumps({"status": "finished", "results": results}, indent=2) + "\n", encoding="utf-8")
    return results


def write_artifact(path: Path, split: str, results: dict[str, dict], limitations: list[str], **more: str) -> Path:
    """The last version in `results` is the model; the others are its baselines."""
    *baselines, model = results
    rows = {name: metric_rows(result, result.get("processing_fps")) for name, result in results.items()}
    artifact = {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "experiment": "RQ3",
        "dataset_id": "team-cctv-v1",
        "split": split,
        "model_id": model,
        "baselines": [{"model_id": name, "metrics": rows[name]} for name in baselines],
        "metrics": rows[model],
        "environment": environment(**more),
        "limitations": limitations,
    }
    return write_evaluation_artifact(path, artifact)


LIMITS = [
    "Manual totals (manual_total) are observed. All other values compare detector estimates with them.",
    "One handheld clip of one road in morning daylight. No night, rain or other places.",
    "The pretrained detector has no three_wheeler type, so it can never count one as such.",
    "Relative error is left out for types with a manual total of 0.",
    "MAE without a group uses the usual direction of each line; 'all cells' adds the opposite directions.",
]


def main():
    parser = argparse.ArgumentParser(description="Freeze the settings and run the test section once")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("freeze")
    command.add_argument("default", type=Path)
    command.add_argument("tuned", type=Path)
    commands.add_parser("test")
    args = parser.parse_args()
    if args.command == "freeze":
        print(json.dumps(freeze(args.default, args.tuned), indent=2))
        return
    folder = Path(os.environ["TT_DATA_DIR"]) / "team-cctv"
    config = pipeline.load_config(ROOT / check_freeze()["default"])
    results = run_test(folder / "prepared" / config["file"], folder / "analyses")
    limits = [*LIMITS, "The test section has 8 intervals, 1 truck and no 'other' vehicle."]
    print(write_artifact(OUTPUT / "evaluation_test.json", "pettah-a test 180-300 s", results, limits))
    for name, result in results.items():
        print(f"{name}: MAE {result['mae']:.2f}, {result['detector']} of {result['manual']}, F1 {result['f1']:.3f}")


if __name__ == "__main__":
    main()
