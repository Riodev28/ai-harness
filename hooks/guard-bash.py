#!/usr/bin/env python3
"""PreToolUse hook for Bash: enforces the harness's git and gate rules.

- "allow": a commit, push, merge or pull request whose files are all docs or
  specs (see is_doc). It runs without a prompt.
- "ask": the same commands when any file is code, every other state-changing
  git command, dependencies, publishing and infrastructure. The permission
  prompt shows the command, and the user's confirmation is the approval.
- "deny": what no gate authorizes (history rewrites, migrations, seeders,
  deleting data). The user runs it outside the session.
- No output: everything else follows the normal permission flow.

See shared/GIT.md and shared/GATES.md. Input and output follow the Claude Code
hooks contract (JSON on stdin with tool_name, tool_input and cwd; JSON on stdout).
"""
import json
import os
import re
import shlex
import subprocess
import sys

# ---------------------------------------------------------------- docs vs code

DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".adoc", ".txt"}
DOC_DIRS = ("docs/",)
# Files that steer the agents behave like code, even when they are Markdown.
STEERING_DIRS = ("agents/", "skills/", "hooks/", ".claude/")
STEERING_NAMES = {"CLAUDE.md", "AGENTS.md", "GEMINI.md"}


def is_doc(path):
    """True when a repository path is documentation or a spec."""
    p = path.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    name = p.rsplit("/", 1)[-1]
    if name in STEERING_NAMES or p.startswith(STEERING_DIRS):
        return False
    if p.startswith(DOC_DIRS):
        return True
    return os.path.splitext(name)[1].lower() in DOC_EXTENSIONS


# ------------------------------------------------------------------ rule tables

GIT_READ_ONLY = {
    "status", "diff", "log", "show", "blame", "grep", "ls-files", "ls-tree",
    "rev-parse", "describe", "shortlog", "cat-file", "reflog", "help", "version",
    "merge-base", "name-rev", "for-each-ref", "check-ignore", "archive", "rev-list",
}
# Subcommands that only read when called bare or with one of these arguments.
GIT_LISTING = {
    "branch": {"--list", "-l", "-a", "-r", "--all", "--remotes", "--show-current", "-v", "-vv", "--contains", "--merged", "--no-merged"},
    "tag": {"-l", "--list", "--contains", "--points-at"},
    "remote": {"-v", "show", "get-url"},
    "worktree": {"list"},
    "stash": {"list", "show"},
    "config": {"--get", "--list", "-l", "--get-all", "--get-regexp"},
}
BARE_IS_LISTING = {"branch", "tag", "remote"}
# Flags that only shape a branch listing. Any other flag makes `git branch` ask.
BRANCH_DISPLAY = {"--sort", "--format", "--points-at", "--no-contains", "--column", "--no-column", "--color", "--no-color",
                  "--abbrev", "--no-abbrev", "--ignore-case", "-i", "--verbose", "-q", "--quiet"}
GIT_DENY = [
    (r"\bpush\b.*(\s--force\b|\s-f\b|\s--force-with-lease\b|\s\+\S)", "force-push rewrites remote history"),
    (r"\breset\b.*--hard\b", "reset --hard discards work"),
    (r"\bclean\b.*\s-\w*f", "clean -f deletes untracked files"),
    (r"\bbranch\b.*\s-D\b", "branch -D deletes an unmerged branch"),
    (r"\b(filter-branch|filter-repo)\b", "it rewrites history"),
    (r"\breflog\s+(expire|delete)\b", "it prunes the reflog"),
    (r"\bgc\b.*--prune", "it prunes objects"),
    (r"\bupdate-ref\b.*\s-d\b", "it deletes a ref"),
]
ASK_PATTERNS = [
    (r"^docker\s+(push|login)\b", "publishes an image"),
    (r"^(terraform|tofu)\s+(apply|destroy|import|state\s+(rm|mv|push))\b", "changes infrastructure"),
    (r"^kubectl\s+(apply|create|delete|patch|replace|scale|rollout|edit|set|label|annotate|drain|cordon)\b", "changes a cluster"),
    (r"^helm\s+(install|upgrade|uninstall|rollback|delete)\b", "changes a cluster"),
    (r"^gh\s+(release\s+create|pr\s+close|repo\s+(create|delete)|secret\s+set|variable\s+set|workflow\s+run|run\s+(rerun|cancel))\b", "changes a remote"),
    (r"^(npm|pnpm|yarn|bun)\s+publish\b|^twine\s+upload\b|^cargo\s+publish\b", "publishes a package"),
    (r"^(pip3?|uv\s+pip|uv|poetry|npm|pnpm|yarn|bun|cargo|go|composer|gem|bundle)\s+(install|i|add|remove|uninstall|update|upgrade|get)\b(?!.*--dry-run)", "installs or changes a dependency, a G2 high-risk point"),
    (r"^(vercel|netlify|flyctl|fly|heroku|railway)\b.*\b(deploy|--prod|env\s+(add|rm|pull))\b", "deploys or changes a remote environment"),
    (r"^(aws|gcloud|az)\s+\S+\s+(create|delete|update|put|deploy|set|remove|terminate)", "changes cloud resources"),
]
DENY_PATTERNS = [
    (r"\b(prisma\s+migrate\s+(deploy|dev|reset)|prisma\s+db\s+(push|seed)|alembic\s+(upgrade|downgrade)|flyway\s+migrate|knex\s+(migrate|seed)|sequelize\s+db:(migrate|seed)|rails\s+db:(migrate|seed|drop|reset)|rake\s+db:|manage\.py\s+(migrate|flush|loaddata)|drizzle-kit\s+(push|migrate)|typeorm\s+migration:run)\b",
     "Migrations and seeders are run by the developer or DBA, never by an agent; draft them and hand them over (GATES.md)."),
    (r"\b(DROP\s+(TABLE|DATABASE|SCHEMA)|TRUNCATE\s+TABLE|DELETE\s+FROM)\b",
     "Modifying or deleting data needs a data-change proposal that the developer runs (GATES.md)."),
]
# Commands that can share a chain with a docs-only git step without blocking the allow.
NEUTRAL = {"cd", "pwd", "true", "echo"}

