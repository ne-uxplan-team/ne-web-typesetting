@echo off
chcp 65001 >nul
setlocal
set "HERE=%~dp0"
set PYTHONIOENCODING=utf-8
if "%~1"=="" (
  python "%HERE%tool\scripts\merge_split.py" "%HERE%data"
) else (
  python "%HERE%tool\scripts\merge_split.py" %*
)
echo.
echo 합친 파일(예: FINAL-01.json)이 두 파일 옆에 생겼습니다. data 폴더에는 합친 파일만 두고, 나눠진 두 파일은 data 밖으로 옮긴 뒤 교정툴_실행.bat 을 켜세요. 25번 도표 PNG는 data\assets 폴더에 넣으세요.
pause
