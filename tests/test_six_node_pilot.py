"""Synthetic inputs for the TT-020 pilot, independent of the SUMO install."""

from xml.etree.ElementTree import Element

import pytest

from spikes.sumo_six_node.pilot import trip_metrics


def test_arrival_means_include_entry_wait_once():
    trips = [
        Element("tripinfo", arrival="112", duration="100", departDelay="12", timeLoss="7", routeLength="1500"),
        Element("tripinfo", arrival="205", duration="200", departDelay="0", timeLoss="13", routeLength="2100"),
        Element("tripinfo", arrival="-1", duration="20", departDelay="90", timeLoss="10", routeLength="200"),
    ]
    # Two arrivals, one running, one waiting to enter.
    assert trip_metrics(trips, 4) == {
        "arrived": 2,
        "unfinished": 2,
        "completion_rate": 0.5,
        "mean_speed_kmh": 45.9,
        "mean_entry_wait_s": 6,
        "mean_time_loss_s": 10,
        "mean_total_delay_s": 16,
        "mean_journey_time_s": 156,
        "trips_via_detour": 1,
    }


@pytest.mark.parametrize(("loaded", "rate"), [(0, None), (1, 0.0)])
def test_no_arrivals(loaded, rate):
    row = trip_metrics([], loaded)
    assert row["completion_rate"] == rate
    assert row["unfinished"] == loaded
    assert all(v is None for k, v in row.items() if k.startswith("mean_"))


def test_reject_invalid_counts_and_duration():
    arrival = Element("tripinfo", arrival="30", duration="0")
    with pytest.raises(ValueError, match="loaded"):
        trip_metrics([arrival], 0)
    with pytest.raises(ValueError, match="duration"):
        trip_metrics([arrival], 1)


def test_partial_run_preserves_unfinished_and_waiting(tmp_path, monkeypatch):
    from subprocess import CompletedProcess

    from spikes.sumo_six_node import pilot

    def simulate(cmd, **kwargs):
        assert cmd[cmd.index("--tripinfo-output.write-unfinished") + 1] == "true"
        assert cmd[cmd.index("--end") + 1] == "1200"
        (tmp_path / "d1400_c1_s2.tripinfo.xml").write_text(
            '<tripinfos><tripinfo arrival="112" duration="100" departDelay="12" timeLoss="7" routeLength="2100"/>'
            '<tripinfo arrival="-1"/></tripinfos>'
        )
        (tmp_path / "d1400_c1_s2.stats.xml").write_text(
            '<statistics><vehicles loaded="3" inserted="2" running="1" waiting="1"/><teleports total="0"/></statistics>'
        )
        return CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(pilot, "sumo_bin", lambda name: name)
    monkeypatch.setattr(pilot.subprocess, "run", simulate)
    row = pilot.run_one(tmp_path / "closed.net.xml", tmp_path, 1400, 1, 2, end_s=1200)
    assert row["run_status"] == "partial"
    assert row["completion_rate"] == 1 / 3
    assert row["unfinished"] == row["waiting_at_end"] + row["running_at_end"] == 2
    assert row["mean_total_delay_s"] == 19
    assert row["mean_journey_time_s"] == 112
    assert row["teleport_count"] == 0


def test_failed_run_has_no_fabricated_metrics(tmp_path, monkeypatch):
    from subprocess import CompletedProcess

    from spikes.sumo_six_node import pilot

    monkeypatch.setattr(pilot, "sumo_bin", lambda name: name)
    monkeypatch.setattr(pilot.subprocess, "run", lambda cmd, **kw: CompletedProcess(cmd, 1, "", "bad network"))
    row = pilot.run_one(tmp_path / "bad.net.xml", tmp_path, 300, 0, 1)
    assert row["run_status"] == "failed"
    assert row["error"] == "bad network"
    assert "completion_rate" not in row


@pytest.mark.sumo
def test_closure_removes_ab_and_routes_arrivals(tmp_path):
    from xml.etree import ElementTree

    from spikes.sumo_six_node import pilot

    nets = pilot.build_networks(tmp_path)
    for closure, net in nets.items():
        edge = ElementTree.parse(net).find("edge[@id='AB']")
        assert (edge is None) == bool(closure)
        row = pilot.run_one(net, tmp_path, 300, closure, 1)
        assert row["run_status"] == "completed"
        assert row["loaded"] == row["departed"] == row["arrived"] > 0
        assert row["trips_via_detour"] == closure * row["arrived"]


@pytest.mark.parametrize("attr", ["timeLoss", "departDelay", "routeLength", "duration"])
def test_reject_invalid_measurement(attr):
    trip = Element("tripinfo", arrival="1", duration="1", departDelay="0", timeLoss="0", routeLength="10")
    trip.set(attr, "nan")
    with pytest.raises(ValueError):
        trip_metrics([trip], 1)


def test_versioned_pilot_evidence():
    import csv
    from itertools import product
    from pathlib import Path

    from spikes.sumo_six_node import pilot

    path = Path(pilot.__file__).parent / "results" / "pilot_v1_sumo1.29.0.csv"
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    keys = [(int(r["demand_vph"]), int(r["closure"]), int(r["seed"])) for r in rows]
    assert sorted(keys) == list(product([300, 800, 1400], [0, 1], [1, 2]))
    for r in rows:
        assert r["label"] == "simulated"
        assert r["config_version"] == pilot.CONFIG_VERSION
        assert r["network_version"] == pilot.NETWORK_VERSION
        assert int(r["sim_end_s"]) == pilot.END_S
        assert r["run_status"] == "completed"
        assert int(r["teleport_count"]) == int(r["unfinished"]) == 0
        assert int(r["arrived"]) == int(r["departed"]) == int(r["loaded"]) > 0
        assert int(r["trips_via_detour"]) == int(r["closure"]) * int(r["arrived"])
        assert float(r["mean_total_delay_s"]) == pytest.approx(
            float(r["mean_entry_wait_s"]) + float(r["mean_time_loss_s"])
        )


@pytest.mark.parametrize(
    "loaded, inserted, running, waiting, teleports, length",
    [
        (1, 1, 0, 0, 1, 2100),  # teleport
        (2, 1, 0, 0, 0, 2100),  # loaded != inserted + waiting
        (1, 1, 1, 0, 0, 2100),  # inserted != arrived + running
        (1, 1, 0, 0, 0, 1500),  # direct arrival despite closure
    ],
)
def test_reject_unsafe_run(tmp_path, monkeypatch, loaded, inserted, running, waiting, teleports, length):
    from subprocess import CompletedProcess

    from spikes.sumo_six_node import pilot

    def simulate(cmd, **kwargs):
        (tmp_path / "d300_c1_s1.tripinfo.xml").write_text(
            '<tripinfos><tripinfo arrival="112" duration="100" departDelay="12" '
            f'timeLoss="7" routeLength="{length}"/></tripinfos>'
        )
        (tmp_path / "d300_c1_s1.stats.xml").write_text(
            f'<statistics><vehicles loaded="{loaded}" inserted="{inserted}" '
            f'running="{running}" waiting="{waiting}"/><teleports total="{teleports}"/></statistics>'
        )
        return CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(pilot, "sumo_bin", lambda name: name)
    monkeypatch.setattr(pilot.subprocess, "run", simulate)
    row = pilot.run_one(tmp_path / "closed.net.xml", tmp_path, 300, 1, 1)
    assert row["returncode"] == 0
    assert row["run_status"] == "failed"
