"""Regression tests for RQ4 coverage gates, selection, and GEH."""

from datetime import timedelta
from itertools import product

import pytest

from simulation.calibration.observations import FIT_STATIONS, HOURS, WEEKS, coverage
from simulation.calibration.search import MAPPING, SEEDS, SPATIAL, averages, metrics
from simulation.calibration.selection import select


def test_geh_includes_zero_zero_and_uses_mean_of_pairwise_geh():
    score = metrics([(0, 0), (8, 12)])
    assert score == pytest.approx({"count_mae": 2, "count_rmse": 8 ** 0.5, "geh": 1.6 ** 0.5 / 2})


def test_temporal_days_use_only_primary_stations_and_gate_spatial_separately():
    first = WEEKS["holdout"][0]
    days = [(first + timedelta(days=i)).isoformat() for i in range(5)]
    bins = dict.fromkeys(product(days, HOURS, FIT_STATIONS), 20)
    for sensor in FIT_STATIONS[:3]:
        del bins[days[0], HOURS[0], sensor]
    for hour in HOURS[:2]:
        del bins[days[1], hour, FIT_STATIONS[0]]
    bins.update(dict.fromkeys(product(days[:2], HOURS, (SPATIAL,)), 99))

    primary, audit = coverage(bins, "holdout")
    assert audit["days"][days[0]] == 37
    assert audit["retained"] == days[1:]
    assert audit["stations"][FIT_STATIONS[0]] == 14  # 14/16 is below the station gate
    assert not audit["eligible"]
    assert not audit["spatial_eligible"]
    assert all(sensor != SPATIAL for _, _, sensor in primary)

    bins[days[1], HOURS[0], FIT_STATIONS[0]] = 20
    _, audit = coverage(bins, "holdout")
    assert audit["eligible"]
    assert not audit["spatial_eligible"]


def test_candidate_requires_every_seed_and_keeps_deterministic_tie_break():
    records = [
        {"config": {"multiplier": 1.0, "bypass_fraction": 0.0, "seed": seed},
         "status": "eligible", "counts": dict.fromkeys(MAPPING, 20)}
        for seed in SEEDS
    ]
    assert not averages(records[:-1])
    bins = {("2019-06-03", hour, FIT_STATIONS[0]): 20 for hour in HOURS}
    predictions = averages(records)
    predictions[0.75, 0.0] = dict.fromkeys(MAPPING, 20)
    winner, scores, finalists = select(bins, predictions)
    assert winner["multipliers"] == dict.fromkeys(HOURS, 0.75)
    assert winner["share"] == 0.0
    assert len(scores) == 60 and len(finalists) == 1
    records[0]["status"] = "failed"
    assert not averages(records)
