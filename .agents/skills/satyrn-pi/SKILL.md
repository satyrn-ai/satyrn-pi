---
name: satyrn-pi
description: "Required for any work in the Satyrn Pi repository. Covers the cycle process, document budgets, the five default checks, integration runs, files that must not be edited, product vocabulary, and what a pull request must contain. Use whenever the task changes code, tests, docs or configuration here, plans a cycle on ROADMAP.md, or prepares a pull request or release."
---

# 🪐 Satyrn Pi: how work happens here

Load this skill before you change anything in the repository. `AGENTS.md` is the
index and it wins when this skill and it differ. Then read, in order:

1. `BRIEF.md` — scope and fixed decisions.
2. `docs/rules-applicability.md` — how the preserved source rules map onto this port.
3. `docs/sdd.md` — the preserved process, caps and close checklist.
4. `ROADMAP.md` — the current cycle in `## Now`, and the rows.

Where the preserved wording and this port disagree, BRIEF's fixed decisions and
the applicability mappings govern. Explicit user instructions come first.

`docs/provenance/` holds verbatim source documents. They are evidence for the
port, not active rules here.

## No decision record of its own yet

This repository has no ADR directory. The rule it inherits comes from
satyrn.ai/get-involved: AI-assisted work is welcome, and the person submitting
owns every line and has read it before reviewers do. satyrn-agent ADR 0002 is
the strictest model policy in the workspace, and this repository has not stated
its own. Look for a new decision record before you rely on that reading.

## The cycle

Every change runs brainstorm → spec → plan → execute → review/close, sized to
the change. Get human approval before implementation.

- A phase holds cycles. Each cycle ships one bounded deliverable or explicitly
  named infrastructure. `ROADMAP.md` has a row for each: Ships, Excludes, Status.
- A pull request opens when the cycle has its deliverable. A plan with nothing
  behind it is not a pull request.
- Plans carry front matter (`phase`, `feature_cycle`, `cycle`, `lifecycle`) and a
  `## Result` only at close.
- A tangent goes to `BACKLOG.md` with a "Reopen when", never into the current cycle.

| Record | Path |
|---|---|
| Spec | `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` |
| Plan | `docs/superpowers/plans/YYYY-MM-DD-<topic>.md` |
| Research | `docs/superpowers/research/` |

## Checks, run fresh after your last edit

```bash
npm test
uv run pytest
uv run ruff check .
```

Default tests use no model, no network and no subprocess. The default-test
tripwire and the one-way import check run in `npm test`, with the Python side of
the tripwire in `pytest`. Show every new test failing before the code that
passes it.

Run `npm run check:docs` for cap, lifecycle, evidence and vocabulary findings;
the same checks run in the default suite. Run integration tests when processes,
paths or grading changed, name the machine they ran on, and say plainly which
platforms you did not run.

## Files that must not be edited

- `docs/sdd.md` — the preserved process. A dated correction belongs in the
  document that supersedes it.
- `docs/provenance/` — verbatim source evidence for the port.
- Pinned suites and task fixtures stay out of lint scope.

Runtime code, remedies, eval execution and measurement claims belong to their
named cycles on `ROADMAP.md`. Do not claim a planned component exists.

## Contributor skills stay off the worker

Contributor skills, including this one, are for contributors. The subject worker
loads none of them. A skill that reaches the worker changes what is measured.

## Never publish private data

Do not put personal information, network detail or credential material in a repository,
a pull request, an issue, a commit message or a comment. That covers account names and home
paths, hostnames, private addresses, ports, keys and tokens. Report a finding by its effect,
not by the value that exposes it: say "the endpoint answered on a private port", not the
address. Redact before you commit, not after a reviewer asks.

Your agent may print your home path, hostname, model route or a key while answering an unrelated question. Read every output before you paste or commit it.
## Read next

| Task | File |
|---|---|
| Where a change goes, which module owns what, the Node/Python seam, the vocabulary gate | [references/architecture.md](references/architecture.md) |
| Before touching the child process, suite data, records or Windows paths | [references/gotchas.md](references/gotchas.md) |
| Document budgets, stacked branches, base branch choice | [references/process.md](references/process.md) |
| Setting up, writing a test, running the suites and integration runs | [references/testing.md](references/testing.md) |
| Before you open a pull request or tag a release | [references/checks.md](references/checks.md) |
| Writing Python or JavaScript, and comments | [references/code-style.md](references/code-style.md) |
| Commit messages, pull request bodies, issues and review replies | [references/submissions.md](references/submissions.md) |
| Choosing a model or agent, adding a commit trailer | [references/model-policy.md](references/model-policy.md) |
