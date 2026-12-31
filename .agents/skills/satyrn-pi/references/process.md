# Satyrn Pi: process, budgets and branches

## Document budgets

| Record | Budget |
|---|---|
| Spec | 150 lines, opening with a reviewer brief of at most 30 |
| Plan | 250 lines, a quarter of it code at most |
| `AGENTS.md` | 80 lines |
| `ROADMAP.md` | 400 lines; Ships and Excludes 900 characters, Status 1,000 |
| Backlog entry | 1,200 characters |

Over budget means split the cycle or link evidence. Never delete reasoning to
fit a number. A decision that would otherwise be lost moves to the spec's
`## Decisions` section. `docs/sdd.md` keeps the original preserved caps and does
not change; these budgets tighten them for new work.

Rationale beyond the reviewer brief links to a research note.

## Choosing a base branch

Fetch before you branch, and check what is already merged:

```bash
git fetch origin
gh pr list -R satyrn-ai/satyrn-pi --json number,title,baseRefName,headRefName,reviewDecision
```

- Pick a base nobody else has a pull request for.
- A fix belongs on the branch that introduced the code, or on top of the stack
  when it crosses several branches.
- Never push to somebody else's branch without asking.
- When the base is not `main`, the first line of the pull request says what it
  is based on and which pull request to review first.

Stacked pull requests sit in order: a cycle's branch bases on the one below it,
so read the stack before you add to it.

## Vocabulary

`docs/glossary.md` is the product vocabulary, capped at the budget recorded
there. Use its words for the product's things and do not invent a synonym for a
defined term. Contributor-process terms are defined where they are used and do
not enter the product glossary.

The published site keeps only the pages that `zensical.toml` lists in `nav`, and
a test re-derives that list and fails when the two disagree. A new published
page needs its entry there.

## Who approves what

- Code or the reference configuration merges on Nicola's approval. Assign him
  every pull request and keep him the assignee; mention Andre and Ben for their
  lanes.
- Documentation on its own merges on a green required check plus Paul's
  authorisation in a comment. GitHub refuses an author's own approval, so that
  authorisation is a comment.
- `main` requires a pull request and `Default suites and strict build`. No
  force-push and no deletion on `main`.
