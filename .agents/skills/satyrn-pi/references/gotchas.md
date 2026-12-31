# satyrn-pi: what actually breaks here

Each line comes from a fix commit in this repository or a rule written after a review
found the problem. Read this when you touch the child process, suite data, records or
Windows paths.

## Starting and stopping the child

- **Kill and reap the whole group.** Interrupting a run must kill and reap the child
  group, not just the direct child. A fix commit exists for exactly this: orphaned Pi
  processes survive an interrupted run otherwise. Use `session.py` and `windows.py`;
  do not write your own cleanup.
- **Disable skill discovery in the child.** The measured subject worker loads none of
  the contributor skills. That has to be set explicitly on the child, and the setting
  is a recorded check — a fix commit exists for getting it wrong and for recording the
  real check afterwards. Verify the setting rather than assuming the default.
- **Windows needs a shim.** `windows.py` resolves the Pi entry point to a `.cmd` shim
  target. A POSIX command name does not work there, and `setup.mjs` has a separate
  Windows path for starting npm and Pi. Test Windows behaviour on Windows.

## Suites, pins and provenance

- **Account for every file a suite root carries.** A fix commit exists for missing one.
  When you validate a copied tree, enumerate what the root actually contains; do not
  assume the shape you expect.
- **Record the graders' digests, not the graders.** The record stores a digest of each
  grader. Writing the grader source instead changes the record contract and the replay.
- **Match the preserved form exactly.** Where a record preserves a form — a value, a
  spelling, a structure — the contract is exact. A fix commit exists for a near match.
- **Stop the version walk at the package root.** Walking upward for a version can
  leave the package and pick up an unrelated `package.json`. It is bounded on purpose.

## Line endings and paths

- `.gitattributes` normalises line endings, and a fix commit exists for keeping them the
  same on every platform. If you see CRLF in a tracked text file here, that is a bug to
  fix, not a local quirk to accept.
- Keep `runs/`, `tmp/`, `.venv/` and generated output out of commits and out of checks.

## Tests

- A default test that reaches the network or spawns a process fails
  `default-test-guard.test.mjs`. Rename it as an integration test with its suites named,
  or remove the reach. Do not add an exception to the guard rules for convenience.
- Keep the pinned suites and task fixtures out of lint scope — a chore commit exists for
  that, because generated fixture content is not source you intend to style.

## Documents

- AGENTS.md has a measured 80-line budget and sits at it. Adding a rule here means
  removing one, or moving the detail into a document under `docs/` and linking it.
- Do not edit `docs/sdd.md`, `docs/rules-applicability.md`, `docs/provenance/` or
  `docs/superpowers/` as part of ordinary work: they are shared method and provenance,
  edited only by the change that decides them.
- A retired term in product-facing copy fails `check:docs`. See the table in
  [architecture.md](architecture.md).
