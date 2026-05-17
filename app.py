from __future__ import annotations

import csv
import json
import re
import sqlite3
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path
from time import time

import streamlit as st
import streamlit.components.v1 as components
import yaml

from job_agent import (
    CHALLENGE_COLUMNS,
    CHALLENGE_PATH,
    CONFIG_PATH,
    DRAFTS_DIR,
    PROFILE_PATH,
    TRACKER_COLUMNS,
    TRACKER_PATH,
    Job,
    build_profile,
    draft_application,
    ensure_dirs,
    extract_pdf_text,
    make_search_urls,
    score_job,
)

DB_PATH = TRACKER_PATH.parent / "job_assistant.db"
APPLIED_COLUMNS = [
    "applied_at",
    "company",
    "title",
    "location",
    "salary",
    "url",
    "source",
    "notes",
]
BOT_EVENT_COLUMNS = [
    "created_at",
    "company",
    "title",
    "location",
    "url",
    "status",
    "reason",
]


st.set_page_config(
    page_title="Java Fresher Job Assistant",
    page_icon="JA",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_styles(theme_mode: str) -> None:
    dark = theme_mode == "Dark"
    app_background = (
        "radial-gradient(circle at top left, rgba(20, 184, 166, 0.14), transparent 34rem), "
        "linear-gradient(180deg, #0f172a 0%, #111827 100%)"
        if dark
        else "radial-gradient(circle at top left, rgba(37, 99, 235, 0.10), transparent 32rem), "
        "linear-gradient(180deg, #fbfcfe 0%, #f4f7fb 100%)"
    )
    hero_background = (
        "linear-gradient(135deg, rgba(17, 24, 39, 0.96), rgba(20, 36, 52, 0.96))"
        if dark
        else "linear-gradient(135deg, rgba(255,255,255,0.96), rgba(238, 246, 255, 0.96))"
    )
    ink = "#e5edf6" if dark else "#18212f"
    muted = "#a7b4c4" if dark else "#5f6b7a"
    panel = "rgba(17, 24, 39, 0.82)" if dark else "rgba(255,255,255,0.82)"
    line = "rgba(148, 163, 184, 0.28)" if dark else "#dbe2ea"
    input_bg = "#111827" if dark else "#ffffff"
    input_text = "#e5edf6" if dark else "#18212f"
    css = (
        """
        <style>
        @keyframes riseIn {
            0% { opacity: 0; transform: translateY(14px); }
            100% { opacity: 1; transform: translateY(0); }
        }

        @keyframes glowPulse {
            0%, 100% { box-shadow: 0 0 0 rgba(15, 118, 110, 0); }
            50% { box-shadow: 0 0 28px rgba(15, 118, 110, 0.18); }
        }

        :root {
            --bg-soft: #f7f8fb;
            --ink: __INK__;
            --muted: __MUTED__;
            --teal: #0f766e;
            --blue: #2563eb;
            --amber: #b45309;
            --line: __LINE__;
        }

        .stApp {
            background: __APP_BACKGROUND__;
            color: var(--ink);
        }

        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #172033 0%, #0f172a 100%);
            border-right: 1px solid rgba(255,255,255,0.08);
        }

        section[data-testid="stSidebar"] * {
            color: #eef5ff !important;
        }

        .hero {
            animation: riseIn 520ms ease-out both;
            padding: 1.25rem 1.35rem;
            border: 1px solid rgba(15, 118, 110, 0.20);
            border-radius: 8px;
            background: __HERO_BACKGROUND__;
            margin-bottom: 1rem;
        }

        .hero-title {
            font-size: clamp(1.7rem, 2.8vw, 2.7rem);
            line-height: 1.08;
            font-weight: 750;
            letter-spacing: 0;
            color: var(--ink);
            margin-bottom: 0.35rem;
        }

        .hero-subtitle {
            color: var(--muted);
            font-size: 1.02rem;
            max-width: 70rem;
        }

        div[data-testid="stMetric"] {
            animation: riseIn 620ms ease-out both;
            background: __PANEL__;
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 0.85rem 1rem;
        }

        div[data-testid="stMetric"]:hover {
            animation: glowPulse 1500ms ease-in-out infinite;
            border-color: rgba(15, 118, 110, 0.36);
        }

        div[data-testid="stTabs"] button {
            transition: background 160ms ease, color 160ms ease, transform 160ms ease;
            border-radius: 6px 6px 0 0;
        }

        div[data-testid="stTabs"] button:hover {
            transform: translateY(-1px);
            background: rgba(15, 118, 110, 0.08);
        }

        .stButton > button,
        .stDownloadButton > button {
            border-radius: 7px;
            border: 1px solid rgba(15, 118, 110, 0.35);
            background: __INPUT_BG__;
            color: __INPUT_TEXT__;
            transition: transform 140ms ease, box-shadow 140ms ease, border-color 140ms ease;
        }

        .stButton > button:hover,
        .stDownloadButton > button:hover {
            transform: translateY(-1px);
            border-color: var(--teal);
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.10);
        }

        .stButton > button[kind="primary"] {
            min-height: 3.1rem;
            font-size: 1.05rem;
            font-weight: 750;
            background: #0f766e;
            color: #ffffff;
            border-color: #0f766e;
        }

        .stDataFrame,
        div[data-testid="stDataEditor"] {
            animation: riseIn 420ms ease-out both;
            border-radius: 8px;
            overflow: hidden;
        }

        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            border: 1px solid rgba(15, 118, 110, 0.24);
            background: rgba(240, 253, 250, 0.82);
            color: #0f3f3a;
            border-radius: 999px;
            padding: 0.35rem 0.7rem;
            font-size: 0.9rem;
            margin: 0.15rem 0.2rem 0.45rem 0;
        }

        .notice {
            border-left: 4px solid var(--teal);
            background: __PANEL__;
            padding: 0.85rem 1rem;
            border-radius: 6px;
            color: var(--ink);
            margin: 0.75rem 0 1rem 0;
        }

        div[data-testid="stTextInput"] input,
        div[data-testid="stTextArea"] textarea,
        div[data-testid="stNumberInput"] input,
        div[data-baseweb="select"] > div {
            background: __INPUT_BG__;
            color: __INPUT_TEXT__;
            border-color: var(--line);
        }

        h1, h2, h3, h4, h5, h6, p, label, span {
            color: var(--ink);
        }
        </style>
        """
        .replace("__INK__", ink)
        .replace("__MUTED__", muted)
        .replace("__LINE__", line)
        .replace("__APP_BACKGROUND__", app_background)
        .replace("__HERO_BACKGROUND__", hero_background)
        .replace("__PANEL__", panel)
        .replace("__INPUT_BG__", input_bg)
        .replace("__INPUT_TEXT__", input_text)
    )
    st.markdown(css, unsafe_allow_html=True)


def hero(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-title">{title}</div>
            <div class="hero-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def client_open_urls(urls: list[str], key: str) -> None:
    payload = json.dumps(urls)
    components.html(
        f"""
        <script>
        const urls = {payload};
        const marker = "job_assistant_opened_{key}";
        if (!sessionStorage.getItem(marker)) {{
            sessionStorage.setItem(marker, "1");
            urls.forEach((url, index) => {{
                setTimeout(() => window.open(url, "_blank"), index * 350);
            }});
        }}
        </script>
        """,
        height=0,
    )


def client_refresh(seconds: int) -> None:
    components.html(
        f"""
        <script>
        setTimeout(() => window.parent.location.reload(), {seconds * 1000});
        </script>
        """,
        height=0,
    )


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_config(config: dict) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, sort_keys=False, allow_unicode=False)


def ensure_tracker() -> None:
    ensure_dirs()
    if not TRACKER_PATH.exists():
        with TRACKER_PATH.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=TRACKER_COLUMNS)
            writer.writeheader()
    if not CHALLENGE_PATH.exists():
        with CHALLENGE_PATH.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CHALLENGE_COLUMNS)
            writer.writeheader()
    ensure_database()


