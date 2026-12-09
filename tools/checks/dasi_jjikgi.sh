#!/bin/zsh
# 다시 찍기 + 줄 대조 한 번에: 도구/dasi_jjikgi.sh [이름표]
cd "$(dirname "$0")/.."
python3 만들기/template_build.py 2>&1 | grep -v 'extra bytes' | tail -1
python3 편집기/serve.py --pdf 문제지 _work/조판/문제지_01.pdf --원고 _work/원고/BB_SYNC_01.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('문제지', d.get('쪽수'),'쪽 경고', len(d.get('경고',[])), d.get('경고'))"
python3 편집기/serve.py --pdf 해설 _work/조판/해설_01.pdf --원고 _work/원고/BB_SYNC_01.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('해설', d.get('쪽수'),'쪽 경고', len(d.get('경고',[])))"
echo "[$1] 문제지 $(python3 도구/juldaejo.py 문제지 _work/조판/문제지_01.pdf 6 2 13 | tail -1) · 해설 $(python3 도구/juldaejo.py 해설 _work/조판/해설_01.pdf 2 1 11 | tail -1)"
