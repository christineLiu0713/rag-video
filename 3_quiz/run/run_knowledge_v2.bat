@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
set LOG=results\knowledge_v2_log.txt
echo Running, please wait. Log: %LOG%
venv\Scripts\python.exe 3_quiz\code\knowledge_v2.py ntu_cs_12 --force > %LOG% 2>&1
venv\Scripts\python.exe 3_quiz\code\knowledge_v2.py mit_1806_l01 --compare 3 --new-only >> %LOG% 2>&1
echo ALL DONE >> %LOG%
type %LOG%
pause
