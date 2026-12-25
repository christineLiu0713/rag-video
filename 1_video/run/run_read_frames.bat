@echo off
rem Gemini reads blackboard / diagram frames that OCR cannot read, then the video's search data is rebuilt.
cd /d "%~dp0..\.."
set PYTHONIOENCODING=utf-8
chcp 65001 >nul
echo Videos:
dir /b /ad results
set /p VIDEO=Video name: 
if not exist "results\%VIDEO%\ocr.json" (
  echo Video not found: %VIDEO%
  pause
  exit /b
)
set PY=venv\Scripts\python.exe
echo Running... a few minutes. Do not close this window.
%PY% 1_video\code\pick_frames.py %VIDEO% || goto fail
%PY% 1_video\code\read_frames.py %VIDEO% || goto fail
set RAG_OUT=results\%VIDEO%
%PY% 1_video\code\build_chunks.py %VIDEO% || goto fail
%PY% 1_video\code\build_db.py || goto fail
set RAG_OUT=
%PY% 1_video\code\build_library.py || goto fail
echo DONE.
pause
exit /b
:fail
echo FAILED. See the message above.
pause
