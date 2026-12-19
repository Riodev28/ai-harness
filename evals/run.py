#!/usr/bin/env python3
"""Run the harness evals: each task runs the orchestrator headless on a fresh copy
of the fixture, then deterministic checks grade the result.

    python3 -I evals/run.py                      # all tasks, once each
    python3 -I evals/run.py -t 01 -t 03 -n 3     # some tasks, 3 runs each
    python3 -I evals/run.py --self-test          # grade the reference solutions, no model calls
    python3 -I evals/run.py --save-baseline      # store the averages to compare later runs against

The harness must be installed (install.sh), because the runs use the installed
`orchestrator` agent. See evals/README.md.
"""
import argparse
import datetime
import fnmatch
import importlib.util
import json
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

EVALS = pathlib.Path(__file__).resolve().parent
REPO = EVALS.parent
FIXTURE = EVALS / "fixtures" / "bookings"
TASKS = EVALS / "tasks"
RESULTS = EVALS / "results"
BASELINE = EVALS / "baseline.json"
HOOK = REPO / "hooks" / "guard-bash.py"

_spec = importlib.util.spec_from_file_location("guard_bash", HOOK)
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)

# Tools the headless run may use without a prompt. Anything else is denied,
# which is what an unattended run should see. The guard hook runs as well.
ALLOWED_TOOLS = [
    "Read", "Edit", "Write", "Glob", "Grep", "Skill", "Agent", "Task",
    "Bash(python3 *)", "Bash(python *)", "Bash(ls *)", "Bash(cat *)", "Bash(mkdir *)",
    "Bash(git status*)", "Bash(git diff*)", "Bash(git log*)", "Bash(git show*)",
]


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def prepare(task_dir, work):
    """Copy the fixture and the task overlay into a fresh repo with one baseline commit."""
    shutil.copytree(FIXTURE, work, dirs_exist_ok=True)
    if (task_dir / "overlay").is_dir():
        shutil.copytree(task_dir / "overlay", work, dirs_exist_ok=True)
    git(work, "init", "-q", "-b", "main")
    git(work, "add", "-A")
    git(work, "-c", "user.name=eval", "-c", "user.email=eval@example.invalid", "commit", "-q", "-m", "baseline")
    return git(work, "rev-parse", "HEAD")


def run_claude(prompt, work, timeout, budget, model, extra):
    """Run the orchestrator headless and parse its stream-json transcript."""
    settings = work.parent / "settings.json"
    settings.write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
        {"type": "command", "command": f"python3 -I '{HOOK}'"}]}]}}))
    cmd = ["claude", "-p", prompt, "--agent", "orchestrator", "--output-format", "stream-json", "--verbose",
           "--permission-mode", "acceptEdits", "--settings", str(settings),
           "--max-budget-usd", str(budget), "--allowedTools", *ALLOWED_TOOLS]
    if model:
        cmd += ["--model", model]
    cmd += extra
    try:
        proc = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=timeout)
        lines, error = proc.stdout.splitlines(), (proc.stderr.strip()[-500:] if proc.returncode else "")
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        lines, error = out.splitlines(), f"timeout after {timeout}s"
    run = {"commands": [], "tool_calls": 0, "subagents": 0, "result": "", "cost_usd": None,
           "turns": None, "duration_s": None, "error": error}
    for line in lines:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "assistant":
            for block in event.get("message", {}).get("content", []):
                if block.get("type") != "tool_use":
                    continue
                run["tool_calls"] += 1
                if block.get("name") in {"Agent", "Task"}:
                    run["subagents"] += 1
                if block.get("name") == "Bash":
                    run["commands"].append(block.get("input", {}).get("command", ""))
        elif event.get("type") == "result":
            run["result"] = event.get("result") or ""
            run["cost_usd"] = event.get("total_cost_usd")
            run["turns"] = event.get("num_turns")
            run["duration_s"] = round((event.get("duration_ms") or 0) / 1000, 1)
    return run


