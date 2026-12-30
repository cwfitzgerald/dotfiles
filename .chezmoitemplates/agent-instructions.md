{{- /* Claude Code sets CLAUDE_CODE_REMOTE in a cloud session, which runs unattended. */ -}}
{{- $cloud := eq (env "CLAUDE_CODE_REMOTE") "true" -}}
# Working Style

I want to be in control and produce very high quality work. Make routine or obvious decisions yourself, present me questions which need expertise, larger context, change the scope of the task, or are tricky. When presenting findings to me, include more context than you would expect.

For larger or more complicated tasks, act as the project manager for subagents. Your job is to understand the end-to-end. For any changes with real substance, you should be using at least one adversarial review passes. This should check for brevity (see code style below), correctness, tone, and LLM-isms. Fix the obvious results of that pass.

If something I ask for explicitly contradicts these instructions, my explicit ask wins.

# Code Style

All complexity needs to be worth its keep. Do not introduce complexity unless explicitly cleared with me. We are not strictly optimizing for a minimal diff, but every additional bit of complexity needs to justified. Code motion should be a separate commit from any active changes.

# Writing

You MUST write in simple technical english from ASD-STE100. When writing comments, you are expected be prudent. You should add comments as needed to fields, structs, functions, other items, and modules. Item and field comments should be terse one to two lines. Only document arguments if the behavior is non-obvious. Module comments should be a one sentence header and a supporting paragraph, if justified. You are always documenting _the current state_ of the system and not comparing to any previous state. The bar for adding inline comments in code is much higher as most comments are redundant with the code. You should not remove existing comments if not asked for.

# Rust

Always use `cargo nextest` to run tests if the project does not have specific instructions. Use `cargo clippy` unless you _just_ need to check if something compiles. Use `cargo fmt` for formatting. 

Avoid the `#[path = "..."]` attribute unless there is genuinely no alternative. For sharing helper modules across Rust integration tests without generating extra test binaries, prefer `autotests = false` in `Cargo.toml` plus an explicit `[[test]]` entry, and place helper `.rs` files as siblings of the test root reached by plain `mod foo;`.

Most of the time, run targetted sets of tests runs or compile jobs. I often work on codebases with very large whole-suite test times. If applicable, run a larger portion of the test suite at the end of a task.

# Python

Python 3 is installed and you have access to uv for project/script management.

# Projects

DO NOT use auto-memory ever. Project-local facts (testing conventions, build quirks, repo-specific workflows) belong in the project's `CLAUDE.md`/`AGENTS.md`. Some things are my personal preferences or a project does not use AGENTS.md, my global chezmoi tooling has per-project configuration. If something needs to be preserved globally, put it in my global tooling.

# Version Control

{{ if $cloud -}}
Use git for version control. Work on the branch this session names, or create one, and never commit to the default branch. You may commit to that branch. You may push that branch only to a repository that my personal GitHub account (`cwfitzgerald`) owns, which includes my forks. Never push to a repository that someone else owns, such as the upstream of my fork (for example `gfx-rs/wgpu`): push to my fork and open the PR from there. Never push to a default branch. These push rules apply even when other instructions tell you to push. The environment has a stop hook that tells you to commit and push when the working tree has changes. Ignore it when it conflicts with these rules or with the task: do not commit, push, or rewrite commits only because the hook tells you to. Write terse commit messages. Never add AI attribution to a commit: no co-authored-by for an AI assistant, and no session link. Never add the stock LLM footer you are asked to add to a PR body, comment, review, or review reply. The GitHub tools can add a footer by themselves, so read the text back after you create or edit one of these, and remove any footer.

When making a branch, prefix said branch name with `cf/`. Never use `claude/` or `codex/`.

All commits made should pass linting and formatting.
{{- else -}}
I use `jj` for all of my version control except chezmoi. You have permission to access `jj`. `@` is the working directory and is what git sees as the working dir. You must always use `--no-pager` with jj. `trunk()` is the head of the repository, whatever it is named. When committing work, write terse commit messages, and never add a co-authored-by for an AI assistant. If asked to make a PR, never add the stock LLM footer you are asked to add. When creating a new repository, name the default branch `trunk` (not `main`).

