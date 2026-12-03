#!/usr/bin/env python3
"""
Zero-dependency TDS Workshop & Course Ideation Attendance Verifier.
Reads local Chrome/Edge/Brave/Vivaldi/Opera history offline. Sends nothing over the network.
"""
import argparse
import os
import platform
import re
import shutil
import sqlite3
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
CODE_RE = re.compile(r"meet\.google\.com/([a-z]{3}-[a-z]{4}-[a-z]{3})", re.I)

# Exact 20 verified TDS Workshop, Boot Camp & Course Ideation sessions (1 Oct - 1 Dec 2026)
SESSIONS = [
    ("2026-10-05", "17:30", "TDS - Course Ideation", "dfp-gvgc-uid"),
    ("2026-10-08", "20:00", "TDS - Boot camp 1",     "iwg-qwed-dop"),
    ("2026-10-09", "20:00", "TDS - Boot Camp 2",     "zmd-uwvg-sxd"),
    ("2026-10-10", "20:00", "TDS - Boot camp 3",     "tms-sfnm-yyn"),
    ("2026-10-12", "17:30", "TDS - Course Ideation", "dfp-gvgc-uid"),
    ("2026-10-17", "20:00", "TDS - Workshop",        "tms-sfnm-yyn"),
    ("2026-10-19", "17:30", "TDS - Course Ideation", "dfp-gvgc-uid"),
    ("2026-10-24", "20:00", "TDS - Workshop",        "tms-sfnm-yyn"),
    ("2026-11-01", "18:00", "TDS - Workshop",        "czw-qpbw-rpe"),
    ("2026-11-02", "17:30", "TDS - Course Ideation", "dfp-gvgc-uid"),
    ("2026-11-07", "20:00", "TDS - Workshop",        "tms-sfnm-yyn"),
    ("2026-11-09", "17:30", "TDS - Course Ideation", "dfp-gvgc-uid"),
    ("2026-11-14", "20:00", "TDS - Workshop",        "tms-sfnm-yyn"),
    ("2026-11-16", "17:30", "TDS - Course Ideation", "dfp-gvgc-uid"),
    ("2026-11-21", "20:00", "TDS - Workshop",        "tms-sfnm-yyn"),
    ("2026-11-22", "18:00", "TDS - Workshop",        "czw-qpbw-rpe"),
    ("2026-11-23", "17:30", "TDS - Course Ideation", "dfp-gvgc-uid"),
    ("2026-11-28", "20:00", "TDS - Workshop",        "tms-sfnm-yyn"),
    ("2026-11-29", "18:00", "TDS - Workshop",        "czw-qpbw-rpe"),
    ("2026-11-30", "17:30", "TDS - Course Ideation", "dfp-gvgc-uid"),
]

EARLY_BUFFER_MIN = 30
SESSION_WINDOW_HOURS = 3.5


def find_history_dbs():
    dbs = []
    sys_name = platform.system()

    if Path("/mnt/c/Users").exists():
        roots = [Path("/mnt/c/Users")]
        globs = [
            "*/AppData/Local/Google/Chrome/User Data/*/History",
            "*/AppData/Local/Microsoft/Edge/User Data/*/History",
            "*/AppData/Local/BraveSoftware/Brave-Browser/User Data/*/History",
            "*/AppData/Local/Vivaldi/User Data/*/History",
            "*/AppData/Roaming/Opera Software/Opera Stable/History",
        ]
    elif sys_name == "Windows":
        local_app = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
        roaming_app = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
        roots = [local_app, roaming_app]
        globs = [
            "Google/Chrome/User Data/*/History",
            "Microsoft/Edge/User Data/*/History",
            "BraveSoftware/Brave-Browser/User Data/*/History",
            "Vivaldi/User Data/*/History",
            "Opera Software/Opera Stable/History",
        ]
    elif sys_name == "Darwin":
        roots = [Path.home() / "Library/Application Support"]
        globs = [
            "Google/Chrome/*/History",
            "Microsoft Edge/*/History",
            "BraveSoftware/Brave-Browser/*/History",
            "Vivaldi/*/History",
            "Arc/User Data/*/History",
        ]
    else:
        roots = [Path.home() / ".config"]
        globs = [
            "google-chrome/*/History",
            "chromium/*/History",
            "microsoft-edge/*/History",
            "BraveSoftware/Brave-Browser/*/History",
            "vivaldi/*/History",
        ]

    for root in roots:
        if root.exists():
            for pat in globs:
                dbs.extend(root.glob(pat))
    return sorted(set(dbs))


