@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
for %%n in (02 03) do (
  if not exist "videos\mit_1806_l%%n.mp4" if exist "%USERPROFILE%\Downloads\%%n.mp4" copy "%USERPROFILE%\Downloads\%%n.mp4" "videos\mit_1806_l%%n.mp4" >nul
)
echo Running, this takes a while. You can keep using the computer.
venv\Scripts\python.exe 3_quiz\code\course.py linear_algebra --lang en mit_1806_l01 mit_1806_l02=videos/mit_1806_l02.mp4 mit_1806_l03=videos/mit_1806_l03.mp4 --count 15 > results\course_log.txt 2>&1
echo ALL DONE >> results\course_log.txt
type results\course_log.txt
pause