# ------------------------------------------------------------------ git queries


def run(cwd, *cmd, timeout=10):
    """Run a read-only command; return stdout or None on any failure."""
    if cwd is None:
        return None
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return proc.stdout if proc.returncode == 0 else None


def names(out):
    return {line.strip() for line in (out or "").splitlines() if line.strip()}


def status_files(cwd, pathspecs):
    """Changed and untracked files under the pathspecs (porcelain -z)."""
    out = run(cwd, "git", "status", "--porcelain", "-z", "-uall", "--", *pathspecs)
    if out is None:
        return None
    files, entries, i = set(), out.split("\0"), 0
    while i < len(entries):
        entry = entries[i]
        if len(entry) > 3:
            files.add(entry[3:])
            if entry[0] in "RC":
                i += 1
        i += 1
    return files


def default_base(cwd):
    """The remote default branch, for example origin/main."""
    ref = run(cwd, "git", "rev-parse", "--abbrev-ref", "origin/HEAD")
    return ref.strip() if ref and ref.strip() != "origin/HEAD" else None


def split_options(args, takes_value):
    """Return (flags, positionals) for git-style arguments."""
    flags, positionals, i = [], [], 0
    while i < len(args):
        a = args[i]
        if a == "--":
            positionals += args[i + 1:]
            break
        if a.startswith("--"):
            flags.append(a)
            if "=" not in a and a in takes_value:
                i += 1
        elif a.startswith("-") and len(a) > 1:
            flags.append(a)
            if a[-1] in takes_value and len(a) == 2 or (len(a) > 2 and a[-1] in takes_value and a[1:].isalpha()):
                i += 1
        else:
            positionals.append(a)
        i += 1
    return flags, positionals


def files_add(cwd, args, ctx):
    flags, specs = split_options(args, set())
    if not specs and not ({"-A", "--all", "-u", "--update"} & set(flags)):
        return set()
    files = status_files(cwd, specs)
    if files is not None:
        ctx["staged"] |= files
    return files


def files_commit(cwd, args, ctx):
    flags, specs = split_options(args, {"m", "F", "C", "c", "t", "--message", "--file", "--author", "--date",
                                        "--reuse-message", "--reedit-message", "--template", "--fixup", "--squash"})
    staged = names(run(cwd, "git", "diff", "--cached", "--name-only"))
    if run(cwd, "git", "rev-parse", "--git-dir") is None:
        return None
    files = staged | ctx["staged"]
    if any(f in {"-a", "--all"} or (not f.startswith("--") and "a" in f[1:] and f[1:].isalpha()) for f in flags):
        files |= names(run(cwd, "git", "diff", "--name-only", "HEAD"))
    if specs:
        found = status_files(cwd, specs)
        if found is None:
            return None
        files |= found
    if "--amend" in flags:
        files |= names(run(cwd, "git", "show", "--name-only", "--format=", "HEAD"))
    ctx["pending"] |= files
    return files


