# Satyrn Pi

A small local model as a bounded coding worker inside Pi.

**Port status:** the eval CLI resolves a run, prepares each trial's workspace, and
starts one bounded Pi session per task. The worker, remedies, suites, grading and
verdicts are not implemented yet; see [ROADMAP.md](ROADMAP.md).

**Site:** <https://satyrn-ai.github.io/satyrn-pi/> carries the home page and the
glossary. It is built from `docs/index.md` and `docs/glossary.md` by the workflow
in `.github/workflows/site.yml`; every other document in `docs/` is contributor
material and is not published.

## Prerequisites

- Node.js 22.19 or newer
- [uv](https://docs.astral.sh/uv/)
- Pi within this package's peer range `^1.1.0`. The repository pins **1.5.2** as a
  dev dependency, so `npm ci` puts the verified target in `node_modules/.bin/pi`
  and your global Pi stays yours; `latest` has already moved past it, so an
  installed version inside the range is not evidence of a verified one

## Set up

```sh
git clone git@github.com:satyrn-ai/satyrn-pi.git
cd satyrn-pi
npm run setup
```

`npm run setup` runs `npm ci` and `uv sync`, then installs the Superpowers
contributor skills into your user-level Pi configuration
(`~/.pi/agent/settings.json`, or `$PI_CODING_AGENT_DIR` if set) at the pinned
commit `bb92a77741419a4ab5f06e711a283343f1ada0c3` (`v7.0.0`).
That last step changes configuration shared with your other Pi projects: if a
Superpowers entry already exists at a different or unpinned revision, setup
refuses and tells you to re-run with `npm run setup -- --yes` to change it.
See [docs/superpowers/setup.md](docs/superpowers/setup.md).

Then open Pi in the repository; its skills are available to your agent.

## Default checks

The default suites use no model, network or subprocess:

```sh
npm test
npm run check:docs
uv run pytest
uv run ruff check .
```

On Windows, run the Python suite with a temporary directory that Git ignores:

```sh
uv run pytest --basetemp .pytest-tmp
```

pytest names its temporary root after the account that runs it, as
`pytest-of-<user>`, and on Windows it can pick the current directory for that
root. The folder then appears in `git status`, and the weight check counts its
files against the budget in BRIEF.md. `.pytest-tmp/` is git-ignored and skipped
by the weight walk. Setting `TEMP` to a writable directory outside the
repository avoids the same problem, but it changes your whole session for one
test command.

## Where things are

- [AGENTS.md](AGENTS.md) — the rules index to read first
- [BRIEF.md](BRIEF.md) — scope and fixed decisions
- [ROADMAP.md](ROADMAP.md) — feature cycles and current work
- [BACKLOG.md](BACKLOG.md) — deferred work and reopen conditions
- [docs/pathologies.md](docs/pathologies.md) — observed failure shapes and evidence
- [docs/domain.md](docs/domain.md) — components, responsibilities and run boundaries
- [docs/glossary.md](docs/glossary.md) — canonical vocabulary
- [docs/sdd.md](docs/sdd.md) — process, document caps and evidence rules
- [docs/rules-applicability.md](docs/rules-applicability.md) — how the preserved rules apply here
- [docs/superpowers/setup.md](docs/superpowers/setup.md) — Superpowers revision and setup record
