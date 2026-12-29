"""Judging a grading run: what pytest reported, and what it means."""

import json
import os

import pytest

from satyrn_pi.grading import judge, reported

HOME = "grader_tests/test_phase1_home.py"
RETURNS_200 = f"{HOME}::test_home_still_returns_200_and_tagline"
DOCTYPE = f"{HOME}::test_home_has_html5_doctype"
LANGUAGE = f"{HOME}::test_home_html_element_declares_english_language"
NAVIGATION = f"{HOME}::test_home_still_has_navigation_links"
ALL_FOUR = (RETURNS_200, DOCTYPE, LANGUAGE, NAVIGATION)
COPIED = "../../tmp/x/grader_tests/test_phase1_home.py"


def test_the_pinned_ids_are_the_four_checks():
    assert len(ALL_FOUR) == 4


def test_a_path_reported_with_backslashes_matches_too():
    windows = COPIED.replace("/", "\\")
    judgement = judge((RETURNS_200,), f"PASSED {windows}::{RETURNS_200.split('::')[1]}\n", 0)
    assert judgement.missing == ()
    assert judgement.passed is True


def test_a_reported_path_matches_by_its_module_basename():
    output = f"PASSED {COPIED}::test_home_still_returns_200_and_tagline\n"
    judgement = judge((RETURNS_200,), output, 0)
    assert judgement.checks == ((RETURNS_200, True),)
    assert judgement.missing == ()
    assert judgement.checks_ran is True
    assert judgement.passed is True


def test_a_failed_line_leaves_its_id_missing():
    output = f"FAILED {COPIED}::test_home_has_html5_doctype\n"
    judgement = judge((DOCTYPE,), output, 1)
    assert judgement.checks == ((DOCTYPE, False),)
    assert judgement.missing == (DOCTYPE,)
    assert judgement.checks_ran is True
    assert judgement.passed is False


def test_a_line_outside_the_expected_list_does_not_enter_the_checks():
    output = (
        f"PASSED {COPIED}::test_home_still_returns_200_and_tagline\n"
        "FAILED ../../tmp/x/grader_tests/test_phase9_extra.py::test_something\n"
    )
    judgement = judge((RETURNS_200,), output, 1)
    assert judgement.checks == ((RETURNS_200, True),)
    assert judgement.missing == ()
    assert judgement.passed is False


def test_every_expected_id_passes_together():
    output = "".join(
        f"PASSED {COPIED}::{one.split('::')[1]}\n" for one in ALL_FOUR
    )
    judgement = judge(ALL_FOUR, output, 0)
    assert judgement.missing == ()
    assert judgement.passed is True


@pytest.mark.parametrize("returncode", [2, 3, 4, 5])
def test_a_run_that_did_not_happen_did_not_pass(returncode):
    judgement = judge(ALL_FOUR, "", returncode)
    assert judgement.checks_ran is False
    assert judgement.passed is False
    assert judgement.missing == ALL_FOUR


def test_reported_reads_only_pass_and_fail_lines():
    output = (
        "=========================== short test summary info ============================\n"
        f"PASSED {COPIED}::test_home_has_html5_doctype\n"
        "1 passed, 1 warning in 0.26s\n"
    )
    assert reported(output) == {("test_phase1_home.py", "test_home_has_html5_doctype"): True}


import inspect

from satyrn_pi.grading import grade_identity, suite_digest

GRADERS = {"test_phase1_home.py": "assert True\n", "_contract.py": "TAGLINE = 'x'\n"}
SETTINGS = {
    "interpreter": "uv run --project {workspace} --with pytest==8.3.4 python -m pytest",
    "flags": ["-q", "-rA", "-p", "no:cacheprovider"],
    "plugin_policy": "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1",
}


def test_the_same_inputs_give_the_same_identity():
    one = grade_identity(expected=ALL_FOUR, graders=GRADERS, settings=SETTINGS)
    two = grade_identity(expected=ALL_FOUR, graders=dict(GRADERS), settings=dict(SETTINGS))
    assert one == two


def test_a_changed_grader_changes_the_identity():
    changed = {**GRADERS, "test_phase1_home.py": "assert False\n"}
    assert grade_identity(expected=ALL_FOUR, graders=changed, settings=SETTINGS) != grade_identity(
        expected=ALL_FOUR, graders=GRADERS, settings=SETTINGS
    )


def test_reordering_the_expected_ids_changes_the_identity():
    reordered = tuple(reversed(ALL_FOUR))
    assert grade_identity(expected=reordered, graders=GRADERS, settings=SETTINGS) != grade_identity(
        expected=ALL_FOUR, graders=GRADERS, settings=SETTINGS
    )


def test_the_identity_takes_no_outcome_and_no_environment():
    parameters = set(inspect.signature(grade_identity).parameters)
    assert parameters == {"expected", "graders", "settings"}


def test_a_suite_digest_ignores_the_order_of_the_copied_map():
    one = suite_digest({"base/app.py": "a" * 64, "expected.json": "b" * 64})
    two = suite_digest({"expected.json": "b" * 64, "base/app.py": "a" * 64})
    assert one == two
    assert suite_digest({"base/app.py": "a" * 64, "expected.json": "c" * 64}) != one


from pathlib import Path

from satyrn_pi.grading import grade

