"""Training runs, their log, the choice and the single test (TT-053). Stand-ins replace the training and the model."""

import json
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2", reason="needs the cv packages")
sv = pytest.importorskip("supervision", reason="needs the cv packages")
pytest.importorskip("trackers", reason="needs the cv packages")

from cv import finetune, pipeline, tune
from cv.counting import CLASSES, OWN_CLASSES
from cv.finetune import Recipe
from cv.ground_truth import Crossing, ManualCount

LEFT, RIGHT = ("left-road", "away"), ("right-road", "towards")
DEFAULT = pipeline.load_config(finetune.CONFIG)
OWN = DEFAULT | {"model": {"model_id": "made-up", "file": "made-up.pth", "sha256": "0" * 64}}


def result(error, f1=0.8):
    return {"error_by_type": error, "score": {"f1": f1}, "chosen": dict(zip(tune.SETTINGS, SETTINGS, strict=True))}


SETTINGS = ("nano", 0.3, 0.3, 0.4, 2, 1)
RESULTS = {"A": result(20), "B": result(12), "C": result(15), "D": result(30)}


def test_every_run_makes_about_the_same_number_of_steps():
    frames = {"A": 124, "B": 124, "C": 248, "D": 62}
    steps = {run: frames[run] / r.batch_size * r.epochs for run, r in finetune.NANO_RUNS.items()}
    assert set(steps.values()) == {930}
    assert len(set(finetune.NANO_RUNS.values())) == 4  # at least three different settings are compared


def test_later_runs_follow_from_the_validation_results():
    assert finetune.recipe_of("E", RESULTS) == Recipe(size="small", lr=5e-5, lr_encoder=7.5e-5)
    everything = RESULTS | {"E": result(5)}
    assert finetune.recipe_of("E-seed2", everything) == Recipe(size="small", lr=5e-5, lr_encoder=7.5e-5, seed=2)
    with pytest.raises(ValueError, match="Only the best run"):
        finetune.recipe_of("A-seed2", everything)
    with pytest.raises(ValueError, match="No validation result yet for: D"):
        finetune.recipe_of("E", {k: v for k, v in RESULTS.items() if k != "D"})
    for name in ("F", "A-seed4", "E-seed1"):
        with pytest.raises(ValueError, match="Unknown run"):
            finetune.recipe_of(name, everything)


def test_the_best_run_has_the_lowest_error_by_type_then_the_highest_f1():
    assert finetune.best_run(RESULTS, "ABCD") == "B"
    assert finetune.best_run(RESULTS | {"C": result(12, 0.9)}, "ABCD") == "C"
    assert finetune.best_run({"A": result(5), "B": result(5)}, "AB") == "A"


@pytest.fixture
def data(tmp_path):
    """Six labelled training frames, two validation frames and their images."""
    labels = tmp_path / "labels"
    labels.mkdir()
    rng = np.random.default_rng(0)
    for section, number in (("train", 6), ("validation", 2)):
        images = tmp_path / "data/team-cctv/labels" / section / "images"
        images.mkdir(parents=True)
        frames = []
        for i in range(number):
            file = f"{section}-{i}.jpg"
            cv2.imwrite(str(images / file), rng.integers(0, 255, (60, 80, 3), np.uint8))
            frames.append({"file": file, "boxes": [{"type": "three_wheeler", "xywh": [i, 5, 40, 30]}]})
        (labels / f"boxes_{section}.json").write_text(json.dumps({"frames": frames}))
    return labels, tmp_path / "data", tmp_path / "out"


def fake_fit(recipe, dataset, output):
    assert (dataset / "train/_annotations.coco.json").exists()
    output.mkdir(parents=True)
    (output / "metrics.csv").write_text("epoch,val/mAP_50_95,loss\n0,0.25,\n0,,3.1\n1,0.5,\n2,0.4,\n")
    (output / "best.pth").write_bytes(b"weights")
    return output / "best.pth"


def coco_of(folder):
    return json.loads((folder / "_annotations.coco.json").read_text())


