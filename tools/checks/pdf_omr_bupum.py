#!/usr/bin/env python3
"""OMR 답안지 부품 — 디자이너 OMR 인쇄 PDF (눕혀 놓은 앞면 · 뒷면) → 바로 선 좌표 (300 × 225 mm) 의 디자인틀 값.

쓰는 법: python3 도구/pdf_omr_bupum.py <master_v1_omr.pdf> [결과.json]
         (결과 기본 = 포맷/파이널_1차/본문/컴포넌트/OMR.json — 엔진값 › 앞면 · 뒷면 › 고정 만 다시 씀, 규칙 값은 그대로)

- 앞면 = 시계 방향 90° 눕힘 (쪽 x, y → 바로 선 u = y, v = 225 − x) · 뒷면 = 반대 방향 (u = 300 − y, v = x) — 디자이너 전달 md 0장
- 고정 = 선 · 면 · 글 (글 = 역할 + 기준선 자리). 답란 덩어리 (엔진이 규칙으로 그림) · 제목 글 (책마다 바뀜) 자리는 뺌
- 색 = 화면색 → 먹 농도 토큰 (IDML Graphic.xml: K100 · 80 · 75 · 60 · 20 · 종이)
- 글 역할 = 서체 + 크기 → OMR 글 스타일 (디자이너 md 5-3) — 모르는 짝은 경고
값은 원본에서 도구로 잼 (원칙 1). 다시 돌리면 같은 값.
"""
import sys, os, json, re
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')
import fitz

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
OUT = ne_paths.at('포맷/파이널_1차/본문/컴포넌트/OMR.json')
MM = 25.4 / 72
W, H = 300.0, 225.0

GRAY = [((0.137, 0.122, 0.125), '먹'), ((0.345, 0.348, 0.356), '회색_80'), ((0.387, 0.392, 0.401), '회색_75'),
        ((0.503, 0.51, 0.52), '회색_60'), ((0.82, 0.826, 0.832), '회색_20'), ((1.0, 1.0, 1.0), '종이')]
ROLE = {   # (PDF 서체, 크기 반올림) → OMR 글 스타일 (디자이너 md 5-3)
    ('GothicA1-Bold', 7.0): 'omr_표기란_숫자', ('GothicA1-Bold', 12.7): 'omr_제목_교시', ('GothicA1-Medium', 30.0): 'omr_제목_원숫자',
    ('GothicA1-Regular', 9.0): 'omr_확인_설명문구_밖_따옴표', ('GothicA1-SemiBold', 9.0): 'omr_문번_숫자', ('GothicA1-ExtraBold', 9.0): 'omr_문번_숫자볼드',
    ('NanumGothicBold', 10.9): 'omr_제목_sub', ('NanumGothicExtraBold', 25.0): 'omr_제목_영어영역',
    ('NotoSansKR-Regular', 7.0): 'omr_서명날인', ('NotoSansKR-Regular', 7.5): 'omr_수험생표기금지', ('NotoSansKR-Regular', 8.8): 'omr_주의사항',
    ('NotoSansKR-Regular', 9.0): 'omr_확인_설명문구_밖', ('NotoSansKR-Regular', 9.5): 'omr_확인_설명문구',
    ('NotoSansKR-SemiBold', 6.9): 'omr_자르는선', ('NotoSansKR-SemiBold', 9.8): 'omr_홀수_짝수', ('NotoSansKR-SemiBold', 9.9): 'omr_홀수_짝수',
    ('NotoSansKR-SemiBold', 10.0): 'omr_확인', ('NotoSansKR-SemiBold', 11.0): 'omr_문번', ('NotoSansKR-SemiBold', 11.5): 'omr_필적확인란',
    ('NotoSansKR-SemiBold', 12.0): 'omr_수험번호', ('NotoSansKR-SemiBold', 13.0): 'omr_성명_문형',
}
ROLE_BACK = {('GothicA1-Bold', 10.0): 'omr_준수사항_설명번호', ('NotoSansKR-Bold', 18.8): 'omr_준수사항_제목', ('NotoSansKR-Regular', 10.0): 'omr_준수사항_설명',
             ('NotoSansKR-Regular', 12.0): 'omr_준수사항', ('NotoSansKR-SemiBold', 6.9): 'omr_자르는선', ('NotoSansKR-SemiBold', 10.0): 'omr_준수사항_설명볼드',
             ('NotoSansKR-SemiBold', 12.0): 'omr_준수사항_볼드'}


def tok(c):
    if not c: return None
    best = min(GRAY, key=lambda g: sum((a - b) ** 2 for a, b in zip(g[0], c)))
    if sum((a - b) ** 2 for a, b in zip(best[0], c)) > 0.002: warns.append(f'모르는 색 {c}')
    return best[1]


