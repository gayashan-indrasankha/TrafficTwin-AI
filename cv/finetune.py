"""Train RF-DETR on our own labelled frames, choose one model and test it once (TT-053).

    .venv\\Scripts\\python -m cv.finetune train A     (then B, C, D, E and the repeats, for example C-seed2)
    .venv\\Scripts\\python -m cv.finetune count A     (counts the validation section with the trained model)
    .venv\\Scripts\\python -m cv.finetune choose
    .venv\\Scripts\\python -m cv.finetune freeze
    .venv\\Scripts\\python -m cv.finetune test

The rules are in docs/research/RQ3_FINETUNING.md. Frames, weights and videos stay in TT_DATA_DIR.
"""

import argparse
import csv
import json
import os
import re
import shutil
import sys
import time
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

import cv2
import numpy as np

from cv import pipeline, tune
from cv.annotate import LABELS, coco
from cv.counting import OWN_CLASSES
from cv.evaluate import FROZEN_CODE, TRUTH, score, text_checksum, usual_routes, write_artifact
from cv.ground_truth import read_count

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "cv/configs/pettah-a.json"
FINAL_CONFIG = ROOT / "cv/configs/pettah-a-finetuned.json"
OUTPUT = ROOT / "artifacts/cctv_counting/finetuned"
PRETRAINED_TEST = ROOT / "artifacts/cctv_counting/test_run.json"
FROZEN = (
    *FROZEN_CODE,
    "cv/finetune.py",
    "cv/tune.py",
    "docs/research/RQ3_COUNTING.md",
    "data/ground_truth/team-cctv/test_final.csv",
    "data/ground_truth/team-cctv/boxes_train.json",
    "data/ground_truth/team-cctv/boxes_validation.json",
)


@dataclass(frozen=True)
class Recipe:
    """One training run. Every run makes about the same number of steps."""

    size: str = "nano"
    epochs: int = 30
    lr: float = 1e-4
    lr_encoder: float = 1.5e-4
    batch_size: int = 4
    changed_copies: bool = False
    frame_step: int = 1  # 2 = every second labelled frame
    seed: int = 1


NANO_RUNS = {
    "A": Recipe(),
    "B": Recipe(lr=5e-5, lr_encoder=7.5e-5),
    "C": Recipe(changed_copies=True, epochs=15),
    "D": Recipe(frame_step=2, epochs=60),
}
PLANNED = (*NANO_RUNS, "E")


