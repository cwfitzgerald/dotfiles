#!/usr/bin/env python3
"""Run one Claude Code turn for another agent.

Takes the brief as its last argument. Prints `session: <id>` and then the final message
of Claude. Exits non-zero, with the Claude errors on stderr, if the turn fails.
"""

import argparse
import json
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("--resume", metavar="SESSION", help="continue this session")
parser.add_argument("-C", "--cd", metavar="DIR", help="working directory")
parser.add_argument("-m", "--model")
parser.add_argument("--effort")
parser.add_argument("brief")
args = parser.parse_args()

# The caller can choose any directory, so do not load its project settings, which can
# hold hooks. In auto mode, a classifier decides on each action that no rule allows.
cmd = ["claude", "-p", "--output-format", "json", "--permission-mode", "auto", "--setting-sources", "user"]
if args.resume:
    cmd += ["--resume", args.resume]
if args.model:
    cmd += ["--model", args.model]
if args.effort:
    cmd += ["--effort", args.effort]

proc = subprocess.run(cmd, input=args.brief, capture_output=True, text=True, cwd=args.cd)

try:
    result = json.loads(proc.stdout)
except json.JSONDecodeError:
    result = {}

session = result.get("session_id", args.resume)
if session:
    print(f"session: {session}")
if "result" in result:
    print(result["result"])
if proc.returncode != 0 or result.get("is_error") or "result" not in result:
    sys.stderr.write(proc.stderr if result else proc.stderr + proc.stdout)
    sys.exit(proc.returncode or 1)
