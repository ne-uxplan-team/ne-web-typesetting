#!/usr/bin/env python3
"""도표 데이터 → SVG (시제품 2026-11-24, 웹스택이 그리는 길 ② — 결정.md 11/24 '보류' 중 본진 파이널 1회 BB DB 에서 시험).

원고팀 새 형식 본문 JSON 의 source_data (chart_data_csv · graph_render_info) 를 읽어, 동료 디자이너 피그마 도표
(`_work/원고/도표_25_동료_1123.svg`, git 밖) 꼴 그대로 막대 · 값 라벨 · 제목을 새로 그림. 값은 문서/도표_스타일시트.md (그 그림에서 잰 값).
- 막대형 (bar · vertical · grouped · 두 계열) 만. 다른 꼴이면 None (엔진이 디자인틀 가안 / 그림 자리로)
- 글자는 Tinos 윤곽선 (서체 파일 없이 같게). 템플릿과 같은 글 (눈금 0~40 · 나라 이름 · 범례) 이면 템플릿 윤곽선을 그대로 씀
- 간격 규칙: 값 숫자 = 막대 가운데 · 잉크 아래 ↔ 막대 위 2.8pt · 옆 막대가 글자 높이에 있으면 2.3pt 이상 띄우고 모자라면 반대쪽으로 밂

    import chart_svg;  svg = chart_svg.make(source_data)     → SVG 글 (또는 None)
"""
import os, re, csv, io, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
TEMPLATE = ne_paths.at('_work', '원고', '도표_25_동료_1123.svg')
FONTS = ne_paths.at('편집기', '포맷', '기본_SYNC', 'fonts')
INK, GRAY = '#231f20', '#808285'
SHRINK = 30                                               # 1차 피드백 T3-22 (11/26): 기출보다 위아래로 김 → 막대 칸 높이를 30 pt (10.6 mm) 줄임 — 가로세로 0.82 → 0.70 (쎄듀 0.71 · 평가원 9월 0.81)
W_MM, H_MM = 88.5, round(72.5 * (205.512 - SHRINK) / 205.512, 2)   # 판 250.866 × 205.512 pt (줄이기 전)
# 템플릿에서 잰 자리 (pt)
BASE, TOP = 171.433, 69.58                                # 막대 바닥 · 맨 위 눈금 (축 0 = 171.28)
AXIS0, AXIS_X0, AXIS_X1 = 171.28, 24.29, 240.95
BW = 12.756                                               # 막대 폭 (쌍은 12.529 만큼 — 선이 겹침)
PAIR = 12.529
T_X = [(32.598, 45.127), (78.066, 90.595), (122.003, 134.532), (165.94, 178.469), (207.042, 219.572)]   # 5개일 때 쌍 자리 (동료가 놓은 그대로)
T_NAMES = ['Ireland', 'Italy', 'Netherlands', 'Spain', 'Sweden']
T_SERIES = ['2020', '2024']
VAL_PT, TICK_PT, NAME_PT, LEG_PT, TITLE_PT, TITLE_H = 8, 8, 8.5, 7, 9.75, 0.98
GAP_TOP, GAP_SIDE = 2.8, 2.3
TITLE_F = 'Tinos-Bold.ttf'                                # 1차 수정 피드백 T4-04 (12/8): 제목 다시 볼드 (11/26 T3-20 에 Regular 로 뺐던 것 번복 — 주목도)
PCT_CX = (8.83 + 19.42) / 2                                # 템플릿 (%) 잉크 좌우 (fitz 로 잰 값, 12/8)
LEG_CY = 48.9648 + 7.087 / 2                              # 범례 네모 가운데 y (템플릿 rect 12 · 13)

_font = {}


def _f(name):
    if name not in _font:
        from fontTools.ttLib import TTFont
        f = TTFont(os.path.join(FONTS, name)); _font[name] = (f, f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm)
    return _font[name]


