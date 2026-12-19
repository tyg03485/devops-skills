#!/bin/sh
# Link (or copy) the skills in this repo into the folders each harness reads.
#
#   ~/.claude/skills/<skill>   Claude Code (personal skills)
#   ~/.agents/skills/<skill>   Codex CLI / IDE and the Zed Agent
#
# Orchestrators that run Claude Code or Codex in their own terminals or
# worktrees (for example Orca) pick these up through the agent they run.
#
# Usage:
#   ./install.sh                 link into both folders (git pull = update)
#   ./install.sh --copy          copy instead of link
#   ./install.sh --claude-only | --agents-only
#   ./install.sh --uninstall     remove only links/copies this script made
#   ./install.sh --dry-run       print what would happen
#
# Existing folders that this script did not create are never overwritten.
set -eu

REPO_DIR=$(cd "$(dirname "$0")" && pwd)
SKILLS_DIR="$REPO_DIR/skills"
CLAUDE_DIR="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
AGENTS_DIR="${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}"
MARKER=".installed-by-devops-skills"
# Skills that only work in Claude Code (they use Claude Code hooks).
CLAUDE_ONLY="readonly-guard"

mode=link; targets="claude agents"; action=install; dry=""
for arg in "$@"; do
  case "$arg" in
    --copy) mode=copy ;;
    --claude-only) targets="claude" ;;
    --agents-only) targets="agents" ;;
    --uninstall) action=uninstall ;;
    --dry-run) dry=1 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

run() { if [ -n "$dry" ]; then echo "would: $*"; else "$@"; fi; }

ours() {  # is $1 something this script installed?
  if [ -L "$1" ]; then
    case "$(readlink "$1")" in "$SKILLS_DIR"/*) return 0 ;; esac
    return 1
  fi
  [ -f "$1/$MARKER" ]
}

for t in $targets; do
  case "$t" in claude) dest="$CLAUDE_DIR" ;; agents) dest="$AGENTS_DIR" ;; esac
  run mkdir -p "$dest"
  for src in "$SKILLS_DIR"/*/; do
    name=$(basename "$src")
    if [ "$t" = agents ] && echo " $CLAUDE_ONLY " | grep -q " $name "; then
      continue
    fi
    target="$dest/$name"
    if [ "$action" = uninstall ]; then
      if ours "$target"; then
        if [ -L "$target" ]; then run unlink "$target"; else run rm -r -- "$target"; fi
        echo "removed $target"
      fi
      continue
    fi
    if [ -e "$target" ] || [ -L "$target" ]; then
      if ours "$target"; then
        if [ "$mode" = link ] && [ -L "$target" ]; then
          echo "ok   $target"; continue
        elif [ "$mode" = copy ] && [ -L "$target" ]; then
          run unlink "$target"          # switch link -> copy below
        else
          echo "skip $target: an earlier copy exists; run --uninstall, then install again to refresh"
          continue
        fi
      else
        echo "skip $target: already exists and was not installed by this script"
        continue
      fi
    fi
    if [ "$mode" = link ]; then
      run ln -s "${src%/}" "$target"
    else
      run cp -R "${src%/}" "$target"
      run touch "$target/$MARKER"
    fi
    echo "$mode $target"
  done
done

if [ "$action" = install ]; then
  cat <<EOF

Done. Next steps:
  1. Restart your agent sessions so they load the new skills.
  2. Point the Terraform skills at your private conventions file:
       mkdir -p ~/.config/devops-skills
       cp "$SKILLS_DIR/infra-conventions-discover/references/conventions-template.md" \\
          ~/.config/devops-skills/infra-conventions.md      # or ask the agent to run infra-conventions-discover
  3. For investigations, copy config/investigation.example.md to
     ~/.config/devops-skills/investigation.md and fill in your endpoints.
EOF
fi
