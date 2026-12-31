"""Choose the counting settings on the validation section (TT-052). The test section is never opened here.

    .venv\\Scripts\\python -m cv.tune detect cv/configs/pettah-a.json    (slow, needs the GPU)
    .venv\\Scripts\\python -m cv.tune search cv/configs/pettah-a.json

`detect` saves every box once, outside the repository. `search` replays the saved boxes through the same tracker
and counter as cv.pipeline for each combination. The rules are in docs/research/RQ3_EVALUATION.md.
"""

import argparse
import copy
import json
import os
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
import supervision as sv

from cv import pipeline
from cv.evaluate import LIMITS, OUTPUT, TRUTH, cells, score, usual_routes, write_artifact
from cv.ground_truth import Crossing, ManualCount, interval_counts, match, read_count
from cv.steady import CameraMotionError, Steadier

SECTION = "validation"
SIZES = ("nano", "small")
CONFIDENCE = (0.2, 0.3, 0.4, 0.5, 0.6)
HIGH = (0.3, 0.4, 0.5, 0.6)
ACTIVATION = (0.3, 0.4, 0.5, 0.6, 0.7)
MARGIN_PX = (2, 4, 8, 12)
CONFIRM_FRAMES = (1, 3, 5)
SETTINGS = ("detector", "confidence", "track_high_confidence", "track_activation", "margin_px", "confirm_frames")


def grid(sizes: tuple[str, ...] = SIZES) -> list[tuple]:
    """Every combination, in the order of the table in RQ3_EVALUATION.md."""
    return [
        (size, low, high, start, margin, confirm)
        for size, low, high, start, margin, confirm in product(
            sizes, CONFIDENCE, HIGH, ACTIVATION, MARGIN_PX, CONFIRM_FRAMES
        )
        if low <= high <= start
    ]


def with_settings(config: dict, values: tuple) -> dict:
    config = copy.deepcopy(config)
    config["detector"] = values[0]
    config["thresholds"].update(zip(SETTINGS[1:4], values[1:4], strict=True))
    config["tracker_settings"].update(zip(SETTINGS[4:], values[4:], strict=True))
    return config


def settings_of(config: dict) -> tuple:
    return (config["detector"], *(({**config["thresholds"], **config["tracker_settings"]})[k] for k in SETTINGS[1:]))


def save_boxes(config: dict, clip: Path, path: Path, detect) -> Path:
    """Run the detector once over the validation section and keep all boxes above the lowest confidence."""
    if Path(path).resolve().is_relative_to(pipeline.ROOT):
        raise ValueError("Keep the saved boxes outside the repository")
    section = pipeline.choose_section(config, SECTION)
    _, reference = next(pipeline.read_frames(clip, config["reference_s"], config["reference_s"] + 1))
    steadier = Steadier(reference)
    times, matrices, frame_of, boxes, scores, kinds = [], [], [], [], [], []
    unmatched = 0
    for number, (time_s, frame) in enumerate(pipeline.read_frames(clip, section.start_s, section.end_s)):
        found = detect(frame, min(CONFIDENCE))
        try:
            matrices.append(steadier.to_reference(frame))
        except CameraMotionError:
            unmatched += 1  # the same rule as cv.pipeline: keep the last known position
            if not matrices:
                raise
            matrices.append(matrices[-1])
        times.append(time_s)
        frame_of += [number] * len(found)
        if len(found):
            boxes.append(found.xyxy)
            scores.append(found.confidence)
            kinds.append(found.class_id)
    if unmatched > pipeline.MAX_UNMATCHED_SHARE * len(times):
        raise CameraMotionError(f"The camera position is unknown in {unmatched} of {len(times)} frames")
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        clip_sha256=config["sha256"],
        fps=pipeline.clip_fps(clip),
        times=np.array(times),
        matrices=np.array(matrices),
        frame_of=np.array(frame_of, int),
        xyxy=np.concatenate(boxes) if boxes else np.empty((0, 4)),
        confidence=np.concatenate(scores) if scores else np.empty(0, np.float32),
        class_id=np.concatenate(kinds) if kinds else np.empty(0, int),
    )
    return path


