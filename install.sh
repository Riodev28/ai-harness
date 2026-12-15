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

# Guardrail hook: asks before state-changing git, dependency, publish and infra
# commands, and denies what no gate authorizes (see shared/GIT.md, shared/GATES.md).
# Registered in settings.json; any earlier registration of it is replaced.
command -v python3 >/dev/null || { echo "python3 not found: the guardrail hook needs it." >&2; exit 1; }
settings="$target/settings.json"
[ -f "$settings" ] && cp "$settings" "$settings.bak"
python3 -I - "$settings" "$repo/hooks/guard-bash.py" <<'PY'
import json, pathlib, sys
path, hook = pathlib.Path(sys.argv[1]), sys.argv[2]
data = json.loads(path.read_text()) if path.exists() and path.read_text().strip() else {}
entries = data.setdefault("hooks", {}).setdefault("PreToolUse", [])
for entry in entries:
    entry["hooks"] = [h for h in entry.get("hooks", []) if "guard-bash.py" not in h.get("command", "")]
entries[:] = [e for e in entries if e.get("hooks")]
entries.append({"matcher": "Bash", "hooks": [{"type": "command", "command": f"python3 -I '{hook}'"}]})
path.write_text(json.dumps(data, indent=2) + "\n")
print(f"hook   {path} -> {hook}")
PY

# Mandatory skill: modern-web-guidance. The install stops here if it fails.
command -v npx >/dev/null || { echo "npx not found: install Node.js, then run this script again." >&2; exit 1; }
echo "Installing the mandatory modern-web-guidance skill..."
(cd "$(dirname "$target")" && npx modern-web-guidance@latest install)

# Remember this target so update.sh can reinstall it.
registry="$repo/.installs"
grep -qxF "$target" "$registry" 2>/dev/null || echo "$target" >> "$registry"

echo
echo "Done. Restart Claude Code, then start a session from your project root with:"
echo "  claude --agent orchestrator"
