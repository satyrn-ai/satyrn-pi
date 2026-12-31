# satyrn-pi: how this repository is built

Read this before you change code, so you put the change where it belongs.

## Two languages, one narrow seam

The repository is a Node.js package with a Python package inside it.

```
package.json            npm@11.5.2, private, type: module; scripts setup | test | check:docs
scripts/                Node side: setup.mjs plus the documentation and structure gates
src/satyrn_pi/          Python side, 3.13+ only, zero runtime dependencies
tests/*.test.mjs        Node tests, run by node --test
tests/python/           Python tests, run by unittest through scripts/run_python_tests.py
```

Node owns the contract and the gate: installation, version resolution, suite
copying, and every documentation and structure check. Python owns the trial:
starting a worker, collecting what it left behind, grading it, writing the record.
The seam is one command — `scripts/run_python_tests.py` starts `python -m unittest`.

Python must not import Node code, and Node must not reimplement a trial. The
direction is enforced by `scripts/import-direction.mjs`, so a crossed seam fails a
check rather than starting an argument.

## The Python modules and what each one owns

| Module | Lines | What it owns |
|---|---|---|
| `cli.py` | 516 | Argument parsing, run orchestration, the report. The only entry point. |
| `session.py` | 213 | Starts the Pi child for one trial and collects what it left behind. |
| `resolve.py` | 213 | Resolves the suite and its pinned revision; owns the `Suite` type. |
| `grading.py` | 211 | Turns a grading run into per-check results, and a run into a verdict. |
| `workspace.py` | 154 | The trial workspace: what the child sees and where it writes. |
| `suite_data.py` | 146 | Validates a suite's copied tree, its provenance and its expected checks. |
| `records.py` | 82 | Writes the records a job leaves behind, including the job id. |
| `windows.py` | 82 | What Windows needs to start Pi and to stop everything Pi started. |
| `trial.py` | 43 | The trial record, replaced whole at each boundary. |

`records.py` owns `job_id()` and `job_path()`. If you need a job identifier or a run
directory, call them; do not build one inline.

## The Node scripts and which gate is which

| Script | Gate |
|---|---|
| `setup.mjs` | Installs Pi at the pinned version, writes the shim and `pi-revision.json` |
| `doc-checks.mjs` | Runs `check:docs`: budgets, links, lifecycle, caps, vocabulary, retired terms, published pages, word counts |
| `import-direction.mjs` | Python may not import Node; Node may not reimplement a trial |
| `reference-pins.mjs` | External references carry a commit and a date |
| `published-pages.mjs` | Every page in `docs/` is reachable from navigation |
| `retired-terms.mjs` | Product-facing scan scope for retired vocabulary |
| `doc-budgets.mjs` | Per-file line budgets, including AGENTS.md at 80 lines |
| `repo-weight.mjs` | Repository size against its cap |
| `default-test-guard.test.mjs` | Default tests may not reach the network (see below) |

## Vocabulary is a gate, not a preference

`scripts/retired-terms.mjs` freezes six retired terms and what to say instead:

| Retired | Say instead |
|---|---|
| stage | Vanilla, Base, Easy, Medium or Hard, or "preset" |
| floor | Vanilla or baseline |
| remedy unit | remedy |
| tier | preset, or name the task collection or integration tests |
| ladder | source mapping only; name the eval package or suite |
| rung | source mapping only; name the task or cycle |

The scan covers `README.md`, `AGENTS.md`, `BACKLOG.md` and `docs/`, and deliberately
excludes `docs/sdd.md`, `docs/rules-applicability.md`, `docs/superpowers` and
`docs/provenance` — those records legitimately name the old concepts. Do not add a
retired term to product-facing copy, and do not widen the exclusion list to dodge a
finding.

## The default-test network guard

`scripts/default-test-rules.json` is what `default-test-guard.test.mjs` reads:

```json
{
  "jsModules": ["child_process", "net", "http", "https", "http2", "dgram", "tls"],
  "jsCalls": ["fetch"],
  "pythonModules": ["subprocess", "socket", "urllib", "http", "requests", "httpx", "aiohttp"],
  "pythonCalls": ["os.system", "os.popen"]
}
```

A default test may not reach the network or spawn a process. A test that needs it is
an integration test: name it `integration:<what-it-verifies>`, list the suites it
covers, and keep it out of the default run.

## Where a change goes

| You are changing | Goes in | Also read |
|---|---|---|
| Trial lifecycle or grading | `src/satyrn_pi/` + a test in `tests/python/` | [testing.md](testing.md), [gotchas.md](gotchas.md) |
| Suite data or provenance | `suite_data.py`, `resolve.py` | [gotchas.md](gotchas.md) |
| Windows launch or teardown | `windows.py` + `tests/python/test_windows.py` | [gotchas.md](gotchas.md) |
| Installation, pinning, gates | `scripts/` + a test in `tests/` | [checks.md](checks.md) |
| A document | its cycle directory under `docs/` | [process.md](process.md), [code-style.md](code-style.md) |
