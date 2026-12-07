#!/usr/bin/env python3
"""요소 재기 — 시험지형 인쇄 PDF 에서 같은 종류 요소의 값 (서체 · 크기 · 행간 · 가로 자리 · 요소 사이 간격 · 상자 선) 을 잰다.
원고가 달라도 '같은 종류 요소가 같은 규칙으로 놓였나' 를 견주려고 (줄바꿈은 견주지 않음). 디자이너 PDF ↔ 우리 조판 PDF (2026-11-17 1회 완성).

쓰는 법: python3 도구/pdf_yoso.py <PDF> [<PDF2> …] [--쪽 2-14] → 표 (JSON) — 파일마다 역할별 값
잣대 (디자인틀 1차 간격 규칙과 같음): 위가 글이면 마지막 줄 기준선, 아래가 글이면 첫 줄 대문자 윗선 (서체 파일 캡높이), 상자는 선.
좌표 = 재단 기준 mm (우리 크롬 PDF 는 도련만큼 옮김). 단 = 쪽 가운데로 나눔.
줄 역할 (첫 글 조각으로 가름 — 서체 이름 · 크기):
  번호발문 = 나눔명조 굵게 13~15 pt '18.' 로 시작 · 발문 = 그 뒤 이어지는 Noto Serif 줄 · 묶음 = Gothic A1 · 선지 = 원문자로 시작하거나 Tinos 11 / Noto Serif 9.5 줄
  지문 = Tinos 11.5 · 주석 = Tinos 10.5 · 머리 = 나눔고딕 · 쪽번호 = '- n -' · 쪽숫자 = 나눔명조 굵게 20 pt 넘음 · 제목 = Inter
"""
import sys, re, json, statistics as ST
import fitz

MM = 25.4 / 72
CAP = {'Tinos': .655, 'NotoSerifKR': .729, 'NanumMyeongjo': .737, 'GothicA1': .759, 'Inter': .727, 'NanumGothic': .74, 'STIXTwoText': .66, 'NotoSansKR': .733}
CIRC = re.compile(r'^[①-⑤]')


def cap(font):
    return next((v for k, v in CAP.items() if k in font), .7)


def rows_of(pg, ox, oy):
    """같은 기준선 · 같은 단 글 조각 → 줄"""
    W = pg.rect.width * MM - 2 * ox
    S = []
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if not s['text'].strip(): continue
                x = s['bbox'][0] * MM - ox
                S.append({'t': s['text'], 'f': s['font'].split('+')[-1], 'z': round(s['size'], 2), 'x': x, 'x1': s['bbox'][2] * MM - ox,
                          'y': s['origin'][1] * MM - oy, 'c': 0 if x < W / 2 - 1 else 1})
    S.sort(key=lambda s: (s['c'], round(s['y'] * 4), s['x']))
    R = []
    for s in S:
        if R and R[-1]['c'] == s['c'] and abs(R[-1]['y'] - s['y']) < .25:
            R[-1]['s'].append(s)
        else:
            R.append({'c': s['c'], 'y': s['y'], 's': [s]})
    return R, W


def role(r, prev):
    a = r['s'][0]; t = ''.join(x['t'] for x in r['s']).strip(); f, z = a['f'], a['z']
    if r['y'] < 32: return '머리'
    if re.fullmatch(r'-\s*\d+\s*-', t): return '쪽번호'
    if 'NanumMyeongjoExtraBold' in f and z > 18: return '쪽숫자'
    if 'NanumMyeongjoExtraBold' in f and re.fullmatch(r'\d{2}\.', a['t'].strip()): return '번호발문'
    if 'GothicA1' in f: return '묶음'
    if 'Inter' in f: return '안내제목'
    if CIRC.match(t) or (len(r['s']) > 1 and any(CIRC.match(x['t'].strip()) for x in r['s'])): return '선지'
    if 'NotoSerifKR' in f and prev in ('번호발문', '발문') and z > 9.3: return '발문'
    if 'Tinos' in f and 10.2 <= z <= 10.8: return '주석'
    if 'NotoSerifKR' in f and prev == '주석': return '주석'
    if 'Tinos' in f and 10.8 < z < 11.2 and prev == '선지': return '선지'
    if 'Tinos' in f or 'STIX' in f: return '지문'
    if 'NotoSerifKR' in f and prev == '선지': return '선지'
    return '기타:' + f[:14]


def boxes_of(pg, ox, oy):
    B = []
    for d in pg.get_drawings():
        r = d['rect']; w = r.width * MM; h = r.height * MM
        if d.get('color') is not None and w > 40 and h > 6:
            B.append({'x0': r.x0 * MM - ox, 'y0': r.y0 * MM - oy, 'x1': r.x1 * MM - ox, 'y1': r.y1 * MM - oy, '선': round((d.get('width') or 0), 2)})
    return B