def read_json(path: Path, missing=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else missing


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def best_run(results: dict[str, dict], names) -> str:
    """The lowest error by type, then the highest F1, then the order of the table."""
    missing = [name for name in names if name not in results]
    if missing:
        raise ValueError(f"No validation result yet for: {', '.join(missing)}")
    names = list(names)
    return min(names, key=lambda n: (results[n]["error_by_type"], -results[n]["score"]["f1"], names.index(n)))


def recipe_of(run: str, results: dict[str, dict]) -> Recipe:
    """The settings of a run. E and the repeats depend on earlier validation results."""
    if run in NANO_RUNS:
        return NANO_RUNS[run]
    if run == "E":
        return replace(NANO_RUNS[best_run(results, NANO_RUNS)], size="small")
    repeat = re.fullmatch(r"([A-E])-seed([23])", run)
    if not repeat:
        raise ValueError(f"Unknown run {run}")
    winner = best_run(results, PLANNED)
    if repeat[1] != winner:
        raise ValueError(f"Only the best run is repeated, and that is {winner}")
    return replace(recipe_of(winner, results), seed=int(repeat[2]))


def changed_copy(image: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """The same frame with other light, contrast, blur and noise. The boxes stay where they are."""
    values = 255 * (image.astype(np.float32) / 255) ** rng.uniform(0.6, 1.6)
    values = (values - values.mean()) * rng.uniform(0.7, 1.3) + values.mean()
    if rng.random() < 0.5:
        values = cv2.GaussianBlur(values, (0, 0), rng.uniform(0.5, 1.5))
    values += rng.normal(0, rng.uniform(0, 8), image.shape)
    return np.clip(values, 0, 255).astype(np.uint8)


def write_dataset(recipe: Recipe, labels: Path, frames_folder: Path, folder: Path) -> dict[str, int]:
    """The folders RF-DETR reads: train/ and valid/, each with its images and one COCO file."""
    shutil.rmtree(folder, ignore_errors=True)
    rng = np.random.default_rng(recipe.seed)
    sizes = {}
    for section, name in (("train", "train"), ("validation", "valid")):
        frames = read_json(labels / f"boxes_{section}.json")["frames"]
        if section == "train":
            frames = frames[:: recipe.frame_step]
        target = folder / name
        target.mkdir(parents=True)
        for frame in frames:
            shutil.copy(frames_folder / section / "images" / frame["file"], target)
        if section == "train" and recipe.changed_copies:
            copies = []
            for frame in frames:
                file = f"changed-{Path(frame['file']).stem}.png"
                image = cv2.imread(str(target / frame["file"]))
                if image is None or not cv2.imwrite(str(target / file), changed_copy(image, rng)):
                    raise OSError(f"Cannot make a changed copy of {frame['file']}")
                copies.append(frame | {"file": file})
            frames = frames + copies
        (target / "_annotations.coco.json").write_text(json.dumps(coco(frames)), encoding="utf-8")
        sizes[section] = len(frames)
    return sizes


def fit(recipe: Recipe, dataset: Path, output: Path) -> Path:
    """Train with RF-DETR. Returns the weights of the best moment on the validation frames."""
    import rfdetr

    model = getattr(rfdetr, pipeline.DETECTORS[recipe.size])()
    model.train(
        dataset_dir=str(dataset),
        output_dir=str(output),
        epochs=recipe.epochs,
        batch_size=recipe.batch_size,
        lr=recipe.lr,
        lr_encoder=recipe.lr_encoder,
        seed=recipe.seed,
        class_names=list(OWN_CLASSES),
        num_workers=0,  # extra loader processes ran out of memory on this laptop
        tensorboard=False,
    )
    return output / "checkpoint_best_total.pth"


def progress(metrics: Path) -> list[float]:
    """mAP 50-95 on the labelled validation frames after each pass."""
    with metrics.open(encoding="utf-8", newline="") as file:
        return [round(float(row["val/mAP_50_95"]), 4) for row in csv.DictReader(file) if row.get("val/mAP_50_95")]


def train(run: str, data_dir: Path, output: Path = OUTPUT, labels: Path = LABELS, fit=fit) -> dict:
    """Train one planned run and log it, also when it fails."""
    recipe = recipe_of(run, read_json(output / "validation.json", {}))
    log = read_json(output / "runs.json", [])
    if any(entry["run"] == run and entry["status"] == "finished" for entry in log):
        raise PermissionError(f"Run {run} is already finished")
    entry = {
        "run": run,
        "label": "ml_estimate",
        "status": "started",
        "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "settings": asdict(recipe),
        "labels": {s: text_checksum(labels / f"boxes_{s}.json") for s in ("train", "validation")},
    }
    log.append(entry)
    write_json(output / "runs.json", log)
    began = time.perf_counter()
    work = data_dir / "team-cctv/training" / run
    try:
        entry["frames"] = write_dataset(recipe, labels, data_dir / "team-cctv/labels", work / "dataset")
        best = fit(recipe, work / "dataset", work / "output")
        weights = data_dir / "models/rfdetr/finetuned" / f"{run}.pth"
        weights.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(best, weights)
        steps = progress(work / "output/metrics.csv")
        entry |= {
            "status": "finished",
            "validation_map_50_95": steps,
            "best_validation_map_50_95": max(steps),
            "weights": {"file": weights.relative_to(data_dir).as_posix(), "sha256": pipeline.sha256(weights)},
        }
    except BaseException as error:  # Ctrl+C too: every started run stays in the log with its reason
        entry |= {"status": "failed", "error": f"{type(error).__name__}: {error}"[:500]}
        raise
    finally:
        entry["seconds"] = round(time.perf_counter() - began)
        write_json(output / "runs.json", log)
    return entry


def model_config(run: str, output: Path = OUTPUT) -> dict:
    """The default counting config with the model of a finished run."""
    done = [e for e in read_json(output / "runs.json", []) if e["run"] == run and e["status"] == "finished"]
    if not done:
        raise ValueError(f"Run {run} is not finished")
    config = pipeline.load_config(CONFIG)
    size = done[-1]["settings"]["size"]
    return config | {"detector": size, "model": {"model_id": f"rf-detr-{size}-pettah-{run}", **done[-1]["weights"]}}


def count(run: str, data_dir: Path, output: Path = OUTPUT, make_detector=pipeline.load_detector) -> dict:
    """Try every counting setting with one trained model on the validation section. Keep the best by type."""
    config = model_config(run, output)
    clip = data_dir / "team-cctv/prepared" / config["file"]
    if pipeline.sha256(clip) != config["sha256"]:
        raise pipeline.ClipError("The clip is not the one in the config")
    boxes = data_dir / "team-cctv/boxes" / f"{config['clip_id']}-{tune.SECTION}-finetuned-{run}.npz"
    tune.save_boxes(config, clip, boxes, make_detector(config, data_dir))
    truth = read_count(TRUTH / f"{tune.SECTION}_gayashan.csv")
    trials = tune.try_all(config, {config["detector"]: boxes}, truth, by_type=True)
    best = tune.choose(trials, tune.settings_of(config))
    output.mkdir(parents=True, exist_ok=True)
    tune.save_trials(trials, output / f"trials_{run}.json")
    found = tune.replay(tune.with_settings(config, best["settings"]), boxes, [best["settings"][4:]])[0]
    results = read_json(output / "validation.json", {})
    results[run] = {
        "label": "ml_estimate",
        "chosen": dict(zip(tune.SETTINGS, best["settings"], strict=True)),
        "error_by_type": sum(best["error"]),
        "score": score(truth, found, usual_routes(config)),
    }
    write_json(output / "validation.json", results)
    return results[run]


def choose(output: Path = OUTPUT, final_config: Path = FINAL_CONFIG) -> dict:
    """The best of the planned runs becomes the final model. Repeats with other seeds are never chosen."""
    if (output / "test_run.json").exists():
        raise PermissionError("The test section was already used")
    results = read_json(output / "validation.json", {})
    winner = best_run(results, PLANNED)
    config = tune.with_settings(model_config(winner, output), tuple(results[winner]["chosen"].values()))
    write_json(final_config, config)
    entry = next(e for e in reversed(read_json(output / "runs.json")) if e["run"] == winner)
    manifest = {
        "schema_version": "1.0",
        "label": "ml_estimate",
        "model_id": config["model"]["model_id"],
        "file_relative_to_TT_DATA_DIR": config["model"]["file"],
        "checksum": f"sha256:{config['model']['sha256']}",
        "base_model": f"RF-DETR {config['detector']} pretrained on COCO (Apache-2.0)",
        "source_dataset_id": "team-cctv-v1",
        "source_labels": entry["labels"],
        "source_licence": "Team recording. Frames and weights are not published",
        "split": "train: pettah-a 0-75 s and pettah-b; validation: pettah-a 90-165 s; test: pettah-a 180-300 s",
        "types": list(OWN_CLASSES),
        "training": entry["settings"],
        "selection": "lowest validation count error by type, then F1 (docs/research/RQ3_FINETUNING.md)",
    }
    write_json(output / "model_manifest.json", manifest)
    return manifest


def freeze(output: Path = OUTPUT, final_config: Path = FINAL_CONFIG) -> dict:
    if (output / "test_run.json").exists():
        raise PermissionError("The test section was already used")
    files = [*FROZEN, final_config.resolve().relative_to(ROOT).as_posix()]
    record = {"config": files[-1], "files": {name: text_checksum(ROOT / name) for name in files}}
    write_json(output / "freeze.json", record)
    return record


def run_test(data_dir: Path, output: Path = OUTPUT, make_detector=pipeline.load_detector) -> dict:
    """Run the frozen model once on the test section. A second call is refused, also after a crash."""
    record = read_json(output / "freeze.json")
    if record is None:
        raise PermissionError("Freeze the final model first")
    changed = [name for name, expected in record["files"].items() if text_checksum(ROOT / name) != expected]
    if changed:
        raise PermissionError(f"Changed after the freeze: {', '.join(changed)}")
    config = pipeline.load_config(ROOT / record["config"])
    clip = data_dir / "team-cctv/prepared" / config["file"]
    if pipeline.sha256(clip) != config["sha256"]:
        raise pipeline.ClipError("The clip is not the one in the config")
    detector = make_detector(config, data_dir)  # checks the weights before the test is used up
    truth = read_count(TRUTH / "test_final.csv")
    marker = output / "test_run.json"
    with marker.open("x", encoding="utf-8") as file:  # fails when the test was started before
        json.dump({"status": "started", "model_id": config["model"]["model_id"]}, file, indent=2)
    section = pipeline.choose_section(config, "test", final_test=True)
    analyses = data_dir / "team-cctv/analyses"
    analysis = pipeline.analyse(config, clip, section, analyses, detector)
    found = read_count(analyses / f"{analysis['analysis_id']}-crossings.csv")
    result = score(truth, found, usual_routes(config))
    result |= {"analysis_id": analysis["analysis_id"], "processing_fps": analysis["processing_fps"]}
    results = {config["model"]["model_id"]: result}
    write_json(marker, {"status": "finished", "results": results})
    return results


def error_by_type(result: dict) -> float:
    """Wrong vehicles per 15 s and direction when a wrong type is an error too."""
    return sum(part["mae"] for part in result["types"].values())


LIMITS = [
    "Manual totals (manual_total) are observed. All other values compare detector estimates with them.",
    "The baselines are the saved results of the single TT-052 test. They were not run again.",
    "The pretrained baselines have no three_wheeler type. The fine-tuned model has.",
    "Most training frames show the same road, camera view and morning as the test section, but other seconds.",
    "One handheld clip of one road in morning daylight. No night, rain or other places.",
    "The test section has 8 intervals, 1 truck and no 'other' vehicle.",
    "MAE without a group uses the usual direction of each line; 'all cells' adds the opposite directions.",
]


def main():
    parser = argparse.ArgumentParser(description="Fine-tune RF-DETR on the team's labelled frames")
    parser.add_argument("command", choices=["train", "count", "choose", "freeze", "test"])
    parser.add_argument("run", nargs="?", help="A to E, or a repeat such as C-seed2")
    args = parser.parse_args()
    if (args.command in ("train", "count")) != bool(args.run):
        parser.error("Name a run for train and count, and only for these")
    for stream in (sys.stdout, sys.stderr):  # RF-DETR prints tables that the Windows console code page cannot show
        stream.reconfigure(encoding="utf-8")
    data_dir = Path(os.environ.get("TT_DATA_DIR", ""))
    if args.command == "train":
        print(json.dumps(train(args.run, data_dir), indent=2))
    elif args.command == "count":
        result = count(args.run, data_dir)
        print(
            f"{args.run}: {result['error_by_type']} wrong by type, F1 {result['score']['f1']:.3f}, {result['chosen']}"
        )
    elif args.command == "choose":
        print(json.dumps(choose(), indent=2))
    elif args.command == "freeze":
        print(json.dumps(freeze(), indent=2))
    else:
        results = run_test(data_dir)
        results = read_json(PRETRAINED_TEST)["results"] | results
        path = OUTPUT / "evaluation_test.json"
        more = {"protocol": "docs/research/RQ3_FINETUNING.md"}
        print(write_artifact(path, "pettah-a test 180-300 s", results, LIMITS, **more))
        for name, result in results.items():
            print(f"{name}: MAE {result['mae']:.2f}, by type {error_by_type(result):.2f}, {result['detector']} counted")


if __name__ == "__main__":
    main()
