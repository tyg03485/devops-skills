---
name: readonly-guard
description: Put the current Claude Code session into read-only mode for infrastructure work - a PreToolUse hook blocks shell commands that can change anything (kubectl apply/delete/exec, terraform apply, cloud CLI create/update/delete, HTTP POST, file writes) and allows reads (get, describe, logs, plan, list, GET queries). Use at the start of an incident investigation, a production read, or any time the user says "read-only", "don't change anything" or "just look". Claude Code only; other harnesses should rely on read-only credentials and their own approval modes.
license: Apache-2.0
metadata:
  version: "0.1.0"
  harness: claude-code
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: 'python3 "${CLAUDE_SKILL_DIR:-$HOME/.claude/skills/readonly-guard}/scripts/readonly_guard.py"'
---

# Read-only guard

Invoking this skill registers a hook that checks every Bash command before it
runs. A command is allowed only if every part of it (split on `|`, `;`, `&&`,
`||`) matches an allowlist of read-only programs and subcommands. Anything
else is blocked and the reason is shown to you.

## Tell the user

Say in one line: "Read-only mode is on for this session: I can look, not
change. Start a new session to leave it." Skill hooks stay registered until
the conversation ends or is cleared.

## What it does and doesn't do

- Allows: `kubectl get/describe/logs/top/events/auth can-i/rollout history`,
  `helm list/status/get`, `terraform plan/show/validate/fmt -check/state
  list|show`, cloud CLI read verbs (`list`, `describe`, `get-*`, `show`,
  `logging read`, `logs filter-log-events`), `curl`/`wget` GET (including
  `curl -G --data-urlencode`), text tools (`grep`, `jq`, `awk`, `sed`
  without `-i`, ...), read-only `git`, and the bundled helper scripts.
- Blocks: writes to cluster or cloud, `exec`, `port-forward`, `terraform
  apply/destroy/import/state rm|mv`, HTTP methods other than GET/HEAD,
  output redirection to files, command substitution `$(...)`, interpreters
  running inline code (`python -c`, `bash -c`), `sudo`, background jobs.
- It only sees the Bash tool. It does not stop file edits through the editor
  tools or calls through MCP servers. Don't use those to change
  infrastructure either.
- It is a text allowlist, so it can be wrong in both directions. The real
  guarantee is a read-only credential: a viewer kube context and a viewer
  cloud role. Recommend those to the user if `kubectl auth can-i` shows write
  access.

## When a needed command is blocked

Don't look for a way around the guard. Explain what you wanted to run and
why, and give the exact command for the user to run themselves. If the
command is read-only and the guard is wrong, say so; the user can run it,
and the allowlist can be fixed in `scripts/readonly_guard.py`.

## Checking a command by hand

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/readonly_guard.py" --check "kubectl -n app get pods"
```

## If the hook doesn't fire

Run `/hooks` in the session. If the hook is missing, the organisation may
restrict hooks to plugins (install this repo as a plugin instead of a
personal skill), or the skill path differs from the fallback above. If every
Bash call is blocked with "can't open file", the script path didn't resolve;
check where the skill is installed.
