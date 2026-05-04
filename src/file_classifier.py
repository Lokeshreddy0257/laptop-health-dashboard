import os
from pathlib import Path

INSTALLER_EXTS  = {'.dmg', '.pkg', '.exe', '.msi', '.deb', '.rpm', '.appimage'}
ARCHIVE_EXTS    = {'.zip', '.tar', '.gz', '.bz2', '.7z', '.rar', '.tgz', '.xz', '.tar.gz'}
DOCUMENT_EXTS   = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
                   '.txt', '.md', '.csv', '.pages', '.numbers', '.key', '.odt'}
MEDIA_EXTS      = {'.mp4', '.mov', '.avi', '.mkv', '.mp3', '.wav', '.flac',
                   '.jpg', '.jpeg', '.png', '.gif', '.svg', '.heic', '.webp',
                   '.m4v', '.m4a', '.aac', '.opus'}
CODE_EXTS       = {'.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h',
                   '.go', '.rs', '.rb', '.sh', '.zsh', '.bash', '.yaml', '.yml',
                   '.json', '.toml', '.html', '.css', '.sql', '.r', '.ipynb'}
TEMP_EXTS       = {'.tmp', '.temp', '.cache', '.part', '.crdownload', '.download',
                   '.log', '.lock', '~'}

LARGE_FILE_BYTES = 500 * 1024 * 1024   # 500 MB


def classify_file(path: str) -> dict:
    p = Path(path)
    ext = p.suffix.lower()
    name = p.name

    try:
        size = p.stat().st_size
    except (FileNotFoundError, PermissionError, OSError):
        size = 0

    if ext in TEMP_EXTS or name.endswith('~'):
        category = 'temp'
        rec = 'delete'
        reason = 'Temporary file — safe to delete'

    elif ext in INSTALLER_EXTS:
        category = 'installer'
        rec = 'delete'
        reason = 'Installer — delete after installation'

    elif ext in ARCHIVE_EXTS:
        extracted = _has_extracted_sibling(p)
        category = 'archive'
        rec = 'delete' if extracted else 'review'
        reason = ('Archive with extracted folder found — likely deletable'
                  if extracted else 'Check whether contents have been extracted')

    elif ext in DOCUMENT_EXTS:
        category = 'document'
        rec = 'keep'
        reason = 'Document — likely useful'

    elif ext in MEDIA_EXTS:
        category = 'media'
        rec = 'review'
        reason = 'Review whether this media file is still needed'

    elif ext in CODE_EXTS:
        category = 'code'
        rec = 'keep'
        reason = 'Code file — keep'

    elif name.startswith('.'):
        category = 'hidden'
        rec = 'review'
        reason = 'Hidden file — review manually'

    else:
        category = 'other'
        rec = 'review'
        reason = 'Unknown type — review manually'

    # Large files always need a human decision
    if size > LARGE_FILE_BYTES and rec == 'keep':
        rec = 'review'
        reason = f'Large file ({size / (1024**3):.1f} GB) — confirm you need it'

    return {
        'category': category,
        'recommendation': rec,
        'reason': reason,
        'size': size,
        'extension': ext or 'none',
    }


def _has_extracted_sibling(archive_path: Path) -> bool:
    """Check if a folder with the same stem exists next to the archive."""
    stem = archive_path.stem
    parent = archive_path.parent
    candidate = parent / stem
    return candidate.is_dir()