def _ink(name, t, size, hs=1.0):
    from fontTools.pens.boundsPen import BoundsPen
    f, gs, cm, u = _f(name); k = size / u; x = 0; L, R, T, B = 1e9, -1e9, -1e9, 1e9
    for c in t:
        g = cm[ord(c)]; bp = BoundsPen(gs); gs[g].draw(bp)
        if bp.bounds: L, R, T, B = min(L, x + bp.bounds[0] * k * hs), max(R, x + bp.bounds[2] * k * hs), max(T, bp.bounds[3] * k), min(B, bp.bounds[1] * k)
        x += f['hmtx'][g][0] * k * hs
    return L, R, T, B, x


def _path(name, t, size, x, y, hs=1.0):
    """글 → 윤곽선 path (x = 왼쪽 기준, y = 기준선)"""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    f, gs, cm, u = _f(name); k = size / u; pen = SVGPathPen(gs)
    for c in t:
        g = cm[ord(c)]; gs[g].draw(TransformPen(pen, (k * hs, 0, 0, -k, x, y))); x += f['hmtx'][g][0] * k * hs
    return f'<path d="{pen.getCommands()}" fill="{INK}"/>'


def _center(name, t, size, cx, y, hs=1.0):
    L, R, *_ = _ink(name, t, size, hs); return _path(name, t, size, cx - (L + R) / 2, y, hs)


