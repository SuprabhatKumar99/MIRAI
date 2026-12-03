"""Generate and qualify five Harbor task packages from a local Click clone."""
import argparse
import ast
from datetime import datetime
from difflib import unified_diff
import json
from pathlib import Path
import re
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from recipes import FEATURES, Feature
from generation import generate, validate_plan


HERE = Path(__file__).resolve().parent
REPO = "https://github.com/pallets/click.git"
BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
IMAGE = f"mirai-track1-click:{BASE_COMMIT[:12]}"
MARKER = "MIRAI_RESULT "


def execute(args, *, cwd=None, log=None, check=True):
    start = monotonic()
    process = subprocess.run(
        args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        encoding="utf-8", errors="replace", check=False,
    )
    elapsed = round(monotonic() - start, 3)
    if log:
        write(log, process.stdout)
    if check and process.returncode:
        suffix = f" See {log}." if log else f"\n{process.stdout}"
        raise RuntimeError(f"{args[0]} exited with {process.returncode}.{suffix}")
    return process, elapsed


def write(path, content):
    path.write_text(content, encoding="utf-8", newline="\n")


def write_json(path, data):
    write(path, json.dumps(data, indent=2, sort_keys=True) + "\n")


def git(repo, *args, check=True):
    return execute(["git", *args], cwd=repo, check=check)[0]


def validate_checkout(repo):
    remote = git(repo, "remote", "get-url", "origin").stdout.strip().lower()
    if remote.removesuffix("/").removesuffix(".git") != REPO.removesuffix(".git"):
        raise RuntimeError(f"The origin must be {REPO}.")
    if git(repo, "rev-parse", "HEAD").stdout.strip() != BASE_COMMIT:
        raise RuntimeError(f"Check out Click 8.5.1 ({BASE_COMMIT}).")
    if git(repo, "status", "--porcelain", "--untracked-files=normal").stdout.strip():
        raise RuntimeError("Use a clean checkout of the pinned commit.")
    if git(repo, "rev-parse", "refs/tags/8.5.1^{commit}").stdout.strip() != BASE_COMMIT:
        raise RuntimeError("The Click 8.5.1 tag must resolve to the pinned commit.")
    git(repo, "fetch", "--no-tags", "origin", "refs/heads/main:refs/remotes/origin/main")
    upstream = git(repo, "rev-parse", "refs/remotes/origin/main").stdout.strip()
    return upstream


def check_novelty(repo, upstream, feature):
    match = git(repo, "grep", "-F", "-n", "-e", feature.upstream_marker,
                upstream, "--", "src/click", check=False)
    if match.returncode != 1:
        raise RuntimeError(f"Upstream novelty check failed for {feature.slug}:\n{match.stdout}")


def source_patch(repo, feature, *, mutated=False):
    original = {}
    changed = {}
    for edit in feature.edits:
        if not edit.path.startswith("src/click/"):
            raise RuntimeError(f"Reference patch may only edit Click source: {edit.path}")
        if edit.path not in original:
            original[edit.path] = git(repo, "show", f"{BASE_COMMIT}:{edit.path}").stdout
            changed[edit.path] = original[edit.path]
        if changed[edit.path].count(edit.before) != 1:
            raise RuntimeError(f"{feature.slug}: expected exactly one edit anchor in {edit.path}")
        updated = edit.after
        if mutated and edit.mutation:
            before, after = edit.mutation
            if updated.count(before) != 1:
                raise RuntimeError(f"{feature.slug}: mutation must alter exactly one location")
            updated = updated.replace(before, after)
        changed[edit.path] = changed[edit.path].replace(edit.before, updated)

    for content in changed.values():
        ast.parse(content)
    return "".join(
        line
        for path in sorted(changed)
        for line in unified_diff(
            original[path].splitlines(keepends=True),
            changed[path].splitlines(keepends=True),
            fromfile=f"a/{path}", tofile=f"b/{path}",
        )
    )