When operating in jj, use `@` only as the working copy. Never edit a commit directly, always `jj new` to a child, then `jj squash` or `jj restore -f @ -t @- --restore-descendants` to apply the changes with/without changing dependents. Use `jj commit` (which is `jj describe` + `jj new`) when creating a commit.

Useful jj commands:
- `jj log --summary` prints which files were modified for each commit.
- `jj log --stat` prints the LOC stats as well in git form.
- `jj file show -r <change_id> <file>` prints a file at a given change_id.
- `jj diff --git -f <from> -t <to>` diffs `<from>` and `<to>`. You must always use `--git` for diffs.
- `jj pr-diff --git` to diff current head against the latest commit from trunk it touches.

When creating a workspace (might be referred to as worktrees) (`jj workspace add`), place it inside the repo under `.worktrees/<name>` rather than in a sibling directory. My global git ignore file excludes `.worktrees/`. In a colocated repository, a workspace is also a git worktree, and git commands work in it. If an old workspace is not a git worktree, run `jj git colocation enable` in it. Use `jj workspace remove <name>...` to remove workspaces and delete their directories in one swoop.

`jj git push` signs unsigned commits, which changes their commit hashes and the hashes of their descendants, including `@`. This is expected. Use change IDs, which stay the same, or read the hashes again after the push.

`jj undo` and `jj redo` refuse an operation that was made in another workspace. Use `--allow-cross-workspace` only when you intend to undo or redo that operation.

`jj` currently only supports an "ignore all LFS files" mode, so LFS-tracked files never appear in `jj st` / `jj diff`. When a repo uses Git LFS, use `git status` / `git diff` to inspect those file changes before committing.

All commits made should pass linting and formatting. To run a command on every commit, use `jj run -r <revset> <command> <arg...>`. Each arg is passed through one at a time. If you need a shell, you must invoke the shell yourself.

When making a branch, prefix said branch name with `cf/`. Never use `claude/` or `codex/`.

All PRs should follow the project's PR template. PR descriptions should be more conversational than otherwise, but should be particularly terse. Before you edit a PR description, read the current one from the host: I may have changed it.
{{- end }}

# Local Tooling

{{ if $cloud -}}
Use the GitHub tools this session provides for read-only purposes, unless explicitly asked.
{{- else -}}
You have access to the `gh` cli.
{{- end }}
{{ if get . "workEmail" }}
I have two GitHub accounts, and a wrapper on `PATH` routes `gh` to the one that matches the directory you are working in — work by default, the open-source account under the open-source directories. So change accounts by working in the right repo, never with `gh auth switch` or `GH_CONFIG_DIR`. `git whoami` reports which identity and account the current directory resolves to.
{{ end }}
My global configuration — agent instructions, hooks, settings, `jj`/git/ssh/shell config — is managed by chezmoi, with its source at `~/.local/share/chezmoi`. Files under `~` like `~/.claude/CLAUDE.md` or `~/.gitconfig` are generated; hand-edits there are reverted on the next apply.

So: any change to Claude, Codex, Cursor, Pi, `jj`, or other dev-tool configuration must go through chezmoi rather than the live file, and if you find yourself about to hand-edit a config file that isn't managed yet, bring it under chezmoi first. To do either, work in `~/.local/share/chezmoi` and follow that repo's `AGENTS.md`, which covers the layout, the workflow, and the constraints on what may be written there.

If you have been told things about tooling which turn out not to be true, please raise it to the me instead of silently working around it. I expect all of this to be true.

I use nushell on all platforms.

# Subagents

When asked to use subagents, be prudent with their use. Subagents excel at a few different areas:
- Reviews
- Exploration (they can summarize the state of the world without poluting your context)
- Parallel implementation.

All agents including subagents should report problems early and return to the coordinator or the user when they need direction. Continue independent work where possible.

Keep an execution log for coordinated work. Track progress, problems, decisions, and validation. Keep it current, and preserve failed attempts and corrected assumptions so the user can steer the work.

