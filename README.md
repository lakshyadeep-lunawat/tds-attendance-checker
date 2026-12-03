# TDS Attendance Checker (1 Oct - 1 Dec 2026)

A zero-dependency, **100% offline** Python script to check whether you attended at least **15 of the 20 TDS Workshop and Course Ideation sessions** (1 Oct - 1 Dec 2026) for **at least 5 minutes** each.

## What It Checks
- Reads your local browser history (**Chrome, Edge, Brave, Vivaldi, Opera**) on Windows, WSL, macOS, or Linux.
- Matches only the 20 official TDS Google Meet sessions (`dfp-gvgc-uid`, `tms-sfnm-yyn`, `czw-qpbw-rpe`, `iwg-qwed-dop`, `zmd-uwvg-sxd`) within their scheduled IST session windows.
- Merges overlapping tabs/reconnects across profiles and prints a **QUALIFIED** or **NOT QUALIFIED** verdict.
- **Privacy:** Runs completely offline. No data is stored or uploaded anywhere—inspect `verify_tds_attendance.py` directly in this repo.

## How to Use

### Option 1: One-Line Command (Mac / Linux / WSL / Git Bash)

    curl -fsSL https://raw.githubusercontent.com/lakshyadeep-lunawat/tds-attendance-checker/main/verify_tds_attendance.py | python3

### Option 2: Windows (Double-Click)
1. Click the green **Code** button above -> **Download ZIP**.
2. Right-click the downloaded zip -> **Extract All...**
3. Double-click **`Run_Me_Windows.bat`**.

### Option 3: Run Manually

    python3 verify_tds_attendance.py

*(Use `python3 verify_tds_attendance.py -q` to print only the session count.)*

## Note
Browser history only tracks desktop/laptop sessions. If you joined any sessions on the **Google Meet mobile app**, add those manually to your count.
