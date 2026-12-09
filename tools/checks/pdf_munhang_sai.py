#!/usr/bin/env python3
"""문항 사이 재기 — 인쇄 PDF 에서 같은 단 안 '앞 문항 마지막 줄 → 다음 문항 머리' 간격 (글자 기준, 디자인틀 1차 간격 규칙과 같은 잣대 · readme G14).

쓰는 법: python3 도구/pdf_munhang_sai.py <책: sync|cedu|pyeong|master> <PDF> [쪽범위 예: 1-40]
앞 줄이 선지 (①~⑤ 로 시작하는 글이 있는 줄) 일 때만. 잰 값 (mm) = 다음 문항 머리 줄들 가운데 가장 높은 대문자 윗선 − 앞 줄 기준선.
대문자 윗선 = 기준선 − 0.66 × 글자 크기 (도구/pdf_janghmun.py 와 같은 어림 — 참고 PDF 서체 파일이 없음)
문항 번호는 pdf_heureum.py 의 BOOKS (서체 · 크기 · 글 꼴) 로 찾음. master = 디자인틀 1차 인쇄 PDF (나눔명조 ExtraBold 14 '18.')
"""
import sys, re, json, statistics, os
import fitz

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pdf_heureum import BOOKS

MM = 25.4 / 72
CAP = 0.66
BOOKS = dict(BOOKS, master={'qfont': r'Nanum', 'qsize': (13.5, 14.5), 'qtext': r'^(\d{2})\.\s*$'})


def spans(pg):
    out = []
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if s['text'].strip(): out.append(s)
    return out


def measure(pg, B):
    S = spans(pg)
    lo, hi = B['qsize']
    Q = [s for s in S if re.match(B['qtext'], s['text'].strip()) and re.search(B['qfont'], s['font']) and (hi == 0 or lo <= s['size'] <= hi)]
    if not Q: return []
    xs = sorted({round(q['bbox'][0] / (10 / MM)) for q in Q})          # 단 = 번호 왼끝 무리 (10 mm)
    res = []
    for q in Q:
        x0 = q['bbox'][0]; k = xs.index(round(x0 / (10 / MM)))
        right = xs[k + 1] * 10 / MM - 3 / MM if k + 1 < len(xs) else pg.rect.width
        qb = q['origin'][1]
        col = [s for s in S if x0 - 3 / MM <= s['bbox'][0] < right]
        head = [s for s in col if abs(s['origin'][1] - qb) < 3 / MM]
        top = min(s['origin'][1] - CAP * s['size'] for s in head)
        prev = [s for s in col if s['origin'][1] < top - 0.5 and s['origin'][1] > 45 / MM]   # 쪽 머리 아래만
        if not prev: continue
        p = max(prev, key=lambda s: s['origin'][1])
        if not any(re.match(r'^[①-⑤]', s['text'].strip()) for s in col if abs(s['origin'][1] - p['origin'][1]) < 1.5): continue   # 앞 줄 = 선지 줄만 (G14 선지 → 다음 발문)
        gap = (top - p['origin'][1]) * MM
        if 0 < gap < 120: res.append({'문항': q['text'].strip().rstrip('.'), '사이': round(gap, 2), '앞줄': p['text'].strip()[:24]})
    return res


def main(book, pdf, rng=None):
    d = fitz.open(pdf); B = BOOKS[book]
    a, b = (int(x) for x in rng.split('-')) if rng else (1, len(d))
    rows = []
    for i in range(a - 1, min(b, len(d))):
        for r in measure(d[i], B): rows.append({'쪽': i + 1, **r})
    v = [r['사이'] for r in rows]
    print(json.dumps({'책': book, '수': len(v), '가장 좁은': min(v) if v else None, '가운데': round(statistics.median(v), 2) if v else None,
                      '좁은 5': sorted(rows, key=lambda r: r['사이'])[:5]}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