def replay(config: dict, path: Path, counting: list[tuple]) -> list[ManualCount]:
    """Track the saved boxes once and count them with each (margin_px, confirm_frames)."""
    with np.load(path, allow_pickle=False) as file:
        saved = {name: file[name] for name in file.files}
    if str(saved["clip_sha256"]) != config["sha256"]:
        raise ValueError("The saved boxes are from another clip")
    limits, classes = config["thresholds"], pipeline.class_ids(config)
    if limits["confidence"] < min(CONFIDENCE):
        raise ValueError("Boxes below this confidence were not saved")
    tracker = pipeline.make_tracker(config, float(saved["fps"]))
    counters = []
    for values in counting:
        counters.append(pipeline.make_counter(with_settings(config, (*settings_of(config)[:4], *values))))
    # The detector keeps scores above its threshold, so the saved boxes are filtered the same way.
    used = saved["confidence"] > limits["confidence"]
    frame_of, xyxy, scores, kinds = (saved[k][used] for k in ("frame_of", "xyxy", "confidence", "class_id"))
    edges = np.searchsorted(frame_of, np.arange(len(saved["times"]) + 1))
    for i, (time_s, matrix) in enumerate(zip(saved["times"], saved["matrices"], strict=True)):
        now = slice(edges[i], edges[i + 1])
        found = sv.Detections(xyxy=xyxy[now], confidence=scores[now], class_id=kinds[now])
        tracked = pipeline.follow(tracker, found, limits["nms_iou"], classes)
        for counter in counters:
            pipeline.count_frame(counter, float(time_s), tracked, matrix, classes)
    start_s, end_s = config["sections"][SECTION]
    routes = tuple((z["id"], d) for z in config["lines"] for d in (z["to_left"], z["to_right"]))
    results = []
    for counter in counters:
        crossings = [
            Crossing(c.time_s, c.line_id, c.direction, counter.vehicle_class(c.track_id)) for c in counter.crossings
        ]
        crossings.sort(key=lambda c: c.time_s)
        name = f"rf-detr-{config['detector']}"
        results.append(
            ManualCount(
                config["clip_id"], SECTION, name, start_s, end_s, config["interval_s"], routes, tuple(crossings)
            )
        )
    return results


