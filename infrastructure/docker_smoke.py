"""Run with python infrastructure/docker_smoke.py against a fresh Compose stack."""

import json
import time
import unittest
from urllib.request import Request, urlopen


def request(path, body=None):
    """Use the website's proxy so a broken connection to the API also fails CI."""
    req = Request(
        f"http://127.0.0.1:3000/api/v1/{path}",
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=10) as response:
        return json.load(response)


class DockerSmoke(unittest.TestCase):
    def test_health(self):
        self.assertEqual(request("health")["status"], "ok")

    def test_video_clips(self):
        # No private clips or detector weights are needed to list the catalogue.
        catalogue = request("video/clips")
        self.assertIsInstance(catalogue["clips"], list)
        self.assertIsInstance(catalogue["versions"], list)

    def test_simulation(self):
        scenario = {
            "schema_version": "1.0",
            "label": "synthetic",
            "network_id": "six-node",
            "network_version": "six-node-v1",
            "closed_edges": ["AB"],
            "seed": 42,
            "sim_end_s": 1800,
            "route_policy": "shortest",
            "demand_vph": 600,
        }
        job_id = request("simulations", scenario)["job_id"]
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            job = request(f"jobs/{job_id}")
            if job["state"] not in ("running", "queued"):
                break
            time.sleep(1)
        else:
            self.fail("SUMO job did not finish within 90 seconds")

        self.assertEqual(job["state"], "succeeded", job.get("error"))
        result = request(f"simulations/{job['result_ref']}")
        self.assertEqual(result["run_status"], "completed")
        self.assertEqual(result["scenario"]["closed_edges"], ["AB"])
        self.assertGreater(result["arrived"], 0)
        self.assertEqual(result["trips_via_detour"], result["arrived"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
