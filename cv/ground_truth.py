"""Manual vehicle counts: read them, turn them into interval counts and compare two counters (TT-051).

.venv\\Scripts\\python -m cv.ground_truth compare first.csv second.csv
.venv\\Scripts\\python -m cv.ground_truth review first.csv second.csv --page count-test.html
"""

import argparse
import csv
import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

CLASSES = ("car", "three_wheeler", "motorcycle", "bus", "truck", "other")
COLUMNS = ("clip_id", "section", "counter", "time_s", "line_id", "direction", "class")
CONFIGS = Path(__file__).with_name("configs")


@dataclass(frozen=True)
class Crossing:
    time_s: float
    line_id: str
    direction: str
    vehicle_class: str


@dataclass(frozen=True)
class ManualCount:
    clip_id: str
    section: str
    counter: str
    start_s: int
    end_s: int
    interval_s: int
    routes: tuple[tuple[str, str], ...]  # every line with each of its directions
    crossings: tuple[Crossing, ...]


def read_count(path: Path, configs: Path = CONFIGS) -> ManualCount:
    """Read one counter's CSV and refuse anything that does not fit the clip."""
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError(f"{Path(path).name}: the columns must be {', '.join(COLUMNS)}")
        rows = list(reader)
    about = {(r["clip_id"], r["section"], r["counter"].strip()) for r in rows}
    if len(about) != 1:
        raise ValueError(f"{Path(path).name}: expected one clip, one section and one counter")
    clip_id, section, counter = about.pop()
    config_path = Path(configs) / f"{clip_id}.json"
    if not counter or not config_path.is_file():
        raise ValueError(f"{Path(path).name}: the counter's name is empty or the clip is unknown")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if section not in config["sections"]:
        raise ValueError(f"{Path(path).name}: unknown section {section}")
    start_s, end_s = config["sections"][section]
    routes = tuple((z["id"], d) for z in config["lines"] for d in (z["to_left"], z["to_right"]))
    crossings = []
    for number, row in enumerate(rows, start=2):
        try:
            time_s = float(row["time_s"])
        except ValueError:
            raise ValueError(f"{Path(path).name} row {number}: time_s is not a number") from None
        if not start_s <= time_s < end_s:
            raise ValueError(f"{Path(path).name} row {number}: {time_s} s is outside the section")
        if (row["line_id"], row["direction"]) not in routes or row["class"] not in CLASSES:
            raise ValueError(f"{Path(path).name} row {number}: unknown line, direction or type")
        crossings.append(Crossing(time_s, row["line_id"], row["direction"], row["class"]))
    crossings.sort(key=lambda c: c.time_s)
    return ManualCount(clip_id, section, counter, start_s, end_s, config["interval_s"], routes, tuple(crossings))


