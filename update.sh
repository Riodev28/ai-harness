#!/usr/bin/env bash
# Update the harness and reinstall it everywhere it is installed: ~/.claude and
# every project that ran install.sh (links, guardrail hook, modern-web-guidance).
# It always previews first (a dry run), then asks before applying.
# Usage: ./update.sh [--dry-run | --yes] [--scan DIR]... [project-path]...
#   project-path reinstall only into these projects (<project>/.claude); without
#                one, reinstall into every install found
#   --dry-run    preview only: fetch and show what would change, change nothing else
#   --yes        apply after the preview without asking
#   --scan DIR   also look for installs under DIR (default: $HOME), repeatable
set -euo pipefail

# The braces make bash read the whole script before running it, so the
# fast-forward below can rewrite this file safely.
{

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
registry="$repo/.installs"
mode=ask
scan_roots=()
projects=()
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) mode=dry ;;
    --yes|-y) mode=yes ;;
    --scan) [ $# -ge 2 ] || { echo "--scan needs a directory" >&2; exit 1; }
            scan_roots+=("$2"); shift ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "Unknown option: $1 (see --help)" >&2; exit 1 ;;
    *) [ -d "$1" ] || { echo "Not a directory: $1" >&2; exit 1; }
       projects+=("$(cd "$1" && pwd)/.claude") ;;
  esac
  shift
