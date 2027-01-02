@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
echo Running, please wait.
venv\Scripts\python.exe 3_quiz\code\quiz.py --scope mit_1806_l01 ntu_cs_12/t_05 ntu_cs_12/t_08 ntu_cs_12/t_14 --count 12 > results\quiz_log.txt 2>&1
echo ALL DONE >> results\quiz_log.txt
type results\quiz_log.txt
pause
