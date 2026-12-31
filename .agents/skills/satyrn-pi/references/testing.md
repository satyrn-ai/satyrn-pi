# Satyrn Pi: setting up and testing

## Set up

```bash
npm ci
uv sync --locked
```

`npm run setup` does the same and then changes your own Pi settings in
`~/.pi/agent/settings.json`. Ask before running it. Node.js 22.19 or newer,
Python 3.12 or newer, and always `uv run` for Python commands.

## The default checks

```bash
npm test
npm run check:docs
uv run pytest
uv run ruff check .
uv run zensical build --strict --clean
```

All five must pass. They are independent, so run them all rather than stopping
at the first failure. They carry no model, no network and no subprocess, and a
check in the suite enforces that: a default test that reaches a model, a socket
or a child process fails the tripwire.

## Writing a test

1. Write the failing test first. Run it and watch it fail for the reason you
   expect.
2. Implement the smallest change that passes it. Run it again.
3. Keep mechanical formatting in its own commit, separate from behaviour.
4. Do not weaken an existing test to make a refactor pass.

A default test injects its dependencies. What you inject for a test is the
extension point; there is no second plugin system. Imports run one way: the
worker never imports the eval package.

## Integration runs

Run them when processes, paths or grading changed. They are separate from the
default suite and they may use real subprocesses.

- Name the machine an integration run happened on.
- A Windows fix can break macOS and Linux. CI covers Linux, so state plainly
  which platforms you did not run.
- Do not report an integration result as a default-check result.

## Docs checks

`npm run check:docs` reports document cap, plan lifecycle, evidence and
vocabulary findings. The same checks run inside the default suite, so a docs
budget breach fails a code pull request too.