def main(pdf, out):
    global warns; warns = []
    E = json.load(open(out, encoding='utf-8')) if os.path.exists(out) else {}
    V = E.setdefault('엔진값', {})
    A = (V.get('앞면') or {}).get('답란') or {}
    빼기 = [(x - 0.5, x + A.get('폭', 36) + 0.5, A.get('위', 27) - 0.5, A.get('위', 27) + A.get('머리', 9) + 20 * A.get('줄', 8.35) + 0.5) for x in A.get('덩어리x', [115, 171, 227])]
    제목칸 = {'omr_제목_sub', 'omr_제목_원숫자', 'omr_제목_교시', 'omr_제목_영어영역'}
    doc = fitz.open(pdf)
    for k, 면 in ((0, '앞면'), (1, '뒷면')):
        p = doc[k]
        U = (lambda x, y: (y * MM, H - x * MM)) if k == 0 else (lambda x, y: (W - y * MM, x * MM))
        roles = ROLE if k == 0 else ROLE_BACK
        안 = lambda u, v: k == 0 and any(a <= u <= b and c <= v <= d for a, b, c, d in 빼기)
        els, 제목 = [], {}
        for d in p.get_drawings():
            pts = [U(q.x, q.y) for it in d['items'] for q in it[1:] if hasattr(q, 'x')]
            if it_rect := [it for it in d['items'] if it[0] == 're']:
                r = it_rect[0][1]; pts = [U(r.x0, r.y0), U(r.x1, r.y1)]
            us, vs = [a for a, _ in pts], [b for _, b in pts]
            if 안(min(us), min(vs)) and 안(max(us), max(vs)): continue      # 답란 덩어리 안 = 엔진이 그림
            path = []; cur = None
            for it in d['items']:
                if it[0] == 're':
                    r = it[1]; (a, b), (c, e) = U(r.x0, r.y0), U(r.x1, r.y1)
                    path.append(f'M{min(a,c):.3f} {min(b,e):.3f} L{max(a,c):.3f} {min(b,e):.3f} L{max(a,c):.3f} {max(b,e):.3f} L{min(a,c):.3f} {max(b,e):.3f} Z'); cur = None; continue
                q = [U(z.x, z.y) for z in it[1:]]
                if cur is None or abs(cur[0] - q[0][0]) > 1e-3 or abs(cur[1] - q[0][1]) > 1e-3: path.append('M%.3f %.3f' % q[0])
                if it[0] == 'l': path.append('L%.3f %.3f' % q[1])
                elif it[0] == 'c': path.append('C%.3f %.3f %.3f %.3f %.3f %.3f' % (q[1] + q[2] + q[3]))
                cur = q[-1]
            if d.get('closePath'): path.append('Z')
            el = {'꼴': '경로', '경로': ' '.join(path)}
            if d.get('fill'): el['채움'] = tok(d['fill'])
            if d.get('color') and d.get('width'): el['선'] = tok(d['color']); el['선pt'] = round(d['width'], 3)
            m = re.match(r'\[\s*([^\]]*)\]', d.get('dashes') or '')
            if m and m.group(1).split(): el['파선pt'] = [float(x) for x in m.group(1).split()]
            if d.get('lineCap') and max(d['lineCap']) == 1: el['선끝'] = '둥글게'
            if d.get('even_odd'): el['짝홀'] = True
            els.append(el)
        for b in p.get_text('rawdict')['blocks']:
            for l in b.get('lines', []):
                for s in l['spans']:
                    t = ''.join(c['c'] for c in s['chars']).replace('\x01', '')
                    if not t.strip(): continue
                    key = (s['font'], round(s['size'], 1))
                    role = roles.get(key)
                    if role is None: warns.append(f'{면} 모르는 글 꼴 {key} {t[:12]!r}'); continue
                    cs = [c for c in s['chars'] if c['c'] not in '\x01']
                    first = cs[0]
                    u, v = U(*first['origin'])
                    끝 = [c for c in cs if c['c'].strip()][-1:]                        # 끝 글자 = 빈칸 아닌 마지막 (글은 끝 빈칸을 뺌)
                    ends = [U(c['bbox'][0], c['bbox'][1])[0] for c in 끝] + [U(c['bbox'][2], c['bbox'][3])[0] for c in 끝]
                    거꾸로 = ends[0] < u - 0.5 and ends[1] < u - 0.5          # 바로 선 꼴에서 반대로 읽는 글 (뒷면 「자르는 선」) = 180° 돌림
                    폭 = round(max(abs(x - u) for x in ends), 2)               # 첫 글자 시작 → 끝 글자 끝 (디자이너 줄 길이 — 엔진이 자간으로 맞춤: 인디자인 옵티컬 커닝)
                    if 안(u, v): continue
                    if role == 'omr_서명날인' and t.strip() == '또는': role = 'omr_또는'
                    if k == 0 and role in 제목칸: 제목[role] = {'글': t.strip(), 'x': round(u, 2), '기준선': round(v, 2)}; continue
                    els.append({'꼴': '글', '글': t.rstrip(), '역할': role, 'x': round(u, 2), '기준선': round(v, 2), '폭': 폭, **({'회전': 180} if 거꾸로 else {})})
        F = V.setdefault(면, {})
        F['고정'] = els
        if 제목: F.setdefault('제목', {}).update({r: {**F.get('제목', {}).get(r, {}), **x} for r, x in 제목.items()})
        print(f'{면}: 고정 {len(els)} (경로 {sum(1 for e in els if e["꼴"] == "경로")} · 글 {sum(1 for e in els if e["꼴"] == "글")}) · 제목 {list(제목)}')
    E['_고정출처'] = f'도구/pdf_omr_bupum.py ← {os.path.basename(pdf)} (디자이너 기지영 12/2 · master_v1_omr) — 다시 돌리면 같은 값'
    json.dump(E, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for w in sorted(set(warns)): print('⚠', w)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else OUT)
