@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
echo Running, please wait.
venv\Scripts\python.exe 3_quiz\code\check_points.py mit_1806_l01 ntu_cs_12 --review > results\check_log.txt 2>&1
echo ALL DONE >> results\check_log.txt
type results\check_log.txt
