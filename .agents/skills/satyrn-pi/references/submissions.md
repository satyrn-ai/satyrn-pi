# Satyrn Pi: commits, pull requests, issues and replies

The submitter reads the text before it is posted. Show the whole thing, not a
summary.

## Commits

The project's convention:

- `feat:`, `fix:`, `docs:`, `test:`, `chore:` or `ci:`, lower case, under 72
  characters, no full stop. `fix: account for every file a suite root carries`
- The body says what was wrong and why this fixes it, wrapped at 76.
- One step per commit, so a reviewer can read them in order.
- No force-push once review has started.

No "Generated with" footer and no co-author line as routine. That is the
submitter's standing choice and it wins over any default attribution. If a
maintainer asks whether AI helped, the answer is yes, and the submitter sees the
reply before it is posted. Never write that no AI was used or that something was
written by hand.

## Pull request body

Title: plain words, what it does. "Run eval on Windows".

```markdown
Based on `<branch>` (#NN), so please review that one first.

I've <done what> and <what now happens>. <One sentence on why it was broken.>

**What changed**
- **<Part>** - <the fault, then what it does now>.

**Checks**
- `npm test` <n> pass, `uv run pytest` <n> pass, `npm run check:docs` no findings.
- <Integration run, and the machine it ran on.>

**Not included** - <what is left out, and what was not tested>.

@hixi for review, @nobilebeniamino <when docs are touched>.
```

- Leave the first line out when the base is `main`.
- Two or three sentences up front, evidence underneath. A finding is the fact and
  the figure, then stop.
- Numbers come from a run of the final commit.
- First person for your own work, "we've" for what was found working with an
  agent. One hedge on a cause: "It looks like".
- Agents do not create GitHub issues unless asked. List proposed issues in the
  pull request description.

## Issues and replies

- Issue: "I've run X on Windows 11 and it fails with Y. It looks like Z." Then
  the steps and the output.
- Reply to every point, briefly, with what changed and the commit. "Fixed in
  `abc1234`, the walk doesn't follow symlinks now and there's a test for it."
- Disagreeing: "I'd push back on that - <reason>, so <what follows>."
- A mistake: one "Sorry", what happened, the repair.
- No bold verdicts, no "Great question", no headings in a short reply, no long
  dashes, acronyms written out the first time.
- Welcoming and direct. The Code of Conduct covers reviews too.

## Documentation language here

satyrn-evals requires ASD-STE100 Simplified Technical English in its documents,
issues and pull requests, and that rule wins over any personal style there. This
repository has no such requirement, so keep prose plain and short either way.
