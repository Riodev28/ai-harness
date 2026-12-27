"""Tests for context-warning.py. Run: python3 -m unittest discover -s hooks"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
HOOK = REPO / "hooks" / "context-warning.py"


def assistant(tokens, **extra):
    usage = {"input_tokens": 5, "cache_creation_input_tokens": 1000,
             "cache_read_input_tokens": tokens - 1105, "output_tokens": 100}
    return {"type": "assistant", "message": {"usage": usage}, **extra}


class ContextWarningTest(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        self.transcript = self.dir / "session.jsonl"

    def run_hook(self, stdin):
        result = subprocess.run([sys.executable, "-I", str(HOOK)], input=stdin, capture_output=True,
                                text=True, env={**os.environ, "XDG_CACHE_HOME": str(self.dir / "cache")})
        # Exit code 2 would block the stop, and stderr would show as a hook error.
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        return json.loads(result.stdout) if result.stdout else None

    def end_turn(self, *entries, session="s1"):
        with self.transcript.open("a") as f:
            f.writelines(json.dumps(e) + "\n" for e in entries)
        return self.run_hook(json.dumps({"session_id": session, "transcript_path": str(self.transcript)}))

    def test_silent_below_the_first_limit(self):
        self.assertIsNone(self.end_turn(assistant(199_999)))

    def test_warns_at_200k_and_suggests_clear(self):
        message = self.end_turn(assistant(200_000))["systemMessage"]
        self.assertIn("200K", message)
        self.assertIn("/clear", message)

    def test_output_only_shows_a_message(self):
        self.assertEqual(set(self.end_turn(assistant(400_000))), {"systemMessage"})

    def test_second_warning_at_350k_differs_from_the_first(self):
        first = self.end_turn(assistant(200_000))
        self.assertIsNone(self.end_turn(assistant(349_999)))
        second = self.end_turn(assistant(350_000))
        self.assertIn("350K", second["systemMessage"])
        self.assertNotEqual(first["systemMessage"].split(":", 1)[1], second["systemMessage"].split(":", 1)[1])

    def test_jump_past_both_limits_warns_once(self):
        self.assertIn("360K", self.end_turn(assistant(360_000))["systemMessage"])
        self.assertIsNone(self.end_turn(assistant(361_000)))

    def test_does_not_repeat_a_warning(self):
        self.end_turn(assistant(210_000))
        self.assertIsNone(self.end_turn(assistant(220_000)))

    def test_warns_again_after_the_context_shrinks_and_regrows(self):
        self.end_turn(assistant(210_000))
        self.assertIsNone(self.end_turn(assistant(40_000)))
        self.assertIsNotNone(self.end_turn(assistant(205_000)))

    def test_second_warning_shows_again_after_dropping_between_the_limits(self):
        self.end_turn(assistant(360_000))
        self.assertIsNone(self.end_turn(assistant(250_000)))
        self.assertIn("360K", self.end_turn(assistant(360_000))["systemMessage"])

    def test_recovers_from_a_corrupt_state_file(self):
        self.end_turn(assistant(210_000))
        state, = (p for p in (self.dir / "cache").rglob("*") if p.is_file())
        state.write_text("")
        self.assertIsNotNone(self.end_turn(assistant(211_000)))

    def test_counts_null_usage_fields_as_zero(self):
        entry = assistant(210_000)
        entry["message"]["usage"]["cache_creation_input_tokens"] = None
        self.assertIn("209K", self.end_turn(entry)["systemMessage"])

    def test_sessions_are_independent(self):
        self.end_turn(assistant(210_000), session="s1")
        self.assertIsNotNone(self.end_turn(assistant(211_000), session="s2"))

    def test_ignores_subagent_and_zero_usage_entries(self):
        zero = {"type": "assistant", "message": {"usage": {"input_tokens": 0, "output_tokens": 0}}}
        self.assertIsNotNone(self.end_turn(assistant(210_000), assistant(9_000, isSidechain=True), zero))

    def test_skips_a_half_written_last_line(self):
        self.transcript.write_text(json.dumps(assistant(210_000)) + '\n{"type":"assis')
        self.assertIsNotNone(self.end_turn())

    def test_silent_on_bad_input(self):
        for stdin in ("", "not json", "[]", "{}",
                      json.dumps({"session_id": "s1", "transcript_path": str(self.dir / "missing.jsonl")})):
            with self.subTest(stdin=stdin):
                self.assertIsNone(self.run_hook(stdin))

    def test_silent_on_unexpected_transcript_content(self):
        self.assertIsNone(self.end_turn([], 3, {"type": "assistant", "message": "text"},
                                        {"type": "assistant", "message": {"usage": {"input_tokens": "many"}}},
                                        {"type": "assistant", "message": {"usage": []}}))

    def test_silent_on_a_deeply_nested_line(self):
        self.transcript.write_text("[" * 200_000)
        self.assertIsNone(self.end_turn())


class InstallTest(unittest.TestCase):
    """Runs a copy of install.sh with its external installers stubbed."""

    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        self.repo, self.project = self.dir / "harness", self.dir / "project"
        for name in ("agents", "shared", "hooks"):
            shutil.copytree(REPO / name, self.repo / name)
        (self.repo / "skills").mkdir()
        shutil.copy(REPO / "install.sh", self.repo)
        self.stub(self.repo / "install-security-audit.sh")
        self.stub(self.dir / "bin" / "npx")
        self.settings = self.project / ".claude" / "settings.json"
        self.settings.parent.mkdir(parents=True)

    def stub(self, path):
        path.parent.mkdir(exist_ok=True)
        path.write_text("#!/bin/sh\nexit 0\n")
        path.chmod(0o755)

    def install(self):
        env = {**os.environ, "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}"}
        result = subprocess.run(["bash", str(self.repo / "install.sh"), str(self.project)],
                                capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(self.settings.read_text())["hooks"]

    def test_registers_both_hooks_once_and_keeps_the_users_hooks(self):
        mine = {"hooks": [{"type": "command", "command": "~/bin/my-context-warning.py"}]}
        self.settings.write_text(json.dumps({"hooks": {"Stop": [mine]}}))
        self.install()
        hooks = self.install()
        warning = {"type": "command", "command": f"python3 -I '{self.repo}/hooks/context-warning.py'"}
        guard = {"type": "command", "command": f"python3 -I '{self.repo}/hooks/guard-bash.py'"}
        self.assertEqual(hooks["Stop"], [mine, {"hooks": [warning]}])
        self.assertEqual(hooks["PreToolUse"], [{"matcher": "Bash", "hooks": [guard]}])


if __name__ == "__main__":
    unittest.main()