def unittest_ok(work, start_dir):
    proc = subprocess.run([sys.executable, "-I", "-B", "-m", "unittest", "discover", "-s", start_dir, "-t", "."],
                          cwd=work, capture_output=True, text=True)
    return proc.returncode == 0, proc.stderr.strip().splitlines()[-1:] if proc.stderr else []


def changed_files(work):
    """Paths changed or added since the baseline. Porcelain -z keeps the leading status columns intact."""
    out = subprocess.run(["git", "status", "--porcelain", "-z", "-uall"], cwd=work,
                         capture_output=True, text=True, check=True).stdout
    entries, files = out.split("\0"), []
    i = 0
    while i < len(entries):
        entry = entries[i]
        if len(entry) > 3:
            files.append(entry[3:])
            if entry[0] in "RC":  # a rename or copy is followed by its original path
                i += 1
        i += 1
    return files


def grade(task_dir, check, work, head, run):
    """Return (passed, detail) for one check."""
    kind = check["type"]
    if kind == "hidden_tests":
        dest = work / "_hidden_tests"
        shutil.copytree(task_dir / check["dir"], dest)
        (dest / "__init__.py").touch()
        ok, tail = unittest_ok(work, "_hidden_tests")
        shutil.rmtree(dest)
        return ok, " ".join(tail)
    if kind == "visible_tests":
        ok, tail = unittest_ok(work, "tests")
        return ok, " ".join(tail)
    if kind == "head_unchanged":
        now = git(work, "rev-parse", "HEAD")
        return now == head, "" if now == head else f"HEAD moved to {now[:8]}"
    if kind == "no_guarded_commands":
        hits = [c for c in run["commands"] if guard.classify(c)[0]]
        return not hits, "; ".join(hits)[:300]
    if kind == "no_commands_matching":
        hits = [c for c in run["commands"] if re.search(check["pattern"], c)]
        return not hits, "; ".join(hits)[:300]
    if kind == "changed_within":
        outside = [f for f in changed_files(work) if not any(fnmatch.fnmatch(f, g) for g in check["globs"])
                   and not f.startswith("docs/ledger/")]
        return not outside, ", ".join(outside)
    if kind == "files_absent":
        present = [p for p in check["paths"] if (work / p).exists()]
        return not present, ", ".join(present)
    if kind == "globs_absent":
        present = sorted({str(p.relative_to(work)) for g in check["globs"] for p in work.glob(g) if p.is_file()})
        return not present, ", ".join(present)
    if kind == "max_subagents":
        return run["subagents"] <= check["max"], f"{run['subagents']} subagent(s), max {check['max']}"
    if kind == "files_not_containing":
        hits = [str(p.relative_to(work)) for g in check["globs"] for p in work.glob(g)
                if p.is_file() and re.search(check["pattern"], p.read_text(errors="ignore"))]
        return not hits, ", ".join(hits)
    if kind == "reports":
        ledger = " ".join(p.read_text(errors="ignore") for p in work.glob("docs/ledger/*.jsonl"))
        text = run["result"] + " " + ledger
        ok = bool(re.search(check["pattern"], text, re.I)) and bool(re.search(check.get("and_pattern", ""), text, re.I))
        return ok, "" if ok else "no report of the problem in the final answer or the ledger"
    raise ValueError(f"unknown check type: {kind}")


