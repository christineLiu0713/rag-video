@echo off
cd /d "%~dp0..\.."
set PYTHONIOENCODING=utf-8
chcp 65001 >nul
echo Videos:
dir /b /ad results
set /p VIDEO=Video name: 
venv\Scripts\python.exe 5_review\code\review.py %VIDEO% --ask
echo.
pause