def interval_counts(count: ManualCount) -> dict[tuple, int]:
    """Vehicles per (interval start, line, direction, class). Every cell is listed, so 0 means none crossed."""
    found = Counter(
        (
            count.start_s + int((c.time_s - count.start_s) // count.interval_s) * count.interval_s,
            c.line_id,
            c.direction,
            c.vehicle_class,
        )
        for c in count.crossings
    )
    starts = range(count.start_s, count.end_s, count.interval_s)
    return {(s, *route, name): found[s, *route, name] for s in starts for route in count.routes for name in CLASSES}


def match(first: ManualCount, second: ManualCount, max_gap_s: float = 1.0):
    """Pair the crossings that both counters saw, at most `max_gap_s` apart.

    Pairs with the same type come first, then the closest times, so two vehicles side by side are not swapped.
    """
    options = sorted(
        (a.vehicle_class != b.vehicle_class, abs(a.time_s - b.time_s), i, j)
        for i, a in enumerate(first.crossings)
        for j, b in enumerate(second.crossings)
        if (a.line_id, a.direction) == (b.line_id, b.direction) and abs(a.time_s - b.time_s) <= max_gap_s
    )
    used_first, used_second, pairs = set(), set(), []
    for _, _, i, j in options:
        if i not in used_first and j not in used_second:
            used_first.add(i)
            used_second.add(j)
            pairs.append((first.crossings[i], second.crossings[j]))
    only_first = [c for i, c in enumerate(first.crossings) if i not in used_first]
    only_second = [c for j, c in enumerate(second.crossings) if j not in used_second]
    return sorted(pairs, key=lambda pair: pair[0].time_s), only_first, only_second


def compare(first: ManualCount, second: ManualCount) -> dict:
    """Agreement between two independent counts of the same section."""
    if (first.clip_id, first.section) != (second.clip_id, second.section):
        raise ValueError("The two files are for different clips or sections")
    if first.counter.casefold() == second.counter.casefold():
        raise ValueError("Both files have the same counter")
    pairs, only_first, only_second = match(first, second)
    same_time = sum(a.time_s == b.time_s for a, b in pairs)
    if len(pairs) >= 10 and same_time > len(pairs) / 2:
        # Two people never press the key at the same hundredth of a second again and again.
        raise ValueError(
            f"Not two separate counts: {same_time} of {len(pairs)} shared vehicles have exactly the same time"
        )
    a, b = interval_counts(first), interval_counts(second)
    vehicles = len(pairs) + len(only_first) + len(only_second)
    return {
        "counters": [first.counter, second.counter],
        "totals": [len(first.crossings), len(second.crossings)],
        "class_totals": {
            name: [sum(c.vehicle_class == name for c in count.crossings) for count in (first, second)]
            for name in CLASSES
        },
        "seen_by_both": len(pairs),
        "seen_by_both_share": len(pairs) / vehicles if vehicles else None,
        "same_class_share": sum(x.vehicle_class == y.vehicle_class for x, y in pairs) / len(pairs) if pairs else None,
        "mean_abs_difference_per_cell": sum(abs(a[k] - b[k]) for k in a) / len(a),
        "to_resolve": sorted(
            [(c.time_s, c.line_id, c.direction, c.vehicle_class, "not counted") for c in only_first]
            + [(c.time_s, c.line_id, c.direction, "not counted", c.vehicle_class) for c in only_second]
            + [
                (x.time_s, x.line_id, x.direction, x.vehicle_class, y.vehicle_class)
                for x, y in pairs
                if x.vehicle_class != y.vehicle_class
            ]
        ),
    }


def write_review(first: ManualCount, second: ManualCount, counting_page: Path) -> Path:
    """Write the page where people settle the differences, next to the counting page and its video."""
    compare(first, second)  # refuses files that cannot be compared
    text = Path(counting_page).read_text(encoding="utf-8")
    page = json.loads(text.split("const S = ", 1)[1].split(";\n", 1)[0])
    if (page["clip_id"], page["section"]) != (first.clip_id, first.section):
        raise ValueError("The counting page is for another clip or section")
    pairs, only_first, only_second = match(first, second)

    def row(crossing, time_s):
        return {"time_s": round(time_s, 2), "line_id": crossing.line_id, "direction": crossing.direction}

    agreed, questions = [], [row(c, c.time_s) | {"classes": [c.vehicle_class]} for c in only_first + only_second]
    for a, b in pairs:
        middle = row(a, (a.time_s + b.time_s) / 2)
        if a.vehicle_class == b.vehicle_class:
            agreed.append(middle | {"class": a.vehicle_class})
        else:
            questions.append(middle | {"classes": [a.vehicle_class, b.vehicle_class]})
    questions.sort(key=lambda q: q["time_s"])
    settings = {key: page[key] for key in ("clip_id", "section", "first_frame_s", "video")}
    settings |= {"classes": CLASSES, "columns": COLUMNS, "agreed": agreed, "questions": questions}
    settings["review_id"] = hashlib.sha256(json.dumps(settings).encode()).hexdigest()[:12]
    output = Path(counting_page).with_name(f"review-{first.section}.html")
    template = Path(__file__).with_name("review_page.html").read_text(encoding="utf-8")
    output.write_text(template.replace("/*SETTINGS*/ null", json.dumps(settings)), encoding="utf-8")
    return output


def main():
    parser = argparse.ArgumentParser(description="Compare two manual counts of the same section")
    parser.add_argument("command", choices=["compare", "review"])
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--page", type=Path, help="the counting page of the section, for review")
    args = parser.parse_args()
    first, second = read_count(args.first), read_count(args.second)
    if args.command == "review":
        if args.page is None:
            parser.error("review needs --page")
        print(write_review(first, second, args.page))
        return
    report = compare(first, second)
    one, two = report["counters"]
    print(f"{'type':<15}{one:>12}{two:>12}")
    for name, (x, y) in {**report["class_totals"], "total": report["totals"]}.items():
        print(f"{name:<15}{x:>12}{y:>12}")
    for title, key in (
        ("Vehicles seen by both", "seen_by_both_share"),
        ("Same type when seen by both", "same_class_share"),
    ):
        print(f"{title}: " + ("no vehicles" if report[key] is None else f"{report[key]:.1%}"))
    print(f"Mean difference per interval, direction and type: {report['mean_abs_difference_per_cell']:.3f}")
    print(f"\nWatch these {len(report['to_resolve'])} together:")
    for time_s, line, direction, x, y in report["to_resolve"]:
        print(f"{time_s:7.1f} s  {line} {direction}: {one} = {x}, {two} = {y}")


if __name__ == "__main__":
    main()
