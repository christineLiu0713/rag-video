@echo off
rem RAG final run: Gemini frame reading + rebuild all databases + retrieval and answer evaluation.
rem About 40-70 minutes. If it stops (e.g. Gemini free limit), run it again: it continues.
cd /d "%~dp0..\.."
set PYTHONIOENCODING=utf-8
if not exist gemini_key.txt if "%GEMINI_API_KEY%"=="" (
  echo Put your Gemini key in a file named gemini_key.txt in the project folder first.
  pause
  exit /b
)
echo Running... about 40-70 minutes. Do not close this window.
venv\Scripts\python.exe 4_evaluation\code\rag_final.py
echo.
echo DONE. Report: results\rag_final.md - you can close this window.
pause
