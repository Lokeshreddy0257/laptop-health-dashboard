import os
import sys
import shutil
from datetime import datetime
from pathlib import Path

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

# Make src importable when running via `streamlit run dashboard/app.py`
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database import (
    init_db, get_todays_files, get_recent_files,
    get_storage_history, get_category_breakdown, get_deletable_files,
)
from src.storage_tracker import get_disk_usage, get_folder_breakdown, bytes_to_human, get_system_stats
from src.health_scorer import compute_health_score

# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Laptop Health Dashboard",
    page_icon="💻",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .metric-card {
        background: #1e1e2e; border-radius: 12px; padding: 16px;
        border: 1px solid #313244; margin-bottom: 8px;
    }
    .health-ring {
        text-align: center; padding: 24px 16px;
        background: linear-gradient(135deg, #1a1a2e, #16213e);
        border-radius: 16px; border: 1px solid #313244;
    }
    .tag-delete  { background:#ffcccc; color:#c0392b; padding:2px 8px; border-radius:4px; font-size:12px; }
    .tag-keep    { background:#ccf5d1; color:#1e8449; padding:2px 8px; border-radius:4px; font-size:12px; }
    .tag-review  { background:#fff3cd; color:#d68910; padding:2px 8px; border-radius:4px; font-size:12px; }
    [data-testid="stMetricValue"] { font-size: 1.8rem !important; }
</style>
""", unsafe_allow_html=True)

init_db()

# Auto-refresh every 30 s via query-param trick (no extra dependency needed)
refresh_interval = 30_000
st.markdown(
    f'<meta http-equiv="refresh" content="{refresh_interval // 1000}">',
    unsafe_allow_html=True,
)

# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("💻 Laptop Health")

    health = compute_health_score()
    disk   = get_disk_usage()
    sys_   = get_system_stats()

    score = health["score"]
    color = health["color"]

    st.markdown(f"""
    <div class="health-ring">
        <div style="font-size:64px; font-weight:900; color:{color}; line-height:1;">{score}</div>
        <div style="font-size:20px; font-weight:600; color:{color}; margin-top:4px;">{health['status']}</div>
        <div style="font-size:12px; color:#888; margin-top:8px;">{health['message']}</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.metric("Free Space",  bytes_to_human(disk["free"]))
    st.metric("Disk Used",   f"{disk['percent']:.1f}%")
    st.metric("CPU",         f"{sys_['cpu_percent']:.0f}%")
    st.metric("RAM Used",    f"{sys_['memory_percent']:.0f}%")

    st.divider()
    if disk["percent"] > 85:
        st.error("⚠️ Disk critically full — clean up now!")
    elif disk["percent"] > 70:
        st.warning("⚠️ Disk usage is high.")
    else:
        st.success("✅ System looks healthy.")

    st.caption(f"Refreshed: {datetime.now().strftime('%H:%M:%S')}")

# ─── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📥 Today", "📊 Trends", "🗂️ Storage", "🧹 Clean Up"])

# ════════════════════════════════════════════════════════════════════
# TAB 1 — TODAY
# ════════════════════════════════════════════════════════════════════
with tab1:
    st.header(f"Files detected today — {datetime.now().strftime('%A, %b %d')}")

    today_files = get_todays_files()
    total       = len(today_files)
    keep_n      = sum(1 for f in today_files if f[6] == 'keep')
    delete_n    = sum(1 for f in today_files if f[6] == 'delete')
    review_n    = sum(1 for f in today_files if f[6] == 'review')
    total_size  = sum(f[4] or 0 for f in today_files)
    waste_size  = sum(f[4] or 0 for f in today_files if f[6] == 'delete')

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Files",  total)
    c2.metric("Keep",         keep_n,   delta=None)
    c3.metric("Delete",       delete_n, delta=f"-{bytes_to_human(waste_size)}" if waste_size else None)
    c4.metric("Review",       review_n)
    c5.metric("Total Size",   bytes_to_human(total_size))

    st.divider()

    if not today_files:
        st.info("No files detected yet today. Drop a file into Downloads, Desktop, or Documents to see it here.")
    else:
        rows = []
        for f in today_files:
            fname, path, _, ts, size, cat, rec, location = f
            tag_html = {
                'delete': '<span class="tag-delete">delete</span>',
                'keep':   '<span class="tag-keep">keep</span>',
                'review': '<span class="tag-review">review</span>',
            }.get(rec, rec)
            rows.append({
                'Time':       pd.to_datetime(ts).strftime('%H:%M'),
                'Filename':   fname,
                'Category':   cat,
                'Size':       bytes_to_human(size or 0),
                'Action':     rec.upper(),
                'Location':   os.path.basename(location),
            })

        df = pd.DataFrame(rows)

        def color_action(val):
            return {
                'DELETE': 'background-color:#ffe0e0; color:#c0392b; font-weight:bold',
                'KEEP':   'background-color:#e0ffe6; color:#1e8449; font-weight:bold',
                'REVIEW': 'background-color:#fff8e1; color:#d68910; font-weight:bold',
            }.get(val, '')

        st.dataframe(
            df.style.applymap(color_action, subset=['Action']),
            use_container_width=True,
            hide_index=True,
            height=min(600, 50 + 35 * len(df)),
        )

        delete_size = bytes_to_human(waste_size) if waste_size else "0 B"
        if delete_n:
            st.info(f"**{delete_n} files** ({delete_size}) can be safely deleted. Go to the **Clean Up** tab.")

# ════════════════════════════════════════════════════════════════════
# TAB 2 — TRENDS
# ════════════════════════════════════════════════════════════════════
with tab2:
    st.header("File Activity Trends")

    col_l, col_r = st.columns(2)

    with col_l:
        recent14 = get_recent_files(days=14)
        if recent14:
            df_trend = pd.DataFrame(recent14, columns=['Date', 'Files', 'Bytes'])
            df_trend['MB'] = df_trend['Bytes'].fillna(0) / (1024 ** 2)
            fig = px.bar(df_trend, x='Date', y='Files', text='Files',
                         title='Files Added Per Day (Last 14 Days)',
                         color='Files', color_continuous_scale='Blues')
            fig.update_traces(textposition='outside')
            fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                               showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("File trend data will appear after the daemon runs for a day.")

    with col_r:
        cat14 = get_category_breakdown(days=14)
        if cat14:
            df_cat = pd.DataFrame(cat14, columns=['Category', 'Count', 'Bytes'])
            fig = px.pie(df_cat, values='Count', names='Category',
                         title='File Types (Last 14 Days)',
                         color_discrete_sequence=px.colors.qualitative.Pastel)
            fig.update_layout(paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Category breakdown will appear after more data is collected.")

    # ── Health factor breakdown ───────────────────────────────────────────────
    st.subheader("Health Score Breakdown")
    health2 = compute_health_score()
    for f in health2['factors']:
        impact = f['impact']
        bar_color = '#e74c3c' if impact < -10 else '#f39c12' if impact < 0 else '#2ecc71'
        label = f"**{f['name']}** — {f['detail']}"
        cols = st.columns([3, 1])
        cols[0].markdown(label)
        cols[1].markdown(
            f"<span style='color:{bar_color}; font-weight:bold;'>{impact} pts</span>",
            unsafe_allow_html=True,
        )

    # ── Weekly insight ────────────────────────────────────────────────────────
    recent7 = get_recent_files(days=7)
    if recent7:
        total7 = sum(r[1] for r in recent7)
        avg    = total7 / 7
        size7  = sum(r[2] or 0 for r in recent7)
        st.divider()
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Files this week",     total7)
        col_b.metric("Avg files / day",     f"{avg:.1f}")
        col_c.metric("Data added this week", bytes_to_human(size7))

        if avg > 30:
            st.warning(f"You're adding ~{avg:.0f} files/day. High velocity increases clutter — schedule weekly clean-ups.")
        else:
            st.success(f"Activity level is manageable (~{avg:.0f} files/day). Good job keeping it lean.")

# ════════════════════════════════════════════════════════════════════
# TAB 3 — STORAGE
# ════════════════════════════════════════════════════════════════════
with tab3:
    st.header("Storage Overview")

    disk3 = get_disk_usage()
    pct   = disk3['percent']

    col_gauge, col_info = st.columns([1, 1])

    with col_gauge:
        bar_color = '#2ecc71' if pct < 70 else '#f39c12' if pct < 85 else '#e74c3c'
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=pct,
            number={'suffix': '%', 'font': {'size': 48}},
            title={'text': 'Disk Usage', 'font': {'size': 18}},
            gauge={
                'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': '#555'},
                'bar':  {'color': bar_color},
                'steps': [
                    {'range': [0,  70], 'color': '#d5f5e3'},
                    {'range': [70, 85], 'color': '#fef9e7'},
                    {'range': [85, 100],'color': '#fdedec'},
                ],
                'threshold': {
                    'line': {'color': 'red', 'width': 3},
                    'thickness': 0.75,
                    'value': 90,
                },
            },
        ))
        fig.update_layout(height=280, paper_bgcolor='rgba(0,0,0,0)', margin=dict(t=40, b=0))
        st.plotly_chart(fig, use_container_width=True)

    with col_info:
        st.subheader("Disk Details")
        st.metric("Total",      bytes_to_human(disk3['total']))
        st.metric("Used",       bytes_to_human(disk3['used']))
        st.metric("Available",  bytes_to_human(disk3['free']))

        if pct > 90:
            st.error("🔴 **Critical:** macOS may become very slow under 10% free space.")
        elif pct > 80:
            st.warning("🟡 **Warning:** Clean up to stay fast.")
        elif pct > 70:
            st.info("🟠 Moderately full. Schedule a clean-up soon.")
        else:
            st.success("🟢 Disk is healthy.")

    st.divider()
    st.subheader("Folder Sizes")

    @st.cache_data(ttl=300)
    def cached_folders():
        return get_folder_breakdown()

    with st.spinner("Scanning folder sizes (cached for 5 min)…"):
        folders = cached_folders()

    if folders:
        df_f = pd.DataFrame([
            {'Folder': k, 'GB': v / (1024 ** 3), 'Human': bytes_to_human(v)}
            for k, v in sorted(folders.items(), key=lambda x: x[1], reverse=True)
        ])
        fig_f = px.bar(df_f, x='Folder', y='GB', text='Human',
                       color='GB', color_continuous_scale='RdYlGn_r',
                       title='Size per Watched Folder (GB)')
        fig_f.update_traces(textposition='outside')
        fig_f.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                            showlegend=False)
        st.plotly_chart(fig_f, use_container_width=True)

    st.subheader("Disk Usage History (Last 30 Days)")
    history = get_storage_history(days=30)
    if len(history) >= 2:
        df_h = pd.DataFrame(history, columns=['Timestamp', 'Percent', 'Free', 'Used'])
        df_h['Timestamp'] = pd.to_datetime(df_h['Timestamp'])

        # Simple linear projection
        if len(df_h) >= 2:
            first_pct = df_h['Percent'].iloc[0]
            last_pct  = df_h['Percent'].iloc[-1]
            days_span = (df_h['Timestamp'].iloc[-1] - df_h['Timestamp'].iloc[0]).total_seconds() / 86400
            rate      = (last_pct - first_pct) / days_span if days_span > 0 else 0
            days_to_90 = (90 - last_pct) / rate if rate > 0 else None

        fig_h = px.line(df_h, x='Timestamp', y='Percent',
                        title='Disk Usage % Over Time',
                        labels={'Percent': 'Usage %'})
        fig_h.add_hline(y=80, line_dash='dash', line_color='orange',
                        annotation_text='Warning 80%', annotation_position='top left')
        fig_h.add_hline(y=90, line_dash='dash', line_color='red',
                        annotation_text='Critical 90%', annotation_position='top left')
        fig_h.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_h, use_container_width=True)

        if days_to_90:
            st.info(f"📈 **Projection:** At the current growth rate you'll hit 90% in ~{days_to_90:.0f} days.")
    else:
        st.info("Storage history builds up as the daemon runs. Come back tomorrow for trend lines.")