def create_task(directory, repo, feature: Feature, regression_ids):
    tests = directory / "tests"
    solution = directory / "solution"
    environment = directory / "environment"
    for folder in (tests, solution, environment):
        folder.mkdir(parents=True)
    write(directory / "instruction.md",
          f"# {feature.title}\n\n{feature.requirements}\n\n"
          "Implement the feature in the Click checkout at /workspace. Preserve existing "
          "behavior outside the requested change. Use pytest to check your work.\n")
    write(directory / "task.toml", f'''schema_version = "1.4"

[metadata]
name = {json.dumps(feature.slug)}
repository = "{REPO}"
base_commit = "{BASE_COMMIT}"
license = "BSD-3-Clause"
language = "Python"
category = "feature-development"

[environment]
build_timeout_sec = 600
cpus = 2
memory_mb = 4096
workdir = "/workspace"

[agent]
timeout_sec = 600

[verifier]
timeout_sec = 180
''')
    copyfile(HERE / "Dockerfile", environment / "Dockerfile")
    write(solution / "feature.patch", source_patch(repo, feature))
    write(solution / "solve.sh", '''#!/usr/bin/env bash
set -euo pipefail
solution_dir="$(cd "$(dirname "$0")" && pwd)"
cd /workspace
git apply --check "$solution_dir/feature.patch"
git apply "$solution_dir/feature.patch"
''')
    copyfile(HERE / "verifier.py", tests / "verifier.py")
    write(tests / "test.sh", '''#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd "$(dirname "$0")" && pwd)"
cd /workspace
exec python "$tests_dir/verifier.py"
''')
    write(tests / "base_commit.txt", BASE_COMMIT + "\n")
    source = "import click\nfrom click.testing import CliRunner\nimport pytest\n" + feature.tests
    write(tests / "test_feature.py", source)
    ids = [
        f"tests/test_feature.py::{node.name}"
        for node in ast.parse(source).body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    ]
    write_json(tests / "fail_to_pass.json", ids)
    write_json(tests / "pass_to_pass.json", regression_ids)
    return ids


def last_report(text):
    reports = [line[len(MARKER):] for line in text.splitlines() if line.startswith(MARKER)]
    if not reports:
        raise RuntimeError("Verifier produced no outcome report.")
    return json.loads(reports[-1])


def next_attempt(path):
    candidate = path
    attempt = 1
    while candidate.exists():
        attempt += 1
        candidate = path.with_name(f"{path.stem}-retry-{attempt}{path.suffix}")
    return candidate


def run_harbor(task, agent, evidence):
    label = next_attempt(evidence / "jobs" / f"{task.name}-{agent}").name
    print(f"[harbor] {task.name} / {agent}", flush=True)
    cmd = ["harbor", "run", "-p", str(task), "-a", agent, "-k", "1",
           "-o", str(evidence / "jobs"), "--job-name", label, "--no-delete", "-y"]
    _, elapsed = execute(cmd, log=evidence / f"{label}.txt")
    return check_harbor_trial(task, agent, evidence / "jobs" / label, elapsed)


def check_harbor_trial(task, agent, job, elapsed=None):
    label = job.name
    trials = list(job.glob("*/result.json"))
    if len(trials) != 1:
        raise RuntimeError(f"Expected one Harbor trial for {label}. See {job}.")
    result = json.loads(trials[0].read_text(encoding="utf-8"))
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    verifier_log = trials[0].parent / "verifier" / "test-stdout.txt"
    if result.get("exception_info") or "reward" not in rewards or not verifier_log.exists():
        raise RuntimeError(f"Null/incomplete reward for {label}. See {trials[0].parent}.")
    details = last_report(verifier_log.read_text(encoding="utf-8"))
    if elapsed is None:
        elapsed = round((datetime.fromisoformat(result["finished_at"])
                         - datetime.fromisoformat(result["started_at"])).total_seconds(), 3)
    details.update({"harbor_reward": rewards["reward"], "seconds": elapsed, "trial": trials[0].parent.name})
    outcomes = details["feature"].values()
    expected_cases = set(json.loads((task / "tests/fail_to_pass.json").read_text(encoding="utf-8")))
    expected_reward = 0.0 if agent == "nop" else 1.0
    expected_outcome = "failed" if agent == "nop" else "passed"
    if (rewards["reward"] != expected_reward or not details["regression_ok"]
            or set(details["feature"]) != expected_cases
            or not outcomes or set(outcomes) != {expected_outcome}
            or details["feature_status"] != int(agent == "nop")):
        raise RuntimeError(f"Unexpected qualification result for {label}: {details}")
    print(f"[harbor] {label}: {rewards['reward']}", flush=True)
    return details


def check_mutation(task, text, elapsed):
    result = last_report(text)
    if (not result["regression_ok"] or result["feature_status"] != 1
            or not 0 < result["reward"] < 1 or set(result["feature"].values()) != {"passed", "failed"}):
        raise RuntimeError(f"Expected a detected partial implementation for {task.name}: {result}")
    result["seconds"] = elapsed
    print(f"[mutation] {task.name}: {result['reward']:.3f}", flush=True)
    return result


def run_mutation(repo, task, feature, evidence):
    log = next_attempt(evidence / f"{task.name}-mutation.txt")
    print(f"[mutation] {task.name} / running in Docker", flush=True)
    with TemporaryDirectory() as tmp:
        patch = Path(tmp) / "mutated.patch"
        write(patch, source_patch(repo, feature, mutated=True))
        process, elapsed = execute([
            "docker", "run", "--rm", "--network", "none",
            "--mount", f"type=bind,src={task / 'tests'},dst=/checks,readonly",
            "--mount", f"type=bind,src={patch},dst=/mutated.patch,readonly",
            IMAGE, "sh", "-ec", "git apply /mutated.patch && python /checks/verifier.py mutation",
        ], log=log)
    return check_mutation(task, process.stdout, elapsed)


