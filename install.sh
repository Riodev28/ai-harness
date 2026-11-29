#!/usr/bin/env bash
# Link the harness agents, skills and shared docs into Claude Code.
# Usage: ./install.sh                     install for your user (~/.claude)
#        ./install.sh /path/to/project    install for one project (<project>/.claude)
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ $# -gt 1 ]; then
  echo "Usage: $0 [project-path]" >&2
  exit 1
fi

if [ $# -eq 1 ]; then
  [ -d "$1" ] || { echo "Not a directory: $1" >&2; exit 1; }
  target="$(cd "$1" && pwd)/.claude"
else
  target="$HOME/.claude"
fi

link() { # link <source> <destination>
  if [ -e "$2" ] && [ ! -L "$2" ]; then
    echo "skip   $2 (exists and is not a link)" >&2
    return
  fi
  ln -sfn "$1" "$2"
  echo "link   $2 -> $1"
}

mkdir -p "$target/skills" "$target/agents"

# Remove links from earlier layouts that point into this repo and no longer exist there.
for dir in "$target/skills" "$target/agents"; do
  for entry in "$dir"/*; do
    [ -L "$entry" ] || continue
    dest="$(readlink "$entry")"
    case "$dest" in
      "$repo"/*) [ -e "$dest" ] || { rm "$entry"; echo "remove $entry (no longer in the harness)"; } ;;
    esac
  done
done

for agent in "$repo"/agents/*.md; do
  link "$agent" "$target/agents/$(basename "$agent")"
done

for skill in "$repo"/skills/*/; do
  link "${skill%/}" "$target/skills/$(basename "$skill")"
done

# Agents and skills reach the shared docs through ../shared and ../../shared,
# so shared must sit next to agents and skills.
link "$repo/shared" "$target/shared"

echo
echo "Done. Restart Claude Code, then start a session from your project root with:"
echo "  claude --agent orchestrator"
