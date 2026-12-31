"""The RQ3 model card must say the same as the saved results and the frozen settings (TT-055)."""

import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CARD = ROOT / "docs/research/RQ3_MODEL_CARD.md"
RESULTS = ROOT / "artifacts/cctv_counting/finetuned"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def card():
    return CARD.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def evaluation():
    return read(RESULTS / "evaluation_test.json")


@pytest.fixture(scope="module")
def versions(evaluation):
    return {version["model_id"]: version["metrics"] for version in [*evaluation["baselines"], evaluation]}


def section(card, title):
    """The table rows below one heading: the first cell, and the other cells without bold and code marks."""
    text = card.split(f"\n## {title}\n")[1].split("\n## ")[0]
    rows = [re.sub(r"[*`]", "", line).strip("| ").split(" | ") for line in text.splitlines() if line.startswith("|")]
    return {row[0].strip(): [cell.strip() for cell in row[1:]] for row in rows}


def value(metrics, name, group=None):
    [found] = [m["value"] for m in metrics if (m["metric"], m.get("group")) == (name, group)]
    return found


def by_type(metrics):
    return sum(m["value"] for m in metrics if m["metric"] == "MAE" and m.get("group", "").startswith("type:"))


def rounded(number, digits):
    return str(Decimal(str(number)).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP))


def test_the_versions_are_compared_with_their_saved_results(card, versions):
    order = ["rf-detr-nano-default", "rf-detr-small-default", "rf-detr-small-tuned", "rf-detr-nano-pettah-A"]
    saved = [versions[model_id] for model_id in order]
    rows = section(card, "Test result")
    assert rows["ml_estimate"] == ["Default Nano", "Default Small", "Tuned Small", "Fine-tuned Nano"]
    assert rows["MAE by type"] == [rounded(by_type(m), 2) for m in saved]
    assert rows["MAE, all vehicles together"] == [rounded(value(m, "MAE"), 2) for m in saved]
    [manual] = {value(m, "manual_total") for m in saved}
    assert rows[f"Vehicles counted (people: {manual})"] == [str(value(m, "detector_total")) for m in saved]
    assert rows["F1, same vehicles found"] == [rounded(100 * value(m, "f1"), 1) + "%" for m in saved]
    assert rows["Speed, frames per second"] == [rounded(value(m, "processing_fps"), 1) for m in saved]


def test_every_vehicle_type_shows_its_saved_result(card, evaluation):
    rows = section(card, "Test result")
    groups = [m["group"] for m in evaluation["metrics"] if m["metric"] == "MAE" and m.get("group", "")[:5] == "type:"]
    assert len(groups) == 6
    for group in groups:
        manual, detected, mae = (
            value(evaluation["metrics"], n, group) for n in ("manual_total", "detector_total", "MAE")
        )
        assert rows[group.removeprefix("type:")] == [str(manual), str(detected), rounded(mae, 2)]


def test_the_text_repeats_the_saved_numbers(card, evaluation, versions):
    text = " ".join(card.split())
    pretrained = min(by_type(baseline["metrics"]) for baseline in evaluation["baselines"])
    assert f"by type from {rounded(pretrained, 2)} to {rounded(by_type(evaluation['metrics']), 2)} vehicles" in text
    run = read(RESULTS / "test_run.json")["results"][evaluation["model_id"]]
    missed, extra = run["manual"] - run["found_both"], run["detector"] - run["found_both"]
    assert (
        f"{missed} vehicles counted by people have no match within 1 second, and {extra} counted by the model" in text
    )
    assert run["called"]["truck"] == {"car": 1} and "one truck, which the model called a car" in text
    assert f"from {len(read(RESULTS / 'trials_A.json')['trials'])} combinations" in text
    repeats = [read(RESULTS / "validation.json")[name]["score"]["types"] for name in ("A", "A-seed2", "A-seed3")]
    errors = [sum(part["mae"] for part in types.values()) for types in repeats]
    assert f"by type from {rounded(min(errors), 1)} to {rounded(max(errors), 1)}." in text


def test_the_settings_and_the_model_file_are_the_frozen_ones(card):
    config = read(ROOT / "cv/configs/pettah-a-finetuned.json")
    settings = {**config["thresholds"], **config["tracker_settings"]}
    rows = section(card, "Settings")
    shown = {name: cells[0] for name, cells in rows.items() if name in settings}
    assert {name: float(number) for name, number in shown.items()} == settings
    model = section(card, "Model")
    assert model["SHA-256 of the file"] == [config["model"]["sha256"]]
    assert "sha256:" + config["model"]["sha256"] == read(RESULTS / "model_manifest.json")["checksum"]
    assert config["model"]["model_id"] in card


def test_the_data_numbers_match_the_labels_and_counts(card):
    rows = section(card, "Data")
    truth = ROOT / "data/ground_truth/team-cctv"
    frames = {name: read(truth / f"boxes_{name}.json")["frames"] for name in ("train", "validation")}
    assert rows["Training"][1] == str(len(frames["train"]))
    assert rows["Validation"][1] == str(len(frames["validation"])) and rows["Test"][1] == "0"
    corrected = sum(f.get("corrected_by") == "AI assistant" for part in frames.values() for f in part)
    assert f"corrected {corrected} of the {sum(map(len, frames.values()))} frames" in card
    assert rows["Validation"][2] == str(read(RESULTS / "validation.json")["A"]["score"]["manual"])
    assert rows["Test"][2] == str(read(RESULTS / "test_run.json")["results"]["rf-detr-nano-pettah-A"]["manual"])


def test_the_limits_are_stated(card):
    limits = " ".join(card.split("\n## Limits\n")[1].split("\n## ")[0].split())
    for words in ("**Same clip.**", "**No vehicle speed.**", "**No number plates and no faces.**", "are not shared"):
        assert words in limits
    assert re.search(r"not a result for a new clip or another road", limits)


def test_every_link_leads_to_a_file(card):
    links = re.findall(r"\]\((?!https?://)([^)#]+)", card)
    assert len(links) >= 10
    assert [link for link in links if not (CARD.parent / link).is_file()] == []