def saved_harbor(task, agent, evidence, checkpoint):
    jobs = evidence / "jobs"
    label = f"{task.name}-{agent}"
    candidates = [jobs / label, *sorted(jobs.glob(f"{label}-retry-*"))]
    for job in candidates:
        if job.is_dir():
            try:
                elapsed = checkpoint.get("seconds") if checkpoint and checkpoint.get("trial") in {
                    entry.name for entry in job.iterdir()
                } else None
                return check_harbor_trial(task, agent, job, elapsed)
            except (OSError, ValueError, KeyError, TypeError, RuntimeError):
                print(f"[resume] Keeping incomplete or invalid Harbor evidence in {job.name}", flush=True)
    return None


def saved_mutation(task, evidence, checkpoint):
    label = f"{task.name}-mutation"
    logs = [evidence / f"{label}.txt", *sorted(evidence.glob(f"{label}-retry-*.txt"))]
    for log in logs:
        if log.is_file():
            try:
                return check_mutation(task, log.read_text(encoding="utf-8"),
                                      checkpoint.get("seconds") if checkpoint else None)
            except (OSError, ValueError, KeyError, TypeError, RuntimeError):
                print(f"[resume] Keeping incomplete or invalid mutation evidence in {log.name}", flush=True)
    return None


def validate_saved_tasks(output, repo, regression_ids, features):
    with TemporaryDirectory() as temp:
        for feature in features:
            task = output / "tasks" / feature.slug
            expected = Path(temp) / feature.slug
            create_task(expected, repo, feature, regression_ids)
            if not task.exists():
                create_task(task, repo, feature, regression_ids)
                continue
            for file in expected.rglob("*"):
                match = task / file.relative_to(expected)
                if file.is_file() and (not match.is_file() or file.read_bytes() != match.read_bytes()):
                    raise RuntimeError(f"Saved package differs from the current factory: {match}. Use a fresh output directory.")

PREFLIGHT = """
run_feature() {
    python -m pytest -q -p no:cacheprovider --disable-warnings /candidate/tests/test_feature.py
}
run_feature >/tmp/nop.txt 2>&1 && status=0 || status=$?
cat /tmp/nop.txt
test "$status" -eq 1
grep -q "3 failed" /tmp/nop.txt
git apply /candidate/solution/feature.patch
run_feature >/tmp/oracle.txt 2>&1 || { cat /tmp/oracle.txt; exit 1; }
cat /tmp/oracle.txt
grep -q "3 passed" /tmp/oracle.txt
git apply -R /candidate/solution/feature.patch
git apply /candidate/mutant.patch
run_feature >/tmp/mutation.txt 2>&1 && status=0 || status=$?
cat /tmp/mutation.txt
test "$status" -eq 1
grep -Eq "[12] failed, [12] passed" /tmp/mutation.txt
"""


def generate_plan(repo, upstream, evidence, regression_ids):
    def read_source(path):
        return git(repo, "show", f"{BASE_COMMIT}:{path}").stdout

    tried = set()
    def check_candidate(feature):
        if feature.slug in tried:
            raise ValueError("The feature slug already exists in this batch.")
        check_novelty(repo, upstream, feature)
        with TemporaryDirectory() as temp:
            candidate = Path(temp) / feature.slug
            create_task(candidate, repo, feature, regression_ids)
            write(candidate / "mutant.patch", source_patch(repo, feature, mutated=True))
            command = ["docker", "run", "--rm", "--network", "none",
                       "--mount", f"type=bind,src={candidate},dst=/candidate,readonly",
                       IMAGE, "sh", "-ec", PREFLIGHT]
            result, _ = execute(command, check=False)
        write(next_attempt(evidence / f"preflight-{feature.slug}.txt"), result.stdout)
        if result.returncode:
            raise ValueError("Candidate preflight failed. " + result.stdout[-2000:])
        tried.add(feature.slug)

    def log_failure(path, attempt, reason):
        write(evidence / f"rejected-{Path(path).stem}-{attempt}.txt", reason + "\n")

    return generate(read_source, check_candidate, log_failure)