# ════════════════════════════════════════════════════════════════════
# TAB 4 — CLEAN UP
# ════════════════════════════════════════════════════════════════════
with tab4:
    st.header("Cleanup Assistant")
    st.markdown(
        "Files **automatically flagged** as deletable based on type and usage. "
        "Files are moved to a safe trash folder — nothing is permanently deleted without your review."
    )

    deletable = get_deletable_files()

    if not deletable:
        st.success("Nothing flagged for deletion yet — all tracked files look useful.")
    else:
        total_waste = sum(f[2] or 0 for f in deletable)
        st.info(
            f"**{len(deletable)} files** can be cleaned up, freeing **{bytes_to_human(total_waste)}**"
        )

        df_del = pd.DataFrame(deletable, columns=['Filename', 'Path', 'Size', 'Category', 'Detected', 'Location'])
        df_del['Size']     = df_del['Size'].apply(lambda x: bytes_to_human(x or 0))
        df_del['Detected'] = pd.to_datetime(df_del['Detected']).dt.strftime('%Y-%m-%d')
        df_del['Folder']   = df_del['Location'].apply(os.path.basename)

        st.dataframe(
            df_del[['Filename', 'Category', 'Size', 'Detected', 'Folder']],
            use_container_width=True,
            hide_index=True,
        )

        st.divider()
        st.subheader("Move a file to trash")

        existing = [(f[0], f[1]) for f in deletable if os.path.exists(f[1])]
        if not existing:
            st.warning("All flagged files have already been removed from disk.")
        else:
            options = {f"{name}  ({path})": path for name, path in existing}
            chosen_label = st.selectbox("Select file", list(options.keys()))
            chosen_path  = options[chosen_label]

            trash_dir = Path.home() / ".laptop-health" / "trash"
            st.caption(f"Safe trash location: `{trash_dir}`")

            if st.button("🗑️ Move to Trash", type="primary"):
                trash_dir.mkdir(parents=True, exist_ok=True)
                dest = trash_dir / os.path.basename(chosen_path)
                # Avoid name collisions
                if dest.exists():
                    stem = dest.stem
                    suffix = dest.suffix
                    dest = trash_dir / f"{stem}_{int(datetime.now().timestamp())}{suffix}"
                try:
                    shutil.move(chosen_path, str(dest))
                    st.success(f"Moved to `{dest}` — restore from there if needed.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not move file: {e}")

        st.divider()
        st.subheader("Why do files slow down your Mac?")
        st.markdown("""
| Disk Usage | Effect |
|------------|--------|
| **< 70%**  | Normal speed — no impact |
| **70 – 80%** | Spotlight re-indexes more aggressively; minor slowdown |
| **80 – 90%** | macOS swap expands on disk; apps launch slower |
| **> 90%**  | System can become unresponsive; writes fail silently |

**Rule of thumb:** Keep ≥ 20 GB free at all times on a Mac.
        """)