GRADER_FILES = {
    "pytest.ini": "[pytest]\n",
    "test_phase1_home.py": "def test_home_has_html5_doctype():\n    assert True\n",
}
MANIFEST = {"base/app.py": "a" * 64, "expected.json": "b" * 64}


class RecordingRunner:
    def __init__(self, returncode=0, output="", outcome="finished"):
        self.returncode, self.output, self.outcome = returncode, output, outcome
        self.calls = []

    def __call__(self, argv, cwd, env, timeout):
        self.calls.append({"argv": list(argv), "cwd": Path(cwd), "env": dict(env),
                           "timeout": timeout})
        return self.returncode, self.output, self.outcome


def all_passed():
    return "".join(f"PASSED ../../tmp/x/grader_tests/test_phase1_home.py::{one.split('::')[1]}\n"
                   for one in ALL_FOUR)


def grade_with(tmp_path, runner, **overrides):
    workspace = tmp_path / "workspace"
    workspace.mkdir(exist_ok=True)
    arguments = {
        "graders": GRADER_FILES,
        "expected": ALL_FOUR,
        "runner": runner,
        "timeout": 300.0,
        "base_env": {
            "PYTEST_ADDOPTS": "-k nothing",
            "PYTEST_PLUGINS": "evil",
            "PATH": "/usr/bin",
        },
        "suite": "easy",
        "version": "1",
        "copied": MANIFEST,
        "prompt_mode": "joined",
    }
    arguments.update(overrides)
    return grade(workspace, **arguments)


def test_a_passing_run_is_graded_and_passed(tmp_path):
    verdict = grade_with(tmp_path, RecordingRunner(output=all_passed()))
    assert verdict.outcome == "graded"
    assert verdict.passed is True
    assert verdict.missing == ()
    assert verdict.suite["digest"] == suite_digest(MANIFEST)
    assert verdict.suite["promptMode"] == "joined"
    assert verdict.grade["id"] == "easy/inherited/1"
    assert verdict.grade["primary"] is True


def test_a_subset_leaves_the_rest_missing_and_unpassed(tmp_path):
    output = "".join(f"PASSED ../../x/grader_tests/test_phase1_home.py::{one.split('::')[1]}\n"
                     for one in ALL_FOUR[:2])
    verdict = grade_with(tmp_path, RecordingRunner(returncode=1, output=output))
    assert verdict.outcome == "graded"
    assert verdict.passed is False
    assert set(verdict.missing) == set(ALL_FOUR[2:])


def test_a_timeout_is_its_own_outcome_with_no_passed(tmp_path):
    verdict = grade_with(tmp_path, RecordingRunner(outcome="timed-out"))
    assert verdict.outcome == "timed-out"
    assert verdict.passed is None
    assert set(verdict.missing) == set(ALL_FOUR)


def test_a_collection_error_is_a_grader_error(tmp_path):
    verdict = grade_with(tmp_path, RecordingRunner(returncode=2, output="1 error during collection"))
    assert verdict.outcome == "grader-error"
    assert verdict.passed is None


def test_the_run_happens_outside_the_workspace_in_the_workspace_cwd(tmp_path):
    runner = RecordingRunner(output=all_passed())
    grade_with(tmp_path, runner)
    call = runner.calls[0]
    assert call["cwd"] == tmp_path / "workspace"
    copy = [one for one in call["argv"] if one.endswith("grader_tests")]
    assert copy, call["argv"]
    assert tmp_path / "workspace" not in Path(copy[0]).parents
    assert "grader_tests" in Path(copy[0]).parts


def test_the_argv_and_environment_carry_the_isolation(tmp_path):
    runner = RecordingRunner(output=all_passed())
    grade_with(tmp_path, runner)
    argv, env = runner.calls[0]["argv"], runner.calls[0]["env"]
    assert "-c" in argv and any(one.endswith("pytest.ini") for one in argv)
    assert "--confcutdir" in argv
    assert "-p" in argv and "no:cacheprovider" in argv
    assert env["PYTHONPATH"].split(os.pathsep)[0] == str(tmp_path / "workspace")
    assert "PYTEST_ADDOPTS" not in env and "PYTEST_PLUGINS" not in env
    assert env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] == "1"
    assert env["PATH"] == "/usr/bin"


def test_the_copy_is_removed_and_the_workspace_untouched(tmp_path):
    runner = RecordingRunner(output=all_passed())
    grade_with(tmp_path, runner)
    copy = Path(next(one for one in runner.calls[0]["argv"] if one.endswith("grader_tests")))
    assert not copy.exists()
    assert list((tmp_path / "workspace").iterdir()) == []


def test_an_identity_is_stable_across_two_identical_runs(tmp_path):
    first = grade_with(tmp_path, RecordingRunner(output=all_passed()))
    second = grade_with(tmp_path, RecordingRunner(output=all_passed()))
    assert first.grade["hash"] == second.grade["hash"]


def test_the_verdict_records_grader_hashes_not_their_source(tmp_path):
    runner = RecordingRunner(output=all_passed())
    verdict = grade_with(tmp_path, runner)
    for name, digest in verdict.grader["files"].items():
        assert len(digest) == 64 and set(digest) <= set("0123456789abcdef"), name
    baked = json.dumps(verdict.grader)
    assert "assert True" not in baked, "a verdict must not embed the graders it ran"
