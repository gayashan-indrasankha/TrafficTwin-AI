"""Fit hourly multipliers and one shared bypass fraction on a fixed cohort."""

from simulation.calibration.observations import HOURS
from simulation.calibration.search import MULTIPLIERS, SHARES, metrics


def compare(bins, predictions, multipliers, share):
    return metrics(
        (observed, predictions[multipliers[hour], share][sensor])
        for (_, hour, sensor), observed in bins.items()
    )


def select(bins, predictions):
    """Keep every score and choose by fit-MAE, breaking ties in protocol order."""
    if (1.0, 0.0) not in predictions:
        raise ValueError("Uncalibrated baseline failed")
    scores = []
    candidates = []
    for share in SHARES:
        multipliers = {}
        for hour in HOURS:
            eligible = []
            for multiplier in MULTIPLIERS:
                counts = predictions.get((multiplier, share))
                score = None if counts is None else metrics(
                    (value, counts[sensor]) for (_, clock, sensor), value in bins.items() if clock == hour
                )
                scores.append({"hour_pacific": hour, "multiplier": multiplier, "bypass_fraction": share, "metrics": score})
                if score is not None:
                    eligible.append((multiplier, score["count_mae"]))
            if eligible:
                multipliers[hour] = min(eligible, key=lambda pair: pair[1])[0]
        if len(multipliers) == len(HOURS):
            fit = compare(bins, predictions, multipliers, share)
            candidates.append({"share": share, "multipliers": multipliers, "metrics": fit})
    if not candidates:
        raise ValueError("No eligible calibration candidate")
    return min(candidates, key=lambda choice: choice["metrics"]["count_mae"]), scores, candidates
