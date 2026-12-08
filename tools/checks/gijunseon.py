#!/usr/bin/env python3
"""기준선 — 샘플 회를 학생용 · 교사용 · 해설로 짜서 '쪽 · 문항 쪽 · 글자 · 판(쓴 색) · 교사용 체크' 를 적어 두고, 고친 뒤 같은지 맞댄다.

쓰는 법 (8802 서버가 켜져 있어야 함):
  python3 도구/gijunseon.py --적기 [이름]        → _work/기준선/<이름>.json (기본 이름 '기준')
  python3 도구/gijunseon.py --맞대기 [이름]      → 지금 조판 ↔ 저장한 기준선, 다른 곳만 보여 줌 (다르면 끝 코드 1)
헤드리스 크롬으로 조판.html 을 열어 DOM 을 읽음 (편집기/serve.py chrome_run 과 같은 방식).
"""
import os, sys, re, json, html, signal, shutil, tempfile, subprocess, urllib.parse
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, os.path.join(ROOT, 'server'))                     # 12/7 serve.py 는 server/ (역할별 구조) — 옛 자리 편집기/ 에서 찾으면 못 찾음
import serve                                                          # find_chrome (포트를 열지 않음 — 함수만 씀)

OUT = ne_paths.at('_work/기준선')
PANS = {'학생용': {'part': 'q'}, '교사용': {'part': 'q', 'teacher': '1'}, '해설': {'part': 'exp'}}   # 조판 주소 키 (12/7 영문)
BASE = 'http://127.0.0.1:8802/editor/typeset.html?'                   # 12/7 화면 주소 영문 (/editor/)


class Pages(HTMLParser):
    """svg.page 마다 글 (text 순서대로) · 쓴 색 (fill · stroke)"""
    def __init__(self):
        super().__init__(); self.pages, self.cur, self.intext = [], None, 0

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == 'svg' and 'page' in (a.get('class') or '').split():
            self.cur = {'쪽': a.get('data-p'), '글': [], '색': set()}; self.pages.append(self.cur)
        if self.cur is None:
            return
        for k in ('fill', 'stroke'):
            v = (a.get(k) or '').lower()
            if v.startswith('#'): self.cur['색'].add(v)
        if tag == 'text':
            self.intext += 1; self.cur['글'].append('')

    def handle_endtag(self, tag):
        if tag == 'text': self.intext -= 1

    def handle_data(self, d):
        if self.cur is not None and self.intext: self.cur['글'][-1] += d


def dump(url):
    """헤드리스 크롬 --dump-dom → 파일로 받음 (파이프로 받으면 남은 크롬 도우미가 파이프를 붙잡아 멈춘 적 있음, 2026-11-17). 끝나면 크롬 묶음째 끔"""
    prof = tempfile.mkdtemp(prefix='gijun_prof_')
    with tempfile.TemporaryFile() as out:
        args = [serve.find_chrome(), '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--font-render-hinting=none',
                '--run-all-compositor-stages-before-draw', '--virtual-time-budget=60000', f'--user-data-dir={prof}', '--dump-dom', url]
        p = subprocess.Popen(args, stdout=out, stderr=subprocess.DEVNULL, **({} if os.name == 'nt' else {'start_new_session': True}))
        try:
            p.wait(timeout=240)
        except subprocess.TimeoutExpired:
            pass
        finally:
            if os.name == 'nt':                                   # 윈도: 크롬 묶음째 끄기 = taskkill /T (killpg 없음, 2026-11-23)
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
            else:
                try: os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError: pass
            p.wait(); shutil.rmtree(prof, ignore_errors=True)
        out.seek(0)
        return out.read().decode('utf-8', 'replace')


_크롬 = []
def 크롬전체():                                                         # 찍는 크롬 전체 버전 (serve.크롬버전 — 브라우저 이름표는 157.0.0.0 처럼 줄여 알려 줌)
    if not _크롬: _크롬.append(serve.크롬버전(serve.find_chrome() or ''))
    return _크롬[0]


def shot(pan, q):
    if os.environ.get('NB_FORMAT'): q = {**q, 'format': os.environ['NB_FORMAT']}   # 포맷을 골라 짜기 (없으면 권 설정 포맷)
    url = BASE + urllib.parse.urlencode(q)
    dom = dump(url)
    a = dom.find('<pre id="result">')
    res = json.loads(html.unescape(dom[a + 17:dom.find('</pre>', a)]) or '{}') if a >= 0 else {'멈춤': '결과 없음'}
    P = Pages(); P.feed(dom)
    return {'쪽수': res.get('쪽수'), '쪽': res.get('쪽'), '문항쪽': res.get('문항쪽'), '넘침문항': res.get('넘침문항'),
            '체크': len(res.get('체크') or []) if res.get('체크') is not None else None, '멈춤': res.get('멈춤'), '경고': res.get('경고'), '채움': res.get('채움'), '크롬': 크롬전체() or res.get('크롬'),
            '쪽마다': [{'쪽': p['쪽'], '글': ' '.join(t.strip() for t in p['글'] if t.strip()), '색': sorted(p['색'])} for p in P.pages]}


def all_shots():
    return {pan: shot(pan, q) for pan, q in PANS.items()}


def compare(A, B):
    diffs = []
    for pan in PANS:
        a, b = A[pan], B[pan]
        for k in ('쪽수', '쪽', '문항쪽', '넘침문항', '체크', '멈춤'):
            if a.get(k) != b.get(k): diffs.append(f'{pan} {k}: {a.get(k)} → {b.get(k)}')
        for pa, pb in zip(a['쪽마다'], b['쪽마다']):
            if pa['글'] != pb['글']:
                i = next((i for i, (x, y) in enumerate(zip(pa['글'], pb['글'])) if x != y), min(len(pa['글']), len(pb['글'])))
                diffs.append(f"{pan} {pa['쪽']}쪽 글 다름: …{pa['글'][max(0, i - 20):i + 30]}… → …{pb['글'][max(0, i - 20):i + 30]}…")
            if pa['색'] != pb['색']: diffs.append(f"{pan} {pa['쪽']}쪽 색(판): {pa['색']} → {pb['색']}")
    return diffs


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else '--맞대기'
    name = sys.argv[2] if len(sys.argv) > 2 else '기준'
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + '.json')
    now = all_shots()
    for pan, s in now.items():
        print(f"{pan}: {s['쪽수']}쪽 · 문항쪽 {len(s['문항쪽'] or {})} · 넘침 {len(s['넘침문항'] or [])} · 체크 {s['체크']}{' · 멈춤' if s['멈춤'] else ''}")
    if mode == '--적기':
        json.dump(now, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('적음 →', ne_paths.rel(path).replace(os.sep, '/')); return
    old = json.load(open(path, encoding='utf-8'))
    for pan in PANS:                                                   # 크롬 버전 — 바뀌면 알림 (줄바꿈이 달라질 수 있음 · 결과가 같으면 괜찮음, 11/20)
        a, b = old[pan].get('크롬'), now[pan].get('크롬')
        if a and b and a != b: print(f'⚠ 크롬 버전 바뀜 ({pan}): {a} → {b} — 아래 결과가 같으면 괜찮음, 다르면 크롬 탓일 수 있음')
        elif not a: print(f'(기준선에 크롬 버전 없음 — {pan}: 지금 {b}. --적기 로 다시 적으면 다음부터 비교)') if pan == '학생용' else None
    d = compare(old, now)
    print('기준선과 같음 ✔' if not d else f'기준선과 다름 {len(d)}곳:'); [print(' ', x) for x in d[:30]]
    sys.exit(1 if d else 0)


if __name__ == '__main__':
    main()
