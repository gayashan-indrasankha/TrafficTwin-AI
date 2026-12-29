"""Line counting with made-up tracks (TT-050). No video or AI library is needed."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from cv.counting import CLASSES, Line, LineCounter

ROOT = Path(__file__).resolve().parents[1]
ROAD = Line("road", (0, 100), (200, 100), to_left="up", to_right="down")


def drive(counter, track, ys, *, x=100, start_s=0.0, kind="car", confidence=0.9):
    for i, y in enumerate(ys):
        counter.add(start_s + i / 10, track, (x, y), kind, confidence)


def test_both_directions_are_counted_once_with_the_time_of_the_crossing():
    counter = LineCounter([ROAD])
    drive(counter, 1, range(60, 150, 10))
    drive(counter, 2, range(140, 50, -10), start_s=5)
    assert [(c.track_id, c.direction) for c in counter.crossings] == [(1, "down"), (2, "up")]
    assert counter.crossings[0].time_s == pytest.approx(0.5)  # first reading past the line, at y = 110


def test_a_track_that_returns_or_circles_is_still_counted_once():
    counter = LineCounter([ROAD])
    drive(counter, 1, [60, 80, 120, 130, 140, 130, 120, 80, 70, 60, 120, 130, 140])
    assert len(counter.crossings) == 1


def test_shaking_or_stopping_on_the_line_is_not_a_crossing():
    counter = LineCounter([ROAD], margin_px=4, confirm_frames=3)
    drive(counter, 1, [80, 97, 103, 98, 102, 99, 101] * 5)  # stopped on the line
    drive(counter, 2, [80, 110, 80, 110, 112, 80, 80])  # box jumps over for one or two frames
    assert counter.crossings == []


def test_a_return_to_the_margin_restarts_the_confirmation():
    counter = LineCounter([ROAD], margin_px=4, confirm_frames=3)
    ys = [80, 110, 100, 110, 100, 110]
    drive(counter, 1, ys)
    assert counter.crossings == []  # never two readings in a row beyond the margin
    drive(counter, 1, [110, 110], start_s=len(ys) / 10)
    assert [(c.direction, c.time_s) for c in counter.crossings] == [("down", pytest.approx(0.5))]


def test_a_missed_frame_neither_confirms_nor_restarts():
    counter = LineCounter([ROAD], margin_px=4, confirm_frames=3)
    for time_s, y in [(0.0, 80), (0.1, 110), (0.3, 112)]:  # not seen at 0.2
        counter.add(time_s, 1, (100, y), "car", 0.9)
    assert counter.crossings == []  # the missed frame is not a third reading
    counter.add(0.6, 1, (100, 114), "car", 0.9)  # not seen at 0.4 and 0.5
    assert [c.time_s for c in counter.crossings] == [0.1]


def test_a_gap_in_the_track_does_not_lose_or_double_the_crossing():
    counter = LineCounter([ROAD])
    counter.add(0.0, 1, (100, 60), "bus", 0.8)
    drive(counter, 1, [140, 150, 160], start_s=2.0, kind="bus")  # hidden while it crossed
    assert [(c.track_id, c.time_s) for c in counter.crossings] == [(1, 2.0)]


def test_passing_beside_the_end_of_the_line_is_not_counted():
    counter = LineCounter([ROAD])
    drive(counter, 1, range(60, 150, 10), x=260)
    assert counter.crossings == []
    # The same vehicle can still be counted if it later crosses the line itself.
    drive(counter, 1, range(140, 50, -10), x=100, start_s=3)
    assert [c.direction for c in counter.crossings] == ["up"]


def test_a_vehicle_first_seen_past_the_line_is_not_counted():
    counter = LineCounter([ROAD])
    drive(counter, 1, range(110, 200, 10))
    assert counter.crossings == []


def test_the_class_is_voted_over_the_whole_track():
    counter = LineCounter([ROAD])
    for i, (y, kind, confidence) in enumerate(
        [(60, "truck", 0.5), (80, "bus", 0.9), (110, "truck", 0.5), (120, "bus", 0.9), (130, "bus", 0.9)]
    ):
        counter.add(i, 1, (100, y), kind, confidence)
    rows = [r for r in counter.counts(0, 15, 15) if r["count"]]
    assert [(r["class"], r["count"]) for r in rows] == [("bus", 1)]


def test_two_lines_count_separately():
    second = Line("exit", (0, 200), (200, 200), "up", "down")
    counter = LineCounter([ROAD, second])
    drive(counter, 1, range(60, 260, 10))
    assert [c.line_id for c in counter.crossings] == ["road", "exit"]


def test_counts_cover_every_interval_and_follow_the_contract():
    counter = LineCounter([ROAD])
    drive(counter, 1, range(60, 150, 10), start_s=90)
    drive(counter, 2, range(60, 150, 10), start_s=104.5)  # crosses exactly at 105.0
    drive(counter, 3, range(60, 150, 10), start_s=119.6)  # crosses at 120.1, after the section
    rows = counter.counts(90, 120, 15)
    assert len(rows) == 2 * 2 * len(CLASSES)
    assert {(r["start_s"], r["count"]) for r in rows if r["count"]} == {(90, 1), (105, 1)}
    schema = json.loads((ROOT / "contracts/VideoAnalysis.schema.json").read_text(encoding="utf-8"))
    for row in rows:
        Draft202012Validator(schema["properties"]["counts"]["items"]).validate(row)


@pytest.mark.parametrize(
    "bad",
    [
        lambda: Line("x", (1, 1), (1, 1), "up", "down"),
        lambda: Line("x", (1, 1), (2, 1), "up", "up"),
        lambda: LineCounter([]),
        lambda: LineCounter([ROAD, ROAD]),
        lambda: LineCounter([ROAD], confirm_frames=0),
        lambda: LineCounter([ROAD]).counts(0, 20, 15),
        lambda: LineCounter([ROAD]).counts(15, 15, 15),
        lambda: LineCounter([ROAD]).add(0, 1, (0, 0), "person", 0.9),
    ],
)
def test_wrong_settings_are_refused(bad):
    with pytest.raises(ValueError):
        bad()