done
[ ${#scan_roots[@]} -gt 0 ] || scan_roots=("$HOME")

# ---- Output helpers: colour only on a terminal, and never with NO_COLOR ----
if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
  B=$'\e[1m' D=$'\e[2m' R=$'\e[31m' G=$'\e[32m' Y=$'\e[33m' C=$'\e[36m' N=$'\e[0m'
else
  B='' D='' R='' G='' Y='' C='' N=''
fi
title() { printf '\n%s%s%s\n' "$B" "$1" "$N"; }
ok()    { printf '  %s✓%s %s\n' "$G" "$N" "$1"; }
warn()  { printf '  %s!%s %s\n' "$Y" "$N" "$1"; }
fail()  { printf '  %s✗%s %s\n' "$R" "$N" "$1"; }
item()  { printf '  %s•%s %s\n' "$C" "$N" "$1"; }
hint()  { printf '  %s→ %s%s\n' "$D" "$1" "$N"; }
short() { case "$1" in "$HOME"/*) echo "~${1#"$HOME"}" ;; *) echo "$1" ;; esac; }
where() { # where <target .claude dir>: how an install is shown
  if [ "$1" = "$HOME/.claude" ]; then echo "~/.claude ${D}(user)${N}"
  else echo "$(short "$(dirname "$1")")"; fi
}
plural() { [ "$1" -eq 1 ] && echo "$1 $2" || echo "$1 ${2}s"; }

cd "$repo"
upstream="$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null)" \
  || { fail "The harness branch has no upstream to update from." >&2; exit 1; }

printf '%sHarness update%s%s\n' "$B" "$N" "$([ "$mode" = dry ] && echo " ${Y}(dry run)${N}")"
printf '  %srepo  %s %s\n' "$D" "$N" "$(short "$repo")"
printf '  %sbranch%s %s ← %s\n' "$D" "$N" "$(git rev-parse --abbrev-ref HEAD)" "$upstream"

# ---- Preview: changes nothing but the remote-tracking branch ----
git fetch --quiet "${upstream%%/*}"
behind="$(git rev-list --count 'HEAD..@{u}')"
ahead="$(git rev-list --count '@{u}..HEAD')"
dirty="$(git status --porcelain --untracked-files=no)"

title "Harness"
if [ "$behind" -eq 0 ]; then
  ok "Already up to date"
else
  printf '  %s↓%s %s\n' "$C" "$N" "$(plural "$behind" "new commit")"
  git log --format="      ${D}%h${N}  %s" 'HEAD..@{u}'
  printf '      %s%s%s\n' "$D" "$(git diff --shortstat 'HEAD...@{u}' | sed 's/^ *//')" "$N"
  git diff --name-status --diff-filter=AD 'HEAD...@{u}' -- 'agents/*.md' 'skills/*/SKILL.md' |
    while read -r st path; do
      case "$path" in agents/*) kind=agent name="$(basename "$path" .md)" ;;
                      *)        kind=skill name="$(basename "$(dirname "$path")")" ;; esac
      if [ "$st" = A ]; then printf '  %s+ new %s%s      %s\n' "$G" "$kind" "$N" "$name"
      else printf '  %s− removed %s%s  %s\n' "$R" "$kind" "$N" "$name"; fi
    done
fi

# Installs: those install.sh recorded, plus any .claude whose orchestrator links
# into this repo (finds projects installed before the registry existed).
if [ ${#projects[@]} -gt 0 ]; then
  targets="$(printf '%s\n' "${projects[@]}" | sort -u)"
else
  targets="$(
    { [ -f "$registry" ] && cat "$registry"
      for root in "${scan_roots[@]}"; do
        find "$root" -maxdepth 6 \
          \( -name node_modules -o -name .git -o -name .cache -o -name .npm -o -name .bun -o -path "$repo" \) -prune \
          -o -type l -path '*/.claude/agents/orchestrator.md' -print 2>/dev/null
      done | while read -r link; do
        case "$(readlink "$link")" in "$repo"/*) dirname "$(dirname "$link")" ;; esac
      done
    } | while read -r t; do [ -d "$t" ] && echo "$t"; done | sort -u
  )"
  [ -n "$targets" ] || targets="$HOME/.claude"
fi
count="$(wc -l <<<"$targets")"

title "Installs to refresh ($count)"
while read -r t; do item "$(where "$t")"; done <<<"$targets"
hint "each gets: agent and skill links, guardrail hook, modern-web-guidance"

if [ "$behind" -gt 0 ] && { [ -n "$dirty" ] || [ "$ahead" -gt 0 ]; }; then
  title "${R}Cannot update the harness${N}"
  if [ -n "$dirty" ]; then
    n="$(wc -l <<<"$dirty")"
    fail "$(plural "$n" "file") with uncommitted changes:"
    head -5 <<<"$dirty" | sed "s/^/      ${D}/; s/\$/${N}/"
    [ "$n" -gt 5 ] && printf '      %s… and %d more%s\n' "$D" $((n - 5)) "$N"
  fi
  [ "$ahead" -gt 0 ] && fail "$(plural "$ahead" "local commit") not on $upstream, so it cannot fast-forward"
  hint "commit, stash or discard them yourself, then run this again"
  [ "$mode" = dry ] && exit 0 || exit 1
fi

if [ "$mode" = dry ]; then
  printf '\n%sDry run: nothing changed.%s Run again without --dry-run to apply.\n' "$Y" "$N"
  exit 0
fi

if [ "$mode" = ask ]; then
  echo
  action="refresh $(plural "$count" install)"
  [ "$behind" -gt 0 ] && action="update the harness and $action"
  read -r -p "${B}Apply?${N} This will $action. [y/N] " reply
  case "$reply" in y|Y|yes|YES) ;; *) echo "Not applied."; exit 0 ;; esac
fi

# ---- Apply ----
title "Applying"
if [ "$behind" -gt 0 ]; then
  git merge --ff-only --quiet '@{u}'
  ok "Harness updated to $(git log -1 --format='%h %s')"
fi

# On a full run, keep only installs that still exist; install.sh re-adds each
# one it completes.
[ ${#projects[@]} -gt 0 ] || : > "$registry"

logs="$(mktemp -d "${TMPDIR:-/tmp}/harness-update.XXXXXX")"
i=0 failed=0 keep_logs=''
while read -r t; do
  i=$((i + 1))
  log="$logs/$i.log"
  printf '  %s[%d/%d]%s %s … ' "$D" "$i" "$count" "$N" "$(where "$t")"
  if [ "$t" = "$HOME/.claude" ]; then set --; else set -- "$(dirname "$t")"; fi
  if "$repo/install.sh" "$@" </dev/null >"$log" 2>&1; then
    printf '%sdone%s\n' "$G" "$N"
  else
    failed=$((failed + 1)) keep_logs=1
    printf '%sfailed%s\n' "$R" "$N"
    tail -3 "$log" | sed "s/^/      ${D}/; s/\$/${N}/"
    hint "full log: $log"
  fi
  skipped="$(grep -c '^skip' "$log" || true)"
  if [ "$skipped" -gt 0 ]; then
    keep_logs=1
    warn "$(plural "$skipped" "file") left alone (exists and is not a link), see $log"
  fi
done <<<"$targets"
[ -n "$keep_logs" ] || rm -rf "$logs"

echo
if [ "$failed" -gt 0 ]; then
  printf '%s%d of %d installs failed.%s\n' "$R" "$failed" "$count" "$N" >&2
  exit 1
fi
printf '%sAll %s refreshed.%s Restart Claude Code sessions to load the changes.\n' "$G" "$(plural "$count" install)" "$N"
exit 0
}
