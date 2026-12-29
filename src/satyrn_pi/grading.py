"""Turn a grading run into per-check results, and a run into a verdict.

The judgment here is deliberately thin: a run either happened or it did not, and only the
expected checks decide whether the work passed. Everything that touches the machine — the
temporary copy, the child process, its clock — arrives as an argument or lives in the CLI's
adapters, so the default suite can exercise grading without starting anything.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

PASSED = "PASSED "
FAILED = "FAILED "
RAN = (0, 1)


@dataclass(frozen=True)
class Judgement:
    """What one run says: each expected check, what is missing, and whether it ran."""

    checks: tuple[tuple[str, bool], ...]
    missing: tuple[str, ...]
    checks_ran: bool
    passed: bool


def _key(identifier: str) -> tuple[str, str]:
    """The module's basename and the test name: pytest reports paths relative to its cwd."""
    module, _, test = identifier.partition("::")
    return module.replace("\\", "/").rsplit("/", 1)[-1], test


def reported(output: str) -> dict[tuple[str, str], bool]:
    """Every `PASSED` or `FAILED` line in a `-rA` run, keyed by module basename and test."""
    seen: dict[tuple[str, str], bool] = {}
    for line in output.splitlines():
        for prefix, passed in ((PASSED, True), (FAILED, False)):
            stripped = line.strip()
            if stripped.startswith(prefix):
                identifier = stripped[len(prefix):].strip()
                if "::" in identifier:
                    seen[_key(identifier)] = passed
    return seen


def judge(expected: Sequence[str], output: str, returncode: int) -> Judgement:
    """Judge one run against the expected ids, which are the only checks that count."""
    seen = reported(output)
    checks = tuple((one, seen.get(_key(one), False)) for one in expected)
    missing = tuple(one for one, ok in checks if not ok)
    checks_ran = returncode in RAN
    return Judgement(
        checks=checks,
        missing=missing,
        checks_ran=checks_ran,
        passed=returncode == 0 and checks_ran and not missing,
    )


def suite_digest(copied: Mapping[str, str]) -> str:
    """One hash over a suite's copied set, so a record names the fixtures it graded."""
    payload = "".join(f"{path}\0{digest}\n" for path, digest in sorted(copied.items()))
    return hashlib.sha256(payload.encode()).hexdigest()


def grade_identity(
    *,
    expected: Sequence[str],
    graders: Mapping[str, str],
    settings: Mapping[str, object],
) -> str:
    """Hash what defines the grading rule: the checks, the graders and the stable settings.

    Outcomes and concrete paths are deliberately absent. A failing workspace graded by the
    same graders is the same grade, and two runs in different temporary directories are too.
    """
    canonical = {
        "expected": list(expected),
        "graders": dict(sorted(graders.items())),
        "settings": dict(sorted(settings.items())),
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


DEFAULT_INTERPRETER = (
    "uv", "run", "--project", "{workspace}", "--with", "pytest==8.3.4", "python",
)
FLAGS = ("-m", "pytest")
REPORTING = ("-q", "-rA", "-p", "no:cacheprovider")
COPY_NAME = "grader_tests"
INI_NAME = "pytest.ini"
DROPPED_ENV = ("PYTEST_ADDOPTS", "PYTEST_PLUGINS")
OUTCOMES = ("graded", "timed-out", "grader-error")


@dataclass(frozen=True)
class Verdict:
    """What one grading attempt says, and what it ran under."""

    suite: dict
    grade: dict
    checks: tuple[tuple[str, bool], ...]
    missing: tuple[str, ...]
    outcome: str
    environment: dict
    grader: dict
    passed: bool | None = None


def _environment(workspace: Path, base_env: Mapping[str, str]) -> dict:
    env = {key: value for key, value in base_env.items() if key not in DROPPED_ENV}
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(workspace) if not existing else f"{workspace}{os.pathsep}{existing}"
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    return env


def _argv(interpreter: Sequence[str], copy: Path, workspace: Path) -> list[str]:
    resolved = [one.replace("{workspace}", str(workspace)) for one in interpreter]
    return [
        *resolved,
        *FLAGS,
        str(copy),
        *REPORTING,
        "-c",
        str(copy / INI_NAME),
        "--confcutdir",
        str(copy),
    ]


def grade(
    workspace: Path,
    *,
    graders: Mapping[str, str],
    expected: Sequence[str],
    runner,
    timeout: float,
    suite: str,
    version: str,
    copied: Mapping[str, str],
    prompt_mode: str,
    interpreter: Sequence[str] = DEFAULT_INTERPRETER,
    base_env: Mapping[str, str] | None = None,
    grade_version: str = "inherited/1",
    primary: bool = True,
) -> Verdict:
    """Copy the graders outside the workspace, run them in it, and judge the result."""
    workspace = Path(workspace)
    settings = {
        "interpreter": list(interpreter),
        "flags": [*FLAGS, *REPORTING, "-c", INI_NAME, "--confcutdir", "."],
        "plugin_policy": "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1",
    }
    identity = grade_identity(expected=expected, graders=graders, settings=settings)
    root = Path(tempfile.mkdtemp(prefix="satyrn-graders-"))
    copy = root / COPY_NAME
    try:
        for relative, text in graders.items():
            target = copy / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        argv = _argv(interpreter, copy, workspace)
        env = _environment(workspace, base_env or {})
        returncode, output, ran = runner(argv, cwd=workspace, env=env, timeout=timeout)
        judgement = judge(expected, output, returncode)
        if ran == "timed-out":
            outcome, passed = "timed-out", None
        elif returncode in RAN:
            outcome, passed = "graded", judgement.passed
        else:
            outcome, passed = "grader-error", None
        return Verdict(
            suite={
                "name": suite,
                "version": version,
                "digest": suite_digest(copied),
                "promptMode": prompt_mode,
            },
            grade={"id": f"{suite}/{grade_version}", "primary": primary, "hash": identity},
            checks=judgement.checks,
            missing=judgement.missing,
            outcome=outcome,
            environment={
                "argv": argv,
                "cwd": str(workspace),
                "pythonpath": env["PYTHONPATH"],
                "pytest": {"disablePluginAutoload": "1", "confcutdir": str(copy)},
                "timeout": timeout,
            },
            grader={
                "copiedFrom": str(copy),
                "files": {
                    name: hashlib.sha256(text.encode()).hexdigest()
                    for name, text in sorted(graders.items())
                },
            },
            passed=passed,
        )
    finally:
        shutil.rmtree(root, ignore_errors=True)
