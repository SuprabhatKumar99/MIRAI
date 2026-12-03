"""Run native pytest and calculate Harbor reward from observed test outcomes."""
import json
from pathlib import Path
import subprocess
import sys

import pytest


class Outcomes:
    def __init__(self):
        self.results = {}

    def pytest_runtest_logreport(self, report):
        if report.failed:
            self.results[report.nodeid] = "failed"
        elif report.skipped and self.results.get(report.nodeid) != "failed":
            self.results[report.nodeid] = "skipped"
        elif report.when == "call":
            self.results.setdefault(report.nodeid, report.outcome)


def run(path, *, stress=False):
    outcomes = Outcomes()
    args = ["-q", "-p", "no:cacheprovider", "-o", "required_plugins="]
    if stress:
        args += ["-m", "stress"]
    status = pytest.main([*args, str(path)], plugins=[outcomes])
    return int(status), outcomes.results


def manifest(folder, name):
    return json.loads((folder / name).read_text())


def report(data):
    print("MIRAI_RESULT " + json.dumps(data, sort_keys=True), flush=True)


def main():
    folder = Path(__file__).resolve().parent
    if sys.argv[1:] in (["baseline"], ["stress"]):
        status, results = run("tests", stress=sys.argv[1:] == ["stress"])
        report({"exit_code": status, "regression": results})
        return status

    # Run the two suites in fresh interpreter processes so imports, pytest
    # plugins and fixture state cannot carry over between them.
    if sys.argv[1:] == ["regression"]:
        status, results = run("tests", stress=sys.argv[1:] == ["stress"])
        report({"exit_code": status, "regression": results})
        return 0

    expected_regression = set(manifest(folder, "pass_to_pass.json"))
    expected_features = set(manifest(folder, "fail_to_pass.json"))
    if not expected_regression or not expected_features:
        raise ValueError("Empty test inventory")

    baseline_commit = (folder / "base_commit.txt").read_text().strip()
    git = subprocess.run(
        ["git", "diff", "--quiet", baseline_commit, "--", "tests"],
        check=False,
    )
    if git.returncode not in (0, 1):
        raise RuntimeError("Unable to verify the repository's original tests")
    tracked_status = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard", "--", "tests"],
        text=True,
    )
    intact = git.returncode == 0 and not tracked_status.strip()

    native = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "regression"],
        check=True, text=True, stdout=subprocess.PIPE,
    )
    print(native.stdout, end="")
    regression_report = json.loads(native.stdout.rsplit("MIRAI_RESULT ", 1)[1])
    regression = regression_report["regression"]
    failed_regression = sorted(
        case for case in expected_regression if regression.get(case) != "passed"
    )

    feature_status, feature_outcomes = run(folder / "test_feature.py")
    feature = {
        "tests/test_feature.py::" + case.split("::", 1)[1]: outcome
        for case, outcome in feature_outcomes.items()
    }
    passed = sum(feature.get(case) == "passed" for case in expected_features)
    regression_ok = intact and not failed_regression and regression_report["exit_code"] == 0
    feature_execution_ok = feature_status in (0, 1) and set(feature) == expected_features
    reward = passed / len(expected_features) if regression_ok and feature_execution_ok else 0.0
    report({
        "feature": feature,
        "feature_status": feature_status,
        "regression_ok": regression_ok,
        "regression_passed": len(expected_regression) - len(failed_regression),
        "regression_expected": len(expected_regression),
        "failed_regression": failed_regression,
        "original_tests_intact": intact,
        "reward": reward,
    })
    if sys.argv[1:] != ["mutation"]:
        logs = Path("/logs/verifier")
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "reward.txt").write_text(f"{reward}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

