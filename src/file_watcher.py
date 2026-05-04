import os
import time
import threading
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from src.file_classifier import classify_file
from src.database import record_file_event, record_storage_snapshot
from src.storage_tracker import get_disk_usage

WATCH_DIRS = [
    str(Path.home() / 'Downloads'),
    str(Path.home() / 'Desktop'),
    str(Path.home() / 'Documents'),
]

_IGNORE_NAMES = {'.DS_Store', '.localized', 'Thumbs.db', 'desktop.ini', '.com.apple.timemachine.donotpresent'}


class LaptopFileHandler(FileSystemEventHandler):
    def __init__(self, watch_dir: str):
        self.watch_dir = watch_dir

    def on_created(self, event):
        if event.is_directory:
            return
        name = os.path.basename(event.src_path)
        if name in _IGNORE_NAMES or name.startswith('._'):
            return

        # Brief wait so the file is fully written before we stat it
        time.sleep(0.8)

        info = classify_file(event.src_path)
        record_file_event(
            path=event.src_path,
            event_type='created',
            size_bytes=info['size'],
            extension=info['extension'],
            category=info['category'],
            recommendation=info['recommendation'],
            watch_dir=self.watch_dir,
        )
        print(f"  [+] {name}  ({info['category']}, rec={info['recommendation']}, "
              f"{info['size'] / 1024:.1f} KB)")

    def on_deleted(self, event):
        if event.is_directory:
            return
        name = os.path.basename(event.src_path)
        if name in _IGNORE_NAMES:
            return
        ext = os.path.splitext(name)[1].lower()
        record_file_event(
            path=event.src_path,
            event_type='deleted',
            size_bytes=0,
            extension=ext,
            category='unknown',
            recommendation='none',
            watch_dir=self.watch_dir,
        )
        print(f"  [-] {name}  (deleted)")


def start_storage_snapshots(interval_seconds: int = 300):
    """Background thread that snapshots disk usage periodically."""
    def _loop():
        while True:
            usage = get_disk_usage()
            record_storage_snapshot(usage['total'], usage['used'], usage['free'], usage['percent'])
            time.sleep(interval_seconds)

    t = threading.Thread(target=_loop, daemon=True)
    t.start()
    return t


def start_watching() -> Observer:
    observer = Observer()
    for d in WATCH_DIRS:
        if os.path.exists(d):
            observer.schedule(LaptopFileHandler(d), d, recursive=True)
            print(f"  Watching: {d}")
        else:
            print(f"  Skipping (not found): {d}")
    observer.start()
    return observer