def files_push(cwd, args, ctx):
    flags, positionals = split_options(args, {"o", "--repo", "--push-option", "--receive-pack", "--exec"})
    if {"--all", "--mirror", "--tags", "--delete", "-d"} & set(flags):
        return None
    branch = (run(cwd, "git", "rev-parse", "--abbrev-ref", "HEAD") or "").strip()
    if any(ref not in {branch, "HEAD", f"HEAD:{branch}", f"{branch}:{branch}"} for ref in positionals[1:]):
        return None
    upstream = run(cwd, "git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    base = upstream.strip() if upstream else default_base(cwd)
    if not base:
        return None
    out = run(cwd, "git", "log", "--name-only", "--format=", f"{base}..HEAD")
    return None if out is None else names(out) | ctx["pending"]


def files_merge(cwd, args, ctx):
    flags, positionals = split_options(args, {"m", "s", "X", "F", "--message", "--strategy", "--strategy-option", "--file"})
    if {"--abort", "--continue", "--quit"} & set(flags) or len(positionals) != 1:
        return None
    out = run(cwd, "git", "diff", "--name-only", f"HEAD...{positionals[0]}")
    return None if out is None else names(out)


def files_pr_create(cwd, args, ctx):
    base = None
    for i, a in enumerate(args):
        if a in {"-B", "--base"} and i + 1 < len(args):
            base = "origin/" + args[i + 1]
        elif a.startswith("--base="):
            base = "origin/" + a.split("=", 1)[1]
    if any(a in {"-H", "--head"} or a.startswith("--head=") for a in args):
        return None
    base = base or default_base(cwd)
    if not base:
        return None
    out = run(cwd, "git", "diff", "--name-only", f"{base}...HEAD")
    return None if out is None else names(out) | ctx["pending"]


def files_pr_merge(cwd, args, ctx):
    _, positionals = split_options(args, {"b", "F", "t", "--body", "--body-file", "--subject", "--author-email", "--match-head-commit"})
    out = run(cwd, "gh", "pr", "diff", *positionals[:1], "--name-only", timeout=20)
    return None if out is None else names(out)


# ------------------------------------------------------------------- classifier


def segments(command):
    """Split a shell command into simple commands on ;, &, |, and newlines outside quotes and $( )."""
    parts, buf, quote, depth, i = [], [], None, 0, 0
    while i < len(command):
        ch = command[i]
        if quote == "'":
            quote = None if ch == "'" else quote
        elif ch == "\\" and i + 1 < len(command):
            buf.append(ch + command[i + 1])
            i += 2
            continue
        elif ch == "$" and command[i + 1:i + 2] == "(":
            depth += 1
        elif ch == ")" and depth:
            depth -= 1
        elif quote == '"':
            quote = None if ch == '"' else quote
        elif ch in "'\"" and not depth:
            quote = ch
        elif ch in ";&|\n" and not depth:
            parts.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return [s.strip() for s in parts if s.strip()]


def strip_prefix(tokens):
    """Drop env assignments and wrappers (sudo, env, time, nohup, xargs)."""
    while tokens and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0])
                      or tokens[0] in {"sudo", "env", "time", "nohup", "command", "exec", "xargs"}):
        tokens = tokens[1:]
    return tokens


def git_subcommand(tokens):
    """Return (subcommand, args, -C path) for a git invocation, skipping global options."""
    i, chdir = 1, None
    while i < len(tokens) and tokens[i].startswith("-"):
        if tokens[i] == "-C" and i + 1 < len(tokens):
            chdir = tokens[i + 1]
        i += 2 if tokens[i] in {"-C", "-c", "--git-dir", "--work-tree", "--namespace"} else 1
    return (tokens[i], tokens[i + 1:], chdir) if i < len(tokens) else (None, [], chdir)


def without_repo_option(tokens):
    """Drop gh's -R/--repo, which it accepts anywhere, so the subcommand is always at tokens[1:]."""
    kept, i = [], 0
    while i < len(tokens):
        if tokens[i] in {"-R", "--repo"}:
            i += 1
        elif not tokens[i].startswith(("-R", "--repo=")):
            kept.append(tokens[i])
        i += 1
    return kept


def git_is_read_only(sub, args):
    if sub is None or sub in GIT_READ_ONLY:
        return True
    if sub not in GIT_LISTING:
        return False
    if not args:
        return sub in BARE_IS_LISTING
    if sub == "branch" and any(a.startswith("-") and a.split("=", 1)[0] not in GIT_LISTING[sub] | BRANCH_DISPLAY for a in args):
        return False  # -d, -m or -f still changes a branch when -v or -r is there too
    return any(a in GIT_LISTING[sub] for a in args)


