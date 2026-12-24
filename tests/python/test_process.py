"""The real child process: its text, and a kill that reaches what it left behind."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

from satyrn_pi import cli, session

BEAT = """import pathlib, sys, time
while True:
    pathlib.Path(sys.argv[1]).write_text(str(time.time()))
    time.sleep(0.05)
"""
LAUNCH = """import os, sys
os.spawnv(os.P_NOWAIT, sys.executable, [sys.executable, *sys.argv[1:]])
"""


@pytest.fixture(autouse=True)
def _flag():
    if os.environ.get("SATYRN_PI_INTEGRATION") != "1":
        pytest.skip("set SATYRN_PI_INTEGRATION=1 to start real processes")


def test_a_childs_output_is_read_as_utf8(tmp_path: Path) -> None:
    code = "import sys; sys.stdout.buffer.write('caf\\u00e9 \\u2713'.encode())"
    child = cli.RealProcess([sys.executable, "-c", code], tmp_path, os.environ)
    assert child.communicate(timeout=30)[0] == "café ✓"
    assert child.exit_status == 0


def test_the_kill_reaches_a_descendant_whose_parent_has_gone(tmp_path: Path) -> None:
    """An agent can leave a server running. It holds the pipes, so the wait outlives Pi."""
    beat = tmp_path / "beat"
    script = tmp_path / "beat.py"
    script.write_text(BEAT, encoding="utf-8")
    argv = [sys.executable, "-c", LAUNCH, str(script), str(beat)]
    child = cli.RealProcess(argv, tmp_path, os.environ)
    try:
        with pytest.raises(session.TimedOut):
            child.communicate(timeout=3)
        assert beat.is_file()
    finally:
        child.kill_group()
    child.communicate(timeout=10)
    last = beat.read_text(encoding="utf-8")
    time.sleep(0.5)
    assert beat.read_text(encoding="utf-8") == last
