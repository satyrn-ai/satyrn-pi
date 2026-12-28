"""The eval CLI.

It resolves, prints, gates and records, in that order, and it does nothing else.
Every fact it would otherwise learn from the machine arrives as a probe, so the
default test suite can exercise the whole command without a process or a socket.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Sequence

from . import __version__
from . import session
from . import windows
from .grading import DEFAULT_INTERPRETER, grade, suite_digest
from .records import (
    VERDICT_NAME,
    aggregate_requests,
    job_id,
    job_path,
    read_trials,
    write_job,
    write_run,
    write_verdict,
)
from .resolve import ResolutionError, resolve_pi, resolve_suite, resolve_worker
from .trial import write_trial
from .workspace import PROMPT_NAME, WorkspaceError, prepare

CLI_VERSION = __version__
DEFAULT_BASE_URL = "http://127.0.0.1:8001/v1"
DEFAULT_MODEL = "Mellum2.1-12B-A2.5B-Thinking"
DEFAULT_DEADLINE_SECONDS = 300.0
PEER_PACKAGE = "@earendil-works/pi-coding-agent"

ON_WINDOWS = os.name == "nt"

OK = 0
FAILED = 1
STOPPED = 2
DEFAULT_GRADE_TIMEOUT_SECONDS = 300.0


def peer_range(repo: Path) -> str:
    """The range this package promises an installer, read from the manifest."""
    manifest = json.loads((Path(repo) / "package.json").read_text(encoding="utf-8"))
    return manifest["peerDependencies"][PEER_PACKAGE]


def project_pi(repo: Path) -> Path:
    """The pinned install `npm ci` provides; absent until setup has run."""
    return runnable_pi(Path(repo) / "node_modules" / ".bin" / "pi")


def runnable_pi(shim: Path) -> Path:
    """The file to start: npm links it on POSIX, and only names it on Windows."""
    return windows.shim_target(shim, PEER_PACKAGE, "pi") if ON_WINDOWS else shim


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="satyrn-pi", add_help=True)
    subcommands = parser.add_subparsers(dest="command")
    evaluate = subcommands.add_parser("eval", help="run a suite")
    evaluate.add_argument("--suite", required=True, help="suite name, e.g. basic")
    evaluate.add_argument("--worker", type=Path, default=None, help="explicit worker path")
    evaluate.add_argument("--base-url", default=DEFAULT_BASE_URL, help="OpenAI-compatible base")
    evaluate.add_argument(
        "--deadline",
        type=float,
        default=DEFAULT_DEADLINE_SECONDS,
        help="seconds one Pi session may run before its process group is killed",
    )
    evaluate.add_argument(
        "--grade-timeout",
        type=float,
        default=DEFAULT_GRADE_TIMEOUT_SECONDS,
        help="seconds the graders may run before their process group is killed",
    )
    return parser


def _fail(message: str) -> int:
    print(f"satyrn-pi eval: {message}", file=sys.stderr)
    return STOPPED


def main(argv: Sequence[str], *, probes, runs_root: Path, cwd: Path) -> int:
    try:
        args = _parser().parse_args(list(argv))
    except SystemExit as exit_code:
        return int(exit_code.code or 0)

    if args.command != "eval":
        return _fail("no subcommand: expected eval")
    if not math.isfinite(args.deadline) or args.deadline <= 0:
        return _fail(f"--deadline must be positive seconds, not {args.deadline:g}")
    if not math.isfinite(args.grade_timeout) or args.grade_timeout <= 0:
        return _fail(f"--grade-timeout must be positive seconds, not {args.grade_timeout:g}")

    started = probes.monotonic()
    try:
        worker = resolve_worker(args.worker, probes.installed_worker)
        pi = resolve_pi(
            candidates=probes.pi_candidates,
            version_of=probes.version_of,
            peer_range=peer_range(cwd),
            exists=probes.exists,
        )
        suite_root = Path(probes.suite_root)
        suite = resolve_suite(args.suite, suite_root)
    except ResolutionError as error:
        return _fail(str(error))

    if not probes.server_health(args.base_url):
        return _fail(f"no server answered at {args.base_url}")

    offered = tuple(probes.server_models(args.base_url))
    if DEFAULT_MODEL not in offered:
        listed = ", ".join(offered) or "nothing"
        return _fail(
            f"the server at {args.base_url} does not serve {DEFAULT_MODEL} "
            f"(it lists: {listed}); this is not the pinned llama-server"
        )

    print(f"worker   {worker.version} {worker.path} ({worker.source})")
    print(f"pi       {pi.version} ({'verified' if pi.verified else 'unverified'}, {pi.source})")
    print(f"suite    {suite.name} {suite.version}, {len(suite.tasks)} tasks")
    print(f"server   {args.base_url}")

    identifier = job_id(probes.now())
    path = job_path(Path(runs_root), suite, identifier)
    extension = (Path(worker.path) / worker.entry).resolve()

    write_job(
        path,
        {
            "suite": suite.name,
            "suite_version": suite.version,
            "suite_digest": (
                suite_digest(suite.data.provenance.copied) if suite.data else None
            ),
            "prompt_mode": suite.prompt_mode,
            "task_count": len(suite.tasks),
            "cli_version": CLI_VERSION,
            "repetition_count": 1,
            "worker_path": str(worker.path),
            "worker_entry": worker.entry,
            "worker_version": worker.version,
            "worker_source": worker.source,
            "pi_path": str(pi.path),
            "pi_version": pi.version,
            "pi_verified": pi.verified,
            "pi_source": pi.source,
            "model": DEFAULT_MODEL,
            "base_url": args.base_url,
            "extensions": [str(extension)],
            "deadline_seconds": args.deadline,
            "started_at": identifier.rsplit("-", 1)[0],
        },
    )

    sessions = path / "sessions"
    failures = 0
    stopped = 0
    redactions = 0
    failed_grades = 0
    grading_errors = 0
    graded = 0
    for index, task in enumerate(suite.tasks, start=1):
        trial = path / f"trial-{index:02d}"
        session_id = f"{identifier}-trial-{index:02d}"
        write_trial(
            trial,
            {
                "task": task["id"],
                "status": "prepared",
                "model": DEFAULT_MODEL,
                "worker": str(worker.path),
                "worker_version": worker.version,
                "pi_version": pi.version,
            },
        )
        try:
            workspace = prepare(task, suite_root / f"suite-{suite.name}", trial)
        except WorkspaceError as error:
            return _fail(str(error))

        write_trial(trial, {"status": "running", "session_id": session_id})
        agent_dir = trial / "agent"
        session.write_agent_profile(agent_dir, base_url=args.base_url, model=DEFAULT_MODEL)
        outcome = session.run_session(
            binary=pi.path,
            trial=trial,
            workspace=workspace,
            prompt=(trial / PROMPT_NAME).read_text(encoding="utf-8").strip(),
            session_id=session_id,
            session_dir=sessions,
            agent_dir=agent_dir,
            extensions=[extension],
            model=DEFAULT_MODEL,
            base_env=probes.base_env,
            spawn=probes.spawn,
            clock=probes.monotonic,
            deadline=args.deadline,
        )
        record: dict[str, object] = {
            "status": "stopped" if outcome.stopped else "session-ended",
            "exit_status": outcome.exit_status,
            "elapsed_seconds": outcome.elapsed_seconds,
            "model_requests": outcome.model_requests,
            "trajectory": session.TRAJECTORY_NAME if outcome.trajectory else None,
        }
        if outcome.stopped:
            record["stopped_by"] = "deadline"
        write_trial(trial, record)
        if outcome.stopped:
            stopped += 1
            print(
                f"{trial.name} stopped after {args.deadline:g}s; no further trials started",
                file=sys.stderr,
            )
            break
        if outcome.exit_status != 0:
            failures += 1
            print(f"{trial.name}: Pi exited with status {outcome.exit_status}", file=sys.stderr)
            if outcome.stderr.strip():
                print(outcome.stderr.strip()[-400:], file=sys.stderr)

        if suite.data is None:
            continue
        graders = _graders(suite_root / f"suite-{suite.name}")
        verdict = grade(
            workspace,
            graders=graders,
            expected=suite.data.expected,
            runner=probes.grade_runner,
            timeout=args.grade_timeout,
            suite=suite.name,
            version=suite.version,
            copied=suite.data.provenance.copied,
            prompt_mode=suite.prompt_mode or "",
            base_env=probes.base_env,
        )
        write_verdict(trial, verdict)
        record = {"graded_at": verdict.outcome}
        if verdict.outcome == "graded":
            graded += 1
            write_trial(trial, {"status": "graded", "verdict": VERDICT_NAME})
            if not verdict.passed:
                failed_grades += 1
                print(
                    f"{trial.name}: {len(verdict.missing)} expected checks did not pass",
                    file=sys.stderr,
                )
        elif verdict.outcome == "timed-out":
            stopped += 1
            print(
                f"{trial.name}: grading stopped after {args.grade_timeout:g}s; "
                f"no further trials started",
                file=sys.stderr,
            )
            break
        else:
            grading_errors += 1
            print(f"{trial.name}: the graders did not run", file=sys.stderr)
            break

    records = read_trials(path)
    requests = aggregate_requests(records)
    elapsed = round(probes.monotonic() - started, 3)
    if stopped:
        exit_status, status = STOPPED, "stopped"
    elif grading_errors:
        exit_status, status = FAILED, "grading-error"
    elif failures:
        exit_status, status = STOPPED, "session-ended"
    elif failed_grades:
        exit_status, status = FAILED, "graded"
    else:
        exit_status, status = OK, ("graded" if graded else "session-ended")
    write_run(
        path,
        {
            "status": status,
            "trials": len(records),
            "failures": failures,
            "stopped": stopped,
            "graded": graded,
            "failed_grades": failed_grades,
            "grading_errors": grading_errors,
            "model_requests": requests,
            "elapsed_seconds": elapsed,
            "counts_source": "sessions",
            "exit_status": exit_status,
        },
    )

    print(
        f"sessions {len(records) - stopped} ended, {failures} failed, {stopped} stopped, "
        f"{requests} model requests"
    )
    print(f"records  {path}")
    return exit_status


def installed_worker(cwd: Path) -> Path | None:
    """The worker an installed npm package would supply. P8 makes this real.

    The package's own name is unscoped, so it is checked first; scoped packages
    are the other shape an install can take. Two candidates would need a guess,
    so they stop the run instead of one being chosen by sort order.
    """
    root = Path(cwd) / "node_modules"
    candidates = [root / "satyrn-pi", *sorted(root.glob("@*/*"))]
    found = [
        candidate for candidate in candidates if _declares_worker(candidate / "package.json")
    ]
    if len(found) > 1:
        names = ", ".join(str(candidate) for candidate in found)
        raise ResolutionError(f"two installed workers: {names}; pass --worker")
    return found[0] if found else None


def _declares_worker(manifest: Path) -> bool:
    if not manifest.is_file():
        return False
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    if not isinstance(data, dict):
        return False
    satyrn = data.get("satyrn")
    return isinstance(satyrn, dict) and bool(satyrn.get("worker"))


def version_beside(binary: Path) -> str:
    """Read the version from the manifest the binary belongs to, without running it."""
    start = Path(binary).resolve()
    for parent in start.parents:
        manifest = parent / "package.json"
        if not manifest.is_file():
            continue
        if (parent / "node_modules").is_dir():
            # A manifest with its own installed dependencies is the top of a
            # package. Stop before it: the walk reports what owns the binary,
            # never what owns the directory that happens to hold it. On Windows
            # a temporary directory can sit inside this repository, whose own
            # `package.json` would otherwise answer for a loose file and report
            # this package's version as Pi's.
            break
        try:
            version = json.loads(manifest.read_text(encoding="utf-8")).get("version")
        except json.JSONDecodeError as error:
            raise ResolutionError(f"{manifest} is not valid JSON: {error}") from error
        if isinstance(version, str) and version.strip():
            return version
        raise ResolutionError(f"{manifest} declares no version")
    raise ResolutionError(f"cannot tell {binary}'s version without running it")


def health_url(base_url: str) -> str:
    """The health endpoint of the base URL's origin, whatever path it carries."""
    from urllib.parse import urlsplit

    parts = urlsplit(base_url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ResolutionError(f"not an http(s) base URL: {base_url!r}")
    return f"{parts.scheme}://{parts.netloc}/health"


def server_models(base_url: str) -> tuple[str, ...]:
    """The model names a server offers, so a run cannot record one it never served."""
    import json as _json
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(f"{base_url.rstrip('/')}/models", timeout=5) as response:
            payload = _json.loads(response.read())
    except (urllib.error.URLError, OSError, ValueError):
        return ()
    return tuple(
        entry.get("id", "") for entry in payload.get("data", []) if isinstance(entry, dict)
    )


def server_health(base_url: str) -> bool:
    """A real health check. The URL is built by `health_url`, tested without a socket."""
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(health_url(base_url), timeout=5) as response:
            return response.status == 200
    except (urllib.error.URLError, OSError):
        return False


def kill_group(pid: int) -> None:
    """Kill the group the child leads.

    `start_new_session=True` makes the child a session and group leader, so its
    pid *is* the group id. Looking the group up with `getpgid` would fail on the
    very race this guards: a child that has just been reaped has no pgid, while
    its descendants may still be running.
    """
    import signal

    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


class RealProcess:
    """The one place a child is started.

    It leads its own session, or on Windows its own job, so the deadline and an
    interrupt kill everything it started.
    """

    def __init__(self, argv, cwd: Path, env) -> None:
        import subprocess

        self._process = subprocess.Popen(
            windows.launch_argv(argv) if ON_WINDOWS else list(argv),
            cwd=str(cwd),
            env=dict(env),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        )
        self._job = windows.Job(int(self._process._handle)) if ON_WINDOWS else None

    def communicate(self, timeout: float | None = None) -> tuple[str, str]:
        """Wait, translating the child's timeout into the boundary's own signal."""
        import subprocess

        try:
            return self._process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired as error:
            raise session.TimedOut() from error

    def kill_group(self) -> None:
        """Kill everything the child started, not only the child."""
        if self._job is not None:
            self._job.kill()
        else:
            kill_group(self._process.pid)

    @property
    def exit_status(self) -> int:
        return int(self._process.returncode)


def _graders(suite_dir: Path) -> dict[str, str]:
    """Every grader file as text, keyed by its path inside `graders/`."""
    root = Path(suite_dir) / "graders"
    if not root.is_dir():
        return {}
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def grade_runner(argv, *, cwd, env, timeout):
    """Run the graders as one child, killing its group if it outlives the bound."""
    handle = RealProcess(argv, cwd, env)
    try:
        out, err = handle.communicate(timeout=timeout)
    except session.TimedOut:
        handle.kill_group()
        handle.communicate()
        return -9, "the graders outlived their bound", "timed-out"
    return handle.exit_status, (out or "") + (err or ""), "finished"


class RealProbes:
    """The probes a real run uses. Each one is still just an attribute."""

    def __init__(self, cwd: Path) -> None:
        import os
        import shutil
        from datetime import datetime, timezone

        self.installed_worker = lambda: installed_worker(cwd)
        path_pi = shutil.which("pi")
        self.pi_candidates = [("project", project_pi(cwd))]
        if path_pi:
            self.pi_candidates.append(("path", runnable_pi(Path(path_pi))))
        self.version_of = version_beside
        self.server_health = server_health
        self.server_models = server_models
        self.suite_root = Path(
            os.environ.get("SATYRN_PI_SUITES", Path(__file__).parent / "suites")
        )
        self.now = lambda: datetime.now(timezone.utc)
        self.monotonic = time.monotonic
        self.exists = lambda path: Path(path).is_file()
        self.spawn = RealProcess
        self.grade_runner = grade_runner
        self.base_env = dict(os.environ)


def run() -> int:
    """The console entry: real probes, the repository root, the working directory."""
    cwd = Path.cwd()
    return main(sys.argv[1:], probes=RealProbes(cwd), runs_root=cwd / "runs", cwd=cwd)