def judge_files(label, files):
    """Return (decision, reason) for a commit-like step given its files."""
    if files is None:
        return "ask", f"{label}: the harness could not tell which files it carries, so it needs your confirmation (GIT.md)."
    if not files:
        return "ask", f"{label}: it carries no changed files that the harness can see, so it needs your confirmation (GIT.md)."
    code = sorted(f for f in files if not is_doc(f))
    if code:
        shown = ", ".join(code[:5]) + (f" and {len(code) - 5} more" if len(code) > 5 else "")
        return "ask", f"{label} includes code ({shown}). Code commits always need your confirmation (GIT.md)."
    return "allow", f"{label}: docs and specs only ({len(files)} files), allowed without confirmation (GIT.md)."


# Attribution trailers, not prose that mentions them: the "Co-Authored-By:" trailer naming
# Claude or Anthropic, and the "Generated with [Claude Code](...)" / robot-emoji footer.
AGENT_ATTRIBUTION = re.compile(r"(?:^|[\s\"'])co-authored-by:[^\n]*(claude|anthropic)|generated with \[claude code\]|\U0001F916 generated with", re.I | re.M)


def classify(command, cwd=None):
    """Return ("allow"|"ask"|"deny"|None, reason) for a full Bash command."""
    for pattern, why in DENY_PATTERNS:
        if re.search(pattern, command, re.I):
            return "deny", why
    # Checked on the whole command, because a heredoc message spans several lines.
    if re.search(r"\bgit\b[^\n]*\bcommit\b", command) and AGENT_ATTRIBUTION.search(command):
        return "deny", ("Commits never carry agent attribution: remove the Co-Authored-By Claude "
                        "or 'Generated with Claude Code' line from the message (GIT.md).")
    ask_reason, allow_reasons, other = None, [], False
    ctx = {"staged": set(), "pending": set()}
    here = cwd
    for seg in segments(command):
        try:
            tokens = strip_prefix(shlex.split(seg))
        except ValueError:
            tokens = strip_prefix(seg.split())
        if not tokens:
            continue
        name, other_repo = tokens[0].rsplit("/", 1)[-1], False
        if name == "gh":
            given, tokens = tokens, without_repo_option(tokens)
            other_repo = tokens != given
        if name == "cd":
            here = os.path.normpath(os.path.join(here, os.path.expanduser(tokens[1]))) if here and len(tokens) > 1 else None
            continue
        if name == "git":
            sub, args, chdir = git_subcommand(tokens)
            where = os.path.normpath(os.path.join(here, chdir)) if here and chdir else here
            if git_is_read_only(sub, args):
                continue
            rest = " " + " ".join([sub] + args)
            for pattern, why in GIT_DENY:
                if re.search(pattern, rest):
                    return "deny", f"git {sub}: {why}. No gate authorizes it; the user runs it outside the session (GIT.md)."
            finder = {"add": files_add, "commit": files_commit, "push": files_push, "merge": files_merge}.get(sub)
            if finder:
                decision, reason = judge_files(f"git {sub}", finder(where, args, ctx))
            else:
                decision, reason = "ask", (f"git {sub} changes the repository or a remote. The user owns git history: "
                                           "approve only if you asked for this exact command (GIT.md).")
        elif name == "gh" and tokens[1:3] in (["pr", "create"], ["pr", "merge"]):
            finder = files_pr_create if tokens[2] == "create" else files_pr_merge
            if tokens[2] == "merge" and any(re.match(r"--delete-branch\b|-[a-zA-Z]*d", a) for a in tokens[3:]):
                decision, reason = "ask", ("gh pr merge: this also deletes the local and remote branch without their own "
                                           "confirmation. Merge without that flag, then clean up (SLICES-AND-WORKTREES.md).")
            else:
                # The files are read from this repository, so they can't vouch for a PR in another one.
                decision, reason = judge_files(f"gh pr {tokens[2]}", None if other_repo else finder(here, tokens[3:], ctx))
        else:
            line = " ".join([name] + tokens[1:])
            hit = next((why for pattern, why in ASK_PATTERNS if re.search(pattern, line)), None)
            if hit:
                decision, reason = "ask", f"This command {hit}. It needs the user's explicit approval (GATES.md)."
            else:
                other = other or name not in NEUTRAL
                continue
        if decision == "ask":
            ask_reason = ask_reason or reason
        else:
            allow_reasons.append(reason)
    if ask_reason:
        return "ask", ask_reason
    if allow_reasons and not other:
        return "allow", " ".join(allow_reasons)
    return None, ""


def main():
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if event.get("tool_name") != "Bash":
        return 0
    decision, reason = classify(event.get("tool_input", {}).get("command", ""), event.get("cwd"))
    if decision:
        json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                          "permissionDecision": decision,
                                          "permissionDecisionReason": reason}}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
