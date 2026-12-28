"""Tests for guard-bash.py. Run: python3 -m unittest discover -s hooks"""
import importlib.util
import json
import pathlib
import subprocess
import sys
import unittest

HOOK = pathlib.Path(__file__).with_name("guard-bash.py")
spec = importlib.util.spec_from_file_location("guard_bash", HOOK)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

ALLOW = [
    "git status", "git diff --stat", "git log --oneline -5", "git -C ../wt status",
    "git branch", "git branch --show-current", "git worktree list", "git stash list",
    "git config --get user.name", "git tag -l", "git remote -v", "git archive HEAD | tar -x -C /tmp/x",
    "python3 -m unittest", "ls -la && git diff", "grep -rn commit src/",
    "echo 'git push'", "pip install --dry-run requests", "kubectl get pods", "terraform plan",
]
ASK = [
    "git add .", "git commit -m 'x'", "git push origin main", "git checkout -b feat",
    "git switch main", "git stash", "git worktree add ../wt -b slice/1", "git branch new-feature",
    "git -c user.name=x commit -m y", "git tag v1.0", "git merge main", "git rebase main",
    "cd repo && git commit -am wip", "FOO=1 git push", "git fetch", "git pull",
    "pip install requests", "npm install lodash", "bun add zod", "uv add httpx",
    "docker push registry/app:1", "terraform apply", "kubectl apply -f k8s/",
    "helm upgrade app ./chart", "gh pr create --fill", "vercel deploy --prod",
]
DENY = [
    "git push --force origin main", "git push -f", "git reset --hard HEAD~1", "git clean -fd",
    "git branch -D old", "git filter-branch --tree-filter x", "npx prisma migrate deploy",
    "python manage.py migrate", "bin/rails db:seed", "psql -c 'DELETE FROM users'",
    "alembic upgrade head",
]


class ClassifyTest(unittest.TestCase):
    def test_allowed(self):
        for cmd in ALLOW:
            with self.subTest(cmd=cmd):
                self.assertIsNone(guard.classify(cmd)[0])

    def test_ask(self):
        for cmd in ASK:
            with self.subTest(cmd=cmd):
                self.assertEqual(guard.classify(cmd)[0], "ask")

    def test_deny(self):
        for cmd in DENY:
            with self.subTest(cmd=cmd):
                self.assertEqual(guard.classify(cmd)[0], "deny")

    def test_deny_wins_over_ask_in_a_chain(self):
        self.assertEqual(guard.classify("git add . && git push --force")[0], "deny")