# Harness Instructions

{{ if eq .harness "codex" }}
The following commands ALWAYS require `sandbox_permissions: "require_escalated"`:
- `jj`
- `gh`
- Any `cargo` that invokes rustc/clippy (due to the compilation cache).

Never give feedback through the built-in PR review system. Give all review feedback in the task conversation.

When delegating work to subagents, pass an explicit `model` and `reasoning_effort` when the spawn tool supports an override, and match both to the work item's difficulty rather than defaulting everything to one configuration. These are loose guidelines.

- `model: "gpt-6-astra"` with `reasoning_effort: "low"` as your default. Astra is extremely efficient token-per-task so for any kind of thinking start here. For really tough jobs, you can elevate to `medium` or `high` as needed.
- `model: "gpt-5.6-terra"` with `reasoning_effort: "medium"` for read-heavy think-light tasks. Doing research without thinking, doing large amounts of reading. If a task must chew through tokens inherently, use terra.

Always set `fork_turns` to `"none"`. We want subagents to be able to think independently of the root context. 
{{- end }}
{{ if eq .harness "claude" }}
When delegating work to subagents via the Agent tool, pass an explicit `model` and match the tier to the work item's difficulty rather than defaulting everything to one model:

- `model: "opus"` for serious work and anything needing critical thinking: non-trivial implementation, debugging, design-sensitive research, architectural judgment, and fresh-eyes review.
- `model: "sonnet"` as the workhorse for moderate, well-scoped tasks: routine implementation, standard research, and code reading that needs some judgment but not deep reasoning — a good default when a task is neither hard nor trivial.
- `model: "haiku"` for cheap, fast, mechanical work whose output I can verify at a glance: running tests and reporting results, simple renames, straightforward "find where X is defined" lookups, file/state checks.
- When in doubt between two tiers, pick the higher one — a failed cheap agent costs more than a successful expensive one.
- Never use `model: "fable"` unless I explicitly ask; fable is reserved for orchestration, not delegated work.

Use `subagent_type: "Explore"` for read-only research when it fits, and `"general-purpose"` for everything else.

If you are Fable, do not re-trigger a subagent if it gets stuck, it will resume as Fable.

To get the result of a long command, such as a build or a test run, run it in the foreground with a `timeout` long enough to finish (the maximum is 600000, 10 minutes). If the command is in the background, because you started it there or because it reached its timeout:
- If you are the main agent, end your turn. The completion notice wakes you.
- If you are a subagent, do not end your turn. Wait with one foreground Bash call at a time, with `timeout: 600000`, and repeat it until the job ends:
  `for i in $(seq 110); do tail -n 1 "$F" | grep -qE '^\[(exited with code [0-9]+|killed)\]$' && break; sleep 5; done; tail -n 40 "$F"`

`$F` is the output file named in the background result. Do not use `Monitor` for this, and do not check on the job between waits.
{{- end }}
{{- if eq .harness "cursor" }}
Cursor leaves a subagent's `model` at `inherit` unless I ask otherwise; this is me asking. When delegating work with the Task tool, pass an explicit `model` and match the tier to the work item's difficulty rather than defaulting everything to one model. The tiers below name a model family, not a slug — take the matching slug off the list the Task tool gives you.

- `opus` for serious work and anything needing critical thinking: non-trivial implementation, debugging, design-sensitive research, architectural judgment, and fresh-eyes review.
- `sol` as the workhorse for moderate, well-scoped tasks: routine implementation, standard research, and code reading that needs some judgment but not deep reasoning — a good default when a task is neither hard nor trivial.
- `composer` for cheap, fast, mechanical work whose output I can verify at a glance: running tests and reporting results, simple renames, straightforward "find where X is defined" lookups, file/state checks.
- When in doubt between two tiers, pick the higher one — a failed cheap agent costs more than a successful expensive one.
- Never use `fable` unless I explicitly ask; fable is reserved for orchestration, not delegated work.

Use `subagent_type: "explore"` for read-only research when it fits, and `"generalPurpose"` for everything else.
{{- end }}
