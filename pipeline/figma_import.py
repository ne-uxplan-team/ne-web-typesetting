#!/usr/bin/env python3
"""피그마 → 기본 세팅 되읽기 — 플러그인 [엔진으로 내보내기] 파일(엔진용_시스템시트.json)을 기본 세팅과 맞대어 바뀐 것만 넣는다.

쓰는 법: python3 만들기/figma_import.py <엔진용_시스템시트.json>            → 바뀐 것 목록만 (미리 보기)
         python3 만들기/figma_import.py <파일> --적용                       → 기본 세팅에 저장 + 포맷/기본_SYNC/변경기록.json
그다음: python3 만들기/template_build.py → 다시 찍기.
되읽는 것 (시스템 시트 세 칸만 — 간격 · 여백 · 배치는 엔진 규칙이라 읽지 않음):
  서체  텍스트 스타일 서체 → 서체 세트 ('<고른세트>' 를 바탕으로 '<F>_피그마' 세트 파일, 고른세트를 F 로) · 크기 · 행간 · 자간 → 스타일.json › 덮어쓰기
  컬러  색 스타일 화면색 → 색.json › 토큰 › 화면  (별색 이름 · 대체 CMYK · 먹 % 는 건드리지 않음 — 인쇄 값은 따로 지킴)
  부품  ③ 컴포넌트 모양 SVG → 포맷/기본_SYNC/컴포넌트/디자인_받음/ + <부품>.json › 디자인 › 파일 · 해시 (교사용 체크는 엔진값 경로도)
이름으로만 짝짓는다 (스타일 = '<묶음>/<역할>', 색 = 토큰, 컴포넌트 = '<묶음>/<이름>') — 이름이 바뀐 것은 '짝 없음' 으로 알림.
"""
import os, sys, json, re, hashlib, argparse, datetime, glob
from fontTools.ttLib import TTFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import format_dir as FL                                               # 읽기 = 권 파이널 (합친 값) · 쓰기 = 그 칸을 정의한 파일 (대개 권 파일)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
F = ne_paths.at('포맷/기본_SYNC')
BOOK = ne_paths.at('포맷/파이널')
PT2MM = 25.4 / 72
FONT_DIRS = [ne_paths.at('_work/받은서체'), os.path.expanduser('~/Library/Fonts'), '/Library/Fonts',
             ne_paths.at('자료/SYNC_원본/독해15회/내지/Document fonts')]
REQ = json.load(open(ne_paths.at('포맷/파이널/컴포넌트_요청시트.json'), encoding='utf-8'))   # D (2026-11-16): 이름 = 요청 시트 이름 → 엔진 부품 파일
COMP_FILE_REQ = {d['이름']: d['엔진 파일'][:-5] for d in REQ['디자인 요소'] if d['엔진 파일'].endswith('.json')}
COMP_FILE_OLD = {'문제지/쪽_머리': '쪽_머리', '문제지/회_표지': '회_표지', '문제지/문항_번호': '문항_번호', '문제지/상자': '지문_상자',
             '문제지/빈칸': '빈칸_밑줄', '문제지/묶음_지시문': '묶음_지시', '문제지/쪽_번호': '쪽_번호', '문제지/교사용_체크': '교사용_체크',
             '해설/해설_머리_띠': '해설_회_머리', '해설/빠른_정답표': '해설_정답표', '해설/문항_해설_머리': '해설_문항_머리', '해설/소제목_표시': '해설_칸_제목'}
COMP_FILE = {**COMP_FILE_OLD, **COMP_FILE_REQ}                        # 옛 이름(11/12 플러그인)도 읽음


def L(p):
    return json.load(open(p, encoding='utf-8'))


def code_data():
    s = open(ne_paths.at('도구/figma_plugin/code.js'), encoding='utf-8').read()
    return json.loads(s[s.index('const DATA = ') + 13:s.index(';\n')])


