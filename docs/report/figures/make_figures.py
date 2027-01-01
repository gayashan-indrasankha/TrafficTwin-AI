"""Draw the report figures from saved results. No model is run.

Run from the repository root: python docs/report/figures/make_figures.py
"""

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).parent
ROOT = OUT.parents[2]
MODEL, BASE, WORSE, INK, MUTED, GRID = "#257de0", "#a3a3a3", "#d9531e", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRID})


def load(path):
    return json.loads((ROOT / "artifacts" / path).read_text(encoding="utf-8"))


def mae(record, group):
    found = [m["value"] for m in record["metrics"] if m["metric"] == "MAE" and m.get("group") == group]
    assert len(found) == 1, (group, found)
    return found[0]


def baseline(record, model_id):
    return next(b for b in record["baselines"] if b["model_id"] == model_id)


def rounded(value, digits):
    """Round 0.625 up to 0.63, as in the model cards."""
    return str(Decimal(str(round(value, 9))).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP))


def clean(ax, grid):
    ax.spines[["top", "right", "left" if grid == "x" else "bottom"]].set_visible(False)
    ax.grid(axis=grid, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def pairs(ax, names, old, new, labels, digits):
    """Two bars for each name: the comparison in grey and our version in blue."""
    for i, (a, b) in enumerate(zip(old, new, strict=True)):
        for y, value, color in ((i - 0.19, a, BASE), (i + 0.19, b, MODEL)):
            ax.barh(y, value, height=0.34, color=color)
            ax.annotate(rounded(value, digits), (value, y), (4, 0), textcoords="offset points", va="center", fontsize=8,
                        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})
    ax.set_yticks(range(len(names)), names)
    ax.invert_yaxis()
    ax.margins(x=0.12)
    clean(ax, "x")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (BASE, MODEL)]
    return handles, labels


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def rq3():
    new = load("cctv_counting/finetuned/evaluation_test.json")
    old = baseline(new, "rf-detr-nano-default")
    kinds = ["three_wheeler", "motorcycle", "car", "bus", "truck"]
    names = ["Three-wheeler", "Motorcycle", "Car", "Bus", "Truck (only 1 in the test)"]
    fig, ax = plt.subplots(figsize=(6.5, 3.4), layout="constrained")
    handles, labels = pairs(ax, names, [mae(old, f"type:{k}") for k in kinds], [mae(new, f"type:{k}") for k in kinds],
                            ["Default Nano, before training on our frames", "Fine-tuned Nano, after training"], 2)
    ax.set_xlabel("MAE: wrong vehicles per 15 seconds and direction. Lower is better")
    fig.legend(handles, labels, loc="outside upper left", ncols=2, frameon=False)
    save(fig, "rq3-error-by-type.png")


def rq4():
    hours = load("calibration/holdout-analysis.json")["by_hour_pacific"]
    score = {k: [hours[h]["metrics"][k]["count_mae"] for h in hours] for k in ("uncalibrated", "calibrated")}
    fig, ax = plt.subplots(figsize=(6.5, 2.9), layout="constrained")
    handles, labels = pairs(ax, [f"{int(h):02}:00" for h in hours], score["uncalibrated"], score["calibrated"],
                            ["Before calibration", "After calibration"], 0)
    ax.set_xlabel("MAE in vehicles per hour and station. Lower is better")
    ax.set_ylabel("Start of the hour (Pacific time)")
    fig.legend(handles, labels, loc="outside upper left", ncols=2, frameon=False)
    save(fig, "rq4-error-by-hour.png")


def rq6():
    model = load("gps_travel_time/evaluation_tt064_test.json")
    simple = baseline(model, "median_by_start_distance_range_baseline")
    fig, axes = plt.subplots(2, 1, figsize=(6.5, 4.6), layout="constrained", sharex=True, height_ratios=(3, 4))
    groups = (
        ("By length of the trip", [("length:<2 km", "Under 2 km"), ("length:2-<5 km", "2 to under 5 km"), ("length:>=5 km", "5 km or more")]),
        ("By start time (UTC)", [(f"departure_utc:{h}", f"{h[:2]}:00 to {h[3:]}:59") for h in ("00-05", "06-11", "12-17", "18-23")]),
    )
    for ax, (title, rows) in zip(axes, groups, strict=True):
        handles, labels = pairs(ax, [name for _, name in rows], [mae(simple, g) for g, _ in rows], [mae(model, g) for g, _ in rows],
                                ["Best baseline: median by distance", "Our model"], 0)
        ax.set_title(title, loc="left", fontsize=9, fontweight="bold")
    axes[1].set_xlabel("MAE in seconds. Lower is better")
    fig.legend(handles, labels, loc="outside upper left", ncols=2, frameon=False)
    save(fig, "rq6-error-by-group.png")