def make(sd):
    if not sd or not os.path.exists(TEMPLATE): return None
    gi = sd.get('graph_render_info') or {}
    if gi.get('chart_family') != 'bar' or gi.get('orientation', 'vertical') != 'vertical': return None
    rows = list(csv.reader(io.StringIO(sd.get('chart_data_csv') or '')))
    if len(rows) < 2 or len(rows[0]) != 3: return None                  # 두 계열 (label, 해1, 해2) 만
    series, data = rows[0][1:], [(r[0], r[1], r[2]) for r in rows[1:] if r]
    src = open(TEMPLATE, encoding='utf-8').read()
    parts = re.findall(r'<(?:rect|path)[^>]*/>', src)
    rects, paths = parts[:14], parts[14:]
    if len(rects) != 14 or len(paths) != 26: return None                # 템플릿 꼴이 바뀜
    vmax = max(float(v) for _, a, b in data for v in (a, b))
    top = max(10, math.ceil(vmax / 10) * 10)                             # 맨 위 눈금 = 최댓값을 10 단위로 올림 (짐작 — 원본 34 → 40)
    A0, B0 = AXIS0 - SHRINK, BASE - SHRINK                               # 줄인 축 0 · 막대 바닥
    unit = (A0 - TOP) / top
    n = len(data)
    if n == len(T_X): xs = T_X
    else:                                                                # 쌍 수가 다르면 가로축을 같게 나눔
        step = (AXIS_X1 - AXIS_X0) / n
        xs = [(AXIS_X0 + step * (i + .5) - (PAIR + BW) / 2, AXIS_X0 + step * (i + .5) - (PAIR + BW) / 2 + PAIR) for i in range(n)]
    out = [rects[0].replace('height="205.512"', f'height="{205.512 - SHRINK:.3f}"')]
    bars = []
    for (x0, x1), (name, a, b) in zip(xs, data):
        for x, v, fill in ((x0, a, '#ffffff'), (x1, b, GRAY)):
            h = float(v) * unit; bars.append((x, B0 - h, v, fill, h))
    for x, y, v, fill, h in bars:
        out.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{BW}" height="{h:.3f}" fill="{fill}" stroke-width="0.25" stroke="{INK}"/>')
    out += rects[11:]                                                    # 범례 상자 · 칸
    out.append(f'<path d="M240.945 {A0:.3f}H24.2939V69.5781" stroke-width="0.3" stroke="{INK}"/>')   # 축 (줄인 높이)
    # 제목 (Bold 9.75 · 98%) — 한 줄 넓이 226 넘으면 두 줄 (길이 비슷하게)
    title = gi.get('title') or ''
    one = _ink(TITLE_F, title, TITLE_PT, TITLE_H)
    if one[1] - one[0] <= 226:
        out.append(_center(TITLE_F, title, TITLE_PT, 125.43, 22.5, TITLE_H))
    else:
        ws = title.split(); best = None
        for i in range(1, len(ws)):
            l1, l2 = ' '.join(ws[:i]), ' '.join(ws[i:])
            d = abs(_ink(TITLE_F, l1, TITLE_PT, TITLE_H)[4] - _ink(TITLE_F, l2, TITLE_PT, TITLE_H)[4])
            best = min(best or (d, l1, l2), (d, l1, l2))
        out += [_center(TITLE_F, best[1], TITLE_PT, 125.43, 16.8, TITLE_H), _center(TITLE_F, best[2], TITLE_PT, 125.43, 28.3, TITLE_H)]
    # 눈금 — 0~40 이면 템플릿 그대로, 아니면 새로 (오른쪽 끝 20.96 · 값 줄 가운데)
    if top == 40 and not SHRINK: out += paths[2:7]
    else:
        for v in range(0, top + 1, 10):
            L, R, T, B, _ = _ink('Tinos-Regular.ttf', str(v), TICK_PT); y = A0 - v * unit
            out.append(_path('Tinos-Regular.ttf', str(v), TICK_PT, 20.96 - R, y + 1.4 + (T + B) / 2))   # 잉크 가운데 = 값 줄 + 1.4 (템플릿)
    아래 = [paths[7]]                                                     # (Country) · 나라 이름 = 축 아래 — 줄인 만큼 올림
    names = [d[0] for d in data]
    if names == T_NAMES: 아래 += paths[8:13]
    else:
        for (x0, x1), nm in zip(xs, names):
            T = _ink('Tinos-Regular.ttf', nm, NAME_PT)[2]
            아래.append(_center('Tinos-Regular.ttf', nm, NAME_PT, (x0 + x1 + BW) / 2, 175.92 + T))
    out.append(f'<g transform="translate(0 {-SHRINK})">' + ''.join(아래) + '</g>')
    # 값 숫자 — 간격 규칙
    for i, (x, y, v, fill, h) in enumerate(bars):
        L, R, T, B, adv = _ink('Tinos-Regular.ttf', v, VAL_PT)
        base = y - GAP_TOP + (B if B < 0 else 0)
        lx = x + BW / 2 - (L + R) / 2
        nb = bars[i + 1] if i % 2 == 0 else bars[i - 1]
        if nb[1] < base:                                                 # 옆 막대가 글자 높이에 있음
            if i % 2 == 0: lx = min(lx, nb[0] - GAP_SIDE - R)
            else: lx = max(lx, nb[0] + BW + GAP_SIDE - L)
        out.append(_path('Tinos-Regular.ttf', v, VAL_PT, lx, base))
    L, R, *_ = _ink('Tinos-Regular.ttf', str(top), TICK_PT)            # (%) = 맨 위 눈금 숫자 바로 위 가운데 (1차 수정 피드백 T4-05, 12/8)
    dx = (20.96 - (R - L) / 2) - PCT_CX                                  # 눈금 숫자 오른쪽 끝 20.96 · 템플릿 (%) 잉크 가운데 PCT_CX
    out.append(f'<g transform="translate({dx:.3f} 0)">{paths[23]}</g>')  # (%)
    for sx, s in zip((189.23, 218.65), series):                          # 범례 글 = 네모 가운데 높이 (1차 피드백 T3-21 — 템플릿 글은 1 pt 아래)
        _, _, T, B, _ = _ink('Tinos-Regular.ttf', s, LEG_PT); out.append(_path('Tinos-Regular.ttf', s, LEG_PT, sx, LEG_CY + (T + B) / 2))
    head = src.split('<rect')[0]
    if SHRINK: head = head.replace('height="206"', f'height="{math.ceil(205.512 - SHRINK)}"').replace('viewBox="0 0 251 206"', f'viewBox="0 0 251 {math.ceil(205.512 - SHRINK)}"')
    return head + '\n'.join(out) + '\n</svg>\n'
