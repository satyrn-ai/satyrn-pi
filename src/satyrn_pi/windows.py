"""What Windows needs to start Pi and to stop everything Pi started.

npm installs Pi as a shell script, a `.cmd` and a `.ps1`. Windows cannot start the
first, and the second cuts a prompt at its first line break, so Pi starts through
`node` with its entry script. Windows has no process groups either: a job object
holds the child and its descendants, whether or not the child is still running.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

SCRIPTS = (".js", ".mjs", ".cjs")


def shim_target(shim: Path, package: str, command: str) -> Path:
    """The entry script npm's shim would run, or the shim itself when that is not known.

    A project's shims sit in `node_modules/.bin`, a global install's beside `node_modules`.
    """
    here = Path(shim).parent
    for modules in (here.parent, here / "node_modules"):
        root = modules / package
        try:
            manifest = json.loads((root / "package.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        declared = manifest.get("bin") if isinstance(manifest, dict) else None
        entry = declared.get(command) if isinstance(declared, dict) else declared
        if isinstance(entry, str) and (root / entry).is_file():
            return (root / entry).resolve()
    return Path(shim)


def launch_argv(argv: Sequence[str]) -> list[str]:
    """Windows ignores a script's first line, so a script needs `node` named for it."""
    argv = list(argv)
    return ["node", *argv] if argv[0].lower().endswith(SCRIPTS) else argv


class Job:
    """A job object: every process the child starts joins it and dies with it.

    The child joins just after it starts. Anything it started before that would be
    missed, but Node and uv take far longer to start than the call that adds them.
    """

    def __init__(self, process_handle: int) -> None:
        import ctypes
        from ctypes import wintypes

        self._error = lambda: ctypes.WinError(ctypes.get_last_error())
        self._kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self._kernel.CreateJobObjectW.argtypes = (wintypes.LPVOID, wintypes.LPCWSTR)
        self._kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self._kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
        self._kernel.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
        self._kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        self._handle = self._kernel.CreateJobObjectW(None, None)
        if not self._handle:
            raise self._error()
        if not self._kernel.AssignProcessToJobObject(self._handle, process_handle):
            error = self._error()
            self.close()
            raise error

    def kill(self) -> None:
        if not self._kernel.TerminateJobObject(self._handle, 1):
            raise self._error()

    def close(self) -> None:
        """Release the handle. Processes still in the job keep running."""
        if self._handle:
            self._kernel.CloseHandle(self._handle)
            self._handle = None

    def __del__(self) -> None:
        if getattr(self, "_handle", None):
            self.close()
