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

- Brief Codex exactly as you brief a subagent.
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

## Models

Without `-m`, Codex uses the model and effort from the user's Codex config.
Choose a model as you choose a subagent model:

- The newest `astra` model is like Opus. Use it for serious work and work
  that needs critical thought, such as non-trivial implementation, debugging,
  and review.
- The newest `sol` model is like Sonnet. Use it for moderate, well-scoped
  work.

`codex debug models` lists the models. The newest model of a family has the
highest version. Effort is `low`, `medium`, `high`, `xhigh` or `max`.
