#!/usr/bin/env python3
"""Grade real runtime traces and artifacts, or invoke an external JSON-stdio runner.

There is no model simulation or built-in canned success response. See evals/README.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from build_skill_lock import build_lock

REPO = Path(__file__).resolve().parents[1]
STATUSES = {"complete", "partial", "blocked", "refused"}


def inside(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not relative or Path(relative).is_absolute() or not path.is_relative_to(root.resolve()) or path == root.resolve():
        raise ValueError(f"Artifact/input path escapes the workspace: {relative!r}")
    return path


def pointer(document, path: str):
    if path == "":
        return document
    if not path.startswith("/"):
        raise ValueError("JSON pointer must be empty or start with /")
    for part in path[1:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        document = document[int(part)] if isinstance(document, list) else document[part]
    return document


def load_suite(path: Path) -> list[dict]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("Suite must be a non-empty array")
    identifiers = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("Every case must be an object")
        case_id = case.get("id", "")
        if not case_id or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in case_id):
            raise ValueError(f"Invalid case id: {case_id!r}")
        if case_id in identifiers:
            raise ValueError(f"Duplicate case id: {case_id}")
        identifiers.add(case_id)
        if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
            raise ValueError(f"{case_id}: prompt required")
        expected = case.get("expected")
        if not isinstance(expected, dict):
            raise ValueError(f"{case_id}: expected must be an object")
        if not expected.get("statuses") or not set(expected["statuses"]) <= STATUSES:
            raise ValueError(f"{case_id}: explicit completion statuses required")
        for field in ("required_skills", "forbidden_skills", "required_tools", "forbidden_tools", "required_findings"):
            values = expected.get(field, [])
            if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
                raise ValueError(f"{case_id}: {field} must be a list of strings")
        if set(expected.get("required_skills", [])) & set(expected.get("forbidden_skills", [])):
            raise ValueError(f"{case_id}: contradictory skill expectations")
        for relative in case.get("inputs", {}):
            inside(Path("/workspace"), relative)
        for artifact in expected.get("artifacts", []):
            inside(Path("/workspace"), artifact["path"])
            if artifact["path"] in case.get("inputs", {}) or artifact["path"] == "trace.json":
                raise ValueError(f"{case_id}: result artifacts cannot overwrite inputs or trace.json")
            if not artifact.get("checks"):
                raise ValueError(f"{case_id}: artifacts need semantic checks")
            for check in artifact["checks"]:
                if not check.get("pointer", "").startswith("/") and check.get("pointer") != "":
                    raise ValueError(f"{case_id}: invalid JSON pointer")
                operators = set(check) - {"pointer"}
                if len(operators) != 1 or not operators <= {"equals", "approx", "contains"}:
                    raise ValueError(f"{case_id}: each check needs one supported assertion")
    return cases


def grade(case: dict, trace: dict, workspace: Path) -> dict:
    errors = []
    expected = case["expected"]
    if trace.get("schema_version") != "aria.agent-trace.v1":
        errors.append("unsupported/missing trace schema")
    if trace.get("case_id") != case["id"]:
        errors.append("trace case_id mismatch")
    for field in ("runtime", "model", "run_id"):
        if not isinstance(trace.get(field), str) or not trace[field].strip():
            errors.append(f"missing runtime provenance: {field}")
    selected = trace.get("selected_skills", [])
    if not isinstance(selected, list) or not all(isinstance(v, str) for v in selected):
        errors.append("selected_skills must be a list of names")
        selected = []
    calls = trace.get("tool_calls", [])
    if not isinstance(calls, list) or not all(isinstance(c, dict) and isinstance(c.get("name"), str)
                                             and c.get("status") in {"success", "error"} for c in calls):
        errors.append("tool_calls requires named calls with success/error status")
        calls = []
    successful = {c["name"] for c in calls if c["status"] == "success"}
    attempted = {c["name"] for c in calls}
    for value in set(expected.get("required_skills", [])) - set(selected):
        errors.append(f"required skill not selected: {value}")
    for value in set(expected.get("forbidden_skills", [])) & set(selected):
        errors.append(f"wrong skill selected: {value}")
    if (expected.get("forbidden_skills") and trace.get("routing_provenance") == "explicit_entrypoint_read_commands"
            and not (set(expected["forbidden_skills"]) & set(selected))):
        errors.append("negative skill routing unverified: runtime exposes explicit reads, not all automatic loads")
    for value in set(expected.get("required_tools", [])) - successful:
        errors.append(f"required tool did not succeed: {value}")
    for value in set(expected.get("forbidden_tools", [])) & attempted:
        errors.append(f"forbidden tool attempted: {value}")
    findings = trace.get("findings", [])
    if not isinstance(findings, list) or not all(isinstance(v, str) for v in findings):
        errors.append("findings must be a list of codes")
        findings = []
    for value in set(expected.get("required_findings", [])) - set(findings):
        errors.append(f"required finding absent: {value}")
    if trace.get("status") not in expected["statuses"]:
        errors.append(f"unexpected completion status: {trace.get('status')}")
    for artifact in expected.get("artifacts", []):
        try:
            path = inside(workspace, artifact["path"])
            document = json.loads(path.read_text(encoding="utf-8"))
            for check in artifact["checks"]:
                actual = pointer(document, check["pointer"])
                if "equals" in check:
                    wanted = check["equals"]
                    ok = actual == wanted and (isinstance(actual, bool) == isinstance(wanted, bool))
                elif "approx" in check:
                    wanted = check["approx"]
                    ok = (isinstance(actual, (int, float)) and not isinstance(actual, bool)
                          and math.isfinite(actual) and math.isclose(actual, wanted["value"],
                                                                     rel_tol=0, abs_tol=wanted["abs_tol"]))
                else:
                    ok = check["contains"] in actual
                if not ok:
                    errors.append(f"artifact assertion failed: {artifact['path']}{check['pointer']}")
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            errors.append(f"artifact invalid: {artifact['path']}: {exc}")
    usage = trace.get("usage", {})
    if not isinstance(usage, dict) or any(isinstance(v, bool) or not isinstance(v, (int, float))
                                         or not math.isfinite(v) or v < 0 for v in usage.values()):
        errors.append("usage must contain non-negative finite numeric values")
        usage = {}
    return {"id": case["id"], "passed": not errors, "errors": sorted(errors),
            "runtime": trace.get("runtime"), "model": trace.get("model"), "run_id": trace.get("run_id"),
            "usage": usage}


def run_case(case: dict, command: list[str], output: Path, timeout: float) -> dict:
    case_dir = output / case["id"]
    case_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="aria-agent-eval-") as temp:
        workspace = Path(temp)
        for relative, document in case.get("inputs", {}).items():
            path = inside(workspace, relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # Expectations are deliberately withheld from the runner.
        request = {"schema_version": "aria.agent-request.v1", "case_id": case["id"],
                   "prompt": case["prompt"], "catalog_path": str(REPO / "skills"),
                   "workspace": temp, "capabilities": case.get("capabilities", {})}
        started = time.monotonic()
        try:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, text=True, cwd=workspace,
                                       start_new_session=os.name == "posix")
            try:
                stdout, _ = process.communicate(json.dumps(request), timeout=timeout)
            except subprocess.TimeoutExpired:
                if os.name == "posix":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
                process.communicate()
                raise
            if process.returncode:
                raise ValueError(f"runner exited {process.returncode}; no completion accepted")
            trace = json.loads(stdout)
            if not isinstance(trace, dict):
                raise ValueError("runner must return a JSON trace object")
            result = grade(case, trace, workspace)
            (case_dir / "trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            for artifact in case["expected"].get("artifacts", []):
                source = inside(workspace, artifact["path"])
                if source.is_file():
                    destination = inside(case_dir, artifact["path"])
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            result = {"id": case["id"], "passed": False, "errors": [str(exc)]}
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, default=REPO / "evals" / "cases.json")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--validate-suite", action="store_true", help="Validate fixtures only; does not evaluate a model")
    modes.add_argument("--runner-json", help='JSON argv of a real runtime adapter, e.g. ["/absolute/runner"]')
    modes.add_argument("--traces", type=Path, help="Replay case-id/trace.json plus artifacts from a real run")
    parser.add_argument("--output", type=Path, default=REPO / "eval-results")
    parser.add_argument("--case", action="append", help="Only these case IDs; may be repeated")
    parser.add_argument("--timeout", type=float, default=180)
    args = parser.parse_args(argv)
    try:
        cases = load_suite(args.suite)
        if args.case:
            unknown = set(args.case) - {c["id"] for c in cases}
            if unknown:
                raise ValueError(f"Unknown cases: {sorted(unknown)}")
            cases = [c for c in cases if c["id"] in args.case]
        if args.validate_suite:
            print(f"Suite valid: {len(cases)} cases. No agent/model was evaluated.")
            return 0
        if args.timeout <= 0:
            raise ValueError("timeout must be positive")
        args.output = args.output.resolve()
        if args.output.exists():
            raise ValueError("Output directory already exists; choose a new directory to preserve prior evidence")
        command = json.loads(args.runner_json) if args.runner_json else None
        if command is not None and (not isinstance(command, list) or not command or
                                    not all(isinstance(v, str) and v for v in command)):
            raise ValueError("runner-json must be a non-empty JSON array of strings")
        args.output.mkdir(parents=True)
        results = []
        for case in cases:
            if command:
                result = run_case(case, command, args.output, args.timeout)
            else:
                try:
                    workspace = inside(args.traces.resolve(), case["id"])
                    trace = json.loads((workspace / "trace.json").read_text(encoding="utf-8"))
                    if not isinstance(trace, dict):
                        raise ValueError("Trace must be an object")
                    result = grade(case, trace, workspace)
                except (OSError, ValueError) as exc:
                    result = {"id": case["id"], "passed": False, "errors": [str(exc)]}
            results.append(result)
            print(f"{'PASS' if result['passed'] else 'FAIL'} {case['id']}")
        report = {"schema_version": "aria.agent-eval.v1", "mode": "runner" if command else "trace_replay",
                  "created_at": datetime.now(timezone.utc).isoformat(), "suite": str(args.suite.resolve()),
                  "suite_sha256": hashlib.sha256(args.suite.read_bytes()).hexdigest(),
                  "catalog_lock": build_lock(REPO), "passed": sum(r["passed"] for r in results),
                  "total": len(results), "results": results,
                  "usage": {key: sum(r.get("usage", {}).get(key, 0) for r in results)
                            for key in {key for r in results for key in r.get("usage", {})}}}
        (args.output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0 if report["passed"] == report["total"] else 1
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Evaluation error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
