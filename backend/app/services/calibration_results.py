"""Serve the saved TT-043 SR-87 calibration and its presentation details."""

import json
import math
from itertools import pairwise

from backend.app.errors import ApiError
from backend.app.services.contracts import contract_problems
from simulation.calibration.hour import STATIONS
from simulation.osm.corridor import NETWORK

RESULT_ID = "sr87-hourly-2019"


def read_artifact(settings, name):
    path = settings.artifacts_dir / "calibration" / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ApiError(503, "calibration_unavailable", "Saved SR-87 calibration evidence is unavailable.") from exc


def calibration_result(settings, calibration_id):
    if calibration_id != RESULT_ID:
        raise ApiError(404, "calibration_not_found", "No saved calibration has this ID.")
    result = read_artifact(settings, "calibration-result.json")
    if contract_problems("CalibrationResult", result) or result["network_id"] != NETWORK["network_id"]:
        raise ApiError(503, "calibration_unavailable", "Saved calibration result failed verification.")
    return result


def position(coordinates, fraction):
    """Interpolate the detector's saved fraction along its mapped edge."""
    scale = math.cos(math.radians(coordinates[0][1]))
    lengths = [math.hypot((b[0] - a[0]) * scale, b[1] - a[1]) for a, b in pairwise(coordinates)]
    distance = sum(lengths) * fraction
    for (a, b), length in zip(pairwise(coordinates), lengths, strict=True):
        if length > 0 and distance <= length:
            return [a[axis] + (b[axis] - a[axis]) * distance / length for axis in range(2)]
        distance -= length
    return coordinates[-1]


def calibration_evidence(settings, calibration_id):
    result = calibration_result(settings, calibration_id)
    try:
        analysis = read_artifact(settings, "holdout-analysis.json")
        temporal = analysis["temporal"]
        sensitivity = analysis["without_lane_mismatches"]
        if (
            analysis["label"] != result["label"]
            or analysis["data_label"] != result["data_label"]
            or temporal["metrics"] != result["metrics"]
        ):
            raise ValueError("Inconsistent holdout metrics")
        count, retained = temporal["n"], sensitivity["n"]
        if type(count) is not int or type(retained) is not int or not 0 < retained < count:
            raise ValueError("Invalid holdout group sizes")
        # Recover the mismatch group's pooled MAE from additive absolute-error totals.
        # This uses saved aggregates only and does not reopen observations.
        mismatch_count = count - retained
        mismatch_mae = {
            key: (count * result["metrics"][key]["count_mae"] - retained * sensitivity["metrics"][key]["count_mae"])
            / mismatch_count
            for key in ("uncalibrated", "calibrated")
        }
        if any(not math.isfinite(mae) or mae < 0 for mae in mismatch_mae.values()):
            raise ValueError("Invalid mismatch aggregate")
        edges = {edge["id"]: edge["geometry"]["coordinates"] for edge in NETWORK["edges"]}
        if result["mapping"] != [{"sensor_id": site["sensor_id"], "edge_id": site["edge_id"]} for site in STATIONS]:
            raise ValueError("Saved mapping does not match the approved network")
        sites = []
        for site in STATIONS:
            longitude, latitude = position(edges[site["edge_id"]], site["fraction"])
            sites.append({**site, "latitude": latitude, "longitude": longitude})
        return {
            "temporal_n": count,
            "lane_mismatch": {
                "sensor_ids": [site["sensor_id"] for site in STATIONS if site["reported_lanes"] != site["map_lanes"]],
                "n": mismatch_count,
                "count_mae": mismatch_mae,
            },
            "sites": sites,
        }
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise ApiError(503, "calibration_unavailable", "Saved calibration evidence failed verification.") from exc
