@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
echo Running, please wait.
venv\Scripts\python.exe 3_quiz\code\course.py linear_algebra --link-only > results\link_log.txt 2>&1
echo ALL DONE >> results\link_log.txt
type results\link_log.txt
pause
