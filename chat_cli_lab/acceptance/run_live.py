"""Opt-in real Jev/writer integration checks. Each case uses an isolated FAQ DB.

Run explicitly after configuring chat_cli_lab/.env. No secrets are printed or read
by this runner; main.py loads .env within the child process.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks import problems  # noqa: E402
from golden_cases import BY_ID, CASES  # noqa: E402


def run_case(case, timeout: int) -> tuple[list[str], dict, float]:
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    command = [sys.executable, str(LAB / "main.py"), "--mode", "live",
               "--db", ":memory:", "--json", case.question]
    start = time.perf_counter()
    try:
        process = subprocess.run(command, cwd=LAB, env=environment,
                                 capture_output=True, text=True, timeout=timeout,
                                 encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return [f"provider timeout after {timeout}s"], {}, time.perf_counter() - start
    elapsed = time.perf_counter() - start
    if process.returncode:
        # Avoid echoing provider diagnostics, config or keys from stderr.
        return [f"CLI exited {process.returncode}; inspect locally if needed"], {}, elapsed
    try:
        result = json.loads(process.stdout)
    except json.JSONDecodeError:
        return ["CLI output was not valid JSON"], {}, elapsed
    return problems(case, result), result, elapsed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", choices=sorted(BY_ID),
                        help="One case ID; repeat to select several")
    parser.add_argument("--all", action="store_true", help="Run all cases, incurring more API calls")
    parser.add_argument("--timeout", type=int, default=70)
    parser.add_argument("--max-seconds", type=float, help="Optional per-case latency gate")
    args = parser.parse_args()
    selected = ([BY_ID[name] for name in args.case] if args.case else
                list(CASES) if args.all else [case for case in CASES if case.live_core])
    print(f"Live cases: {len(selected)}. Each runs with an isolated in-memory FAQ.")
    failed = 0
    for case in selected:
        errors, result, elapsed = run_case(case, args.timeout)
        if args.max_seconds is not None and elapsed > args.max_seconds:
            errors.append(f"latency {elapsed:.2f}s exceeds {args.max_seconds:.2f}s")
        if errors:
            failed += 1
            print(f"FAIL {case.id} ({elapsed:.2f}s): {case.question}")
            for error in errors:
                print(f"  - {error}")
            if result:
                print(f"  - answer: {result.get('answer', '')[:220]}")
        else:
            print(f"PASS {case.id} ({elapsed:.2f}s): {case.question}")
    print(f"Result: {len(selected)-failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())


