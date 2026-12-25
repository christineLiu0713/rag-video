@echo off
rem Build knowledge structure and quizzes with Gemini (about 15 calls, a few minutes).
cd /d "%~dp0..\.."
set PYTHONIOENCODING=utf-8
echo Running... a few minutes. Do not close this window.
venv\Scripts\python.exe 3_quiz\code\knowledge.py --force mit_1806_l01 ntu_cs_12 > results\logs\quiz.log 2>&1
venv\Scripts\python.exe 3_quiz\code\quiz.py mit_1806_l01 ntu_cs_12 --count 10 >> results\logs\quiz.log 2>&1
chcp 65001 >nul
type results\logs\quiz.log
echo.
echo DONE. See results\VIDEO\knowledge.md and quiz.md
pause
