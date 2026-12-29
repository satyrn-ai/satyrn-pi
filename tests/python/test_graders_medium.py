"""Medium's eighteen checks against the two preserved witnesses.

Marked: this is one of the few places in the suite that starts a process. Run it with
`SATYRN_PI_INTEGRATION=1 uv run pytest tests/python/test_graders_medium.py -q`.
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
MEDIUM = SUITES / "suite-medium"

pytestmark = pytest.mark.integration

# Measured with SATYRN_PI_INTEGRATION=1 uv run pytest tests/python/test_graders_medium.py
# -q -k broken against the preserved known-broken tree: the three checks that assert a 303
# redirect. Fifteen of the eighteen still pass, which is what makes the set a property of
# that tree's app.py rather than of the harness.
BROKEN_FAILS = (
    "grader_tests/test_phase3_add.py::test_post_complaint_redirects_to_complaints_board",
    (
        "grader_tests/test_phase4_resolve_reopen.py::"
        "test_resolve_route_marks_complaint_resolved_and_redirects"
    ),
    (
        "grader_tests/test_phase4_resolve_reopen.py::"
        "test_reopen_route_marks_complaint_open_and_redirects"
    ),
)


def _witness(tmp_path: Path, kind: str) -> Path:
    workspace = tmp_path / kind
    shutil.copytree(MEDIUM / "source" / "base", workspace)
    shutil.copytree(MEDIUM / "source" / "fixtures" / kind, workspace, dirs_exist_ok=True)
    return workspace


def _graders() -> dict[str, str]:
    root = MEDIUM / "graders"
    return {
        str(path.relative_to(root)): path.read_text()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _grade(workspace: Path):
    data = load_suite_data(MEDIUM)
    return grade(
        workspace,
        graders=_graders(),
        expected=data.expected,
        runner=grade_runner,
        timeout=600.0,
        suite="medium",
        version="1",
        copied=data.provenance.copied,
        prompt_mode="joined",
        base_env=dict(os.environ),
    )


@pytest.fixture(autouse=True)
def _flag():
    if os.environ.get("SATYRN_PI_INTEGRATION") != "1":
        pytest.skip("set SATYRN_PI_INTEGRATION=1 to run the grader witnesses")


def test_the_known_good_witness_passes_all_eighteen_checks(tmp_path: Path) -> None:
    verdict = _grade(_witness(tmp_path, "known-good"))
    assert verdict.outcome == "graded"
    assert verdict.missing == ()
    assert verdict.passed is True
    assert len(verdict.checks) == 18


def test_the_known_broken_witness_fails_the_measured_checks(tmp_path: Path) -> None:
    verdict = _grade(_witness(tmp_path, "known-broken"))
    assert verdict.outcome == "graded"
    assert verdict.passed is False
    assert tuple(sorted(verdict.missing)) == tuple(sorted(BROKEN_FAILS))
