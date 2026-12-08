#!/usr/bin/env python3
"""교사용 ↔ 학생용 PDF 대조 — 쪽마다 다른 글자 · 별색(Separation) 이름.

쓰는 법: python3 -I 도구/pdf_gyosa_daejo.py <학생용.pdf> <교사용.pdf> [결과.json]
"""
import sys, json, re
import fitz


def all_separations(doc):
    out = {}
    for x in range(1, doc.xref_length()):
        try:
            o = doc.xref_object(x)
        except Exception:
            continue
        for m in re.finditer(r'/Separation\s*/([^\s/\[\]]+)', o):
            out[m.group(1)] = out.get(m.group(1), 0) + 1
    return out


def words(pg):
    t = pg.trimbox  # 재단 안쪽만 (슬러그의 파일 이름 · 시각 빼기)
    return [(round(w[0], 1), round(w[1], 1), w[4]) for w in pg.get_text('words')
            if t.x0 <= w[0] and w[2] <= t.x1 and t.y0 <= w[1] and w[3] <= t.y1]


def main(a, b, out=None):
    A, B = fitz.open(a), fitz.open(b)
    rows = []
    for i in range(min(len(A), len(B))):
        wa, wb = set(w[2] for w in words(A[i])), [w for w in words(B[i])]
        ca = {}
        for w in words(A[i]):
            ca[w[2]] = ca.get(w[2], 0) + 1
        extra = []
        for w in wb:
            if ca.get(w[2], 0) > 0:
                ca[w[2]] -= 1
            else:
                extra.append(w)
        missing = [k for k, v in ca.items() for _ in range(v)]
        if extra or missing:
            rows.append({'page_index': i + 1, 'teacher_only': [e[2] for e in extra][:40],
                         'teacher_only_pos': [e[:2] for e in extra][:5], 'student_only': missing[:20]})
    # 별색 '교사용'(Separation) 이 쓰인 쪽
    spot_pages = []
    for i in range(len(B)):
        cs = B[i].get_contents()
        names = set()
        for x in B.get_page_xobjects(i):
            names.add(x[1])
        if '/CS' in ''.join(B.xref_object(B[i].xref)) or True:
            o = B.xref_object(B[i].xref)
            r = B.xref_get_key(B[i].xref, 'Resources')
            if 'B1#B3#BB#E7#BF#EB' in o or 'B1#B3#BB#E7#BF#EB' in str(r):
                spot_pages.append(i + 1)
    res_spot = spot_pages
    res = {'teacher_spot_pages_direct': res_spot, 'student_separations': all_separations(A), 'teacher_separations': all_separations(B),
           'pages_differ': len(rows), 'rows': rows}
    if out:
        json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('별색 학생', res['student_separations'], '교사', res['teacher_separations'])
    print('글자가 다른 쪽', len(rows))
    for r in rows[:12]:
        print(r['page_index'], r['teacher_only'][:15], r['teacher_only_pos'][:2], '| 학생만', r['student_only'][:5])


if __name__ == '__main__':
    main(*sys.argv[1:])
