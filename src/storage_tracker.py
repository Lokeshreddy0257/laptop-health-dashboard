import psutil
from pathlib import Path


def get_disk_usage() -> dict:
    usage = psutil.disk_usage('/')
    return {
        'total':   usage.total,
        'used':    usage.used,
        'free':    usage.free,
        'percent': usage.percent,
    }


def get_system_stats() -> dict:
    cpu = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory()
    return {
        'cpu_percent':      cpu,
        'memory_percent':   mem.percent,
        'memory_used':      mem.used,
        'memory_total':     mem.total,
        'memory_available': mem.available,
    }


def get_folder_size(path: Path) -> int:
    total = 0
    try:
        for entry in path.rglob('*'):
            if entry.is_file():
                try:
                    total += entry.stat().st_size
                except (PermissionError, OSError):
                    pass
    except (PermissionError, OSError):
        pass
    return total


def get_folder_breakdown() -> dict[str, int]:
    home = Path.home()
    targets = {
        'Downloads': home / 'Downloads',
        'Documents': home / 'Documents',
        'Desktop':   home / 'Desktop',
        'Pictures':  home / 'Pictures',
        'Movies':    home / 'Movies',
        'Music':     home / 'Music',
    }
    return {name: get_folder_size(path)
            for name, path in targets.items()
            if path.exists()}


def bytes_to_human(size: int) -> str:
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} PB"
