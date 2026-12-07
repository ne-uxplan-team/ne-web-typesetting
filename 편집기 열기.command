#!/bin/bash
# 더블클릭 → 터미널이 열리고 이 폴더 편집기 서버(포트 8802 고정)를 켠 뒤 기본 브라우저에 첫 화면(교재)을 연다. (내신백신 v2 '편집기 열기.command' 와 같은 짜임)
# 서버가 이미 켜져 있으면 새로 켜지 않고 페이지만 연다. 내신백신 서버(8801) · 크롬 설정은 건드리지 않는다.
# 끄는 법: 이 터미널 창을 닫거나 Ctrl+C. (다른 데서 켠 서버면 터미널에서: lsof -ti tcp:8802 -sTCP:LISTEN | xargs kill)
cd "$(dirname "$0")" || exit 1
BASE="http://127.0.0.1:8802/%ED%8E%B8%EC%A7%91%EA%B8%B0"            # /편집기
URL="$BASE/%EA%B5%90%EC%9E%AC.html?v=$(date +%s)"                   # /편집기/교재.html (첫 화면 — 권 편집기는 교재에서 들어감)
PY="$(command -v python3)"
if [ -z "$PY" ]; then echo "python3 을 찾지 못했습니다. (터미널에서 xcode-select --install)"; read -n1 -p "아무 키나 누르면 닫힙니다"; exit 1; fi
show(){
  echo ""
  echo "  · 교재 (첫 화면): http://127.0.0.1:8802/편집기/교재.html"
  echo "  · 검수:           http://127.0.0.1:8802/편집기/검수.html"
  echo "  · 시스템 설정:    http://127.0.0.1:8802/편집기/시스템시트.html"
  echo ""
}
if lsof -ti tcp:8802 -sTCP:LISTEN >/dev/null 2>&1; then
  echo ""; echo "  수능 파이널 — 편집기가 이미 켜져 있어 페이지만 엽니다."; show
  open "$URL"; sleep 2; exit 0
fi
echo ""
echo "  수능 파이널 — 편집기가 켜졌습니다. (끝내려면 이 창을 닫거나 Ctrl+C)"
show
( sleep 1.5; open "$URL" ) &
exec "$PY" 편집기/serve.py
