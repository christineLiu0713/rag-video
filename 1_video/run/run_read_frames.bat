@echo off
cd /d "%~dp0..\.."
echo Step 1: pick frames again (duplicates removed)...
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe 1_video\code\pick_frames.py mit_1806_l01 ntu_cs_12 > results\logs\pick_frames.log 2>&1
type results\logs\pick_frames.log
echo.
echo Step 2: Gemini reads the picked frames (about 2-5 minutes). Do not close this window...
venv\Scripts\python.exe 1_video\code\read_frames.py mit_1806_l01 ntu_cs_12 > results\logs\read_frames.log 2>&1
type results\logs\read_frames.log
echo.
echo DONE. You can close this window.
pause