def test_datasets_use_the_right_frames_and_only_training_frames_are_changed(data, tmp_path):
    labels, root, _ = data
    images, folder = root / "team-cctv/labels", tmp_path / "set"
    assert finetune.write_dataset(Recipe(frame_step=2), labels, images, folder) == {"train": 3, "validation": 2}
    assert [i["file_name"] for i in coco_of(folder / "train")["images"]] == [
        "train-0.jpg",
        "train-2.jpg",
        "train-4.jpg",
    ]

    sizes = finetune.write_dataset(Recipe(changed_copies=True), labels, images, folder)
    assert sizes == {"train": 12, "validation": 2}  # the earlier dataset was replaced, not mixed in
    made = coco_of(folder / "train")
    assert made["annotations"][0]["bbox"] == made["annotations"][6]["bbox"]
    assert made["annotations"][0]["category_id"] == OWN_CLASSES.index("three_wheeler")
    before, after = (cv2.imread(str(folder / "train" / made["images"][i]["file_name"])) for i in (0, 6))
    assert before.shape == after.shape and not np.array_equal(before, after)
    assert not list((folder / "valid").glob("changed-*"))
    finetune.write_dataset(Recipe(changed_copies=True), labels, images, tmp_path / "again")
    name = made["images"][6]["file_name"]
    assert (folder / "train" / name).read_bytes() == (tmp_path / "again/train" / name).read_bytes()  # same seed


def test_a_finished_run_is_logged_with_its_settings_seed_and_result(data):
    labels, root, output = data
    finetune.train("A", root, output, labels, fake_fit)
    (entry,) = json.loads((output / "runs.json").read_text())
    assert entry["status"] == "finished" and entry["settings"]["seed"] == 1 and entry["settings"]["lr"] == 1e-4
    assert entry["validation_map_50_95"] == [0.25, 0.5, 0.4] and entry["best_validation_map_50_95"] == 0.5
    assert entry["frames"] == {"train": 6, "validation": 2} and len(entry["labels"]["train"]) == 64
    weights = root / entry["weights"]["file"]
    assert weights.read_bytes() == b"weights" and pipeline.sha256(weights) == entry["weights"]["sha256"]
    with pytest.raises(PermissionError, match="already finished"):
        finetune.train("A", root, output, labels, fake_fit)
    config = finetune.model_config("A", output)
    assert config["detector"] == "nano" and config["model"]["model_id"] == "rf-detr-nano-pettah-A"


@pytest.mark.parametrize("error", [RuntimeError("CUDA out of memory"), KeyboardInterrupt()])
def test_a_failed_run_stays_in_the_log_and_can_be_tried_again(data, error):
    labels, root, output = data

    def broken(*_):
        raise error

    with pytest.raises(type(error)):
        finetune.train("B", root, output, labels, broken)
    with pytest.raises(ValueError, match="not finished"):
        finetune.model_config("B", output)
    finetune.train("B", root, output, labels, fake_fit)
    first, second = json.loads((output / "runs.json").read_text())
    assert first["status"] == "failed" and type(error).__name__ in first["error"] and "weights" not in first
    assert second["status"] == "finished"


def test_our_own_model_can_count_three_wheelers_and_the_pretrained_one_never_lists_them():
    found = sv.Detections(
        xyxy=np.array([[0, 0, 50, 50], [100, 0, 150, 50]], float),
        confidence=np.array([0.9, 0.8]),
        class_id=np.array([1, 3]),
    )
    ours, pretrained = pipeline.class_ids(OWN), pipeline.class_ids(DEFAULT)
    assert [ours[i] for i in pipeline.keep_vehicles(found, 0.7, ours).class_id] == ["three_wheeler", "bus"]
    assert [pretrained[i] for i in pipeline.keep_vehicles(found, 0.7, pretrained).class_id] == ["car"]  # 1 is a person
    assert pipeline.make_counter(OWN).classes == OWN_CLASSES
    assert pipeline.make_counter(DEFAULT).classes == CLASSES and "three_wheeler" not in CLASSES


def test_missing_or_changed_weights_are_refused(tmp_path):
    with pytest.raises(ValueError, match="missing"):
        pipeline.load_detector(OWN, tmp_path)
    (tmp_path / "made-up.pth").write_bytes(b"other")
    with pytest.raises(ValueError, match="not the model in the config"):
        pipeline.load_detector(OWN, tmp_path)


def manual(*rows):
    routes = tuple((line, d) for line in ("left-road", "right-road") for d in ("away", "towards"))
    crossings = tuple(Crossing(t, *route, kind) for t, route, kind in rows)
    return ManualCount("pettah-a", "validation", "x", 90, 165, 15, routes, crossings)


def test_a_wrong_type_is_an_error_only_when_counting_by_type():
    truth = manual((91, LEFT, "three_wheeler"), (92, RIGHT, "bus"), (120, RIGHT, "car"))
    found = manual((91, LEFT, "car"), (92, RIGHT, "bus"), (120, RIGHT, "car"))
    assert tune.interval_scores(truth, found)["error"] == [0, 0, 0, 0, 0]
    assert tune.interval_scores(truth, found, by_type=True)["error"] == [2, 0, 0, 0, 0]


def test_the_search_uses_only_the_size_of_the_model():
    assert len(tune.grid(("small",))) == 528 and {values[0] for values in tune.grid(("small",))} == {"small"}