def interval_scores(truth: ManualCount, found: ManualCount, by_type: bool = False) -> dict:
    """Per interval: the absolute count error over all cells, and the numbers needed for F1.

    With `by_type` a vehicle with the wrong type is an error too (TT-053)."""
    real, seen = (interval_counts(c) if by_type else cells(c) for c in (truth, found))
    starts = list(range(truth.start_s, truth.end_s, truth.interval_s))

    def place(crossing):
        return int((crossing.time_s - truth.start_s) // truth.interval_s)

    error, both, manual, detector = ([0] * len(starts) for _ in range(4))
    for key in real:
        error[starts.index(key[0])] += abs(real[key] - seen[key])
    for pair in match(truth, found)[0]:
        both[place(pair[0])] += 1
    for crossing in truth.crossings:
        manual[place(crossing)] += 1
    for crossing in found.crossings:
        detector[place(crossing)] += 1
    return {"error": error, "both": both, "manual": manual, "detector": detector}


def _replay_group(job):
    config, path, counting, truth, by_type = job
    return [interval_scores(truth, found, by_type) for found in replay(config, path, counting)]


def try_all(
    config: dict, box_files: dict[str, Path], truth: ManualCount, workers: int = 6, by_type: bool = False
) -> list[dict]:
    """Score every combination for the sizes in `box_files`. The tracker runs once for each set of thresholds."""
    groups, combinations = {}, grid(tuple(box_files))
    for values in combinations:
        groups.setdefault(values[:4], []).append(values[4:])
    jobs = [
        (with_settings(config, (*first, *counting[0])), box_files[first[0]], counting, truth, by_type)
        for first, counting in groups.items()
    ]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        scored = {
            (*first, *values): result
            for (first, counting), results in zip(groups.items(), pool.map(_replay_group, jobs), strict=True)
            for values, result in zip(counting, results, strict=True)
        }
    return [{"settings": values, **scored[values]} for values in combinations]


def rank(trial: dict, default: tuple, keep: list[int], order: int) -> tuple:
    """Smaller is better: count error, then F1, then the number of changed settings, then the table order."""
    error, both, manual, detector = (sum(trial[k][i] for i in keep) for k in ("error", "both", "manual", "detector"))
    f1 = 2 * both / (manual + detector) if manual + detector else 0.0
    return error, -f1, sum(a != b for a, b in zip(trial["settings"], default, strict=True)), order


def choose(trials: list[dict], default: tuple, keep: list[int] | None = None) -> dict:
    keep = list(range(len(trials[0]["error"]))) if keep is None else keep
    return min(enumerate(trials), key=lambda item: rank(item[1], default, keep, item[0]))[1]


def leave_one_out(trials: list[dict], default: tuple) -> list[dict]:
    """Choose without one interval, then look at the error in that interval."""
    everything = range(len(trials[0]["error"]))
    usual = next(t for t in trials if t["settings"] == default)
    rows = []
    for left_out in everything:
        best = choose(trials, default, [i for i in everything if i != left_out])
        rows.append(
            {
                "interval": left_out,
                "settings": best["settings"],
                "error_chosen": best["error"][left_out],
                "error_default": usual["error"][left_out],
            }
        )
    return rows


def save_trials(trials: list[dict], path: Path) -> None:
    """One line per combination: the settings, then per interval the wrong vehicles, the pairs and both totals."""
    columns = ("settings", "error", "both", "manual", "detector")
    lines = ",\n".join(json.dumps([trial[name] for name in columns]) for trial in trials)
    head = f'"label": "ml_estimate",\n"settings": {json.dumps(SETTINGS)},\n"columns": {json.dumps(columns)}'
    path.write_text(f'{{\n{head},\n"trials": [\n{lines}\n]\n}}\n', encoding="utf-8")


def load_trials(path: Path) -> list[dict]:
    saved = json.loads(Path(path).read_text(encoding="utf-8"))
    trials = [dict(zip(saved["columns"], row, strict=True)) for row in saved["trials"]]
    return [trial | {"settings": tuple(trial["settings"])} for trial in trials]


def search(config: dict, box_files: dict[str, Path], output: Path, tuned_path: Path) -> dict:
    truth = read_count(TRUTH / f"{SECTION}_gayashan.csv")
    trials = try_all(config, box_files, truth)
    default = settings_of(config)
    best = choose(trials, default)
    output.mkdir(parents=True, exist_ok=True)
    save_trials(trials, output / "trials_validation.json")
    tuned = with_settings(config, best["settings"])
    tuned_path.write_text(json.dumps(tuned, indent=2) + "\n", encoding="utf-8")
    versions = {
        "rf-detr-nano-default": default,
        f"rf-detr-{best['settings'][0]}-default": (best["settings"][0], *default[1:]),
    }
    versions[f"rf-detr-{best['settings'][0]}-tuned"] = best["settings"]
    results = {}
    for name, values in versions.items():
        found = replay(with_settings(config, values), box_files[values[0]], [values[4:]])[0]
        results[name] = score(truth, found, usual_routes(config))
    summary = {
        "label": "ml_estimate",
        "combinations": len(trials),
        "chosen": dict(zip(SETTINGS, best["settings"], strict=True)),
        "leave_one_out": [
            row | {"settings": dict(zip(SETTINGS, row["settings"], strict=True))}
            for row in leave_one_out(trials, default)
        ],
        "results": results,
    }
    (output / "selection.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    limits = [
        *LIMITS,
        "These scores are too good to expect elsewhere: the settings were chosen on this same section.",
        "The validation section has 5 intervals and one counter, who had seen detector results for it before.",
    ]
    write_artifact(output / "evaluation_validation.json", "pettah-a validation 90-165 s", results, limits)
    return summary


def main():
    parser = argparse.ArgumentParser(description="Choose the counting settings on the validation section")
    parser.add_argument("command", choices=["detect", "search"])
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    config = pipeline.load_config(args.config)
    folder = Path(os.environ["TT_DATA_DIR"]) / "team-cctv"
    box_files = {size: folder / "boxes" / f"{config['clip_id']}-{SECTION}-{size}.npz" for size in SIZES}
    if args.command == "detect":
        clip = folder / "prepared" / config["file"]
        if pipeline.sha256(clip) != config["sha256"]:
            raise pipeline.ClipError("The clip is not the one in the config")
        for size, path in box_files.items():
            print(save_boxes(config, clip, path, pipeline.RfDetr(size)))
        return
    tuned_path = args.config.with_name(f"{config['clip_id']}-tuned.json")
    print(json.dumps(search(config, box_files, OUTPUT, tuned_path), indent=2))


if __name__ == "__main__":
    main()
