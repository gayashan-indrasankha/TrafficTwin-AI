"""Scores against manual counts and the single test run (TT-052). All counts here are made up."""

import copy
import csv
import json
from collections import Counter

import pytest

pytest.importorskip("cv2", reason="needs the cv packages")
pytest.importorskip("trackers", reason="needs the cv packages")

from cv import error_page, evaluate, pipeline
from cv.ground_truth import COLUMNS, read_count
from tests.test_cv_pipeline import ROOT

LEFT, RIGHT = ("left-road", "away"), ("right-road", "towards")
DEFAULT = ROOT / "cv/configs/pettah-a.json"
USUAL = {LEFT, RIGHT}


def count(path, rows, counter="person", section="validation"):
    lines = [",".join(COLUMNS)] + [f"pettah-a,{section},{counter},{t},{r[0]},{r[1]},{kind}" for t, r, kind in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return read_count(path)


@pytest.fixture
def result(tmp_path):
    truth = [(91, LEFT, "car"), (92, LEFT, "three_wheeler"), (100, RIGHT, "bus"), (130, RIGHT, "motorcycle")]
    found = [(91.2, LEFT, "car"), (92.3, LEFT, "car"), (100.1, RIGHT, "bus"), (140, ("left-road", "towards"), "car")]
    return evaluate.score(count(tmp_path / "a.csv", truth), count(tmp_path / "b.csv", found, "model"), USUAL)


def test_scores_match_an_example_worked_out_by_hand(result):
    # 5 intervals x 2 usual directions = 10 cells; only the missed motorcycle is an error there.
    assert result["mae"] == pytest.approx(1 / 10)
    # 5 x 4 = 20 cells with the opposite directions: the false count is an error too.
    assert result["mae_all_cells"] == pytest.approx(2 / 20)
    assert (result["manual"], result["detector"], result["opposite_direction"]) == (4, 4, 1)
    assert result["relative_error"] == 0  # a miss and a false count cancel out, so F1 is needed
    assert result["precision"] == result["recall"] == result["f1"] == pytest.approx(3 / 4)
    assert result["routes"]["right-road towards"]["relative_error"] == pytest.approx(1 / 2)
    assert result["routes"]["left-road away"]["mae"] == 0


def test_scores_by_type_show_what_three_wheelers_are_called(result):
    three_wheeler = result["types"]["three_wheeler"]
    assert (three_wheeler["manual"], three_wheeler["detector"], three_wheeler["missed"]) == (1, 0, 0)
    assert three_wheeler["mae"] == pytest.approx(1 / 10) and three_wheeler["relative_error"] == 1
    assert result["types"]["motorcycle"]["missed"] == 1 and result["types"]["car"]["extra"] == 1
    assert result["called"] == {"car": {"car": 1}, "three_wheeler": {"car": 1}, "bus": {"bus": 1}}
    assert result["types"]["truck"]["relative_error"] is None


def test_undefined_relative_errors_are_left_out_and_the_artifact_fits_the_contract(result, tmp_path, monkeypatch):
    rows = evaluate.metric_rows(result, 12.5)
    assert not [r for r in rows if r["metric"] == "relative_error" and r.get("group") == "type:truck"]
    assert [r["value"] for r in rows if r["metric"] == "processing_fps"] == [12.5]
    monkeypatch.setattr(evaluate, "version", lambda name: f"{name} made-up")  # the detector is not installed in CI
    path = tmp_path / "evaluation_x.json"
    evaluate.write_artifact(path, "made-up", {"first": result, "second": result}, ["made-up"])
    artifact = json.loads(path.read_text(encoding="utf-8"))
    assert artifact["model_id"] == "second" and [b["model_id"] for b in artifact["baselines"]] == ["first"]
    assert artifact["label"] == "ml_estimate" and artifact["experiment"] == "RQ3"


def test_counts_of_different_sections_are_not_compared(tmp_path):
    first = count(tmp_path / "a.csv", [(100, LEFT, "car")])
    with pytest.raises(ValueError, match="different clips or sections"):
        evaluate.score(first, count(tmp_path / "b.csv", [(200, LEFT, "car")], section="test"), USUAL)


def tuned_config(size="small"):
    config = copy.deepcopy(pipeline.load_config(DEFAULT))
    config["detector"] = size
    config["thresholds"]["confidence"] = 0.3
    return config


def test_the_default_of_the_chosen_size_is_tested_too():
    default = pipeline.load_config(DEFAULT)
    names = ["rf-detr-nano-default", "rf-detr-small-default", "rf-detr-small-tuned"]
    assert list(evaluate.planned_runs(default, tuned_config())) == names
    assert list(evaluate.planned_runs(default, tuned_config("nano"))) == [names[0], "rf-detr-nano-tuned"]
    moved = tuned_config()
    moved["lines"][0]["start_px"] = [1, 1]
    with pytest.raises(ValueError, match="may only change"):
        evaluate.planned_runs(default, moved)
    with pytest.raises(ValueError, match="nothing to compare"):
        evaluate.planned_runs(default, copy.deepcopy(default))


@pytest.fixture
def frozen(tmp_path, monkeypatch):
    """A frozen test with a made-up clip, a made-up manual count and a stand-in for the pipeline."""
    monkeypatch.setattr(evaluate, "ROOT", tmp_path)
    monkeypatch.setattr(evaluate, "TRUTH", tmp_path / "truth")
    monkeypatch.setattr(evaluate, "FROZEN_CODE", ())
    (tmp_path / "docs/research").mkdir(parents=True)
    (tmp_path / "docs/research/RQ3_COUNTING.md").write_text("rules\n")
    (tmp_path / "truth").mkdir()
    count(tmp_path / "truth/test_final.csv", [(200, LEFT, "car")], section="test")
    clip = tmp_path / "clip.mp4"
    clip.write_bytes(b"made-up")
    for name, config in (("default", pipeline.load_config(DEFAULT)), ("tuned", tuned_config())):
        config["sha256"] = pipeline.sha256(clip)
        (tmp_path / f"{name}.json").write_text(json.dumps(config))
    calls = []

    def analyse(config, clip, section, output, detect):
        calls.append((detect, config["thresholds"]["confidence"], section.name))
        name = f"run{len(calls)}"
        count(output / f"{name}-crossings.csv", [(200.1, LEFT, "car")], "model", "test")
        return {"analysis_id": name, "processing_fps": 9.0}

    monkeypatch.setattr(pipeline, "analyse", analyse)
    output = tmp_path / "out"
    evaluate.freeze(tmp_path / "default.json", tmp_path / "tuned.json", output)
    return tmp_path, clip, output, calls


def test_the_test_section_runs_once(frozen):
    folder, clip, output, calls = frozen
    results = evaluate.run_test(clip, folder, lambda size: size, output)
    assert calls == [("nano", 0.5, "test"), ("small", 0.5, "test"), ("small", 0.3, "test")]
    assert all(r["f1"] == 1 for r in results.values())
    with pytest.raises(FileExistsError):
        evaluate.run_test(clip, folder, lambda size: size, output)
    with pytest.raises(PermissionError, match="already used"):
        evaluate.freeze(folder / "default.json", folder / "tuned.json", output)
    assert len(calls) == 3


def test_a_crash_also_uses_up_the_test(frozen):
    folder, clip, output, _ = frozen

    def broken(size):
        raise RuntimeError("out of memory")

    with pytest.raises(RuntimeError):
        evaluate.run_test(clip, folder, broken, output)
    assert json.loads((output / "test_run.json").read_text())["status"] == "started"
    with pytest.raises(FileExistsError):
        evaluate.run_test(clip, folder, lambda size: size, output)


@pytest.mark.parametrize("name", ["tuned.json", "truth/test_final.csv", "docs/research/RQ3_COUNTING.md"])
def test_nothing_may_change_after_the_freeze(frozen, name):
    folder, clip, output, calls = frozen
    with (folder / name).open("a") as file:
        file.write("\n")
    with pytest.raises(PermissionError, match="Changed after the freeze"):
        evaluate.run_test(clip, folder, lambda size: size, output)
    assert not calls and not (output / "test_run.json").exists()


def test_line_ends_do_not_change_a_checksum(tmp_path):
    (tmp_path / "a").write_bytes(b"one\ntwo\n")
    (tmp_path / "b").write_bytes(b"one\r\ntwo\r\n")
    assert evaluate.text_checksum(tmp_path / "a") == evaluate.text_checksum(tmp_path / "b")


def test_the_error_page_lists_missed_and_extra_vehicles(tmp_path):
    truth = count(tmp_path / "a.csv", [(91, LEFT, "car"), (120, RIGHT, "bus")])
    found = count(tmp_path / "b.csv", [(91.1, LEFT, "car"), (110, RIGHT, "truck")], "model")
    page = error_page.write_page(tmp_path, truth, found, "replay.mp4", 90.02).read_text(encoding="utf-8")
    settings = json.loads(page.split("const S = ", 1)[1].split(";\n", 1)[0])
    assert settings["items"] == [
        {"error": "extra", "time_s": 110.0, "line_id": "right-road", "class": "truck"},
        {"error": "missed", "time_s": 120.0, "line_id": "right-road", "class": "bus"},
    ]
    with pytest.raises(ValueError, match="outside the repository"):
        error_page.write_page(ROOT / "artifacts", truth, found, "replay.mp4", 90.02)


def test_the_named_reasons_cover_every_validation_error():
    with (ROOT / "data/ground_truth/team-cctv/validation_errors.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert all(row["reason"] in error_page.REASONS[row["error"]] for row in rows)
    selection = json.loads((ROOT / "artifacts/cctv_counting/selection.json").read_text(encoding="utf-8"))
    tuned = list(selection["results"].values())[-1]
    both = tuned["found_both"]
    assert Counter(row["error"] for row in rows) == {
        "missed": tuned["manual"] - both,
        "extra": tuned["detector"] - both,
    }


def test_the_committed_test_artifact_matches_the_single_run():
    folder = ROOT / "artifacts/cctv_counting"
    run = json.loads((folder / "test_run.json").read_text(encoding="utf-8"))
    artifact = json.loads((folder / "evaluation_test.json").read_text(encoding="utf-8"))
    frozen = json.loads((folder / "freeze.json").read_text(encoding="utf-8"))
    assert run["status"] == "finished" and list(run["results"]) == frozen["runs"]
    versions = {b["model_id"]: b["metrics"] for b in artifact["baselines"]} | {
        artifact["model_id"]: artifact["metrics"]
    }
    assert list(versions) == frozen["runs"]
    for name, rows in versions.items():
        assert rows == evaluate.metric_rows(run["results"][name], run["results"][name]["processing_fps"])