@pytest.fixture
def ready(data, tmp_path, monkeypatch):
    """All planned runs finished and counted, with B as the best, and a made-up test."""
    labels, root, output = data
    monkeypatch.setattr(finetune, "ROOT", tmp_path)
    monkeypatch.setattr(finetune, "TRUTH", tmp_path)
    monkeypatch.setattr(finetune, "FROZEN", ("rules.md",))
    (tmp_path / "rules.md").write_text("rules\n")
    clip = root / "team-cctv/prepared/clip.mp4"
    clip.parent.mkdir(parents=True)
    clip.write_bytes(b"made-up")
    base = tmp_path / "base.json"
    base.write_text(json.dumps(DEFAULT | {"file": "clip.mp4", "sha256": pipeline.sha256(clip)}))
    monkeypatch.setattr(finetune, "CONFIG", base)
    for run in "ABCD":
        finetune.train(run, root, output, labels, fake_fit)
        finetune.write_json(output / "validation.json", {r: RESULTS[r] for r in "ABCD"[: "ABCD".index(run) + 1]})
    finetune.train("E", root, output, labels, fake_fit)
    finetune.write_json(output / "validation.json", RESULTS | {"E": result(14), "B-seed2": result(1)})
    header = "clip_id,section,counter,time_s,line_id,direction,class\n"
    row = "pettah-a,test,{},200,left-road,away,three_wheeler\n"
    (tmp_path / "test_final.csv").write_text(header + row.format("people"))
    calls = []

    def analyse(config, clip, section, analyses, detect):
        calls.append((config["model"]["model_id"], config["thresholds"]["confidence"], section.name))
        analyses.mkdir(parents=True, exist_ok=True)
        (analyses / "x-crossings.csv").write_text(header + row.format("model"))
        return {"analysis_id": "x", "processing_fps": 9.0}

    monkeypatch.setattr(pipeline, "analyse", analyse)
    return tmp_path, root, output, tmp_path / "final.json", calls


def test_the_final_model_is_the_best_planned_run_and_never_a_lucky_repeat(ready):
    _, _, output, final, _ = ready
    manifest = finetune.choose(output, final)
    config = json.loads(final.read_text())
    assert manifest["model_id"] == config["model"]["model_id"] == "rf-detr-nano-pettah-B"
    assert config["thresholds"]["confidence"] == 0.3 and config["tracker_settings"]["margin_px"] == 2
    assert manifest["training"]["lr"] == 5e-5 and manifest["checksum"].endswith(config["model"]["sha256"])


def test_the_final_model_runs_once_on_the_test_section(ready):
    _, root, output, final, calls = ready
    with pytest.raises(PermissionError, match="Freeze"):
        finetune.run_test(root, output, lambda *_: None)
    finetune.choose(output, final)
    finetune.freeze(output, final)
    results = finetune.run_test(root, output, lambda *_: None)
    assert calls == [("rf-detr-nano-pettah-B", 0.3, "test")]
    scored = results["rf-detr-nano-pettah-B"]
    assert scored["types"]["three_wheeler"]["detector"] == 1 and finetune.error_by_type(scored) == 0
    with pytest.raises(FileExistsError):
        finetune.run_test(root, output, lambda *_: None)
    for again in (finetune.choose, finetune.freeze):
        with pytest.raises(PermissionError, match="already used"):
            again(output, final)
    assert len(calls) == 1


@pytest.mark.parametrize("name", ["rules.md", "final.json"])
def test_a_change_after_the_freeze_stops_the_test_before_it_is_used(ready, name):
    folder, root, output, final, calls = ready
    finetune.choose(output, final)
    finetune.freeze(output, final)
    with (folder / name).open("a") as file:
        file.write("\n")
    with pytest.raises(PermissionError, match="Changed after the freeze"):
        finetune.run_test(root, output, lambda *_: None)
    assert not calls and not (output / "test_run.json").exists()


def test_the_results_to_beat_in_the_rules_match_the_saved_test():
    saved = json.loads(finetune.PRETRAINED_TEST.read_text(encoding="utf-8"))["results"]
    text = Path(finetune.ROOT / "docs/research/RQ3_FINETUNING.md").read_text(encoding="utf-8").replace("*", "")
    for name, row in (
        ("nano-default", "Default Nano"),
        ("small-default", "Default Small"),
        ("small-tuned", "Tuned Small"),
    ):
        scored = saved[f"rf-detr-{name}"]
        assert f"| {row} | {scored['mae'] + 1e-9:.2f} | {finetune.error_by_type(scored) + 1e-9:.2f} |" in text
