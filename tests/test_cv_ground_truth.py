"""Manual counts with made-up files (TT-051)."""

import json
from collections import Counter
from pathlib import Path

import pytest

from cv.ground_truth import CLASSES, COLUMNS, compare, interval_counts, main, match, read_count, write_review

COUNTS = Path(__file__).resolve().parents[1] / "data/ground_truth/team-cctv"
LEFT, RIGHT = ("left-road", "away"), ("right-road", "towards")


def save(path, rows, counter="Gayashan", section="validation", clip="pettah-a"):
    lines = [",".join(COLUMNS)]
    lines += [f"{clip},{section},{counter},{t},{road[0]},{road[1]},{kind}" for t, road, kind in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_interval_counts_cover_every_cell(tmp_path):
    count = read_count(save(tmp_path / "a.csv", [(104.99, LEFT, "car"), (105, LEFT, "car"), (164.9, RIGHT, "bus")]))
    cells = interval_counts(count)
    assert len(cells) == 5 * 4 * len(CLASSES)  # 5 intervals, 2 lines with 2 directions
    assert {k: v for k, v in cells.items() if v} == {
        (90, *LEFT, "car"): 1,
        (105, *LEFT, "car"): 1,
        (150, *RIGHT, "bus"): 1,
    }


def test_agreement_between_two_counters(tmp_path):
    first = save(
        tmp_path / "a.csv", [(91, LEFT, "car"), (95, LEFT, "three_wheeler"), (100, RIGHT, "bus"), (120, LEFT, "car")]
    )
    second = save(
        tmp_path / "b.csv",
        [(91.4, LEFT, "car"), (95.2, LEFT, "car"), (100.1, LEFT, "bus"), (120.9, LEFT, "car"), (160, RIGHT, "truck")],
        counter="Pasindu",
    )
    report = compare(read_count(first), read_count(second))
    assert report["totals"] == [4, 5]
    assert report["seen_by_both"] == 3  # the two buses are on different roads
    assert report["seen_by_both_share"] == pytest.approx(3 / 6)
    assert report["same_class_share"] == pytest.approx(2 / 3)
    assert report["to_resolve"] == [
        (95.0, *LEFT, "three_wheeler", "car"),
        (100.0, *RIGHT, "bus", "not counted"),
        (100.1, *LEFT, "not counted", "bus"),
        (160.0, *RIGHT, "not counted", "truck"),
    ]
    # Cells that differ: three-wheeler, car, two buses and one truck, of 5 x 4 x 6.
    assert report["mean_abs_difference_per_cell"] == pytest.approx(5 / 120)


def test_vehicles_side_by_side_are_not_swapped(tmp_path):
    first = save(tmp_path / "a.csv", [(100.0, LEFT, "car"), (100.3, LEFT, "bus")])
    second = save(tmp_path / "b.csv", [(100.0, LEFT, "bus"), (100.3, LEFT, "car")], counter="Pasindu")
    report = compare(read_count(first), read_count(second))
    assert report["same_class_share"] == 1 and report["to_resolve"] == []


def test_a_large_time_gap_is_not_the_same_vehicle(tmp_path):
    first = save(tmp_path / "a.csv", [(100.0, LEFT, "car")])
    second = save(tmp_path / "b.csv", [(101.2, LEFT, "car")], counter="Pasindu")
    assert compare(read_count(first), read_count(second))["seen_by_both"] == 0


@pytest.mark.parametrize(
    "rows, options",
    [
        ([], {}),
        ([(89.9, LEFT, "car")], {}),  # before the section
        ([(165, LEFT, "car")], {}),  # the end is not included
        ([(100, LEFT, "van")], {}),
        ([(100, ("left-road", "north"), "car")], {}),
        ([("soon", LEFT, "car")], {}),
        ([("nan", LEFT, "car")], {}),
        ([(100, LEFT, "car")], {"section": "night"}),
        ([(100, LEFT, "car")], {"clip": "unknown"}),
        ([(100, LEFT, "car")], {"counter": " "}),
    ],
)
def test_wrong_files_are_refused(tmp_path, rows, options):
    with pytest.raises(ValueError):
        read_count(save(tmp_path / "a.csv", rows, **options))


def test_only_two_people_and_one_section_can_be_compared(tmp_path):
    first = read_count(save(tmp_path / "a.csv", [(100, LEFT, "car")]))
    with pytest.raises(ValueError, match="same counter"):
        compare(first, read_count(save(tmp_path / "b.csv", [(100, LEFT, "car")], counter="gayashan")))
    with pytest.raises(ValueError, match="different clips or sections"):
        compare(first, read_count(save(tmp_path / "c.csv", [(200, LEFT, "car")], "Pasindu", "test")))


def test_a_copied_count_is_not_a_second_count(tmp_path):
    rows = [(91 + i, LEFT, "car") for i in range(12)]
    first = read_count(save(tmp_path / "a.csv", rows))
    with pytest.raises(ValueError, match="12 of 12 shared vehicles have exactly the same time"):
        compare(first, read_count(save(tmp_path / "b.csv", rows, counter="Pasindu")))
    own = [(t + 0.05 * (i % 3), road, kind) for i, (t, road, kind) in enumerate(rows)]  # a third has the same time
    assert compare(first, read_count(save(tmp_path / "c.csv", own, counter="Pasindu")))["seen_by_both"] == 12


def test_the_review_page_asks_only_about_the_differences(tmp_path):
    first = read_count(save(tmp_path / "a.csv", [(100, LEFT, "car"), (110, LEFT, "bus"), (120, RIGHT, "truck")]))
    second = read_count(save(tmp_path / "b.csv", [(100.2, LEFT, "car"), (110.4, LEFT, "truck")], counter="Pasindu"))
    page = tmp_path / "count-validation.html"
    settings = {"clip_id": "pettah-a", "section": "validation", "first_frame_s": 90.02, "video": "clip.mp4"}
    page.write_text(f"const S = {json.dumps(settings)};\n", encoding="utf-8")
    text = write_review(first, second, page).read_text(encoding="utf-8")
    review = json.loads(text.split("const S = ", 1)[1].split(";\n", 1)[0])
    left, right = ({"line_id": road[0], "direction": road[1]} for road in (LEFT, RIGHT))
    assert review["agreed"] == [{"time_s": 100.1, **left, "class": "car"}]
    assert review["questions"] == [
        {"time_s": 110.2, **left, "classes": ["bus", "truck"]},
        {"time_s": 120.0, **right, "classes": ["truck"]},
    ]
    page.write_text(f"const S = {json.dumps(settings | {'section': 'test'})};\n", encoding="utf-8")
    with pytest.raises(ValueError, match="another clip or section"):
        write_review(first, second, page)


def test_the_report_names_what_to_watch_again(tmp_path, monkeypatch, capsys):
    first = save(tmp_path / "a.csv", [(100, LEFT, "car")])
    second = save(tmp_path / "b.csv", [(100.2, LEFT, "truck")], counter="Pasindu")
    monkeypatch.setattr("sys.argv", ["ground_truth", "compare", str(first), str(second)])
    main()
    assert "100.0 s  left-road away: Gayashan = car, Pasindu = truck" in capsys.readouterr().out


def test_the_agreed_test_count_comes_from_the_two_separate_counts():
    first, second, final = (read_count(COUNTS / f"test_{name}.csv") for name in ("hesara", "yasith", "final"))
    pairs, only_first, only_second = match(first, second)

    def key(crossing, time_s):
        return f"{time_s:.2f}", crossing.line_id, crossing.direction

    same = Counter(
        (*key(a, (a.time_s + b.time_s) / 2), a.vehicle_class) for a, b in pairs if a.vehicle_class == b.vehicle_class
    )
    settled = Counter((*key(c, c.time_s), c.vehicle_class) for c in final.crossings)
    assert not same - settled  # nothing that both people saw was changed or lost
    questions = Counter(key(c, c.time_s) for c in only_first + only_second)
    for a, b in pairs:
        if a.vehicle_class != b.vehicle_class:  # one vehicle at the middle time, or two at their own times
            questions += Counter([key(a, (a.time_s + b.time_s) / 2), key(a, a.time_s), key(b, b.time_s)])
    extra = Counter()
    for (*where, _), number in (settled - same).items():
        extra[tuple(where)] += number
    assert not extra - questions  # nothing was added that neither person saw