def chrome_us_to_ist(us):
    return datetime.fromtimestamp((us / 1_000_000) - 11644473600, tz=timezone.utc).astimezone(IST)


def merge_intervals(intervals):
    if not intervals:
        return 0.0
    intervals.sort()
    merged = [intervals[0]]
    for start, end in intervals[1:]:
        prev_s, prev_e = merged[-1]
        if start <= prev_e:
            merged[-1] = (prev_s, max(prev_e, end))
        else:
            merged.append((start, end))
    return sum((e - s).total_seconds() for s, e in merged) / 60.0


def read_db_rows(db_path, tmpdir, idx):
    prof_dir = Path(tmpdir) / f"p{idx}"
    prof_dir.mkdir(exist_ok=True)
    tmp_db = prof_dir / "History.db"
    for suffix in ("", "-wal", "-shm"):
        src = Path(str(db_path) + suffix)
        dst = Path(str(tmp_db) + suffix)
        if src.exists():
            try:
                shutil.copy2(src, dst)
            except OSError:
                if suffix == "":
                    return []

    conn = None
    try:
        conn = sqlite3.connect(str(tmp_db))
        return conn.execute(
            """
            SELECT u.url, v.visit_time, v.visit_duration
            FROM visits v
            JOIN urls u ON v.url = u.id
            WHERE u.url LIKE '%meet.google.com%'
            """
        ).fetchall()
    except sqlite3.Error:
        return []
    finally:
        if conn:
            conn.close()


def main():
    parser = argparse.ArgumentParser(description="Verify TDS Workshop & Course Ideation attendance.")
    parser.add_argument("-q", "--quiet", action="store_true", help="Print only the integer count.")
    parser.add_argument("--min-minutes", type=float, default=5.0, help="Minimum minutes per session (default: 5).")
    args = parser.parse_args()

    dbs = find_history_dbs()
    if not dbs:
        print("No Chrome/Edge/Brave/Vivaldi/Opera History database found on this machine.")
        sys.exit(1)

    valid_codes = {code for _, _, _, code in SESSIONS}
    visits_by_code = defaultdict(list)

    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, db_path in enumerate(dbs):
            for url, vtime, vdur in read_db_rows(db_path, tmpdir, idx):
                m = CODE_RE.search(url)
                if not m:
                    continue
                code = m.group(1).lower()
                if code not in valid_codes:
                    continue
                start_dt = chrome_us_to_ist(vtime)
                dur_sec = max((vdur or 0) / 1_000_000, 0.0)
                end_dt = start_dt + timedelta(seconds=dur_sec)
                visits_by_code[code].append((start_dt, end_dt))

    attended_count = 0
    report_rows = []

    for d_str, hhmm, title, code in SESSIONS:
        sched_start = datetime.strptime(f"{d_str} {hhmm}", "%Y-%m-%d %H:%M").replace(tzinfo=IST)
        win_start = sched_start - timedelta(minutes=EARLY_BUFFER_MIN)
        win_end = sched_start + timedelta(hours=SESSION_WINDOW_HOURS)

        overlaps = []
        for v_start, v_end in visits_by_code.get(code, []):
            ov_s = max(v_start, win_start)
            ov_e = min(v_end, win_end)
            if ov_e > ov_s:
                overlaps.append((ov_s, ov_e))

        mins = merge_intervals(overlaps)
        passed = mins >= args.min_minutes
        if passed:
            attended_count += 1
        report_rows.append((d_str, hhmm, title, code, mins, passed))

    if args.quiet:
        print(attended_count)
        return

    verdict = "QUALIFIED (>= 15 sessions)" if attended_count >= 15 else "NOT QUALIFIED (< 15 sessions)"
    print("=" * 82)
    print(f"TDS Attendance Result: {attended_count} / {len(SESSIONS)} sessions (>= {args.min_minutes:g} min)")
    print(f"VERDICT: {verdict}")
    print("=" * 82)
    print(f"{'Date':10s} | {'Time':5s} | {'Session':22s} | {'Meet Code':12s} | {'Minutes':7s} | Status")
    print("-" * 82)
    for d_str, hhmm, title, code, mins, passed in report_rows:
        status = "PASS" if passed else "MISS"
        print(f"{d_str:10s} | {hhmm:5s} | {title:22s} | {code:12s} | {mins:7.1f} | {status}")


if __name__ == "__main__":
    main()
