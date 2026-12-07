#!/usr/bin/env python3
"""Wait until pull requests land or need attention.

Polls each PR with `gh` and prints one line when its status changes. Exits 0
when every PR is merged (or, with `--checks`, has all checks green), and 1 as
soon as one PR needs attention: closed, conflicted, dequeued, a failed check,
a queue command the bot did not acknowledge, or a bot comment after the
command. Only the newest run of each check counts.
"""

import argparse
import datetime
import json
import subprocess
import sys
import time

FAILED = {"FAILURE", "CANCELLED", "TIMED_OUT", "STARTUP_FAILURE", "ERROR"}


def gh(*args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip().splitlines()[-1])
    return json.loads(out.stdout)


def parse_time(text):
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))


def checks(rollup, ignored):
    """Returns the failed and pending check names, from the newest run of each check."""
    newest = {}
    for check in rollup:
        name = check.get("name") or check.get("context")
        started = check.get("startedAt") or ""
        if name not in newest or started >= newest[name][0]:
            state = check.get("conclusion") or check.get("state") or check.get("status")
            newest[name] = (started, state)
    failed = sorted(n for n, (_, s) in newest.items() if s in FAILED and n not in ignored)
    pending = sorted(
        n for n, (_, s) in newest.items() if s in {"", None, "QUEUED", "IN_PROGRESS", "PENDING", "EXPECTED"}
    )
    return failed, pending


def command_state(repo, number, args):
    """Returns the state of the newest bot command comment: none, waiting, acked, unacked, or replied."""
    comments = gh("api", "--paginate", "--slurp", f"repos/{repo}/issues/{number}/comments?per_page=100")
    comments = [c for page in comments for c in page]
    commands = [i for i, c in enumerate(comments) if c["body"].lstrip().lower().startswith(args.command)]
    if not commands:
        return "none"
    last = commands[-1]
    if any(c["user"]["login"] == args.bot for c in comments[last + 1 :]):
        return "replied"
    reactions = gh("api", f"repos/{repo}/issues/comments/{comments[last]['id']}/reactions")
    if any(r["user"]["login"] == args.bot for r in reactions):
        return "acked"
    age = datetime.datetime.now(datetime.timezone.utc) - parse_time(comments[last]["created_at"])
    return "unacked" if age.total_seconds() > args.ack_timeout else "waiting"


def poll(repo, number, args):
    """Returns (status line, verdict) where verdict is "done", "attention" or "wait"."""
    pr = gh("pr", "view", str(number), "-R", repo, "--json", "state,mergeable,labels,statusCheckRollup")
    labels = [label["name"] for label in pr["labels"]]
    failed, pending = checks(pr["statusCheckRollup"], args.ignore_check)
    command = "none" if pr["state"] != "OPEN" else command_state(repo, number, args)

    reasons = []
    if pr["state"] == "CLOSED":
        reasons.append("closed")
    if pr["state"] == "OPEN":
        if pr["mergeable"] == "CONFLICTING":
            reasons.append("conflicted")
        if args.dequeued_label in labels:
            reasons.append("dequeued")
        if failed:
            reasons.append("failed: " + ", ".join(failed))
        if command == "unacked":
            reasons.append("command not acknowledged")
        if command == "replied":
            reasons.append("bot commented after the command")

    line = f"#{number} {pr['state']} labels=[{', '.join(labels)}] command={command} pending={len(pending)}"
    if reasons:
        return f"{line} ATTENTION: {'; '.join(reasons)}", "attention"
    if pr["state"] == "MERGED" or (args.checks and pr["state"] == "OPEN" and not pending):
        return line, "done"
    return line, "wait"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("prs", nargs="+", type=int, metavar="PR")
    parser.add_argument("-R", "--repo", required=True, help="OWNER/REPO")
    parser.add_argument("--checks", action="store_true", help="an open PR with all checks green is done")
    parser.add_argument("--ignore-check", action="append", default=[], metavar="NAME")
    parser.add_argument("--interval", type=int, default=90, help="seconds between polls")
    parser.add_argument("--ack-timeout", type=int, default=300, help="seconds the bot has to react")
    parser.add_argument("--bot", default="mergify[bot]")
    parser.add_argument("--command", default="@mergifyio", help="prefix of a bot command comment")
    parser.add_argument("--dequeued-label", default="queue: dequeued")
    args = parser.parse_args()

    last = {}
    while True:
        verdicts = []
        for number in args.prs:
            try:
                line, verdict = poll(args.repo, number, args)
            except (RuntimeError, json.JSONDecodeError) as error:
                line, verdict = f"#{number} poll failed: {error}", "wait"
            if last.get(number) != line:
                print(line, flush=True)
                last[number] = line
            verdicts.append(verdict)
        if "attention" in verdicts:
            sys.exit(1)
        if all(verdict == "done" for verdict in verdicts):
            sys.exit(0)
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
