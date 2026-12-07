#!/usr/bin/env python3
"""선지 칸 재기 — 인쇄 PDF 에서 문항마다 선지를 몇 열로 놓았는지 (1 · 2 · 5열) 와 가장 긴 선지 폭 · 단 폭을 잰다 → 열 고르는 기준 (2026-11-17, 기준 = 쎄듀).

쓰는 법: python3 도구/pdf_seonji.py <PDF> [쪽범위 9-40]  → 문항마다 {열, 가장 긴 선지 폭 mm, 단 폭 mm, 비율} + 열마다 비율 범위 · 경계
- 선지 = ①~⑤ 로 시작하는 글 조각부터 그 줄에서 다음 원문자 앞까지 (한 줄에 원문자 둘 = 2열, 셋 넘게 = 5열, 하나 = 1열)
- 선지 폭 = 원문자 왼끝 → 그 선지 글 오른끝 (두 줄 선지는 1열 · '두 줄' 표시)
- 단 폭 = 그 쪽 그 단의 글 줄 왼끝 가장 작은 값 → 오른끝 가장 큰 값 (양끝 맞춘 지문 줄)
"""
import sys, re, json, statistics as ST
import fitz

MM = 25.4 / 72
C = '①②③④⑤'


def lines(pg):
    L = []
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            sp = [s for s in l['spans'] if s['text'].strip()]
            if sp: L.append(sp)
    # 같은 기준선 · 같은 단 조각을 한 줄로
    S = sorted([s for l in L for s in l], key=lambda s: (round(s['origin'][1]), s['bbox'][0]))
    W = pg.rect.width
    rows = []
    for s in S:
        c = 0 if s['bbox'][0] < W / 2 else 1
        if rows and rows[-1]['c'] == c and abs(rows[-1]['y'] - s['origin'][1]) < 1.2:
            rows[-1]['s'].append(s)
        else:
            rows.append({'c': c, 'y': s['origin'][1], 's': [s]})
    for r in rows: r['s'].sort(key=lambda s: s['bbox'][0])
    return rows


def pieces(row):
    """줄 → 원문자로 나눈 선지 조각 [(번호, x0, x1)]"""
    out, cur = [], None
    for s in row['s']:
        t = s['text']
        for i, ch in enumerate(t):
            if ch in C:
                if cur: out.append(cur)
                # 글자 자리 어림: 조각 안 비율
                x = s['bbox'][0] + (s['bbox'][2] - s['bbox'][0]) * i / max(1, len(t))
                cur = [C.index(ch) + 1, x, x]
        if cur: cur[2] = max(cur[2], s['bbox'][2])
    if cur: out.append(cur)
    return out


def measure(path, rng=None):
    d = fitz.open(path); a, b = rng or (1, len(d)); res = []
    for i in range(a - 1, min(b, len(d))):
        pg = d[i]; R = lines(pg)
        colw = {}
        for c in (0, 1):
            body = [r for r in R if r['c'] == c and len(''.join(s['text'] for s in r['s'])) > 40]
            if body: colw[c] = (max(r['s'][-1]['bbox'][2] for r in body) - min(r['s'][0]['bbox'][0] for r in body)) * MM
        k = 0
        while k < len(R):
            r = R[k]; p = pieces(r)
            if p and p[0][0] == 1 and abs(p[0][1] - r['s'][0]['bbox'][0]) < 3:          # ① 로 시작하는 줄 = 선지 묶음 시작
                grp, rows, j = [], [], k
                while j < len(R) and len(grp) < 5 and R[j]['c'] == r['c']:
                    q = pieces(R[j])
                    if q and q[0][0] == len(grp) + 1:
                        grp += q; rows.append(len(q))
                    elif grp and not q:                                                # 두 줄 선지 뒤 줄
                        grp[-1][2] = max(grp[-1][2], R[j]['s'][-1]['bbox'][2]); rows.append(0)
                    else: break
                    j += 1
                if len(grp) == 5 and r['c'] in colw:
                    n = max(rows); 열 = 1 if n == 1 else 2 if n == 2 else 5 if n >= 3 else 1
                    w = max(x1 - x0 for _, x0, x1 in grp) * MM
                    res.append({'쪽': i + 1, '열': 열, '가장 긴 선지': round(w, 1), '단 폭': round(colw[r['c']], 1), '비율': round(w / colw[r['c']], 3), '두 줄': 0 in rows})
                k = j; continue
            k += 1
    by = {}
    for x in res:
        if not x['두 줄']: by.setdefault(x['열'], []).append(x['비율'])
    summ = {f'{k}열': {'수': len(v), '가장 작은': min(v), '가장 큰': max(v), '가운데': round(ST.median(v), 3)} for k, v in sorted(by.items())}
    return {'문항': res, '열마다 (한 줄 선지만)': summ, '두 줄 선지 (1열)': sum(1 for x in res if x['두 줄'])}


if __name__ == '__main__':
    rng = tuple(int(x) for x in sys.argv[2].split('-')) if len(sys.argv) > 2 else None
    out = measure(sys.argv[1], rng)
    print(json.dumps({k: v for k, v in out.items() if k != '문항'}, ensure_ascii=False, indent=1))
