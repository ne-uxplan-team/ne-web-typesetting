#!/usr/bin/env python3
"""장문 (A)~(D) 상자 재기 — 인쇄 PDF 에서 (A)~(D) 표기와 그 아래 상자의 간격 (글자 기준, 디자인틀 1차 간격 규칙과 같은 잣대).

쓰는 법: python3 도구/pdf_janghmun.py <PDF> [최대쪽수=4]   → 쪽마다 상자 수 · 값 (mm) · JSON 한 줄
잰 값 (mm):
  표기→상자   = (A) 표기 줄 기준선 → 그 아래 상자 위 선        (규칙 G10)
  상자→표기   = 상자 아래 선 → 다음 표기 대문자 윗선           (규칙 G11)
  안_위       = 상자 위 선 → 상자 안 첫 줄 대문자 윗선
  안_아래     = 상자 안 마지막 줄 기준선 → 상자 아래 선
  상자→상자   = 표기 없이 이어진 상자 사이 (선 → 선)
대문자 윗선 = 기준선 − 0.66 × 글자 크기 (Times · Tinos 계열 어림 — 평가원 · 쎄듀 서체 파일이 없어 0.66 으로 둠)
"""
import sys, re, json, statistics
import fitz

MM = 25.4 / 72
CAP = 0.66
LBL = re.compile(r'^\(([A-D])\)$')


def boxes(pg):
    out = []
    for d in pg.get_drawings():
        r = d['rect']
        if d.get('color') is not None and 60 / MM < r.width < 120 / MM and r.height > 8 / MM:   # 선 있는 넓은 사각형 = 상자 (단 폭 가까이 — 쪽 테두리는 뺌)
            out.append(r)
    out.sort(key=lambda r: (round(r.x0), r.y0))
    return out


def lines(pg):
    L = []
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if t:
                s = l['spans'][0]
                L.append({'t': t, 'x0': l['bbox'][0], 'x1': l['bbox'][2], 'base': s['origin'][1], 'size': s['size']})
    return L


def rules(pg):
    """가로 선 (상자 위 · 아래 선) — 참고 PDF (SYNC · 쎄듀 · 평가원) 는 상자를 위 · 아래 가로 선 두 줄로 그림"""
    out = []
    for d in pg.get_drawings():
        r = d['rect']
        if d.get('color') is not None and r.height < 1.5 and r.width > 60 / MM and len(d['items']) == 1:
            out.append(r)
    return sorted(out, key=lambda r: r.y0)


def boxes_from_rules(pg, L):
    """표기마다: 표기 아래 가장 가까운 가로 선 = 상자 위, 그다음 선 = 상자 아래"""
    R, B = rules(pg), []
    for l in L:
        if not LBL.match(l['t']): continue
        col = [r for r in R if r.x0 - 2 <= l['x0'] <= r.x1 and r.y0 > l['base']]
        if len(col) < 2 or col[0].y0 - l['base'] > 12 / MM: continue
        top = col[0]; bot = next((r for r in col[1:] if any(top.y0 < x['base'] < r.y0 and r.x0 - 1 <= x['x0'] for x in L)), None)
        if bot: B.append(fitz.Rect(top.x0, top.y0, top.x1, bot.y0))
    return B


def measure(pg):
    L = lines(pg)
    B = boxes(pg) + boxes_from_rules(pg, L)   # 사각형 상자 + 가로 선 두 줄 상자
    res = []
    for r in B:
        inside = [l for l in L if r.x0 - 1 <= l['x0'] and l['x1'] <= r.x1 + 1 and r.y0 < l['base'] < r.y1]
        above = [l for l in L if LBL.match(l['t']) and r.x0 - 2 <= l['x0'] <= r.x1 and l['base'] < r.y0 and r.y0 - l['base'] < 12 / MM]
        below = [l for l in L if LBL.match(l['t']) and r.x0 - 2 <= l['x0'] <= r.x1 and l['base'] > r.y1 and l['base'] - r.y1 < 15 / MM]
        nxt = [b for b in B if b is not r and abs(b.x0 - r.x0) < 2 and 0 <= b.y0 - r.y1 < 15 / MM]
        if not inside: continue
        f, z = min(inside, key=lambda l: l['base']), max(inside, key=lambda l: l['base'])
        v = {'안_위': (f['base'] - CAP * f['size'] - r.y0) * MM, '안_아래': (r.y1 - z['base']) * MM}
        if above: a = max(above, key=lambda l: l['base']); v['표기→상자'] = (r.y0 - a['base']) * MM; v['표기'] = a['t']
        if below: b = min(below, key=lambda l: l['base']); v['상자→표기'] = (b['base'] - CAP * b['size'] - r.y1) * MM
        if nxt and not below: v['상자→상자'] = (min(b.y0 for b in nxt) - r.y1) * MM
        res.append({k: (round(x, 2) if isinstance(x, float) else x) for k, x in v.items()})
    return res


def main(pdf, n=4):
    d = fitz.open(pdf); found = []
    for i, pg in enumerate(d):
        t = pg.get_text()
        if not re.search(r'\(A\)', t) or not re.search(r'\(D\)', t): continue
        m = [x for x in measure(pg) if '표기' in x]
        if len(m) >= 2:
            found.append({'쪽': i + 1, '상자': m})
            if len(found) >= n: break
    print(json.dumps(found, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4)
