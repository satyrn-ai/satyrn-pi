"""Easy's four checks against the two preserved witnesses.

Marked: this is the one place in the suite that starts a process and installs the
workspace's dependencies. Run it with `SATYRN_PI_INTEGRATION=1 uv run pytest
tests/python/test_graders_easy.py -q`.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from satyrn_pi.cli import grade_runner
from satyrn_pi.grading import grade
from satyrn_pi.suite_data import load_suite_data

SUITES = Path(__file__).resolve().parents[2] / "src" / "satyrn_pi" / "suites"
EASY = SUITES / "suite-easy"

pytestmark = pytest.mark.integration

LANGUAGE = "grader_tests/test_phase1_home.py::test_home_html_element_declares_english_language"


def _witness(tmp_path: Path, kind: str) -> Path:
    """The suite's base with one witness's files over it, as a trial would build it."""
    workspace = tmp_path / kind
    shutil.copytree(EASY / "source" / "base", workspace)
    shutil.copytree(EASY / "source" / "fixtures" / kind, workspace, dirs_exist_ok=True)
    return workspace


def _graders() -> dict[str, str]:
    root = EASY / "graders"
    return {
        str(path.relative_to(root)): path.read_text()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _grade(workspace: Path):
    data = load_suite_data(EASY)
    return grade(
        workspace,
        graders=_graders(),
        expected=data.expected,
        runner=grade_runner,
        timeout=600.0,
        suite="easy",
        version="1",
        copied=data.provenance.copied,
        prompt_mode="joined",
        base_env=dict(os.environ),
    )


@pytest.fixture(autouse=True)
def _flag():
    if os.environ.get("SATYRN_PI_INTEGRATION") != "1":
        pytest.skip("set SATYRN_PI_INTEGRATION=1 to run the grader witnesses")


def test_the_known_good_witness_passes_all_four_checks(tmp_path: Path) -> None:
    verdict = _grade(_witness(tmp_path, "known-good"))
    assert verdict.outcome == "graded"
    assert verdict.missing == ()
    assert verdict.passed is True
    assert [one for one, _ in verdict.checks] == list(load_suite_data(EASY).expected)


def test_the_known_broken_witness_fails_only_the_language_check(tmp_path: Path) -> None:
    verdict = _grade(_witness(tmp_path, "known-broken"))
    assert verdict.outcome == "graded"
    assert verdict.passed is False
    assert list(verdict.missing) == [LANGUAGE]
