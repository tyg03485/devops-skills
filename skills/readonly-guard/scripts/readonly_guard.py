#!/usr/bin/env python3
"""Claude Code PreToolUse hook: allow only read-only shell commands.

Reads the hook payload on stdin. For a Bash tool call, splits the command into
simple commands (on ; && || | and newlines) and allows it only if EVERY simple
command matches the read-only allowlist below. Anything else is blocked with
exit code 2 and a reason on stderr, which Claude Code shows to the model.

This is defence in depth, not a security boundary: an allowlist on command
text can be fooled, and it does nothing for tools other than Bash. The real
guarantee is read-only credentials (a viewer kube context, a viewer cloud
role). See the readonly-guard skill.

Self-test:  python3 readonly_guard.py --check "kubectl get pods -A | grep Crash"
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys

# Programs that only read, whatever their arguments (within reason).
ALWAYS_OK = {
    "cat", "head", "tail", "less", "grep", "egrep", "fgrep", "rg", "ag", "wc", "sort",
    "uniq", "cut", "tr", "column", "jq", "yq", "awk", "ls", "tree", "stat", "file",
    "date", "echo", "printf", "true", "false", "pwd", "whoami", "id", "env", "printenv",
    "which", "command", "type", "basename", "dirname", "realpath", "readlink", "diff",
    "comm", "nl", "fold", "base64", "sha256sum", "md5sum", "dig", "nslookup", "host",
    "ping", "traceroute", "nc", "openssl", "git", "test", "[", "seq", "sleep", "xxd",
    "hexdump", "strings", "zcat", "gzip", "zgrep", "tac", "paste", "join", "expand",
}

# Subcommands of `git` that change nothing.
GIT_OK = {"status", "log", "show", "diff", "blame", "grep", "ls-files", "ls-tree",
          "rev-parse", "describe", "branch", "tag", "remote", "config", "shortlog",
          "cat-file", "reflog", "merge-base", "name-rev", "fetch"}

KUBECTL_OK = {"get", "describe", "logs", "top", "explain", "api-resources",
              "api-versions", "version", "cluster-info", "events", "auth", "config"}
KUBECTL_WRITE = {"apply", "create", "delete", "edit", "patch", "replace", "scale", "rollout",
                 "set", "label", "annotate", "exec", "cp", "port-forward", "run", "expose",
                 "autoscale", "drain", "cordon", "uncordon", "taint", "debug", "attach",
                 "proxy", "certificate", "kustomize", "wait"}
KUBECTL_CONFIG_OK = {"view", "get-contexts", "current-context", "get-clusters", "get-users"}

HELM_OK = {"list", "ls", "status", "get", "history", "show", "search", "version", "env", "template", "lint"}

TERRAFORM_OK = {"plan", "show", "validate", "fmt", "output", "providers", "version",
                "graph", "init", "state", "workspace", "console", "test", "get"}
TERRAFORM_STATE_OK = {"list", "show", "pull"}
TERRAFORM_WORKSPACE_OK = {"list", "show"}

# Cloud CLIs: allow verbs that read. Matched against every word after the
# program name, so `gcloud container clusters describe x` passes on "describe".
CLOUD_READ_VERBS = re.compile(
    r"^(ls|list|describe|get|show|read|search|lookup|check|print-.*|get-.*|describe-.*|"
    r"list-.*|batch-get-.*|view|query|tail|filter-log-events|start-query|get-query-results|"
    r"test-iam-permissions|troubleshoot|version|info|whoami|account|signed-in-user)$")
CLOUD_PROGRAMS = {"gcloud", "aws", "az", "gsutil", "bq", "eksctl"}
CLOUD_WRITE_WORDS = re.compile(
    r"^(create|delete|update|set|add|remove|patch|apply|put|post|deploy|start|stop|"
    r"restart|resize|reset|import|export|attach|detach|enable|disable|run|invoke|"
    r"cp|mv|rm|rsync|mb|rb|ssh|scp|exec|login|logout|.*-iam-policy-binding|"
    r"put-.*|create-.*|delete-.*|update-.*|modify-.*|attach-.*|detach-.*|tag-.*|untag-.*)$")

HTTP_WRITE_FLAGS = {"-X", "--request", "-d", "--data", "--data-raw", "--data-binary",
                    "--data-urlencode", "-F", "--form", "-T", "--upload-file", "--json",
                    "-o", "--output", "-O", "--remote-name"}
HTTP_READ_METHODS = {"GET", "HEAD", "OPTIONS"}

OPERATORS = {"|", "||", "&&", ";", "&", "|&"}
REDIRECTS = {">", ">>", ">|", "&>", "&>>", ">&"}


def split_commands(command: str) -> list[list[str]] | str:
    """Tokenise like a shell (quotes respected) and split into simple commands.

    Returns a list of token lists, or a reason string if the command must be
    blocked before looking at programs (substitution, file redirection).
    """
    if "$(" in command or "`" in command or "<(" in command or ">(" in command:
        return "command substitution is not allowed in read-only mode"
    lex = shlex.shlex(command.replace("\n", " ; "),
                      posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        tokens = list(lex)
    except ValueError as e:
        return f"could not parse: {e}"
    cmds: list[list[str]] = [[]]
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in OPERATORS:
            cmds.append([])
        elif t in REDIRECTS:
            target = tokens[i + 1] if i + 1 < len(tokens) else ""
            # allow 2>&1, >&2, >/dev/null, 2>/dev/null
            if t == ">&" and target.isdigit():
                pass
            elif target != "/dev/null":
                return f"output redirection to {target or '?'} writes a file"
            i += 1
        elif t == "<":
            i += 1  # input redirection only reads
        else:
            cmds[-1].append(t)
        i += 1
    return [c for c in cmds if c]


def check_simple(toks: list[str]) -> str | None:
    """Return None if the simple command `toks` is allowed, else a reason."""
    # strip leading env assignments: FOO=bar cmd ...
    while toks and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[0]):
        toks = toks[1:]
    if not toks:
        return None
    # a trailing fd number before a redirect ("2" in "2>&1") ends up as an arg; drop bare digits at the end
    while len(toks) > 1 and toks[-1].isdigit():
        toks = toks[:-1]
    prog = os.path.basename(toks[0])
    args = toks[1:]
    words = [a for a in args if not a.startswith("-")]

    if prog in {"sudo", "doas", "su"}:
        return f"{prog} is not allowed"
    if prog in {"sh", "bash", "zsh", "dash", "eval", "exec", "xargs", "python", "python3",
                "node", "ruby", "perl", "source", "."}:
        # Allow running the bundled read-only helper scripts.
        if prog.startswith("python") and words and re.search(
                r"(plan_risk|cidr_check|readonly_guard|cost_breakdown)\.py$", words[0]):
            return None
        return f"{prog} can run anything; run the inner command directly"
    if prog == "sed":
        if any(a == "-i" or a.startswith("-i") or a == "--in-place" for a in args):
            return "sed -i edits files"
        return None
    if prog == "find":
        bad = {"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprintf", "-fls"}
        if any(a in bad for a in args):
            return "find with -delete/-exec can change files"
        return None
    if prog == "git":
        sub = words[0] if words else ""
        if sub in GIT_OK:
            if sub in {"branch", "tag", "remote", "config"} and len(words) > 1 and sub != "config":
                return f"git {sub} with arguments can change refs; list only"
            if sub == "config" and not any(a in {"--get", "--list", "-l", "--get-all", "--get-regexp"} for a in args):
                return "git config without --get/--list writes config"
            return None
        return f"git {sub} is not read-only"
    if prog in ALWAYS_OK:
        return None
    if prog == "kubectl" or prog == "oc":
        # flags with values may come before the subcommand (kubectl -n ns get ...)
        sub = next((w for w in words if w in KUBECTL_OK or w in KUBECTL_WRITE), words[0] if words else "")
        words = words[words.index(sub):] if sub in words else words
        if sub == "rollout":
            if len(words) > 1 and words[1] in {"history", "status"}:
                return None
            return "kubectl rollout: only history/status"
        if sub not in KUBECTL_OK:
            return f"kubectl {sub} is not read-only"
        if sub == "config" and (len(words) < 2 or words[1] not in KUBECTL_CONFIG_OK):
            return "kubectl config: only view/get-contexts/current-context"
        if sub == "auth" and (len(words) < 2 or words[1] not in {"can-i", "whoami"}):
            return "kubectl auth: only can-i/whoami"
        if sub == "logs" and any(a in {"-f", "--follow"} for a in args):
            return "kubectl logs -f never returns; drop -f and use --since"
        return None
    if prog == "helm":
        sub = next((w for w in words if w in HELM_OK), words[0] if words else "")
        return None if sub in HELM_OK else f"helm {sub} is not read-only"
    if prog in {"terraform", "tofu", "terragrunt"}:
        sub = words[0] if words else ""
        if prog == "terragrunt" and sub == "run-all" and len(words) > 1:
            sub = words[1]
        if sub not in TERRAFORM_OK:
            return f"{prog} {sub} is not read-only"
        if sub == "state" and (len(words) < 2 or words[1] not in TERRAFORM_STATE_OK):
            return f"{prog} state: only list/show/pull"
        if sub == "workspace" and (len(words) < 2 or words[1] not in TERRAFORM_WORKSPACE_OK):
            return f"{prog} workspace: only list/show"
        if sub == "fmt" and not any(a in {"-check", "--check", "-diff"} for a in args):
            return f"{prog} fmt rewrites files; use fmt -check -diff"
        if sub == "plan" and any(a.startswith("-destroy") for a in args):
            return None  # a destroy plan is still only a plan
        return None
    if prog in CLOUD_PROGRAMS:
        if any(CLOUD_WRITE_WORDS.match(w) for w in words):
            hit = next(w for w in words if CLOUD_WRITE_WORDS.match(w))
            return f"{prog} ... {hit} changes something"
        if prog in {"gsutil"}:
            sub = words[0] if words else ""
            return None if sub in {"ls", "cat", "stat", "du", "version", "iam"} and "ch" not in words else f"gsutil {sub} is not read-only"
        if any(CLOUD_READ_VERBS.match(w) for w in words):
            return None
        return f"{prog}: no read verb (list/describe/get/...) found"
    if prog in {"curl", "wget", "http", "xh"}:
        method = "GET"
        for i, a in enumerate(args):
            if a in {"-X", "--request"} and i + 1 < len(args):
                method = args[i + 1].upper()
            elif a.startswith("-X") and len(a) > 2:
                method = a[2:].upper()
        if method not in HTTP_READ_METHODS:
            return f"HTTP {method} is not read-only"
        # -G (also bundled, e.g. -sG) turns --data* into ?query on a GET
        as_query = any(a == "--get" or (re.match(r"^-[A-Za-z]+$", a) and "G" in a) for a in args)
        data_flags = {"-d", "--data", "--data-raw", "--data-binary", "--data-urlencode"}
        bad = [a for a in args if (a in HTTP_WRITE_FLAGS - {"-X", "--request"} and not (as_query and a in data_flags)) or
               (any(a.startswith(f + "=") for f in ("--json", "--output")) or (a.startswith("--data") and "=" in a.split(" ")[0] and not as_query))]
        if bad:
            return f"{prog} {bad[0]} sends a body or writes a file"
        if prog in {"http", "xh"} and words and words[0].upper() not in HTTP_READ_METHODS and "=" in " ".join(words):
            return f"{prog} with key=value items sends a body"
        return None
    return f"{prog} is not on the read-only allowlist"


def check(command: str) -> str | None:
    parts = split_commands(command)
    if isinstance(parts, str):
        return parts
    if re.search(r"(?<![|&>])&\s*$", command.strip()):
        return "background jobs are not allowed"
    for toks in parts:
        reason = check_simple(toks)
        if reason:
            return reason
    return None


def main() -> int:
    if len(sys.argv) >= 3 and sys.argv[1] == "--check":
        r = check(" ".join(sys.argv[2:]))
        print("BLOCK: " + r if r else "ALLOW")
        return 0 if r is None else 2
    try:
        payload = json.load(sys.stdin)
    except Exception as e:  # malformed input: fail closed
        print(f"readonly-guard: cannot read hook input ({e}); blocking", file=sys.stderr)
        return 2
    if payload.get("tool_name") != "Bash":
        return 0  # no decision: normal permission flow
    command = (payload.get("tool_input") or {}).get("command", "")
    reason = check(command)
    if reason is None:
        return 0
    print(f"readonly-guard: blocked ({reason}). This session is in read-only "
          f"investigation mode. Ask the user to run it, or start a new session "
          f"without the readonly-guard skill.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
