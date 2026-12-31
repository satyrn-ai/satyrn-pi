# Satyrn Pi: code and comment style

## Comments

An imperative, then what breaks, then the issue number.

```python
# Don't hand back a keyword for a quoted token, or a C string like "DATABASE"
# starts a gpre statement (#791).
```

One comment says one thing. Do not restate what the next line plainly does. A
comment that names a bug carries the issue number so a reader can find the
record.

## Python

- `uv run` for every Python command; no second environment.
- Type hints on public functions. Precise types over `Any`.
- Ruff's default rules, with lint scope kept off pinned suites and task
  fixtures. Run `uv run ruff check .` before you commit.
- No broad per-file ignores and no blanket suppression comments. A suppression
  is narrow, specific, and justified by a real checker limitation or a project
  contract. Do not change public behaviour to satisfy a linter.

## JavaScript

- Node.js 22.19 or newer, plain ESM in the existing style of the file you edit.
- Tests are `.test.mjs` next to what they cover, and `npm test` finds them.
- No new dependency for a small piece of work. A framework arrives when three
  concrete cases need the same shape, not before.

## Structure

- Imports run one way: the worker never imports the eval package.
- What you inject for a test is the extension point. There is no second plugin
  system.
- Keep runtime code, remedies and eval execution inside the cycle that owns them
  on `ROADMAP.md`.