def measure(path, rng=None):
    d = fitz.open(path)
    W, H = d[0].rect.width * MM, d[0].rect.height * MM
    ox, oy = (W - 225) / 2, (H - 300) / 2                                 # 크롬 PDF = 재단 + 도련
    a, b = rng or (1, len(d))
    out = {'줄': {}, '행간': {}, '사이': {}, '가로': {}, '상자선': [], '상자안': {'위': [], '아래': [], '왼': []}, '쪽': {}}
    def put(k, sub, v):
        out[k].setdefault(sub, []).append(round(v, 2))
    for i in range(a - 1, min(b, len(d))):
        pg = d[i]
        R, Wt = rows_of(pg, ox, oy)
        B = boxes_of(pg, ox, oy)
        prev = None
        for k, r in enumerate(R):
            ro = role(r, prev if (k and R[k - 1]['c'] == r['c']) else None); r['r'] = ro
            f0 = r['s'][0]
            put('줄', ro, 0) if False else None
            out['줄'].setdefault(ro, set()).add(f"{f0['f']} {f0['z']}")
            col0 = 0 if r['c'] == 0 else Wt / 2
            if ro in ('쪽번호', '쪽숫자', '머리'): out['쪽'].setdefault(ro, []).append({'쪽': i + 1, 'y': round(r['y'], 2), 'x': round(f0['x'], 2), '글': ''.join(x['t'] for x in r['s'])[:16]}); prev = ro; continue
            if k and R[k - 1]['c'] == r['c']:
                p = R[k - 1]; dy = r['y'] - p['y']
                inbox = lambda y: next((bx for bx in B if bx['x0'] - 1 <= f0['x'] <= bx['x1'] and bx['y0'] < y < bx['y1']), None)
                bp, bn = inbox(p['y']), inbox(r['y'])
                if p['r'] == ro and dy < 9 and bp is bn: put('행간', ro, dy / MM)
                elif bp is bn:
                    put('사이', f"{p['r']}>{ro}", (r['y'] - cap(f0['f']) * f0['z'] * MM) - p['y'])
                else:
                    edge = next((bx for bx in B if bx['x0'] - 1 <= f0['x'] <= bx['x1'] and p['y'] < bx['y0'] < r['y']), None) if bn else None
                    if bp and not bn:
                        put('사이', f"상자>{ro}", (r['y'] - cap(f0['f']) * f0['z'] * MM) - bp['y1'])
                    elif bn and not bp:
                        put('사이', f"{p['r']}>상자", bn['y0'] - p['y'])
            prev = ro
        for bx in B:
            out['상자선'].append(bx['선'])
            inside = [r for r in R if bx['x0'] - 1 <= r['s'][0]['x'] <= bx['x1'] and bx['y0'] < r['y'] < bx['y1']]
            if inside:
                f, z = inside[0]['s'][0]['f'], inside[0]['s'][0]['z']
                out['상자안']['위'].append(round(inside[0]['y'] - cap(f) * z * MM - bx['y0'], 2))
                out['상자안']['아래'].append(round(bx['y1'] - inside[-1]['y'], 2))
                out['상자안']['왼'].append(round(min(r['s'][0]['x'] for r in inside) - bx['x0'], 2))
        for r in R:
            col0 = 0 if r['c'] == 0 else Wt / 2
            if r.get('r') in ('번호발문',):
                put('가로', '번호 왼끝 (단 왼끝에서)', r['s'][0]['x'] - (18 if r['c'] == 0 and (i + 1) % 2 == 0 else 0))
                if len(r['s']) > 1: put('가로', '발문 시작 − 번호 왼끝', r['s'][1]['x'] - r['s'][0]['x'])
    out['줄'] = {k: sorted(v) for k, v in out['줄'].items()}
    S = lambda v: {'수': len(v), '가운데': round(ST.median(v), 2), '좁은': min(v), '넓은': max(v)} if v else None
    for k in ('행간', '사이', '가로'):
        out[k] = {kk: S(v) for kk, v in sorted(out[k].items())}
    out['상자선'] = sorted(set(out['상자선']))
    out['상자안'] = {k: S(v) for k, v in out['상자안'].items()}
    return out


if __name__ == '__main__':
    args = sys.argv[1:]; rng = None
    if '--쪽' in args:
        i = args.index('--쪽'); a, b = args[i + 1].split('-'); rng = (int(a), int(b)); del args[i:i + 2]
    print(json.dumps({p: measure(p, rng) for p in args}, ensure_ascii=False, indent=1))
