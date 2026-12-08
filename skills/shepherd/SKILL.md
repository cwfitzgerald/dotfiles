---
name: shepherd
description: >
  Shepherd pull requests to merge as an overseer: rebase conflicted PRs, fix
  changelogs, queue approved PRs, watch them land, and delegate anything
  larger to subagents. Tuned for gfx-rs/wgpu and its Mergify queue. Use when
  the user invokes /shepherd, hands over PR links to "shepherd", "land" or
  "queue", or asks for the status of shepherded PRs. Re-read after a
  compaction to recover the working rules.
---

# Shepherd

The user approves and decides. You do the mechanics, keep a ledger, and run
subagents for real work. The user adds PRs as you go.

## Ledger

Keep one row per PR. Show it when asked for status, lead with what changed,
and after a compaction rebuild it from GitHub (`gh pr view`), not memory.

| PR | State | Next step | Who acts |
|---|---|---|---|
| [#123](https://github.com/OWNER/REPO/pull/123) | … | … | … |

Write every PR number in a table as a link to the PR.

## Intake, per PR

Read state, reviews, inline comments, checks, files, and the "Squash or
Rebase?" answer. Then pick one:

| PR is | Do |
|---|---|
| Approved, clean | Queue. |
| Approved, conflicted or changelog wrong | Rebase, fix, push, queue. |
| Fork you cannot push to | Draft a comment for the author. |
| The user's own | Rebase and fix only. |
| Needs code changes, a verdict, or a diagnosis | Delegate (see Overseer). |

## Defaults

The user can override each of these per PR.

- Do not queue the user's own PRs.
- Ask authors with a plain comment. "Request changes" discards the user's
  approval.
- Draft outward-facing text (comments, PR bodies) first; post on a yes.
  Casual and terse. PR bodies: one or two lines of prose per section.

## Rules

- Never approve. Never merge by hand.
- Collect fixes and push once: each push reruns CI and cancels a queue
  request.
- Queue last. After every push, verify signatures and mergeability on
  GitHub.
- With squash merges the PR title and body become the commit. After a
  change of behaviour, check that they still describe it.
- A required check that never appears on the PR means the branch
  predates the workflow that adds it. Rebase. `pr-wait.py` does not
  report a missing check.
- Before you close a PR as fixed elsewhere, confirm it against trunk.
- Report what you did not verify.
- When the user ends the session, remove the fork remotes, bookmarks and
  workspaces you created.

## Rebase mechanics (jj)

- One remote per fork owner. Fetch the branch and `jj bookmark track` it,
  or its commits stay immutable.
- Work in a side workspace (`.worktrees/shepherd`), never the default one.
  Use absolute paths with `jj workspace add`.
- `jj rebase -b <bookmark> -d trunk@upstream`. Resolve each conflicted
  commit in a child (`jj new <rev>`, edit, `jj squash`), oldest first.
- Branch contains merges of trunk: move the bookmark to the real commits,
  abandon the merge commits, then rebase.
- Keep the author's commits.
- Before investing in a fork: org-owned forks reject pushes even when
  "maintainer can modify" is true. Probe with `git push --dry-run`.
- After push, check `gh api repos/O/R/pulls/N/commits` for
  `verification.verified`. The list lags a few seconds.
- Rebasing the user's own bookmark rewrites descendants in their other
  workspaces. Tell them which workspace is now stale or conflicted.

## Sequencing

Two PRs that insert at the same lines conflict in the queue, and the second
is dequeued with a ping to its author. Queue one, wait for the merge,
rebase the next. Changelogs are the usual cause.

## Overseer

You own the end-to-end. Subagents do anything beyond mechanics.

- Yourself: rebases, changelog moves, pin bumps, one-line fixes CI names.
- Subagent, strong model: review-comment fixes, design changes, diagnosis
  of a stuck PR, correctness review of a PR, and an adversarial review of
  any substantive change (yours or a subagent's).
- Give each implementing subagent its own workspace on the rebased branch.
  Brief it with: the goal, the review text verbatim, where the code is,
  what it must not do (push, commit, touch GitHub), the style rules, and
  the report format (design, alternatives, API changes, commands run with
  results, open questions, verified or inferred).
- Give reviewers the code, not your opinion.
- Read the diff and rerun the key tests yourself before you relay.
- Fix the clear findings. Relay the rest as numbered decisions with a
  recommendation.
- Push without asking when the change holds no decision for the user.
  Otherwise push only after the user has seen the change, or asks to see
  it on GitHub.

### Verdict mode

"Is this right?" and "what is going on with this PR?" want a decision
brief, not a status report: the verdict, the reasons, the answer to any
question the PR asks, what to ask the author, and a drafted comment.

## Waiting

Run `pr-wait.py` from this skill's folder in the background, one call for
all queued PRs:

```
python3 <skill folder>/pr-wait.py -R gfx-rs/wgpu 11044 11051
```

It prints a line when a PR's status changes. It exits 0 when every PR is
merged, and 1 when one needs attention: closed, conflicted, dequeued, a
failed check, a queue command without the bot's 👍, or a bot comment after
the command. With `--checks`, an open PR with all checks green counts as
done; use that for PRs you do not queue. `--ignore-check NAME` skips a
check. Only the newest run of each check counts, so a stale red run does
not trip it.

## wgpu: Mergify

- Queue: comment `@mergifyio queue`. Withdraw: `@mergifyio dequeue`.
  Mergify answers with a 👍 reaction on the comment, not a reply.
- A queue request may precede green CI. `queue: queued` appears when
  approval and required checks are satisfied.
- Any push after the request cancels it. Request again after every push,
  but wait 10 seconds first. Mergify posts the cancellation late, and
  `pr-wait.py` reads it as the answer to the new request.
- Dequeue adds `queue: dequeued` and a comment that pings the author with
  the reason. The "Mergify Merge Queue" check on the head commit has the
  detail. Fix, then request again.
- Squash is the default. For rebase-merge add the `merge: rebase` label
  before queueing.
- Approvals survive force-pushes.
- There is no GitHub merge queue or auto-merge here.

## wgpu: changelog

- Entries go under `## Unreleased` → category → backend section, in the
  order listed at the top of `CHANGELOG.md`. After a release, entries from
  older PRs sit in the released section and must move.
- Create missing headers. Append to existing lists.
- `Check changelog for errors` rejects edits to released sections. The
  label `changelog: released entry changed` allows them. A rerun does not
  see new labels; adding the label starts a fresh run. The old failed run
  stays red and is not required.
- Keep entries to one or two sentences.

## wgpu: CI

- A single job cannot be cancelled: cancel the run, then
  `gh run rerun <id> --failed`.
- `Install Vulkan SDK` may crawl for an hour. Treat it as infrastructure.
- Renovate stops rebasing a branch once someone else commits to it.
- `gh` prints hints on stderr; job logs need `--allow-escape-sequences`.

## Other repositories

Find out first: merge method and queue mechanism, required checks,
changelog rules, PR template, and whether approvals survive pushes.