def db_connection() -> sqlite3.Connection:
    ensure_dirs()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_database() -> None:
    ensure_dirs()
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS applied_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                applied_at TEXT NOT NULL,
                company TEXT NOT NULL,
                title TEXT NOT NULL,
                location TEXT,
                salary TEXT,
                url TEXT UNIQUE,
                source TEXT,
                notes TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS apply_bot_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                company TEXT,
                title TEXT,
                location TEXT,
                url TEXT,
                status TEXT NOT NULL,
                reason TEXT
            )
            """
        )
        conn.commit()


def record_applied_job(row: dict, source: str = "tracker") -> None:
    ensure_database()
    url = row.get("url", "").strip()
    if not url:
        url = f"manual:{row.get('company', '')}:{row.get('title', '')}:{datetime.now().isoformat(timespec='seconds')}"
    with db_connection() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO applied_jobs
            (applied_at, company, title, location, salary, url, source, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                row.get("company", "").strip() or "Unknown",
                row.get("title", "").strip() or "Java Developer Fresher",
                row.get("location", "").strip(),
                row.get("salary", "").strip(),
                url,
                source,
                row.get("notes", "").strip(),
            ),
        )
        conn.commit()


def read_applied_jobs() -> list[dict]:
    ensure_database()
    with db_connection() as conn:
        rows = conn.execute(
            """
            SELECT applied_at, company, title, location, salary, url, source, notes
            FROM applied_jobs
            ORDER BY applied_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def read_bot_events(limit: int = 100) -> list[dict]:
    ensure_database()
    with db_connection() as conn:
        rows = conn.execute(
            """
            SELECT created_at, company, title, location, url, status, reason
            FROM apply_bot_events
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def bot_event_stats() -> dict[str, int]:
    events = read_bot_events(limit=500)
    return {
        "applied": len([row for row in events if row.get("status") == "applied"]),
        "skipped": len([row for row in events if row.get("status") == "skipped"]),
        "blocked": len([row for row in events if row.get("status") == "blocked"]),
        "errors": len([row for row in events if row.get("status") == "error"]),
    }


def applied_db_stats() -> dict[str, int]:
    rows = read_applied_jobs()
    today = datetime.now().date()
    week_start = today - timedelta(days=today.weekday())

    def applied_date(row: dict) -> datetime.date | None:
        try:
            return datetime.fromisoformat(row.get("applied_at", "")).date()
        except ValueError:
            return None

    return {
        "total": len(rows),
        "today": len([row for row in rows if applied_date(row) == today]),
        "this_week": len([row for row in rows if (applied_date(row) or today) >= week_start]),
    }


def read_tracker() -> list[dict]:
    ensure_tracker()
    with TRACKER_PATH.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_tracker(rows: list[dict]) -> None:
    ensure_tracker()
    with TRACKER_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TRACKER_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def read_challenges() -> list[dict]:
    ensure_tracker()
    with CHALLENGE_PATH.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_challenges(rows: list[dict]) -> None:
    ensure_tracker()
    with CHALLENGE_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CHALLENGE_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def add_challenge(platform: str, company: str, title: str, url: str, challenge_type: str, notes: str) -> None:
    rows = read_challenges()
    rows.append(
        {
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "status": "waiting",
            "platform": platform,
            "company": company,
            "title": title,
            "url": url,
            "challenge_type": challenge_type,
            "notes": notes,
        }
    )
    write_challenges(rows)


def add_job(title: str, company: str, location: str, salary: str, url: str, notes: str) -> int:
    job = Job(title, company, location, salary, url, notes)
    score = score_job(job)
    rows = read_tracker()
    rows.append(
        {
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "status": "new",
            "score": str(score),
            "title": title,
            "company": company,
            "location": location,
            "salary": salary,
            "url": url,
            "notes": notes,
        }
    )
    write_tracker(rows)
    return score


def rerank_jobs() -> list[dict]:
    rows = read_tracker()
    for row in rows:
        job = Job(
            row.get("title", ""),
            row.get("company", ""),
            row.get("location", ""),
            row.get("salary", ""),
            row.get("url", ""),
            row.get("notes", ""),
        )
        row["score"] = str(score_job(job))
    rows.sort(key=lambda row: int(row.get("score") or 0), reverse=True)
    write_tracker(rows)
    return rows


def create_draft(company: str, role: str) -> Path:
    class Args:
        pass

    args = Args()
    args.company = company
    args.role = role

    before = set(DRAFTS_DIR.glob("*.txt")) if DRAFTS_DIR.exists() else set()
    draft_application(args)
    after = set(DRAFTS_DIR.glob("*.txt"))
    new_files = sorted(after - before, key=lambda path: path.stat().st_mtime, reverse=True)
    if new_files:
        return new_files[0]
    return max(DRAFTS_DIR.glob("*.txt"), key=lambda path: path.stat().st_mtime)


def csv_download(rows: list[dict]) -> str:
    lines = []
    lines.append(",".join(TRACKER_COLUMNS))
    for row in rows:
        values = []
        for col in TRACKER_COLUMNS:
            value = str(row.get(col, "")).replace('"', '""')
            values.append(f'"{value}"')
        lines.append(",".join(values))
    return "\n".join(lines)


def applied_csv_download(rows: list[dict]) -> str:
    lines = [",".join(APPLIED_COLUMNS)]
    for row in rows:
        values = []
        for col in APPLIED_COLUMNS:
            value = str(row.get(col, "")).replace('"', '""')
            values.append(f'"{value}"')
        lines.append(",".join(values))
    return "\n".join(lines)


def applied_stats(rows: list[dict]) -> dict[str, int]:
    now = datetime.now()
    today = now.date()
    week_start = today - timedelta(days=today.weekday())
    applied_rows = [row for row in rows if row.get("status") == "applied"]

    def created_date(row: dict) -> datetime.date | None:
        try:
            return datetime.fromisoformat(row.get("created_at", "")).date()
        except ValueError:
            return None

    return {
        "total": len(applied_rows),
        "today": len([row for row in applied_rows if created_date(row) == today]),
        "this_week": len([row for row in applied_rows if (created_date(row) or today) >= week_start]),
        "pending": len([row for row in rows if row.get("status") in {"new", "pending", ""}]),
        "shortlisted": len([row for row in rows if row.get("status") == "shortlisted"]),
        "challenges": len(read_challenges()),
    }


ensure_dirs()
ensure_tracker()
config = load_config()
appearance = config.setdefault("appearance", {})
theme_options = ["Light", "Dark"]
current_theme = appearance.get("theme_mode", "Light")
if current_theme not in theme_options:
    current_theme = "Light"
inject_styles(current_theme)

st.sidebar.title("Job Assistant")
st.sidebar.caption("Java fresher applications")
selected_theme = st.sidebar.radio(
    "Theme",
    theme_options,
    index=theme_options.index(current_theme),
    horizontal=True,
)
if selected_theme != current_theme:
    appearance["theme_mode"] = selected_theme
    save_config(config)
    st.rerun()
st.sidebar.write(f"Candidate: **{config['candidate']['name']}**")
st.sidebar.write(f"Expected CTC: **{config['default_answers']['expected_ctc']}**")
st.sidebar.write("Locations: **Karnataka, Tamil Nadu, Andhra Pradesh**")
st.sidebar.markdown(
    """
    <span class="status-pill">Auto-search ready</span>
    <span class="status-pill">Tracker active</span>
    """,
    unsafe_allow_html=True,
)

tabs = st.tabs(["Dashboard", "Automation", "Platforms", "Search", "Tracker", "Applied Jobs", "Challenges", "Draft", "Profile", "Ideas", "Settings"])

with tabs[0]:
    hero(
        "Java Fresher Job Assistant",
        "Search, rank, track, and draft applications for Java developer roles across Karnataka, Tamil Nadu, and Andhra Pradesh.",
    )
    rows = read_tracker()
    stats = applied_stats(rows)
    db_stats = applied_db_stats()
    drafts = len(list(DRAFTS_DIR.glob("*.txt"))) if DRAFTS_DIR.exists() else 0

    st.header("Application Dashboard")
    st.subheader("Quick Start")
    q1, q2, q3 = st.columns([1, 1, 2])
    if q1.button("Start Applying Now", type="primary", key="dashboard-start"):
        if "auto_apply_running" not in st.session_state:
            st.session_state.auto_apply_running = False
        if "auto_apply_next_cycle" not in st.session_state:
            st.session_state.auto_apply_next_cycle = 0.0
        if "auto_apply_cycle_count" not in st.session_state:
            st.session_state.auto_apply_cycle_count = 0
        st.session_state.auto_apply_running = True
        st.session_state.auto_apply_next_cycle = 0.0
        st.session_state.auto_apply_cycle_count = 0
        client_open_urls([url for _, url in make_search_urls()], f"dashboard_{int(time())}")
        st.success("Started. Job searches are opening in new tabs.")
    if q2.button("Stop", key="dashboard-stop"):
        st.session_state.auto_apply_running = False
        st.session_state.auto_apply_next_cycle = 0.0
        st.success("Stopped.")
    q3.markdown("Use **Automation** tab for full controls. OTP/CAPTCHA jobs are skipped or tracked in Challenges.")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tracked jobs", len(rows))
    c2.metric("Applied", db_stats["total"])
    c3.metric("Applied today", db_stats["today"])
    c4.metric("Drafts", drafts)

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Applied this week", db_stats["this_week"])
    c6.metric("Pending", stats["pending"])
    c7.metric("Shortlisted", stats["shortlisted"])
    c8.metric("Challenges", stats["challenges"])

    st.subheader("Application Goal")
    weekly_goal = st.number_input("Weekly application goal", min_value=1, value=50, step=5)
    progress = min(db_stats["this_week"] / weekly_goal, 1.0)
    st.progress(progress, text=f"{db_stats['this_week']} of {weekly_goal} applications this week")

    st.subheader("Default Answers")
    st.table(
        {
            "Field": list(config["default_answers"].keys()),
            "Answer": list(config["default_answers"].values()),
        }
    )

    st.subheader("Best Saved Matches")
    ranked = sorted(rows, key=lambda row: int(row.get("score") or 0), reverse=True)
    st.dataframe(ranked[:10], use_container_width=True, hide_index=True)

with tabs[1]:
    hero("Automation", "Run repeated job-search cycles and continue with roles that match your saved rules.")
    automation = config.setdefault("automation", {})
    preferences = config["preferences"]

    st.subheader("Auto-Apply Policy")
    preferences["auto_apply"] = st.toggle(
        "Auto-apply to matching jobs",
        value=bool(preferences.get("auto_apply", True)),
    )
    automation["no_per_job_permission_required"] = st.toggle(
        "Do not ask permission for every matching job",
        value=bool(automation.get("no_per_job_permission_required", True)),
    )
    automation["allowed_to_submit_when_truthful_answers_known"] = st.toggle(
        "Submit when all truthful answers are known and the portal allows it",
        value=bool(automation.get("allowed_to_submit_when_truthful_answers_known", True)),
    )
    automation["skip_jobs_requiring_otp_or_captcha"] = st.toggle(
        "Skip jobs that require OTP or CAPTCHA",
        value=bool(automation.get("skip_jobs_requiring_otp_or_captcha", True)),
    )
    automation["allow_manual_captcha_entry"] = st.toggle(
        "Allow manual CAPTCHA handling",
        value=bool(automation.get("allow_manual_captcha_entry", True)),
    )
    automation["minimum_match_score"] = st.slider(
        "Minimum match score",
        min_value=0,
        max_value=100,
        value=int(automation.get("minimum_match_score", 70)),
    )
    automation["cycle_minutes"] = st.number_input(
        "Search cycle minutes",
        min_value=15,
        value=int(automation.get("cycle_minutes", 120)),
        step=15,
    )

    st.subheader("Required Stops")
    stops = automation.get(
        "stop_for",
        ["OTP", "CAPTCHA", "Payment", "Unknown truthful answer", "Portal automation block"],
    )
    st.write(", ".join(stops))

    st.markdown(
        """
        <div class="notice">
        The app can continue applying to jobs that do not ask for OTP/CAPTCHA. When a job asks for those, it should skip it or put it in the Challenges tab for manual handling.
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    if col1.button("Save Automation Policy"):
        save_config(config)
        st.success("Automation policy saved.")
    if col2.button("Run Auto Search Cycle"):
        cycle_key = str(int(time()))
        client_open_urls([url for _, url in make_search_urls()], cycle_key)
        st.success("Opened all matching job searches. Apply using saved browser sessions and profile details.")

    st.subheader("Start / Stop")
    st.write("Start keeps launching matching search cycles until you stop it.")
    if "auto_apply_running" not in st.session_state:
        st.session_state.auto_apply_running = False
    if "auto_apply_next_cycle" not in st.session_state:
        st.session_state.auto_apply_next_cycle = 0.0
    if "auto_apply_cycle_count" not in st.session_state:
        st.session_state.auto_apply_cycle_count = 0

    start_col, stop_col, status_col = st.columns([1, 1, 2])
    if start_col.button("Start Applying", type="primary"):
        st.session_state.auto_apply_running = True
        st.session_state.auto_apply_next_cycle = 0.0
        st.session_state.auto_apply_cycle_count = 0
        st.rerun()
    if stop_col.button("Stop"):
        st.session_state.auto_apply_running = False
        st.session_state.auto_apply_next_cycle = 0.0
        st.success("Automation stopped.")

    if st.session_state.auto_apply_running:
        now = time()
        cycle_minutes = int(automation.get("cycle_minutes", 120))
        if now >= float(st.session_state.auto_apply_next_cycle):
            st.session_state.auto_apply_cycle_count += 1
            cycle_key = f"{st.session_state.auto_apply_cycle_count}_{int(now)}"
            client_open_urls([url for _, url in make_search_urls()], cycle_key)
            st.session_state.auto_apply_next_cycle = now + (cycle_minutes * 60)
            st.success(f"Cycle {st.session_state.auto_apply_cycle_count} started. Matching searches opened.")
        seconds_left = max(0, int(float(st.session_state.auto_apply_next_cycle) - time()))
        status_col.metric("Status", "Running")
        status_col.write(f"Next cycle in about {max(1, seconds_left // 60)} minutes.")
        client_refresh(30)
    else:
        status_col.metric("Status", "Stopped")

    rows = rerank_jobs()
    eligible = [
        row
        for row in rows
        if int(row.get("score") or 0) >= int(automation.get("minimum_match_score", 70))
        and row.get("status") in {"new", "pending", ""}
    ]
    st.subheader("Eligible Saved Jobs")
    st.dataframe(eligible, use_container_width=True, hide_index=True)

with tabs[2]:
    hero("Job Platforms", "Open login and profile pages for the portals you use most.")
    st.write("Use these links to log in once. Let your browser or password manager save the credentials.")
    st.markdown(
        """
        <div class="notice">
        Add your portal email here for reference. Do not save passwords in this hosted app; use Chrome/Edge password manager for passwords.
        </div>
        """,
        unsafe_allow_html=True,
    )

    platform_accounts = config.setdefault("platform_accounts", {})

    for platform in config.get("platforms", []):
        name = platform["name"]
        account = platform_accounts.setdefault(name, {})
        st.subheader(name)
        acct_col, pass_col = st.columns(2)
        account["email"] = acct_col.text_input(f"{name} email / username", value=account.get("email", ""), key=f"email-{name}")
        pass_col.text_input(f"{name} password", type="password", key=f"password-{name}", help="Not saved. Let your browser/password manager remember it on the portal login page.")
        c1, c2, c3 = st.columns([1, 1, 3])
        if c1.button("Login", key=f"login-{platform['name']}"):
            client_open_urls([platform["login_url"]], f"login_{name}_{int(time())}")
            st.toast(f"Opened {platform['name']} login")
        if c2.button("Profile", key=f"profile-{platform['name']}"):
            client_open_urls([platform["profile_url"]], f"profile_{name}_{int(time())}")
            st.toast(f"Opened {platform['name']} profile")
        c3.markdown(f"[Login page]({platform['login_url']})  |  [Profile page]({platform['profile_url']})")

    if st.button("Save Portal Emails"):
        save_config(config)
        st.success("Portal emails saved. Passwords were not saved.")

    st.markdown(
        """
        <div class="notice">
        For safety, do not type job-portal passwords into this app. Save them in your browser or password manager.
        </div>
        """,
        unsafe_allow_html=True,
    )

with tabs[3]:
    hero("Targeted Searches", "Open Java fresher searches across the configured states and portals.")
    st.write("Open these searches after logging into each portal in your browser.")
    urls = make_search_urls()
    for label, url in urls:
        left, right = st.columns([3, 1])
        left.markdown(f"**{label}**  \n[{url}]({url})")
        if right.button("Open", key=f"open-{label}"):
            client_open_urls([url], f"search_{label}_{int(time())}")
            st.toast(f"Opened {label}")

    if st.button("Open All Searches"):
        client_open_urls([url for _, url in urls], f"all_searches_{int(time())}")
        st.success("Opened all targeted searches in your default browser.")

with tabs[4]:
    hero("Application Tracker", "Save jobs, rank them by match score, and track where each application stands.")
    tracker_stats = applied_stats(read_tracker())
    st.subheader("Applied Summary")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Total applied", tracker_stats["total"])
    s2.metric("Applied today", tracker_stats["today"])
    s3.metric("Applied this week", tracker_stats["this_week"])
    s4.metric("Pending", tracker_stats["pending"])

    with st.form("add-job-form"):
        c1, c2 = st.columns(2)
        title = c1.text_input("Job title", value="Java Developer Fresher")
        company = c2.text_input("Company")
        location = c1.text_input("Location", value="Bengaluru, Karnataka")
        salary = c2.text_input("Salary", value="3-4 LPA")
        url = st.text_input("Job URL")
        notes = st.text_area("Notes", height=80)
        submitted = st.form_submit_button("Add Job")
        if submitted:
            if not title or not company or not url:
                st.error("Job title, company, and URL are required.")
            else:
                score = add_job(title, company, location, salary, url, notes)
                st.success(f"Added job with match score {score}.")

    col_a, col_b = st.columns([1, 1])
    if col_a.button("Re-rank Jobs"):
        rows = rerank_jobs()
        st.success("Jobs re-ranked.")
    rows = read_tracker()
    edited_rows = st.data_editor(
        rows,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        key="tracker-editor",
    )
    if col_b.button("Save Tracker Changes"):
        write_tracker(edited_rows)
        st.success("Tracker saved.")

    st.subheader("Quick Status Update")
    if rows:
        options = [
            f"{index + 1}. {row.get('company', 'Unknown')} - {row.get('title', 'Role')}"
            for index, row in enumerate(rows)
        ]
        selected = st.selectbox("Choose job", options)
        selected_index = options.index(selected)
        status_cols = st.columns(4)
        for status, column in zip(["applied", "pending", "shortlisted", "rejected"], status_cols):
            if column.button(status.title(), key=f"status-{status}"):
                rows[selected_index]["status"] = status
                if status == "applied":
                    record_applied_job(rows[selected_index], source="quick_status")
                write_tracker(rows)
                st.success(f"Marked as {status}.")
                st.rerun()
    else:
        st.info("Add jobs to the tracker to use quick status updates.")

    st.download_button(
        "Download Tracker CSV",
        data=csv_download(read_tracker()),
        file_name="applications.csv",
        mime="text/csv",
    )

with tabs[5]:
    hero("Applied Jobs", "See every job marked as applied and store application details in the local database.")
    applied_rows = read_applied_jobs()
    db_stats = applied_db_stats()
    a1, a2, a3 = st.columns(3)
    a1.metric("Total applied", db_stats["total"])
    a2.metric("Applied today", db_stats["today"])
    a3.metric("Applied this week", db_stats["this_week"])

    st.subheader("Record Applied Job")
    with st.form("manual-applied-form"):
        c1, c2 = st.columns(2)
        company = c1.text_input("Company", key="applied-company")
        title = c2.text_input("Job title", value="Java Developer Fresher", key="applied-title")
        location = c1.text_input("Location", value="Bengaluru, Karnataka", key="applied-location")
        salary = c2.text_input("Salary", value="3-4 LPA", key="applied-salary")
        url = st.text_input("Application URL", key="applied-url")
        notes = st.text_area("Notes", key="applied-notes")
        if st.form_submit_button("Save Applied Job"):
            record_applied_job(
                {
                    "company": company,
                    "title": title,
                    "location": location,
                    "salary": salary,
                    "url": url,
                    "notes": notes,
                },
                source="manual",
            )
            st.success("Applied job saved to database.")
            st.rerun()

    st.subheader("Applied Jobs Database")
    st.dataframe(applied_rows, use_container_width=True, hide_index=True)
    st.download_button(
        "Download Applied Jobs CSV",
        data=applied_csv_download(applied_rows),
        file_name="applied_jobs.csv",
        mime="text/csv",
    )

    st.subheader("Playwright Bot Activity")
    bot_events = read_bot_events()
    bot_stats = bot_event_stats()
    b1, b2, b3, b4 = st.columns(4)
    b1.metric("Bot applied", bot_stats["applied"])
    b2.metric("Skipped", bot_stats["skipped"])
    b3.metric("Blocked", bot_stats["blocked"])
    b4.metric("Errors", bot_stats["errors"])
    if bot_events:
        st.dataframe(bot_events, use_container_width=True, hide_index=True)
        st.download_button(
            "Download Bot Activity CSV",
            data=csv_download(bot_events),
            file_name="apply_bot_activity.csv",
            mime="text/csv",
        )
    else:
        st.info("No Playwright bot activity recorded yet. Run the local apply bot to populate this table.")

with tabs[6]:
    hero("Challenges", "Track OTP, CAPTCHA, or manual-answer cases while the assistant continues with easier applications.")
    st.write("Use this when a portal asks for OTP, CAPTCHA, or another manual step.")

    with st.form("challenge-form"):
        c1, c2 = st.columns(2)
        platform = c1.selectbox("Platform", ["Naukri", "LinkedIn", "Indeed", "Foundit", "Company Website"])
        challenge_type = c2.selectbox("Challenge type", ["CAPTCHA", "OTP", "Unknown truthful answer", "Portal block"])
        company = c1.text_input("Company", key="challenge-company")
        title = c2.text_input("Job title", value="Java Developer Fresher", key="challenge-title")
        url = st.text_input("Application URL", key="challenge-url")
        notes = st.text_area("Notes", key="challenge-notes")
        if st.form_submit_button("Add Challenge"):
            add_challenge(platform, company, title, url, challenge_type, notes)
            st.success("Challenge added. The assistant should continue with other jobs.")

    challenge_rows = read_challenges()
    edited_challenges = st.data_editor(
        challenge_rows,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        key="challenge-editor",
    )
    if st.button("Save Challenges"):
        write_challenges(edited_challenges)
        st.success("Challenges saved.")

with tabs[7]:
    hero("Application Draft", "Generate a short tailored cover letter from your saved resume profile.")
    role = st.text_input("Role", value="Java Developer Fresher")
    company = st.text_input("Company name", key="draft-company")
    if st.button("Generate Draft"):
        if not company:
            st.error("Company name is required.")
        else:
            path = create_draft(company, role)
            st.success(f"Draft created: {path}")
            st.text_area("Draft", value=path.read_text(encoding="utf-8"), height=360)

    st.subheader("Previous Drafts")
    draft_files = sorted(DRAFTS_DIR.glob("*.txt"), key=lambda path: path.stat().st_mtime, reverse=True)
    for path in draft_files[:10]:
        with st.expander(path.name):
            st.text(path.read_text(encoding="utf-8"))

with tabs[8]:
    hero("Resume Profile", "Review or refresh the extracted text from your resume.")
    uploaded_resume = st.file_uploader("Upload resume PDF", type=["pdf"])
    if uploaded_resume is not None and st.button("Extract Uploaded Resume"):
        temp_resume = DRAFTS_DIR / "uploaded_resume.pdf"
        temp_resume.write_bytes(uploaded_resume.getvalue())
        text = extract_pdf_text(str(temp_resume))
        PROFILE_PATH.write_text(text, encoding="utf-8")
        st.success("Uploaded resume extracted.")

    if st.button("Extract Resume Again"):
        try:
            build_profile()
            st.success("Resume profile refreshed.")
        except FileNotFoundError as exc:
            st.error(str(exc))
    if PROFILE_PATH.exists():
        st.text_area("Extracted resume text", PROFILE_PATH.read_text(encoding="utf-8"), height=480)
    else:
        st.warning("Profile not extracted yet. Click Extract Resume Again.")

with tabs[9]:
    hero("Feature Ideas", "Useful upgrades that would make this assistant stronger for real job hunting.")

    ideas = [
        {
            "Feature": "Resume fit score",
            "Why it helps": "Compare each job description with your resume and show what skills are missing.",
            "Priority": "High",
        },
        {
            "Feature": "Company blacklist / whitelist",
            "Why it helps": "Avoid training institutes, unpaid roles, bond-heavy jobs, or companies you do not want.",
            "Priority": "High",
        },
        {
            "Feature": "Follow-up reminders",
            "Why it helps": "Remind you 5-7 days after applying so you can send polite follow-up messages.",
            "Priority": "High",
        },
        {
            "Feature": "Custom resume versions",
            "Why it helps": "Keep Java, Spring Boot, frontend, and Python resume variants ready for different roles.",
            "Priority": "Medium",
        },
        {
            "Feature": "Interview prep from job description",
            "Why it helps": "Generate likely Java/OOP/Spring/MySQL questions for each saved job.",
            "Priority": "Medium",
        },
        {
            "Feature": "Application analytics",
            "Why it helps": "Show applied count, response rate, portal performance, city-wise success, and weekly progress.",
            "Priority": "Medium",
        },
        {
            "Feature": "Email template generator",
            "Why it helps": "Create recruiter messages for LinkedIn, email, and referral requests.",
            "Priority": "Medium",
        },
    ]
    st.dataframe(ideas, use_container_width=True, hide_index=True)
    st.markdown(
        """
        <div class="notice">
        Best next build: add resume fit scoring plus a company blacklist. Those two reduce wasted applications and make the automation much smarter.
        </div>
        """,
        unsafe_allow_html=True,
    )

with tabs[10]:
    hero("Settings", "Edit profile details, default answers, target roles, and location preferences.")
    st.subheader("Candidate")
    candidate = config["candidate"]
    candidate["name"] = st.text_input("Name", value=candidate.get("name", ""))
    candidate["phone"] = st.text_input("Phone", value=candidate.get("phone", ""))
    candidate["email"] = st.text_input("Email", value=candidate.get("email", ""))
    candidate["linkedin"] = st.text_input("LinkedIn", value=candidate.get("linkedin", ""))
    candidate["github"] = st.text_input("GitHub", value=candidate.get("github", ""))
    candidate["resume_path"] = st.text_input("Resume path", value=candidate.get("resume_path", ""))

    st.subheader("Default Answers")
    answers = config["default_answers"]
    answers["notice_period"] = st.text_input("Notice period", value=answers.get("notice_period", "Immediate"))
    answers["willing_to_relocate"] = st.selectbox(
        "Willing to relocate",
        options=["Yes", "No"],
        index=0 if answers.get("willing_to_relocate", "Yes") == "Yes" else 1,
    )
    answers["work_mode"] = st.text_input("Work mode", value=answers.get("work_mode", ""))
    answers["current_ctc"] = st.text_input("Current CTC", value=answers.get("current_ctc", ""))
    answers["expected_ctc"] = st.text_input("Expected CTC", value=answers.get("expected_ctc", ""))
    answers["work_authorization"] = st.text_input("Work authorization", value=answers.get("work_authorization", ""))

    st.subheader("Preferences")
    preferences = config["preferences"]
    preferences["roles"] = [
        item.strip()
        for item in st.text_area("Roles", value="\n".join(preferences.get("roles", []))).splitlines()
        if item.strip()
    ]
    preferences["locations"] = [
        item.strip()
        for item in st.text_area("States", value="\n".join(preferences.get("locations", []))).splitlines()
        if item.strip()
    ]
    preferences["cities"] = [
        item.strip()
        for item in st.text_area("Cities", value="\n".join(preferences.get("cities", []))).splitlines()
        if item.strip()
    ]
    preferences["expected_ctc_lpa_min"] = st.number_input(
        "Minimum expected CTC LPA",
        min_value=0,
        value=int(preferences.get("expected_ctc_lpa_min", 3)),
    )
    preferences["expected_ctc_lpa_max"] = st.number_input(
        "Maximum expected CTC LPA",
        min_value=0,
        value=int(preferences.get("expected_ctc_lpa_max", 4)),
    )

    if st.button("Save Settings"):
        save_config(config)
        st.success("Settings saved.")
