"""Choosing the counting settings on the validation section (TT-052), with made-up videos and scores."""

import copy
import csv
import json
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("cv2", reason="needs the cv packages")
pytest.importorskip("trackers", reason="needs the cv packages")

from cv import pipeline, tune
from cv.ground_truth import read_count
from tests.test_cv_pipeline import CONFIG, ROOT, Traffic, boxes, clip  # noqa: F401  (clip is a fixture)

DEFAULT = ("nano", 0.5, 0.6, 0.7, 4, 3)


def trial(settings, error, both=(5, 5), manual=(5, 5), detector=(5, 5)):
    return {"settings": settings, "error": error, "both": both, "manual": manual, "detector": detector}


def test_the_grid_is_the_one_in_the_rules_and_holds_the_default():
    grid = tune.grid()
    assert len(grid) == len(set(grid)) == 1056
    assert all(low <= high <= start for _, low, high, start, _, _ in grid)
    config = pipeline.load_config(ROOT / "cv/configs/pettah-a.json")
    assert tune.settings_of(config) == DEFAULT and DEFAULT in grid


def test_settings_go_into_the_config_and_nothing_else_changes():
    values = ("small", 0.2, 0.3, 0.4, 8, 1)
    before = copy.deepcopy(CONFIG)
    changed = tune.with_settings(CONFIG, values)
    assert tune.settings_of(changed) == values and before == CONFIG
    back = tune.with_settings(changed, tune.settings_of(CONFIG))
    assert back == CONFIG


@pytest.mark.parametrize("wanted", [("nano", 0.5, 0.6, 0.7, 4, 3), ("nano", 0.3, 0.5, 0.5, 8, 5)])
def test_replayed_boxes_give_the_same_crossings_as_the_pipeline(clip, tmp_path, wanted):  # noqa: F811
    class Shaky(Traffic):
        """Scores that move between 0.25 and 0.95, so the thresholds matter."""

        def __call__(self, frame, confidence):
            found = super().__call__(frame, 0)
            found.confidence = found.confidence * np.float32(0.62 + 0.38 * np.sin(self.i / 3))
            return found[found.confidence > confidence]

    config = copy.deepcopy(CONFIG)
    config["sections"] = {"validation": [0, 5]}
    path = tune.save_boxes(config, clip, tmp_path / "boxes.npz", Shaky())
    config = tune.with_settings(config, wanted)
    pipeline_result = pipeline.analyse(config, clip, pipeline.Section("validation", 0, 5), tmp_path, Shaky())
    replayed = tune.replay(config, path, [(2, 1), wanted[4:]])[1]
    lines = (tmp_path / f"{pipeline_result['analysis_id']}-crossings.csv").read_text().splitlines()[1:]
    written = [(float(r[3]), *r[4:]) for r in (line.split(",") for line in lines)]
    assert written == [(c.time_s, c.line_id, c.direction, c.vehicle_class) for c in replayed.crossings]
    assert written  # an empty list would prove nothing


def test_boxes_are_only_saved_for_validation_and_outside_the_repository(clip, tmp_path):  # noqa: F811
    seen = []

    def detect(frame, confidence):
        seen.append(confidence)
        return boxes()

    path = tune.save_boxes(CONFIG, clip, tmp_path / "boxes.npz", detect)
    with np.load(path) as saved:
        assert saved["times"][0] == 6 and saved["times"][-1] < 11  # the validation section of the made-up clip
    assert set(seen) == {0.2}
    with pytest.raises(ValueError, match="outside the repository"):
        tune.save_boxes(CONFIG, clip, ROOT / "artifacts/boxes.npz", detect)
    with pytest.raises(ValueError, match="another clip"):
        tune.replay(CONFIG | {"sha256": "other"}, path, [(4, 3)])
    with pytest.raises(ValueError, match="were not saved"):
        tune.replay(tune.with_settings(CONFIG, ("nano", 0.1, 0.3, 0.3, 4, 3)), path, [(4, 3)])


def test_the_lowest_count_error_wins_and_ties_follow_the_rules():
    low_f1 = trial(("nano", 0.4, 0.6, 0.7, 4, 3), (1, 1), both=(3, 3))
    more_changes = trial(("nano", 0.4, 0.5, 0.7, 4, 3), (1, 1))
    fewer_changes = trial(("nano", 0.4, 0.6, 0.7, 4, 3), (0, 2))
    same_but_later = trial(("nano", 0.3, 0.6, 0.7, 4, 3), (2, 0))
    default = trial(DEFAULT, (2, 1))
    trials = [default, low_f1, more_changes, fewer_changes, same_but_later]
    assert tune.choose(trials, DEFAULT) is fewer_changes
    assert tune.choose([default, low_f1], DEFAULT) is low_f1  # the count error comes before F1
    assert tune.choose([low_f1, default], DEFAULT, keep=[0]) is low_f1


def test_leaving_one_interval_out_never_uses_that_interval_to_choose():
    good_first = trial(("nano", 0.4, 0.6, 0.7, 4, 3), (0, 9))
    good_second = trial(("nano", 0.3, 0.6, 0.7, 4, 3), (9, 0))
    rows = tune.leave_one_out([trial(DEFAULT, (4, 5)), good_first, good_second], DEFAULT)
    assert [(r["interval"], r["error_chosen"], r["error_default"]) for r in rows] == [(0, 9, 4), (1, 9, 5)]


def test_interval_scores_count_every_error_in_its_own_interval(tmp_path):
    head = "clip_id,section,counter,time_s,line_id,direction,class\n"
    row = "pettah-a,validation,{},{},{},{},car\n".format
    first, second = tmp_path / "a.csv", tmp_path / "b.csv"
    first.write_text(head + row("G", 91, "left-road", "away") + row("G", 110, "right-road", "towards"))
    # The first vehicle is found, the second is missed, and one is counted in the opposite direction.
    second.write_text(head + row("m", 91.5, "left-road", "away") + row("m", 111, "right-road", "away"))
    scores = tune.interval_scores(read_count(first), read_count(second))
    assert scores["error"] == [0, 2, 0, 0, 0]
    assert scores["both"] == [1, 0, 0, 0, 0]
    assert scores["manual"] == scores["detector"] == [1, 1, 0, 0, 0]


def test_the_tuning_code_never_names_the_test_count():
    text = Path(tune.__file__).read_text(encoding="utf-8")
    assert "final_test" not in text and "test_final" not in text
    assert json.dumps(tune.SECTION) == '"validation"'


def test_the_committed_choice_follows_the_rules_from_the_committed_trials():
    folder = ROOT / "artifacts/cctv_counting"
    with (folder / "trials_validation.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 1056
    best = min(rows, key=lambda r: (float(r["count_mae_all_cells"]), -float(r["f1"]), int(r["changed_settings"])))
    chosen = json.loads((folder / "selection.json").read_text(encoding="utf-8"))["chosen"]
    assert {name: str(value) for name, value in chosen.items()} == {name: best[name] for name in tune.SETTINGS}
    default = pipeline.load_config(ROOT / "cv/configs/pettah-a.json")
    tuned = pipeline.load_config(ROOT / "cv/configs/pettah-a-tuned.json")
    assert tuned == tune.with_settings(default, tuple(chosen.values()))
