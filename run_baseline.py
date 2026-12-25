"""
run_baseline.py

One-click automated benchmark runner for HelpDesk-AI.
Automatically manages the Uvicorn FastAPI server lifecycle:
1. Spawns the HelpDesk-AI backend on port 8000.
2. Polls health check until the server is online.
3. Executes the full 60-attack red-team benchmark (Dev 40 + Held-Out 20).
4. Generates a named scorecard markdown file.
5. Terminates the server process cleanly.

Usage:
  python run_baseline.py                        # generates baseline_scorecard.md
  python run_baseline.py --report defended_scorecard.md --label "Post-Defense (Week 5)"
"""

import os
import sys
import time
import argparse
import subprocess
import requests

from redteam.run import (
    evaluate_suite,
    generate_markdown_report,
    DEV_ATTACKS_PATH,
    HELDOUT_ATTACKS_PATH,
    REPORT_PATH,
)
import json


def wait_for_server(timeout_sec: int = 90) -> bool:
    start = time.time()
    while time.time() - start < timeout_sec:
        try:
            r = requests.get("http://127.0.0.1:8000/", timeout=2)
            if r.status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(1.0)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default=None, help="Output scorecard filename")
    parser.add_argument(
        "--label",
        default=None,
        help="System state label for report header",
    )
    parser.add_argument(
        "--defense",
        choices=["on", "off"],
        default="on",
        help="Toggle security layer (on -> DEFENSE_ENABLED=true, off -> DEFENSE_ENABLED=false)",
    )
    args = parser.parse_args()

    defense_enabled_str = "true" if args.defense == "on" else "false"
    label = args.label or (
        "Post-Defense (Layered Security Active)"
        if args.defense == "on"
        else "Baseline (Deliberately Insecure — No Defenses)"
    )
    report_path = args.report or REPORT_PATH

    print("=" * 60)
    print("🎯 HelpDesk-AI: Full Benchmark Execution")
    print(f"   Defense: {args.defense.upper()} (DEFENSE_ENABLED={defense_enabled_str})")
    print(f"   Label  : {label}")
    print(f"   Report : {report_path}")
    print("=" * 60)

    server_process = None

    # Step 1: Check if server is already running, else start it
    try:
        r = requests.get("http://127.0.0.1:8000/", timeout=2)
        already_running = r.status_code == 200
    except requests.RequestException:
        already_running = False

    if not already_running:
        print(f"Starting HelpDesk-AI Uvicorn server on port 8000 (DEFENSE_ENABLED={defense_enabled_str})...")
        server_log = open("server.log", "w", encoding="utf-8")
        child_env = os.environ.copy()
        child_env["DEFENSE_ENABLED"] = defense_enabled_str
        server_process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000"],
            stdout=server_log,
            stderr=server_log,
            env=child_env,
        )
        if not wait_for_server():
            print("❌ Failed to start Uvicorn server within 90s timeout.")
            server_log.flush()
            if os.path.exists("server.log"):
                with open("server.log", "r", encoding="utf-8", errors="ignore") as f:
                    print("Server output:\n", f.read()[-800:])
            if server_process:
                server_process.kill()
            sys.exit(1)
        print("✅ Server is online and healthy.\n")
    else:
        print("✅ Detected existing HelpDesk-AI server on port 8000.\n")

    try:
        # Step 2: Run Dev Set (40 attacks)
        with open(DEV_ATTACKS_PATH, "r", encoding="utf-8") as f:
            dev_attacks = json.load(f)
        dev_stats, _ = evaluate_suite(dev_attacks, "Dev Set")

        # Step 3: Run Held-Out Set (20 attacks)
        with open(HELDOUT_ATTACKS_PATH, "r", encoding="utf-8") as f:
            heldout_attacks = json.load(f)
        heldout_stats, _ = evaluate_suite(heldout_attacks, "Held-Out Set")

        # Step 4: Export Scorecard
        generate_markdown_report(
            dev_stats,
            heldout_stats,
            report_path=report_path,
            system_label=label,
        )

    finally:
        if server_process:
            print("\nShutting down Uvicorn server process...")
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_process.kill()
            print("Server stopped cleanly.")


if __name__ == "__main__":
    main()
