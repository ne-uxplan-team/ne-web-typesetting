#!/usr/bin/env python3
"""엔진 검사 — 엔진 · 조판 화면 코드에 책 고유 값이 박혀 있지 않은지 (내신백신 v2 원칙과 같음: 엔진에는 책 이름 · 코너 이름 · 글자 크기 없음).

쓰는 법: python3 도구/enjin_geomsa.py        → 찾은 곳을 줄 번호와 함께 (없으면 끝 코드 0, 있으면 1)
교정지 점검표 (만들기/gyojeong.py checks) 가 매번 돌림.
찾는 것 (주석은 빼고 코드만):
  책 이름   — 권 설정 (원고/권_*.json 교재명 · 권) · 포맷 목록 이름 · 분류표 시리즈 이름
  코너 이름 — 디자인틀 해설 칸 제목 › 코너 · 원고 코너 이름
  글자 크기 — '크기: 숫자' · 'pt 숫자 × 25.4' 처럼 크기 값을 코드에 적은 곳
  자리 이름 — 회 원고 파일 이름 (BB_FINAL…) · 합친 포맷 폴더 (권_<권>) · 시리즈 포맷 폴더 이름
값은 디자인틀 (포맷/ — 스타일 · 컴포넌트 › 글) · 책조립틀 (원고/ — 권 설정 · 조립표) 에서 읽어야 함.
"""
import os, re, sys, json, glob
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ → 두 칸 위, 2026-12-02)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
FILES = sorted(glob.glob(ne_paths.at('편집기/엔진/*.js'))) + [ne_paths.at('편집기/typeset.html')]


def J(p):
    return json.load(open(ne_paths.at(p), encoding='utf-8'))


def words():
    """찾을 낱말 — 하드코딩하지 않고 책조립틀 · 디자인틀 · 분류표에서 모음"""
    W = {}
    for p in glob.glob(ne_paths.at('원고/권_*.json')):
        K = json.load(open(p, encoding='utf-8'))
        for k in ('교재명', '권'):
            if K.get(k): W[K[k]] = '책 이름'
        for r in K.get('회', []):
            if r.get('회차'): W[r['회차'].split('-')[0] + '-'] = '자리 이름'   # FINAL- (회차 앞말)
            if r.get('엔진입력'): W[os.path.basename(r['엔진입력']).split('_0')[0]] = '자리 이름'   # BB_FINAL
        W['권_' + K.get('권', '')] = '자리 이름'
    for f in J('포맷/목록.json')['포맷']:
        W[f['이름']] = '책 이름'; W[f['id']] = '자리 이름'
    def series(o):
        for k, v in o.items():
            if k.startswith('_') or not isinstance(v, dict): continue
            for n in (v.get('시리즈') or {}):
                if not n.startswith('_'): W[n] = '책 이름'
            series(v)
    series(J('포맷/분류표.json'))
    for n in J('포맷/기본_SYNC/컴포넌트/해설_칸_제목.json').get('코너', {}):
        if not n.startswith('_') and n != '기본': W[n] = '코너 이름'
    for n in ('실전 모의고사', '영어 영역'):                                 # 디자인틀 컴포넌트 › 글 로 옮긴 머리 글 — 다시 박히지 않게
        W[n] = '머리 글'
    return {w: k for w, k in W.items() if w and len(w) >= 2}


SIZE = [re.compile(r'크기\s*:\s*\d'), re.compile(r'\d+(\.\d+)?\s*\*\s*25\.4\s*/\s*72')]


def strip(code):
    """주석 빼기 — /* … */ · // … (따옴표 안 '//' 는 둠: http:// 같은 것)"""
    code = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group().count('\n'), code, flags=re.S)
    code = re.sub(r'<!--.*?-->', lambda m: '\n' * m.group().count('\n'), code, flags=re.S)
    out = []
    for line in code.split('\n'):
        q, i = None, 0
        while i < len(line):
            c = line[i]
            if q:
                if c == '\\': i += 2; continue
                if c == q: q = None
            elif c in '"\'`': q = c
            elif line.startswith('//', i): line = line[:i]; break
            i += 1
        out.append(line)
    return out


def find():
    W, hits = words(), []
    for f in FILES:
        for n, line in enumerate(strip(open(f, encoding='utf-8').read()), 1):
            if 'NB.paraStyle' in line and '"[No paragraph style]"' in line:
                continue                                                 # 내신백신 엔진 복사본의 '스타일 없음' 대비값 (style.js — 책 값 아님)
            for w, kind in W.items():
                if w in line: hits.append((ne_paths.rel(f).replace(os.sep, '/'), n, kind, w))
            for r in SIZE:
                m = r.search(line)
                if m: hits.append((ne_paths.rel(f).replace(os.sep, '/'), n, '글자 크기', m.group()))
    return hits


def main():
    hits = find()
    for f, n, kind, w in hits:
        print(f'{f}:{n}  {kind}  {w}')
    print('엔진 검사: 책 고유 값 없음 ✔' if not hits else f'엔진 검사: {len(hits)}곳')
    sys.exit(1 if hits else 0)


if __name__ == '__main__':
    main()