def overview():
    """Model error as a share of the best baseline, read from the table in section 13."""
    rows = {}
    for line in (OUT.parent / "13-results.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip("| ").split("|")]
        if len(cells) == 6 and cells[0].startswith("RQ") and cells[0] != "Exp.":
            rows.setdefault(cells[0], []).append((cells[1], 100 * float(cells[3].split()[0]) / float(cells[4].split()[0])))
    assert sum(map(len, rows.values())) == 24
    names = {"RQ1": "RQ1 Scenario estimate", "RQ2": "RQ2 Speed forecast", "RQ3": "RQ3 Vehicle counting",
             "RQ4": "RQ4 Calibration", "RQ5": "RQ5 Flow forecast", "RQ6": "RQ6 Taxi travel time"}
    fig, axes = plt.subplots(len(rows), 1, figsize=(6.5, 7.6), layout="constrained", sharex=True,
                             height_ratios=[len(v) + 0.9 for v in rows.values()])
    for ax, (rq, cases) in zip(axes, rows.items(), strict=True):
        for i, (_, share) in enumerate(cases):
            color = BASE if share == 100 else MODEL if share < 100 else WORSE
            ax.plot([100, share], [i, i], color=color, linewidth=2)
            ax.plot(share, i, "o" if share <= 100 else "s", color=color, markersize=7)
            left = share < 100
            ax.annotate(f"{share:.0f}%", (share, i), (-8 if left else 8, 0), textcoords="offset points", va="center",
                        ha="right" if left else "left", fontsize=8)
        ax.axvline(100, color=MUTED, linewidth=1)
        ax.set_yticks(range(len(cases)), [name for name, _ in cases])
        ax.set_ylim(len(cases) - 0.4, -0.6)
        ax.set_xlim(0, 168)
        ax.set_title(names[rq], loc="left", fontsize=9, fontweight="bold")
        clean(ax, "x")
    axes[-1].set_xticks([0, 50, 100, 150], ["0%", "50%", "100%\nsame error", "150%"])
    axes[-1].set_xlabel("Model error compared with the best baseline")
    marks = [plt.Line2D([], [], color=c, marker=m, markersize=7, linewidth=2) for c, m in ((MODEL, "o"), (BASE, "o"), (WORSE, "s"))]
    fig.legend(marks, ["Model is better", "Equal", "Baseline is better"], loc="outside upper left", ncols=3, frameon=False)
    save(fig, "results-overview.png")


def architecture():
    fig, ax = plt.subplots(figsize=(6.5, 4.2), layout="constrained")
    ax.set(xlim=(0, 100), ylim=(0, 65))
    ax.axis("off")

    def box(x, y, w, h, title, text, color="#f4f7fb"):
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=color, edgecolor="#8aa4c4", linewidth=1))
        ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontweight="bold", fontsize=8.5)
        ax.text(x + w / 2, y + h - 6.6, text, ha="center", va="top", fontsize=7.5, color=INK, linespacing=1.35)

    def arrow(start, end, style="-|>"):
        ax.annotate("", end, start, arrowprops={"arrowstyle": style, "color": MUTED, "linewidth": 1.2, "shrinkA": 1, "shrinkB": 1})

    ax.text(1, 62, "OFFLINE: before the application starts", fontsize=7.5, color=MUTED, fontweight="bold")
    box(1, 41, 27, 18, "Recorded data", "Freeway sensors\nTaxi GPS\nTeam video")
    box(36, 41, 28, 18, "Python programs", "Clean and split the data\nRun SUMO benchmarks\nCalibrate the simulation\nTrain and test the models")
    box(72, 41, 27, 18, "Saved files", "Trained models\nPrepared data\nTest results\nDataset manifests")
    arrow((28, 50), (36, 50))
    arrow((64, 50), (72, 50))
    ax.plot([1, 99], [32, 32], color="#c9c9c9", linewidth=1, linestyle=(0, (4, 3)))
    ax.text(1, 29, "ONLINE: while a person uses it", fontsize=7.5, color=MUTED, fontweight="bold")
    box(1, 1, 27, 25, "Website", "Next.js\nNine pages with maps,\ncharts and tables")
    box(36, 1, 28, 25, "API", "FastAPI\nChecks each request\nLoads models and results\nStarts jobs")
    box(72, 14.5, 27, 11.5, "Background jobs", "SUMO simulation\nVehicle counting")
    box(72, 1, 27, 11.5, "SQLite database", "Jobs, runs and\nanalyses")
    arrow((28, 13.5), (36, 13.5), "<|-|>")
    arrow((64, 20), (72, 20), "<|-|>")
    arrow((64, 6.5), (72, 6.5), "<|-|>")
    ax.plot([85.5, 85.5, 50], [41, 36, 36], color=MUTED, linewidth=1.2)
    arrow((50, 36.3), (50, 26))
    ax.text(68, 37.6, "read only", fontsize=7.5, color=MUTED, ha="center")
    save(fig, "architecture.png")


if __name__ == "__main__":
    for draw in (architecture, rq3, rq4, rq6, overview):
        draw()
        print("drawn", draw.__name__)
