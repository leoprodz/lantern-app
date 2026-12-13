"""Frozen eval. Cases are checkable properties, never expected prose.

The report is deterministic: same corpus and same code give byte-identical output.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import corpus as store
from .tribunal import Tribunal

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "evals" / "bible" / "cases.yaml"
REPORT = ROOT / "evals" / "report.md"


@dataclass(frozen=True)
class Result:
    case_id: str
    family: str
    status: str
    detail: str


def get_path(data, dotted: str):
    value = data
    for part in dotted.split("."):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def compare(computation, expect: dict) -> list[str]:
    data = computation.to_dict()
    failures: list[str] = []
    for path, expected in expect.items():
        try:
            actual = get_path(data, path)
        except (KeyError, IndexError, ValueError):
            failures.append(f"{path}: missing")
            continue
        if actual != expected:
            failures.append(f"{path}: expected {expected!r}, got {actual!r}")
    return failures


def run_case(court: Tribunal, case: dict) -> Result:
    params = case.get("params", {})
    if "expect_error" in case:
        try:
            court.run(case["family"], **params)
        except ValueError as error:
            if case["expect_error"] in str(error):
                return Result(case["id"], case["family"], "pass", f"raised: {error}")
            return Result(case["id"], case["family"], "fail", f"wrong error: {error}")
        return Result(case["id"], case["family"], "fail", "expected an error, got a computation")
    computation = court.run(case["family"], **params)
    failures = compare(computation, case.get("expect", {}))
    return Result(case["id"], case["family"], "fail" if failures else "pass", "; ".join(failures) or "ok")


def render(results: list[Result]) -> str:
    lines = [
        "# Eval report",
        "",
        "Frozen cases. Checkable properties, not expected prose.",
        "",
        "| case | family | status | detail |",
        "|---|---|---|---|",
    ]
    for result in results:
        detail = result.detail.replace("|", "/")
        lines.append(f"| {result.case_id} | {result.family} | {result.status} | {detail} |")
    passed = sum(result.status == "pass" for result in results)
    lines.extend(["", f"{passed}/{len(results)} passed."])
    return "\n".join(lines) + "\n"


def main() -> int:
    os.environ.setdefault("LANTERN_HOME", str(ROOT / ".lantern"))
    cases = yaml.safe_load(CASES.read_text(encoding="utf-8"))
    courts: dict[str, Tribunal] = {}
    results: list[Result] = []
    for case in cases:
        corpus_id = case["corpus"]
        if corpus_id not in courts:
            courts[corpus_id] = Tribunal(store.load(corpus_id))
        results.append(run_case(courts[corpus_id], case))
    report = render(results)
    REPORT.write_text(report, encoding="utf-8")
    print(report)
    return 0 if all(result.status == "pass" for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