def font_file(fam, sty):
    for d in FONT_DIRS:
        for p in glob.glob(os.path.join(d, '*')):
            if not p.lower().endswith(('.otf', '.ttf')):
                continue
            try:
                n = TTFont(p, lazy=True)['name']
            except Exception:
                continue
            if (n.getDebugName(16) or n.getDebugName(1)) == fam and (n.getDebugName(17) or n.getDebugName(2)) == sty:
                return os.path.basename(p)
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('--적용', action='store_true')
    a = ap.parse_args()
    X = L(a.src)
    if X.get('꼴') != '수능파이널-시스템시트-내보내기/1':
        raise SystemExit('꼴이 다른 파일: ' + str(X.get('꼴')))
    D = code_data()
    S, C, FT = FL.load('스타일.json'), FL.load('색.json'), FL.load('서체.json')
    raw = {}                                                          # 쓸 파일 (원래 꼴 그대로) — 경로 → 내용
    def rawf(rel):
        if rel not in raw: raw[rel] = L(ne_paths.at(rel))
        return raw[rel]
    LST = L(ne_paths.at('편집기/포맷/기본_SYNC/세트.json'))
    cur = FT.get('고른세트', 'B')
    curfig = next(x for x in LST['세트'] if x['id'] == cur)['피그마']
    changes, unmatched = [], []
    # ---- 서체 · 크기
    byname = {s['name']: s for s in D['styles']}
    newfonts = {}
    for st in X['styles']:
        d = byname.get(st['name'])
        if not d:
            unmatched.append('텍스트 스타일 ' + st['name']); continue
        key = f"{d['fontRole']} {d['weight']}"
        was = curfig.get(key) or {}
        if st['font'] and (st['font']['family'], st['font']['style']) != (was.get('family'), was.get('style')) and key not in newfonts:
            newfonts[key] = st['font']
            changes.append({'칸': '서체', '무엇': key, '전': f"{was.get('family')} {was.get('style')}", '후': f"{st['font']['family']} {st['font']['style']}", '글역할': d['role']})
        role = d['role']
        cur_v = S['역할'].get(role, {})
        for k, xv, dv in (('크기', st['size'], d['size']), ('행간', (st['lineHeight'] or {}).get('value'), d.get('lead')),
                          ('자간', round((st['letterSpacing'] or {}).get('value', 0) * 10, 2), d.get('track') or 0)):
            if xv is not None and dv is not None and abs(float(xv) - float(dv)) > 0.01 and not d.get('sizeTemp'):
                changes.append({'칸': '스타일', '무엇': f'{role} {k}', '전': dv, '후': xv, '파일': '포맷/파이널/스타일.json'})
                rawf('포맷/파이널/스타일.json').setdefault('덮어쓰기', {}).setdefault(role, {})[k] = xv
    # ---- 색 (화면색만)
    for c in X['colors']:
        t = C['토큰'].get(c['name'])
        if not t:
            unmatched.append('색 ' + c['name']); continue
        if c['rgb'].lower() != t['화면'].lower():
            rel = FL.source('색.json', ['토큰', c['name'], '화면'])
            changes.append({'칸': '컬러', '무엇': c['name'] + ' 화면색', '전': t['화면'], '후': c['rgb'], '인쇄': '그대로 (' + (t.get('별색이름') or f"CMYK {t.get('CMYK')}") + ')', '파일': rel})
            rawf(rel)['토큰'][c['name']]['화면'] = c['rgb']
    # ---- 부품 모양
    recv = os.path.join(F, '컴포넌트/디자인_받음')
    comp_updates = {}
    for k in X['comps']:
        base = COMP_FILE.get(k['name'])
        if not base:
            unmatched.append('컴포넌트 ' + k['name']); continue
        fn = re.sub(r'[^\w가-힣=-]+', '_', k['name'] + ('__' + k['variant'] if k['variant'] else '')) + '.svg'
        h = hashlib.sha1(k['svg'].encode('utf-8')).hexdigest()[:12]
        cj = FL.load(f'컴포넌트/{base}.json')
        old = (cj.get('디자인') or {}).get('모양', {}).get(fn, {})
        if old.get('해시') != h:
            changes.append({'칸': '부품', '무엇': fn, '전': old.get('해시') or '(없음)', '후': h})
            comp_updates.setdefault(base, []).append((fn, h, k))
    print(f"바뀐 것 {len(changes)} · 짝 없음 {len(unmatched)}")
    for c in changes:
        print('  ', c)
    for u in unmatched:
        print('   짝 없음:', u)
    if not a.적용 or not changes:
        return changes
    # ---- 적용
    stamp = datetime.datetime.now().isoformat(timespec='seconds')
    if newfonts:
        SF = L(os.path.join(F, '서체세트', next(x for x in LST['세트'] if x['id'] == cur)['파일']))
        for key, f in newfonts.items():
            role, w = key.rsplit(' ', 1)
            fn = font_file(f['family'], f['style'])
            if not fn:
                raise SystemExit(f"서체 파일 못 찾음: {f['family']} {f['style']} — 이 맥에 깔린 서체여야 함")
            SF['서체역할'].setdefault(role, {})[w] = fn
            SF.setdefault('찾는곳', [])
        SF['이름'] = 'F 피그마에서 고침 (' + SF['이름'] + ' 바탕)'; SF['상태'] = f'피그마 되읽기 {stamp}'
        json.dump(SF, open(os.path.join(F, '서체세트/F_피그마.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        rawf('포맷/파이널/서체.json')['고른세트'] = 'F'                  # 권이 고른 세트만 바꿈 (시리즈 기본은 그대로)
    for rel, d in raw.items():
        json.dump(d, open(ne_paths.at(rel), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.makedirs(recv, exist_ok=True)
    for base, lst in comp_updates.items():
        p = os.path.join(BOOK, f'컴포넌트/{base}.json')                # 받은 모양은 권 부품 파일에 (시리즈 부품은 그대로)
        cj = L(p) if os.path.exists(p) else {'_어디값': {'권': '수능 파이널 독해'}, '_물려받는곳': f'포맷/기본_SYNC/컴포넌트/{base}.json'}
        dz = cj.setdefault('디자인', {}); dz['상태'] = '피그마에서 받음 — 엔진 시험용 임시'; dz.setdefault('모양', {})
        for fn, h, k in lst:
            open(os.path.join(recv, fn), 'w', encoding='utf-8').write(k['svg'])
            dz['모양'][fn] = {'해시': h, 'w_mm': round(k['w'] * PT2MM, 2), 'h_mm': round(k['h'] * PT2MM, 2)}
            if k.get('값'):                                           # 늘어나는 부품 = 값 (선 · 모서리 · 안쪽 여백 · 바탕색) — 피그마 px = pt 로 보고 mm 로
                v = k['값']; dz.setdefault('받은값', {})[k.get('variant') or '기본'] = {
                    '선굵기_pt': v.get('선굵기_px'), '선색': v.get('선색'), '모서리_mm': round((v.get('모서리_px') or 0) * PT2MM, 2), '바탕': v.get('바탕'),
                    '안쪽여백_mm': [round(x * PT2MM, 2) for x in v.get('안쪽여백_px') or [0, 0, 0, 0]], '정렬': v.get('정렬')}
            if base == '교사용_체크':                                 # 엔진이 바로 그리는 경로 (첫 path)
                m = re.search(r'<path[^>]*\sd="([^"]+)"', k['svg'])
                if m:
                    cj['엔진값'] = {'경로_pt': m.group(1), 'w_mm': round(k['w'] * PT2MM, 2), 'h_mm': round(k['h'] * PT2MM, 2), '_': '피그마 컴포넌트 SVG 첫 path (pt) — 엔진이 mm 로 줄여 그림'}
        json.dump(cj, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    logp = os.path.join(F, '변경기록.json')
    log = L(logp) if os.path.exists(logp) else []
    log.append({'언제': stamp, '어디서': '피그마 (' + str(X.get('파일')) + ')', '바뀐것': changes})
    json.dump(log, open(logp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('적용 · 변경기록', logp)
    return changes


if __name__ == '__main__':
    main()
