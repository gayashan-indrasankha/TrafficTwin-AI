"""Starter tests: the machine, the version pins and the Git safety rules are set up correctly."""
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MAX_TRACKED_BYTES = 5 * 1024 * 1024


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False
    )


def tracked_files() -> list[str]:
    result = git("ls-files", "-z")
    assert result.returncode == 0, result.stderr
    return [name for name in result.stdout.split("\0") if name]


def is_ignored(path: str) -> bool:
    result = git("check-ignore", "--no-index", "-q", path)
    assert result.returncode in (0, 1), result.stderr
    return result.returncode == 0


def test_python_version_matches_the_pin():
    pinned = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    assert f"{sys.version_info.major}.{sys.version_info.minor}" == pinned
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["requires-python"] == f"=={pinned}.*"


def test_node_version_is_the_same_in_nvmrc_and_package_json():
    pinned = (ROOT / ".nvmrc").read_text(encoding="utf-8").strip()
    package = json.loads((ROOT / "frontend" / "package.json").read_text(encoding="utf-8"))
    assert package["engines"]["node"] == f"{pinned}.x"


def test_python_dependencies_are_pinned_exactly():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    requirements = list(config["project"]["dependencies"])
    for group in config["project"]["optional-dependencies"].values():
        requirements += group
    assert [r for r in requirements if "==" not in r] == []


@pytest.mark.parametrize("path", [
    ".env",
    ".env.local",
    "data/raw/trips.csv",
    "cv/clip.mp4",
    "ml/surrogate/model.joblib",
    "cv/weights.pth",
    "ingestion/observations.parquet",
    "artifacts/surrogate/model.bin",
    "artifacts/surrogate/predictions.csv",
])
def test_private_and_large_files_are_ignored(path):
    assert is_ignored(path)


@pytest.mark.parametrize("path", [
    ".env.example",
    "artifacts/surrogate/manifest.json",
    "artifacts/surrogate/MODEL_CARD.md",
    "data/fixtures/sensors/sample.parquet",
    "data/fixtures/sensors/sample.csv",
])
def test_metadata_and_fixtures_can_be_committed(path):
    assert not is_ignored(path)


def test_no_tracked_file_breaks_the_ignore_rules():
    result = git("ls-files", "--cached", "--ignored", "--exclude-standard")
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == []


def test_no_tracked_file_is_large():
    large = [name for name in tracked_files()
             if (ROOT / name).is_file() and (ROOT / name).stat().st_size > MAX_TRACKED_BYTES]
    assert large == []


def test_env_example_documents_variables_without_values():
    lines = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    variables = dict(line.split("=", 1) for line in lines if line.strip() and not line.startswith("#"))
    assert "TT_DATA_DIR" in variables
    assert {name: value for name, value in variables.items() if value} == {}


def test_claude_md_loads_the_shared_rules():
    assert "@AGENTS.md" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
    assert (ROOT / "AGENTS.md").is_file()
