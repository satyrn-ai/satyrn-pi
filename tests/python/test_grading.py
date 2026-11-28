"""Judging a grading run: what pytest reported, and what it means."""

import pytest

from satyrn_pi.grading import Judgement, judge, reported

HOME = "grader_tests/test_phase1_home.py"
RETURNS_200 = f"{HOME}::test_home_still_returns_200_and_tagline"
DOCTYPE = f"{HOME}::test_home_has_html5_doctype"
LANGUAGE = f"{HOME}::test_home_html_element_declares_english_language"
NAVIGATION = f"{HOME}::test_home_still_has_navigation_links"
ALL_FOUR = (RETURNS_200, DOCTYPE, LANGUAGE, NAVIGATION)
COPIED = "../../tmp/x/grader_tests/test_phase1_home.py"


def test_the_pinned_ids_are_the_four_checks():
    assert len(ALL_FOUR) == 4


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