class MergeCleanupTest(unittest.TestCase):
    """Each deletion after a merge needs the user's confirmation (SLICES-AND-WORKTREES.md)."""

    def test_every_deletion_asks(self):
        # The rules forbid --force; asking is only the fallback if an agent tries it.
        # Deleting the remote branch is covered in DocsOnlyCommitTest, which can have unpushed docs.
        for cmd in ("git worktree remove ../app-worktrees/0004-x", "git worktree remove --force ../app-worktrees/0004-x",
                    "git branch -d slice/0004-x", "git branch --delete slice/0004-x"):
            with self.subTest(cmd=cmd):
                self.assertEqual(guard.classify(cmd, str(HOOK.parent))[0], "ask")

    def test_a_listing_flag_does_not_hide_a_branch_change(self):
        for cmd in ("git branch -d -v slice/x", "git branch -v -d slice/x", "git branch -vd slice/x", "git branch -dr origin/x",
                    "git branch -r --delete origin/x", "git branch -v --del slice/x", "git branch -v -m old new",
                    "git branch -v -f slice/x main", "git branch -a --set-upstream-to=origin/x"):
            with self.subTest(cmd=cmd):
                self.assertEqual(guard.classify(cmd, str(HOOK.parent))[0], "ask")
        self.assertEqual(guard.classify("git branch -v -D slice/x")[0], "deny")

    def test_gh_repo_option_does_not_hide_the_subcommand(self):
        self.assertEqual(guard.classify("gh -R o/r release create v1")[0], "ask")
        self.assertEqual(guard.classify("gh pr -R o/r close 7")[0], "ask")
        self.assertIsNone(guard.classify("gh -R o/r pr view 7")[0])

    def test_listing_branches_does_not_ask(self):
        for cmd in ("git branch -a", "git branch -vv", "git branch --list 'slice/*'", "git branch --merged main",
                    "git branch -a --sort=-committerdate", "git branch -r --format '%(refname)'", "git branch --contains HEAD"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(guard.classify(cmd, str(HOOK.parent))[0])

    def test_checking_the_merge_does_not_ask(self):
        for cmd in ("gh pr view 7 --json state,headRefOid", "git rev-parse slice/0004-x",
                    "git merge-base --is-ancestor slice/0004-x main", "cd ../app-worktrees/0004-x && git status --short"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(guard.classify(cmd, str(HOOK.parent))[0])


class HookContractTest(unittest.TestCase):
    def run_hook(self, payload):
        out = subprocess.run([sys.executable, "-I", str(HOOK)], input=json.dumps(payload),
                             capture_output=True, text=True, check=True)
        return out.stdout

    def test_emits_permission_decision(self):
        out = json.loads(self.run_hook({"tool_name": "Bash", "tool_input": {"command": "git commit -m x"}}))
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PreToolUse")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "ask")
        self.assertIn("GIT.md", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_silent_for_read_only_and_other_tools(self):
        self.assertEqual(self.run_hook({"tool_name": "Bash", "tool_input": {"command": "git status"}}), "")
        self.assertEqual(self.run_hook({"tool_name": "Read", "tool_input": {"file_path": "x"}}), "")


def sh(cwd, *cmd):
    subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True)


class DocsOnlyCommitTest(unittest.TestCase):
    """Commits, pushes, merges and PRs run without a prompt only when every file is docs."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.remote, self.repo = root / "remote.git", root / "repo"
        sh(root, "git", "init", "-q", "--bare", "-b", "main", str(self.remote))
        sh(root, "git", "init", "-q", "-b", "main", str(self.repo))
        for k, v in {"user.name": "t", "user.email": "t@example.invalid"}.items():
            sh(self.repo, "git", "config", k, v)
        self.write("src/app.py", "x = 1\n")
        self.write("README.md", "# app\n")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-q", "-m", "base")
        sh(self.repo, "git", "remote", "add", "origin", str(self.remote))
        sh(self.repo, "git", "push", "-q", "-u", "origin", "main")
        sh(self.repo, "git", "remote", "set-head", "origin", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, text):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def decide(self, command):
        return guard.classify(command, str(self.repo))

    def test_is_doc(self):
        for path in ["README.md", "docs/analysis/0001-x.md", "docs/ledger/2026-12-15.jsonl", "shared/GIT.md", "notes.txt"]:
            self.assertTrue(guard.is_doc(path), path)
        for path in ["src/app.py", "agents/qa.md", "skills/qa/SKILL.md", "CLAUDE.md", ".claude/settings.json", "package.json"]:
            self.assertFalse(guard.is_doc(path), path)

    def test_staged_docs_commit_is_allowed(self):
        self.write("docs/spec.md", "spec\n")
        sh(self.repo, "git", "add", "docs/spec.md")
        self.assertEqual(self.decide("git commit -m 'docs: spec'")[0], "allow")

    def test_staged_code_commit_asks_and_names_the_file(self):
        self.write("src/app.py", "x = 2\n")
        sh(self.repo, "git", "add", "src/app.py")
        decision, reason = self.decide("git commit -m fix")
        self.assertEqual(decision, "ask")
        self.assertIn("src/app.py", reason)

    def test_add_then_commit_in_one_chain(self):
        self.write("docs/spec.md", "spec\n")
        self.write("src/app.py", "x = 2\n")
        self.assertEqual(self.decide("git add docs/spec.md && git commit -m docs")[0], "allow")
        self.assertEqual(self.decide("git add -A && git commit -m all")[0], "ask")

    def test_commit_all_includes_tracked_code(self):
        self.write("src/app.py", "x = 2\n")
        self.assertEqual(self.decide("git commit -am wip")[0], "ask")

    def test_steering_markdown_counts_as_code(self):
        self.write("agents/qa.md", "rules\n")
        self.assertEqual(self.decide("git add agents/qa.md && git commit -m x")[0], "ask")

    def test_empty_commit_asks(self):
        self.assertEqual(self.decide("git commit -m nothing")[0], "ask")

    def test_push_of_docs_commits_is_allowed_and_of_code_asks(self):
        self.write("docs/spec.md", "spec\n")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-q", "-m", "docs")
        self.assertEqual(self.decide("git push")[0], "allow")
        self.write("src/app.py", "x = 3\n")
        sh(self.repo, "git", "commit", "-q", "-am", "code")
        self.assertEqual(self.decide("git push origin main")[0], "ask")

    def test_deleting_a_remote_branch_asks_even_when_only_docs_are_unpushed(self):
        self.write("docs/spec.md", "spec\n")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-q", "-m", "docs")
        for cmd in ("git push origin --delete slice/0004-x", "git push origin :slice/0004-x"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.decide(cmd)[0], "ask")

    def test_merge_and_pr_follow_the_branch_contents(self):
        sh(self.repo, "git", "checkout", "-q", "-b", "docs-branch")
        self.write("docs/spec.md", "spec\n")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-q", "-m", "docs")
        self.assertEqual(self.decide("gh pr create --fill")[0], "allow")
        sh(self.repo, "git", "checkout", "-q", "main")
        self.assertEqual(self.decide("git merge docs-branch")[0], "allow")
        sh(self.repo, "git", "checkout", "-q", "-b", "code-branch")
        self.write("src/app.py", "x = 4\n")
        sh(self.repo, "git", "commit", "-q", "-am", "code")
        self.assertEqual(self.decide("gh pr create --base main --fill")[0], "ask")
        sh(self.repo, "git", "checkout", "-q", "main")
        self.assertEqual(self.decide("git merge code-branch")[0], "ask")

    def test_pr_merge_uses_the_pr_files(self):
        original = guard.files_pr_merge
        try:
            guard.files_pr_merge = lambda cwd, args, ctx: {"docs/a.md"}
            self.assertEqual(self.decide("gh pr merge 12 --squash")[0], "allow")
            for flag in ("--delete-branch", "--delete-branch=true", "-d", "-sd"):
                with self.subTest(flag=flag):
                    decision, reason = self.decide(f"gh pr merge 12 --squash {flag}")
                    self.assertEqual(decision, "ask")
                    self.assertIn("deletes", reason)
            # With another repository named, the local files say nothing about what the PR carries.
            for cmd in ("gh pr -R o/r merge 12 -d", "gh -R o/r pr merge 12", "gh --repo o/r pr merge 12", "gh pr --repo=o/r merge 12",
                        "gh pr -Ro/r merge 12", "gh pr merge 12 -R o/r", "gh pr merge --repo=o/r 12", "gh pr -R o/r create --fill"):
                with self.subTest(cmd=cmd):
                    self.assertEqual(self.decide(cmd)[0], "ask")
            guard.files_pr_merge = lambda cwd, args, ctx: {"docs/a.md", "src/app.py"}
            self.assertEqual(self.decide("gh pr merge 12 --squash")[0], "ask")
            guard.files_pr_merge = lambda cwd, args, ctx: None
            self.assertEqual(self.decide("gh pr merge 12")[0], "ask")
        finally:
            guard.files_pr_merge = original

    def test_docs_commit_chained_with_another_command_is_not_auto_allowed(self):
        self.write("docs/spec.md", "spec\n")
        sh(self.repo, "git", "add", "docs/spec.md")
        self.assertIsNone(self.decide("git commit -m docs && rm -rf build")[0])

    def test_commit_with_agent_attribution_is_denied(self):
        self.write("docs/spec.md", "spec\n")
        sh(self.repo, "git", "add", "docs/spec.md")
        heredoc = 'git commit -m "$(cat <<\'EOF\'\ndocs: spec\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nEOF\n)"'
        self.assertEqual(self.decide(heredoc)[0], "deny")
        self.assertEqual(self.decide('git commit -m "docs: spec" -m "Generated with [Claude Code](https://claude.com)"')[0], "deny")
        self.assertEqual(self.decide('git commit -m "docs: spec" -m "Co-Authored-By: Ana <ana@example.com>"')[0], "allow")
        self.assertEqual(self.decide('git commit -m "docs: spec" -m "Co-Authored-By: Claude <noreply@anthropic.com>"')[0], "deny")
        prose = 'git commit -m "docs: rule\n\nNo commit carries a Co-Authored-By Claude line or a\nGenerated with Claude Code footer."'
        self.assertEqual(self.decide(prose)[0], "allow")

    def test_multiline_message_does_not_break_the_docs_allow(self):
        self.write("docs/spec.md", "spec\n")
        self.assertEqual(self.decide('git add docs/spec.md && git commit -m "docs: spec\n\n- one; two | three"')[0], "allow")
        heredoc = 'git add docs/spec.md && git commit -m "$(cat <<\'EOF\'\ndocs: spec\n\n- body line\nEOF\n)"'
        self.assertEqual(self.decide(heredoc)[0], "allow")

    def test_force_push_is_still_denied(self):
        self.assertEqual(self.decide("git push --force")[0], "deny")

    def test_without_a_working_directory_commits_ask(self):
        self.assertEqual(guard.classify("git commit -m x")[0], "ask")


if __name__ == "__main__":
    unittest.main()
