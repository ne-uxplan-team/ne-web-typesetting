#!/usr/bin/env python3
"""문항 나란히 — 디자이너 PDF 와 우리 조판 PDF 에서 같은 번호 문항 (= 같은 종류 요소: 편지 · 도표 · 안내문 · 빈칸 · 순서 · 요약 · 장문 …) 을 잘라 한 장에 나란히.
원고가 달라 줄바꿈은 견주지 않음 — 간격 · 크기 · 자리 · 상자 · 표시를 눈으로 견줌 (2026-11-17 1회 완성).

쓰는 법: python3 도구/naranhi_munhang.py <디자이너 PDF> <우리 PDF> <결과 PDF> [왼 이름] [오른 이름]
문항 자리 = 번호 글 ('18.' 나눔명조 굵게 13~15 pt) 기준선 − 8 mm 부터 같은 단 다음 번호 (또는 단 아래 275 mm) 까지. 묶음 지시 · 묶음 지문은 첫 문항에 붙임 (묶음 머리 '[41~42]' 부터).
"""
import sys, re
import fitz

MM = 25.4 / 72
K = 72 / 25.4


def places(path):
    d = fitz.open(path); out = {}
    for i, pg in enumerate(d):
        ox = (pg.rect.width * MM - 225) / 2; oy = (pg.rect.height * MM - 300) / 2
        S = [s for b in pg.get_text('dict')['blocks'] for l in b.get('lines', []) for s in l['spans']]
        heads = []
        for s in S:
            t = s['text'].strip(); y = s['origin'][1] * MM - oy; x = s['bbox'][0] * MM - ox
            c = 0 if x < 112 else 1
            m = re.fullmatch(r'(\d{2})\.', t)
            if m and 'ExtraBold' in s['font'] and 13 <= s['size'] <= 15: heads.append((c, y, int(m.group(1))))
            g = re.match(r'\[(\d{2})\s*[~～]\s*\d{2}\]', t)
            if g: heads.append((c, y, 'g' + g.group(1)))
        heads.sort(key=lambda h: (h[0], h[1]))
        for k, (c, y, q) in enumerate(heads):
            nxt = next((h[1] for h in heads[k + 1:] if h[0] == c), 278)
            out.setdefault(q, []).append((i, c, y - 8, nxt - 8 if nxt < 278 else 278, ox, oy))
    return d, out


def main(a, b, dst, la='디자이너 PDF', lb='우리 조판'):
    A, PA = places(a); B, PB = places(b)
    D = fitz.open(); W, H = 420 * K, 297 * K                         # A3 가로 한 장에 둘
    font = fitz.Font('cjk')
    for q in [x for x in sorted(set(PA) & set(PB), key=lambda x: int(str(x).lstrip('g')) - (0.5 if str(x).startswith('g') else 0))]:
        pg = D.new_page(width=W, height=H)
        tw = fitz.TextWriter(pg.rect); tw.append((12 * K, 10 * K), f"{str(q).replace('g', '묶음 ')}{'' if str(q).startswith('g') else '번'}  —  왼: {la} · 오른: {lb}", font=font, fontsize=11); tw.write_text(pg)
        hh = max(P[q][0][3] - P[q][0][2] for P in (PA, PB))               # 두 쪽 같은 배율 — 더 긴 쪽 높이로 자름
        for side, (doc, P) in enumerate(((A, PA), (B, PB))):
            i, c, y0, y1, ox, oy = P[q][0]; y1 = min(y0 + hh, 278)
            src = doc[i]; even = (src.rect.width * MM - 225) / 2
            x0 = (18 if (c == 0) else 111.5) + ox - (0 if True else 0)
            clip = fitz.Rect((x0 - 2) * K, (y0 + oy) * K, (x0 + 98) * K, (y1 + oy) * K)
            box = fitz.Rect((10 + side * 205) * K, 16 * K, (10 + side * 205 + 200) * K, 16 * K + min(274, 2 * hh) * K)   # 2배 (넘으면 쪽 높이까지)
            pg.show_pdf_page(box, doc, i, clip=fitz.Rect(clip.x0, clip.y0, clip.x1, clip.y0 + hh * K), keep_proportion=True)
            pg.draw_rect(box, color=(.8, .8, .8), width=0.3)
    D.save(dst)
    print(dst, len(D), '쪽')


if __name__ == '__main__':
    main(*sys.argv[1:])
