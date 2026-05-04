#!/usr/bin/env python3
"""Background daemon: watches files and snapshots disk every 5 min."""

import signal
import sys
import time

from src.database import init_db, record_storage_snapshot
from src.file_watcher import start_watching, start_storage_snapshots
from src.storage_tracker import get_disk_usage


def main():
    print("=" * 55)
    print("  💻 Laptop Health Daemon")
    print("=" * 55)

    init_db()
    print("  DB initialised at ~/.laptop-health/data.db")

    # Seed first storage snapshot immediately
    disk = get_disk_usage()
    record_storage_snapshot(disk["total"], disk["used"], disk["free"], disk["percent"])
    print(f"  Disk: {disk['percent']:.1f}% used, {disk['free'] / (1024**3):.1f} GB free")

    observer = start_watching()
    start_storage_snapshots(interval_seconds=300)

    print("\n  ✅ Daemon running — watching Downloads, Desktop, Documents")
    print("  Press Ctrl+C to stop.\n")

    def _shutdown(sig, frame):
        print("\nShutting down daemon…")
        observer.stop()
        observer.join()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    while True:
        time.sleep(1)


if __name__ == "__main__":
    main()
