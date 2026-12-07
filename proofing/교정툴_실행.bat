@echo off
chcp 65001 >nul
setlocal
set "HERE=%~dp0"
set "DATA=%~1"
where python >nul 2>nul
if errorlevel 1 (
  echo [!] Python is not installed. Install it from https://www.python.org/downloads/
  echo     During setup, check "Add python.exe to PATH". Then run this file again.
  pause
  exit /b 1
)
python -c "import anthropic" >nul 2>nul
if errorlevel 1 (
  echo Installing the anthropic package - first run only...
  python -m pip install -U anthropic
)
set PYTHONIOENCODING=utf-8
rem 2026-12-07: 인자가 없으면 웹조판 조판 원고 (_work/BB_DB) 를 바로 읽고 씀. 따로 JSON 을 열 때만 인자로 파일 · 폴더
if "%DATA%"=="" (
  python "%HERE%tool\app\server.py" --typeset "%HERE%.." --open
) else (
  python "%HERE%tool\app\server.py" --data "%DATA%" --open
)
pause
