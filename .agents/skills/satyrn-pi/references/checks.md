# Satyrn Pi: checks before a pull request and before a release

## Before a pull request

1. **Allowed** - check for a decision record in this repository first. It has
   none of its own, so the project rule from satyrn.ai/get-involved applies and
   the person submitting owns every line.
2. **Agreed** - the change has human approval. If it is not on the roadmap, the
   team knows it is coming.
3. **Base** - fetched today, right position in the stack, nobody else has a pull
   request for it.
4. **Scope** - one job. Read `git diff <base>...HEAD` and take out anything
   unrelated.
5. **Tests seen failing first**, then all five default checks green, run fresh
   after the last edit.
6. **Integration tests** where processes, paths or grading changed. Name the
   machine they ran on.
7. **Other platforms** - a Windows fix can break macOS and Linux. CI covers
   Linux, so say plainly that macOS was not run.
8. **Docs** - changelog, roadmap row, glossary entry where needed.
9. **Pinned files** untouched: `docs/sdd.md`, `docs/provenance/`, copied suites,
   archived plans.
10. **Nothing private** in the diff or the text: tokens, home folder paths, raw
    runs.
11. **Reviewed** by somebody or something other than the author, with the
    findings fixed.
12. **The submitter has read** the diff and the text, and can explain both.

After it is open: assign @hixi, read the checks, answer every comment. Never
merge your own pull request.

## Before a release

This repository has never been released and the project has not written its
release checks yet. `docs/rules-applicability.md` says they must exist for both
packages before publishing. What is fixed:

- A release is a tag. The tag, `package.json`, `pyproject.toml`, the README
  install lines and a `CHANGELOG.md` section all agree on the version.
- `[Unreleased]` is reconciled with the commits since the last tag.
- Publishing happens from CI with trusted publishing, no person holds a token.
  The `pypi` environment only takes `v*.*.*` tags and needs approval from an
  approver.
- Closing a cycle or a phase does not publish anything.

Open items to check before you rely on any of it: where the release workflow
lives, and how the version is set for PyPI and npm. `package.json` still carries
`"private": true`, which blocks an npm publish.

Proposal until the project writes its own, labelled as a proposal when you raise
it:

1. Every pull request check above, on the exact commit to be tagged.
2. Build both packages (`uv build`, `npm pack --dry-run`) and read the file
   lists. Suites and graders belong in the Python package; no runs or tokens in
   either.
3. Install the built wheel in an empty environment, run `satyrn-pi eval --help`,
   then one Easy run against the pinned server.
4. Do that on Linux, macOS and Windows, or write which were not tested into the
   release notes.
5. Tagging and publishing wait for the maintainers. Never tag, publish or approve
   on their behalf.
