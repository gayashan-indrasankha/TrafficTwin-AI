"""Render cached RQ1 predictions without loading models or benchmark files."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np

from ml.surrogate.design import ROOT, TARGETS

matplotlib.use("Agg")
from matplotlib import pyplot as plt


def plot(samples, split, path):
    fig, axes = plt.subplots(2, 3, figsize=(13, 7), layout="constrained")
    fig.suptitle(f"RQ1   /   {split}   •   Six-node simulation", fontsize=16)
    for col, (target, unit) in enumerate(TARGETS.items()):
        d = samples[target]
        actual, pred, demand, closed = (np.asarray(d[k]) for k in ("actual", "prediction", "demand", "closed"))
        a, b = axes[:, col]
        bounds = [min(actual.min(), pred.min()), max(actual.max(), pred.max())]
        a.plot(bounds, bounds, color="#64748b", linestyle="--")
        b.axhline(0, color="#64748b", linestyle="--")
        for flag, name, color, marker in [(0, "AB open", "#006b78", "o"), (1, "AB closed", "#bd4d18", "^")]:
            m = closed == flag
            for ax, x, y in [(a, actual, pred), (b, demand, pred - actual)]:
                ax.scatter(x[m], y[m], color=color, marker=marker, s=22, alpha=0.65, label=name)
        a.set(title=target.replace("_", " "), xlabel=f"Simulated ({unit})", ylabel=f"ML estimate ({unit})")
        b.set(xlabel="Demand (vehicles/h)", ylabel=f"Estimate − simulation ({unit})")
        for ax in (a, b):
            ax.spines[["right", "top"]].set_visible(False)
            ax.grid(alpha=0.15)
    axes[0, 0].legend()
    fig.savefig(path, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    cache = parser.parse_args().cache
    for split in ("test", "v2_in_range", "v2_high_demand"):
        plot(json.loads((cache / f"{split}.json").read_bytes()), split, ROOT / f"docs/research/rq1_{split}.png")
