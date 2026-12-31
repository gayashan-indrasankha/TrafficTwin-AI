"""Smoke check every single closure and the normal route using real SUMO."""

from backend.app.settings import Settings
from simulation.osm import corridor


def scenario(edge=None):
    return {
        "schema_version": "1.0",
        "label": "synthetic",
        "network_id": "sr87-n",
        "network_version": "sr87-n-v1",
        "closed_edges": [edge] if edge else [],
        "route_policy": "fastest",
        "sim_end_s": 3600,
        "demand_vph": 300,
        "seed": 42,
    }


if __name__ == "__main__":
    root = Settings().data_dir
    for edge in [None, *corridor.NETWORK["eligible_closures"]]:
        r = corridor.run(scenario(edge), output_root=root / "sr87-check", data=root)
        print(
            edge,
            r["run_id"],
            r["run_status"],
            r["arrived"],
            r["trips_via_detour"],
            r["teleport_count"],
            r["mean_journey_time_s"],
            flush=True,
        )
        if r["run_status"] != "completed" or r["arrived"] != 75 or r["trips_via_detour"] != (75 if edge else 0):
            raise SystemExit("Inspect incomplete run")
