#!/usr/bin/env python3
"""Run one Codex turn for another agent.

Reads the brief from stdin. Prints `thread: <id>` and then the final message
of Codex. Exits non-zero, with the Codex errors on stderr, if the turn fails.
"""

import argparse
import json
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("--write", action="store_true", help="let Codex edit the workspace")
parser.add_argument("--resume", metavar="THREAD", help="continue this thread")
parser.add_argument("-C", "--cd", metavar="DIR", help="working directory")
parser.add_argument("-m", "--model")
parser.add_argument("--effort", help="model reasoning effort")
args = parser.parse_args()

# `codex exec resume` has no sandbox flags, so new and resumed threads both use -c.
# With --write, the Codex reviewer decides on each escalation, as --approve-for-me does.
if args.write:
    config = ['sandbox_mode="workspace-write"', 'approval_policy="on-request"', 'approvals_reviewer="auto_review"']
else:
    config = ['sandbox_mode="read-only"', 'approval_policy="never"']
if args.effort:
    config.append(f'model_reasoning_effort="{args.effort}"')

# -C must come before `resume`: there it also overrides the directory of the thread.
cmd = ["codex", "exec"]
if args.cd:
    cmd += ["-C", args.cd]
if args.resume:
    cmd += ["resume", args.resume]
cmd += ["--json", "--skip-git-repo-check"]
for c in config:
    cmd += ["-c", c]
if args.model:
    cmd += ["-m", args.model]
cmd.append("-")

proc = subprocess.run(cmd, stdin=sys.stdin, capture_output=True, text=True)

thread = args.resume
message = None
completed = False
errors = []
# Not splitlines(): it also splits at U+2028 inside a JSON string.
for line in proc.stdout.split("\n"):
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        continue
    kind = event.get("type")
    if kind == "thread.started":
        thread = event["thread_id"]
    elif kind == "item.completed" and event["item"].get("type") == "agent_message":
        message = event["item"]["text"]
    elif kind == "turn.completed":
        completed = True
    elif kind in ("error", "turn.failed"):
        errors.append(line)

if thread:
    print(f"thread: {thread}")
if message is not None:
    print(message)
if proc.returncode != 0 or not completed or message is None:
    sys.stderr.write(proc.stderr)
    sys.stderr.write("\n".join(errors) + "\n")
    sys.exit(proc.returncode or 1)
