# Laptop Health Dashboard

Keep your Mac clean, fast, and organised by tracking every file that lands on your system.

```
┌──────────────────────────────────────────────────────────────┐
│                  💻 Laptop Health Dashboard                  │
├─────────────┬────────────────┬──────────────┬───────────────┤
│  📥 Today   │  📊 Trends     │  🗂️ Storage  │  🧹 Clean Up │
│  New files  │  Files/day bar │  Disk gauge  │  Safe trash   │
│  Keep/Del   │  Category pie  │  Folder sizes│  Free space   │
│  Size impact│  Growth rate   │  30-day plot │  Projections  │
└─────────────┴────────────────┴──────────────┴───────────────┘
       ▲                                ▲
  File Watcher Daemon              Health Score
  (watchdog → SQLite)          100 − disk penalty
  ~/Downloads                      − clutter penalty
  ~/Desktop                        − velocity penalty
  ~/Documents
```

## Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run daemon + dashboard together
python main.py

# Or run them separately in two terminals:
python main.py daemon      # terminal 1
python main.py dashboard   # terminal 2
```

Dashboard opens automatically at **http://localhost:8501**

## What it tracks

| Signal | Metric |
|--------|--------|
| New files | Every file created in watched folders |
| File type | installer / archive / document / media / code / temp |
| Recommendation | keep / review / delete (rule-based) |
| Disk usage | Snapshotted every 5 minutes → trend chart |
| Health score | 0–100 composite: disk + clutter + velocity |

## Health score formula

```
score = 100
  - up to 40 pts  for disk usage > 60 %
  - up to 30 pts  for installer/temp clutter (last 30 days)
  - up to 30 pts  for download velocity (files/week)
```

| Score | Status   | Meaning |
|-------|----------|---------|
| 80–100| Healthy  | All good |
| 60–79 | Fair     | Minor attention needed |
| 40–59 | Warning  | Clean up soon |
| 0–39  | Critical | System will slow down |

## Data storage

All data lives in `~/.laptop-health/data.db` (SQLite).  
Files moved to trash go to `~/.laptop-health/trash/` — nothing is permanently deleted.

## Architecture

```
src/
  database.py        SQLite schema + queries
  file_classifier.py rule-based file categoriser
  file_watcher.py    watchdog daemon (FSEvents on macOS)
  storage_tracker.py psutil disk + memory stats
  health_scorer.py   composite health score
dashboard/
  app.py             Streamlit UI (4 tabs)
daemon.py            entry point for the background watcher
main.py              launcher (daemon + dashboard)
```
