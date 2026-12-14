---
name: codex
description: Give a task to OpenAI Codex and get its report back, as with a subagent. Use when the user asks for Codex, or for a second opinion or review from a different model.
---

# Codex

`codex-task.py` in this skill's folder runs one Codex turn. It reads the brief
from stdin and prints `thread: <id>` and then the final message of Codex.

```
python3 <skill folder>/codex-task.py [--write] [--resume THREAD] [-C DIR] [-m MODEL] [--effort LEVEL] <<'BRIEF'
<brief>
BRIEF
```

- Codex knows only the brief. Write it as for a fresh subagent: the goal,
  the files, what you already ruled out, and the form of the report.
- Codex can only read by default. Give `--write` to let it edit the working
  directory; the Codex reviewer then decides on each escalation, such as
  network access.
- To send a follow-up, give `--resume` with the thread id. Codex keeps the
  context of the thread.
- A turn can take many minutes. Run it in the background, as for any long
  command.
- Do not run two `--write` turns, or a `--write` turn and your own edits, on
  the same files at the same time.
- The report is a claim, not proof. Check the diff or the result before you
  tell the user that the work is done.
