#!/usr/bin/env python3
"""나란히 그림 — 원본 쪽 | 우리 조판 쪽 (재단선 안끼리, 같은 배율).

쓰는 법: python3 도구/naranhi.py <판: 문제지|해설> <우리.pdf> <원본 쪽 시작> <우리 쪽 시작> <쪽 수> [--dpi 60] [--out _work/그림/나란히]
- 원본 = SYNC 인쇄 PDF (문제지 = 학생용, 해설 = 정답) 의 TrimBox, 우리 = 도련 3 mm 를 잘라 낸 재단 안
- 쪽마다 한 장 + 전체 한 장 (모아 보기)
"""
import os, sys, argparse
import fitz

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
SRC = ne_paths.at('자료/SYNC_원본/독해15회/PDF/내지P/인쇄용/수능 SYNC 실전 독해 모의고사 15회_')
MM = 72 / 25.4


def trim_pix(pg, dpi, ours):
    if ours:
        r = pg.rect
        clip = fitz.Rect(r.x0 + 3 * MM, r.y0 + 3 * MM, r.x1 - 3 * MM, r.y1 - 3 * MM)
    else:
        clip = pg.trimbox
    return pg.get_pixmap(dpi=dpi, clip=clip)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('판'); ap.add_argument('ours'); ap.add_argument('src0', type=int); ap.add_argument('our0', type=int); ap.add_argument('n', type=int)
    ap.add_argument('--dpi', type=int, default=60); ap.add_argument('--out', default=ne_paths.at('_work/그림/나란히'))
    ap.add_argument('--빈쪽', type=int, default=0, help='우리 쪽에만 있는 앞쪽 수 (임시 회 표지)')
    a = ap.parse_args()
    S = fitz.open(SRC + ('내지(최종)학생용.pdf' if a.판 == '문제지' else '정답(최종).pdf'))
    O = fitz.open(a.ours)
    os.makedirs(a.out, exist_ok=True)
    pairs = []
    for k in range(a.n):
        si, oi = a.src0 - 1 + k, a.our0 - 1 + k + a.빈쪽
        if si >= len(S) or oi >= len(O):
            break
        sp, op = trim_pix(S[si], a.dpi, False), trim_pix(O[oi], a.dpi, True)
        pairs.append((si + 1, oi + 1, sp, op))
    W, H, G = pairs[0][2].width, pairs[0][2].height, 12
    # 쪽마다
    for s, o, sp, op in pairs:
        doc = fitz.open()
        pg = doc.new_page(width=W * 2 + G * 3, height=H + 30)
        pg.insert_text((G, 18), f'SYNC original p.{s}', fontsize=11, fontname='helv')
        pg.insert_text((W + G * 2, 18), f'ours (engine) sheet {o}', fontsize=11, fontname='helv')
        pg.insert_image(fitz.Rect(G, 26, G + W, 26 + H), pixmap=sp)
        pg.insert_image(fitz.Rect(W + G * 2, 26, W * 2 + G * 2, 26 + H), pixmap=op)
        pg.draw_rect(fitz.Rect(G, 26, G + W, 26 + H), color=(.6, .6, .6), width=.5)
        pg.draw_rect(fitz.Rect(W + G * 2, 26, W * 2 + G * 2, 26 + H), color=(.6, .6, .6), width=.5)
        pg.get_pixmap(dpi=72).save(os.path.join(a.out, f'{a.판}_{s:03d}.png'))
    print(a.out, len(pairs), '장')


if __name__ == '__main__':
    main()
