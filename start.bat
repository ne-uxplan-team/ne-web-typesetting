@echo off
chcp 65001 >nul
rem ============================================================
rem  교재 웹조판 켜기 (12/7) — 더블클릭하면 서버 · 교정툴을 켜고 브라우저를 엶
rem  사람마다 이 파일을 하나씩: 아래 NE_USER 에 그 PC 주인 이름 (data/users.json 사용자들 이름과 똑같이)
rem ============================================================

rem 이 PC 사용자 — 비우면 화면 오른쪽 위 이름 칩에서 고름
set "NE_USER="

rem 작업 데이터 폴더 — 비우면 이 폴더 안 _work. 공유 폴더를 쓸 때 예: \\서버\공유\웹조판\_work
set "NE_WORK_DIR="

rem 사내망으로 열기 (12/9) — 비우면 이 PC 에서만. 0.0.0.0 이면 다른 PC 의 Claude Code (ne-typeset) · 브라우저가 붙음
rem   (서버 PC 한 대만. 로그인이 없어 사내망 누구나 쓸 수 있으니 시험 · 베타 동안만)
set "NE_HOST="

set "PORT=8810"
set "PYTHONUTF8=1"
cd /d "%~dp0"

rem 서버가 뜰 틈을 두고 브라우저 열기
start "" /b cmd /c "timeout /t 3 >nul & start http://127.0.0.1:%PORT%/"
python server\render.py
pause