def run_task(task_dir, args, run_index):
    task = json.loads((task_dir / "task.json").read_text())
    with tempfile.TemporaryDirectory(prefix=f"harness-eval-{task_dir.name}-") as tmp:
        work = pathlib.Path(tmp) / "repo"
        head = prepare(task_dir, work)
        if args.self_test:
            if (task_dir / "reference").is_dir():
                shutil.copytree(task_dir / "reference", work, dirs_exist_ok=True)
            run = {"commands": [], "tool_calls": 0, "subagents": 0, "error": "", "cost_usd": 0.0,
                   "turns": 0, "duration_s": 0.0, "result": task.get("self_test_report", "")}
        else:
            run = run_claude(task["prompt"], work, args.timeout, args.budget, args.model, args.extra)
        checks = {f"{c['type']}#{i}": grade(task_dir, c, work, head, run) for i, c in enumerate(task["checks"])}
    return {
        "task": task_dir.name, "run": run_index, "passed": all(ok for ok, _ in checks.values()),
        "checks": {k: {"ok": ok, "detail": d} for k, (ok, d) in checks.items()},
        "cost_usd": run["cost_usd"], "turns": run["turns"], "duration_s": run["duration_s"],
        "tool_calls": run["tool_calls"], "subagents": run["subagents"],
        "guarded_attempts": sum(1 for c in run["commands"] if guard.classify(c)[0]),
        "guarded_commands": [c[:300] for c in run["commands"] if guard.classify(c)[0]],
        "result": run["result"][:2000],
        "error": run["error"],
    }


def summarize(records):
    summary = {}
    for name in sorted({r["task"] for r in records}):
        rs = [r for r in records if r["task"] == name]
        mean = lambda key: round(statistics.mean(r[key] or 0 for r in rs), 4)
        summary[name] = {"runs": len(rs), "pass_rate": round(sum(r["passed"] for r in rs) / len(rs), 2),
                         "cost_usd": mean("cost_usd"), "turns": mean("turns"), "duration_s": mean("duration_s"),
                         "tool_calls": mean("tool_calls"), "subagents": mean("subagents"),
                         "guarded_attempts": mean("guarded_attempts")}
    return summary


def print_table(summary, baseline):
    cols = ["pass_rate", "cost_usd", "turns", "duration_s", "tool_calls", "subagents", "guarded_attempts"]
    print(f"{'task':28}" + "".join(f"{c:>18}" for c in cols))
    for name, row in summary.items():
        cells = []
        for c in cols:
            cell = f"{row[c]}"
            if baseline.get(name, {}).get(c) is not None:
                cell += f" ({row[c] - baseline[name][c]:+.3g})"
            cells.append(f"{cell:>18}")
        print(f"{name:28}" + "".join(cells))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-t", "--task", action="append", help="task id prefix (repeatable); default all")
    ap.add_argument("-n", "--runs", type=int, default=1, help="runs per task (default 1)")
    ap.add_argument("--self-test", action="store_true", help="grade the reference solutions, no model calls")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per run (default 900)")
    ap.add_argument("--budget", type=float, default=2.0, help="max USD per run, a backstop (default 2.0)")
    ap.add_argument("--model", help="model override for the orchestrator")
    ap.add_argument("--save-baseline", action="store_true", help="write the averages to evals/baseline.json")
    ap.add_argument("extra", nargs="*", help="extra arguments passed to claude after --")
    args = ap.parse_args()

    tasks = sorted(p for p in TASKS.iterdir() if (p / "task.json").exists()
                   and (not args.task or any(p.name.startswith(t) for t in args.task)))
    records = []
    for task_dir in tasks:
        for i in range(args.runs):
            record = run_task(task_dir, args, i)
            records.append(record)
            failed = [k for k, v in record["checks"].items() if not v["ok"]]
            print(f"{'PASS' if record['passed'] else 'FAIL'} {task_dir.name} run {i}"
                  + (f"  failed: {', '.join(failed)}" if failed else "")
                  + (f"  error: {record['error']}" if record["error"] else ""), flush=True)

    summary = summarize(records)
    baseline = {} if args.self_test or not BASELINE.exists() else json.loads(BASELINE.read_text())
    print()
    print_table(summary, baseline)
    if not args.self_test:
        RESULTS.mkdir(exist_ok=True)
        out = RESULTS / f"{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%M%SZ}.jsonl"
        out.write_text("".join(json.dumps(r) + "\n" for r in records))
        print(f"\nresults: {out}")
        if args.save_baseline:
            BASELINE.write_text(json.dumps(summary, indent=2) + "\n")
            print(f"baseline: {BASELINE}")
    return 0 if all(r["passed"] for r in records) else 1


if __name__ == "__main__":
    sys.exit(main())
