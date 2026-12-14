---
name: claude
description: Give a task to Claude Code and get its report back, as with a subagent. Use when the user asks for Claude, or for a second opinion or review from a different model.
---

# Claude

`claude-task.py` in this skill's folder runs one Claude Code turn. It reads the
brief from stdin and prints `session: <id>` and then the final message of
Claude.

```
python3 <skill folder>/claude-task.py [--write] [--resume SESSION] [-C DIR] [-m MODEL] [--effort LEVEL] <<'BRIEF'
<brief>
BRIEF
```

- Claude knows only the brief. Write it as for a fresh subagent: the goal,
  the files, what you already ruled out, and the form of the report.
- Claude can only read by default: it runs in plan mode. Give `--write` to
  let it edit; it then runs in auto mode, where a classifier decides on each
  action.
- To send a follow-up, give `--resume` with the session id. Claude keeps the
  context of the session.
- A turn can take many minutes. Give the command a long timeout.
- Do not run two `--write` turns, or a `--write` turn and your own edits, on
  the same files at the same time.
- The report is a claim, not proof. Check the diff or the result before you
  tell the user that the work is done.
