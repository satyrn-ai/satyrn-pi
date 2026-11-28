"""Turn a grading run into per-check results, and a run into a verdict.

The judgment here is deliberately thin: a run either happened or it did not, and only the
expected checks decide whether the work passed. Everything that touches the machine — the
temporary copy, the child process, its clock — arrives as an argument or lives in the CLI's
adapters, so the default suite can exercise grading without starting anything.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Mapping, Sequence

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
    return module.rsplit("/", 1)[-1], test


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
