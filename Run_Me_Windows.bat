@echo off
title TDS Attendance Checker
python "%~dp0verify_tds_attendance.py" || py "%~dp0verify_tds_attendance.py" || python3 "%~dp0verify_tds_attendance.py"
echo.
pause
