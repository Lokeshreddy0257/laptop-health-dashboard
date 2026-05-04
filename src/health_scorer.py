import psutil
from src.database import get_recent_files, get_category_breakdown


def compute_health_score() -> dict:
    score = 100
    factors = []

    # ── Factor 1: Disk usage (40 pts) ─────────────────────────────────────────
    disk = psutil.disk_usage('/')
    pct = disk.percent

    if pct > 90:
        penalty = 40
        detail = f"{pct:.0f}% full — CRITICAL"
    elif pct > 80:
        penalty = 25
        detail = f"{pct:.0f}% full — High"
    elif pct > 70:
        penalty = 12
        detail = f"{pct:.0f}% full — Warning"
    elif pct > 60:
        penalty = 4
        detail = f"{pct:.0f}% full — OK"
    else:
        penalty = 0
        detail = f"{pct:.0f}% full — Healthy"

    score -= penalty
    factors.append({'name': 'Disk Usage', 'impact': -penalty, 'detail': detail})

    # ── Factor 2: Clutter — installers & temp files (30 pts) ─────────────────
    categories = get_category_breakdown(days=30)
    clutter = sum(count for cat, count, _ in categories if cat in ('installer', 'temp'))

    if clutter > 50:
        penalty = 30
        detail = f"{clutter} temp/installer files — Very cluttered"
    elif clutter > 20:
        penalty = 15
        detail = f"{clutter} temp/installer files — Cluttered"
    elif clutter > 10:
        penalty = 5
        detail = f"{clutter} temp/installer files — Minor clutter"
    else:
        penalty = 0
        detail = f"{clutter} temp/installer files — Clean"

    score -= penalty
    factors.append({'name': 'Clutter', 'impact': -penalty, 'detail': detail})

    # ── Factor 3: Download velocity (30 pts) ──────────────────────────────────
    recent = get_recent_files(days=7)
    week_total = sum(r[1] for r in recent) if recent else 0

    if week_total > 200:
        penalty = 30
        detail = f"{week_total} files this week — Very high activity"
    elif week_total > 100:
        penalty = 15
        detail = f"{week_total} files this week — High activity"
    elif week_total > 50:
        penalty = 5
        detail = f"{week_total} files this week — Moderate"
    else:
        penalty = 0
        detail = f"{week_total} files this week — Normal"

    score -= penalty
    factors.append({'name': 'Download Rate', 'impact': -penalty, 'detail': detail})

    # ── Clamp & label ─────────────────────────────────────────────────────────
    score = max(0, min(100, score))

    if score >= 80:
        status, color = 'Healthy', '#2ecc71'
        message = 'System is in great shape. Keep it up!'
    elif score >= 60:
        status, color = 'Fair', '#f39c12'
        message = 'Some attention needed to stay healthy.'
    elif score >= 40:
        status, color = 'Warning', '#e67e22'
        message = 'Clean up files to improve performance.'
    else:
        status, color = 'Critical', '#e74c3c'
        message = 'Action required — low disk health is slowing your Mac.'

    return {
        'score':   score,
        'status':  status,
        'color':   color,
        'message': message,
        'factors': factors,
    }
