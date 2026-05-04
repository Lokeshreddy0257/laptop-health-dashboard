#!/usr/bin/env python3
"""
Laptop Health Dashboard — launcher.

Usage:
  python main.py            # start daemon + dashboard together
  python main.py daemon     # daemon only
  python main.py dashboard  # dashboard only (reads existing DB)
"""

import subprocess
import sys
import threading
import time


def run_daemon():
    subprocess.run([sys.executable, "daemon.py"])


def run_dashboard():
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        "dashboard/app.py",
        "--server.port", "8501",
        "--server.headless", "false",
        "--browser.gatherUsageStats", "false",
    ])


def main():
    print("=" * 55)
    print("  💻 Laptop Health Dashboard")
    print("=" * 55)

    mode = sys.argv[1] if len(sys.argv) > 1 else "both"

    if mode == "daemon":
        run_daemon()
    elif mode == "dashboard":
        run_dashboard()
    else:
        print("  Starting daemon in background…")
        t = threading.Thread(target=run_daemon, daemon=True)
        t.start()
        time.sleep(2)  # let daemon seed the first DB snapshot
        print("  Opening dashboard at http://localhost:8501\n")
        run_dashboard()


if __name__ == "__main__":
    main()