def factory(repo, output, *, resume=False, live=False, plan=None):
    upstream = validate_checkout(repo)
    version = execute(["harbor", "--version"])[0].stdout.strip()
    if not re.search(r"\b0\.25\.\d+\b", version):
        raise RuntimeError(f"Harbor 0.25.x is required. Installed: {version}")
    execute(["docker", "info"])
    evidence = output / "evidence"
    summary = evidence / "summary.json"
    baseline_log = evidence / "baseline.txt"
    if resume:
        report = json.loads(summary.read_text(encoding="utf-8"))
        if report.get("base_commit") != BASE_COMMIT or report.get("harbor_version") != version:
            raise RuntimeError("Saved run uses a different baseline or Harbor version. Use a fresh output directory.")
        baseline_summary = last_report(baseline_log.read_text(encoding="utf-8"))
    else:
        output.mkdir(parents=True)
        evidence.mkdir()

    print(f"[baseline] Click 8.5.1 at {BASE_COMMIT}", flush=True)
    if not resume or execute(["docker", "image", "inspect", IMAGE], check=False)[0].returncode:
        execute(["docker", "build", "-t", IMAGE, "-f", str(HERE / "Dockerfile"), str(HERE)],
                log=next_attempt(evidence / "build.txt"))
    if not resume:
        baseline, elapsed = execute([
            "docker", "run", "--rm", "--network", "none",
            "--mount", f"type=bind,src={HERE / 'verifier.py'},dst=/baseline.py,readonly",
            IMAGE, "python", "/baseline.py", "baseline",
        ], log=baseline_log)
        baseline_summary = last_report(baseline.stdout)
    regression_ids = sorted(
        case for case, result in baseline_summary["regression"].items() if result == "passed"
    )
    if not regression_ids or baseline_summary["exit_code"] != 0:
        raise RuntimeError("Native baseline suite failed or passed no tests.")
    saved_plan = evidence / "generated-plan.json"
    if resume and saved_plan.is_file():
        plan_data = json.loads(saved_plan.read_text(encoding="utf-8"))
    elif live:
        plan_data = generate_plan(repo, upstream, evidence, regression_ids)
        write_json(saved_plan, plan_data)
    elif plan:
        plan_data = json.loads(plan.read_text(encoding="utf-8"))
        write_json(saved_plan, plan_data)
    elif resume and report.get("generation", {}).get("provider") == "gemini":
        raise RuntimeError("Saved generated plan is missing.")
    else:
        plan_data = None
    features = validate_plan(plan_data) if plan_data is not None else FEATURES
    for feature in features:
        check_novelty(repo, upstream, feature)
    if resume:
        if report.get("baseline_passed") != len(regression_ids):
            raise RuntimeError("Saved baseline log and summary disagree. Use a fresh output directory.")
        validate_saved_tasks(output, repo, regression_ids, features)
    else:
        report = {
            "base_commit": BASE_COMMIT, "upstream_main_checked": upstream,
            "harbor_version": version, "baseline_seconds": elapsed,
            "baseline_passed": len(regression_ids),
            "baseline_other": sorted(set(baseline_summary["regression"]) - set(regression_ids)),
            "tasks": {},
        }

    def checkpoint():
        pending = summary.with_suffix(".tmp")
        write_json(pending, report)
        pending.replace(summary)

    report.update(status="in_progress", upstream_main_checked=upstream,
                  generation={key: plan_data[key] for key in ("provider", "model")}
                  if plan_data is not None else {"provider": "reference"})
    checkpoint()
    print(f"[baseline] {len(regression_ids)} native tests passed", flush=True)
    if not resume:
        for feature in features:
            create_task(output / "tasks" / feature.slug, repo, feature, regression_ids)
            print(f"[package] {feature.slug}", flush=True)

    for feature in features:
        task = output / "tasks" / feature.slug
        row = report["tasks"].setdefault(feature.slug, {})
        for agent in ("nop", "oracle"):
            saved = saved_harbor(task, agent, evidence, row.get(agent)) if resume else None
            row[agent] = saved or run_harbor(task, agent, evidence)
            checkpoint()
        saved = saved_mutation(task, evidence, row.get("mutation")) if resume else None
        row["mutation"] = saved or run_mutation(repo, task, feature, evidence)
        checkpoint()
    report["status"] = "qualified"
    checkpoint()
    print(f"Qualified {len(features)} tasks. See {summary}.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="Local clean Click 8.5.1 clone")
    parser.add_argument("--output", type=Path, required=True, help="Run output directory")
    parser.add_argument("--resume", action="store_true", help="Continue a run with saved baseline evidence")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--generate", action="store_true", help="Synthesize five features from Click source with Gemini")
    modes.add_argument("--plan", type=Path, help="Rebuild from an earlier generated plan without an API key")
    args = parser.parse_args()
    if args.resume and (args.generate or args.plan):
        parser.error("--resume reuses the plan saved in the run directory")
    try:
        factory(args.repo.resolve(strict=True), args.output.resolve(), resume=args.resume,
                live=args.generate, plan=args.plan)
    except KeyboardInterrupt:
        parser.exit(130, "\nTrack 1 factory interrupted. Use --resume with the same output directory after baseline evidence is saved.\n")
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Track 1 factory failed: {exc}\n")


if __name__ == "__main__":
    main()
