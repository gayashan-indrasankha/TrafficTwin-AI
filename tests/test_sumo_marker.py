"""Tests marked `sumo` run when SUMO is installed and are skipped, with a reason, when it is not."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest_plugins = ["pytester"]

CONFTEST = Path(__file__).with_name("conftest.py").read_text(encoding="utf-8")
PROGRAM = "sumo.exe" if os.name == "nt" else "sumo"


@pytest.mark.parametrize("found, expected", [
    (None, {"passed": 1, "skipped": 1}),
    ("/opt/sumo/bin/sumo", {"passed": 2}),
])
def test_only_marked_tests_depend_on_sumo(pytester, found, expected):
    pytester.makeconftest(f"{CONFTEST}\n\ndef find_sumo():\n    return {found!r}\n")
    pytester.makepyprojecttoml('[tool.pytest.ini_options]\nmarkers = ["sumo: needs SUMO"]\n')
    pytester.makepyfile("""
        import pytest

        @pytest.mark.sumo
        def test_with_sumo():
            pass

        def test_without_sumo():
            pass
    """)
    result = pytester.runpytest("-rs")
    result.assert_outcomes(**expected)
    if found is None:
        result.stdout.fnmatch_lines(["SKIPPED*SUMO is not installed*"])


@pytest.fixture
def no_sumo(tmp_path, monkeypatch):
    """Hide any real SUMO on this computer, so the next two tests give the same result everywhere."""
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    monkeypatch.setenv("PATH", str(tmp_path))


def test_sumo_is_missing_when_it_is_not_installed(no_sumo, request):
    assert request.getfixturevalue("sumo_program") is None


def test_sumo_on_the_path_is_found(no_sumo, tmp_path, request):
    program = tmp_path / PROGRAM
    program.touch(mode=0o755)
    assert Path(request.getfixturevalue("sumo_program")) == program


def test_sumo_package_is_found(tmp_path, monkeypatch, request):
    program = tmp_path / "sumo" / "bin" / PROGRAM
    program.parent.mkdir(parents=True)
    (tmp_path / "sumo" / "__init__.py").touch()
    program.touch()
    monkeypatch.delitem(sys.modules, "sumo", raising=False)
    monkeypatch.syspath_prepend(tmp_path)
    assert Path(request.getfixturevalue("sumo_program")) == program


@pytest.mark.sumo
def test_installed_sumo_is_the_project_version(sumo_program):
    result = subprocess.run([sumo_program, "--version"], capture_output=True, text=True, timeout=60, check=True)
    assert "sumo 1.29." in result.stdout.splitlines()[0]
