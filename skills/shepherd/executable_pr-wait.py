#!/usr/bin/env python3
"""Wait until pull requests land or need attention.

Polls all PRs with one GraphQL request and prints one line when a PR's status
changes. Exits 0 when every PR is merged (or, with `--checks`, has all checks
green), and 1 as soon as one PR needs attention: closed, conflicted, dequeued,
a failed check, a queue command the bot did not acknowledge, or a bot comment
after the command. Only the newest run of each check counts.
"""

import argparse
import datetime
import json
import subprocess
import sys
import time

FAILED = {"FAILURE", "CANCELLED", "TIMED_OUT", "STARTUP_FAILURE", "ERROR"}
PENDING = {None, "QUEUED", "IN_PROGRESS", "PENDING", "EXPECTED", "WAITING", "REQUESTED"}

CONTEXTS = """
contexts(first: 100, after: $cursor) {
  pageInfo { hasNextPage endCursor }
  nodes {
    __typename
    ... on CheckRun { name status conclusion startedAt }
    ... on StatusContext { context state createdAt }
  }
}"""

PULL_REQUEST = """
fragment pr on PullRequest {
  state
  mergeable
  labels(first: 50) { nodes { name } }
  comments(last: 50) {
    nodes {
      author { login }
      createdAt
      body
      reactionGroups { reactors(first: 20) { nodes { ... on Bot { login } ... on User { login } } } }
    }
  }
  commits(last: 1) { nodes { commit { statusCheckRollup { %s } } } }
}""" % CONTEXTS


def graphql(query, **variables):
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    for name, value in variables.items():
        args += ["-F" if isinstance(value, int) else "-f", f"{name}={value}"]
    out = subprocess.run(args, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip().splitlines()[-1])
    return json.loads(out.stdout)["data"]


def fetch(owner, name, numbers):
    """Returns the `pr` fragment for each PR number, from one request."""
    aliases = " ".join(f"p{n}: pullRequest(number: {n}) {{ ...pr }}" for n in numbers)
    query = "query($owner: String!, $name: String!, $cursor: String) { repository(owner: $owner, name: $name) { %s } } %s"
    data = graphql(query % (aliases, PULL_REQUEST), owner=owner, name=name)
    return {n: data["repository"][f"p{n}"] for n in numbers}


def contexts(owner, name, number, pr):
    """Returns all check contexts of the head commit. Requests more pages only past 100."""
    commit = pr["commits"]["nodes"][0]["commit"]
    if commit["statusCheckRollup"] is None:
        return []
    page = commit["statusCheckRollup"]["contexts"]
    nodes = list(page["nodes"])
    query = (
        "query($owner: String!, $name: String!, $number: Int!, $cursor: String) {"
        " repository(owner: $owner, name: $name) { pullRequest(number: $number) {"
        " commits(last: 1) { nodes { commit { statusCheckRollup { %s } } } } } } }" % CONTEXTS
    )
    while page["pageInfo"]["hasNextPage"]:
        data = graphql(query, owner=owner, name=name, number=number, cursor=page["pageInfo"]["endCursor"])
        commit = data["repository"]["pullRequest"]["commits"]["nodes"][0]["commit"]
        page = commit["statusCheckRollup"]["contexts"]
        nodes += page["nodes"]
    return nodes


def checks(nodes, ignored):
    """Returns the failed and pending check names, from the newest run of each check."""
    newest = {}
    for node in nodes:
        if node["__typename"] == "CheckRun":
            key, started = node["name"], node["startedAt"] or ""
            state = node["conclusion"] if node["status"] == "COMPLETED" else node["status"]
        else:
            key, started, state = node["context"], node["createdAt"], node["state"]
        if key not in newest or started >= newest[key][0]:
            newest[key] = (started, state)
    failed = sorted(k for k, (_, s) in newest.items() if s in FAILED and k not in ignored)
    pending = sorted(k for k, (_, s) in newest.items() if s in PENDING and k not in ignored)
    return failed, pending


def command_state(comments, args):
    """Returns the state of the newest bot command comment: none, waiting, acked, unacked, or replied."""

    def is_bot(actor):
        return actor is not None and actor.get("login") == args.bot

    commands = [i for i, c in enumerate(comments) if c["body"].lstrip().lower().startswith(args.command)]
    if not commands:
        return "none"
    last = commands[-1]
    if any(is_bot(c["author"]) for c in comments[last + 1 :]):
        return "replied"
    if any(is_bot(r) for group in comments[last]["reactionGroups"] for r in group["reactors"]["nodes"]):
        return "acked"
    created = datetime.datetime.fromisoformat(comments[last]["createdAt"].replace("Z", "+00:00"))
    age = datetime.datetime.now(datetime.timezone.utc) - created
    return "unacked" if age.total_seconds() > args.ack_timeout else "waiting"


def judge(number, pr, nodes, args):
    """Returns (status line, verdict) where verdict is "done", "attention" or "wait"."""
    labels = [label["name"] for label in pr["labels"]["nodes"]]
    failed, pending = checks(nodes, args.ignore_check)
    is_open = pr["state"] == "OPEN"
    command = command_state(pr["comments"]["nodes"], args) if is_open else "none"

    reasons = []
    if pr["state"] == "CLOSED":
        reasons.append("closed")
    if is_open:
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
    if pr["state"] == "MERGED" or (args.checks and is_open and not pending):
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
    parser.add_argument("--bot", default="mergify", help="login of the queue bot, without `[bot]`")
    parser.add_argument("--command", default="@mergifyio", help="prefix of a bot command comment")
    parser.add_argument("--dequeued-label", default="queue: dequeued")
    args = parser.parse_args()
    owner, name = args.repo.split("/")

    last = {}
    while True:
        try:
            prs = fetch(owner, name, args.prs)
            results = {n: judge(n, pr, contexts(owner, name, n, pr), args) for n, pr in prs.items()}
        except (RuntimeError, KeyError, TypeError, json.JSONDecodeError) as error:
            print(f"poll failed: {error}", flush=True)
            time.sleep(args.interval)
            continue
        for number, (line, _) in results.items():
            if last.get(number) != line:
                print(line, flush=True)
                last[number] = line
        verdicts = [verdict for _, verdict in results.values()]
        if "attention" in verdicts:
            sys.exit(1)
        if all(verdict == "done" for verdict in verdicts):
            sys.exit(0)
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
