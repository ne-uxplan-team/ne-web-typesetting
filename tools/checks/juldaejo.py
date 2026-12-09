#!/usr/bin/env python3
"""줄 대조 — 원본 쪽 ↔ 우리 쪽, 영어 줄 첫 낱말이 같은 비율 (줄 나눔 일치율) + 줄 수.

쓰는 법: python3 도구/juldaejo.py <판: 문제지|해설> <우리.pdf> <원본 첫 쪽> <우리 첫 쪽(1부터)> <쪽 수>
쪽마다 줄 자리는 비교하지 않고 '그 쪽에 있는 영어 줄들의 첫 낱말 묶음'만 견준다 (단 · 문항 자리가 같은지는 쪽 틀이 정함).
"""
import os, re, sys
import fitz
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ → 두 칸 위, 2026-12-02)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
SRC = ne_paths.at('자료/SYNC_원본/독해15회/PDF/내지P/인쇄용/수능 SYNC 실전 독해 모의고사 15회_')


KO = os.environ.get('JUL_KO') == '1'          # 한글 줄 (첫 네 글자) 로 견줌


def heads(pg, ours):
    clip = pg.rect if ours else pg.trimbox
    out = []
    for b in pg.get_text('dict', clip=clip)['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if KO:
                t2 = re.sub(r'^[\d①-⑤\s\t.]+', '', t)                   # 줄 머리 번호 · 원문자는 빼고
                if len(t2) > 8 and re.match(r'[가-힣]', t2):
                    out.append(re.sub(r'\s', '', t2)[:4])
                continue
            m = re.match(r"[“‘(]?([A-Za-z][A-Za-z’'-]{2,})", t)
            if m and len(t) > 25:
                out.append(m.group(1))
    return out


def main(pan, ours, s0, o0, n):
    S = fitz.open(SRC + ('내지(최종)학생용.pdf' if pan == '문제지' else '정답(최종).pdf'))
    O = fitz.open(ours)
    tot = same = 0
    for k in range(int(n)):
        si, oi = int(s0) - 1 + k, int(o0) - 1 + k
        if si >= len(S) or oi >= len(O):
            break
        a, b = heads(S[si], False), heads(O[oi], True)
        from collections import Counter
        ca, cb = Counter(a), Counter(b)
        m = sum((ca & cb).values())
        tot += len(a); same += m
        print(f'원본 {si+1}쪽 ↔ 우리 {oi+1}째: 영어 줄 {len(a)} ↔ {len(b)} · 첫 낱말 같음 {m} ({m/max(1,len(a))*100:.0f}%)')
    print(f'합: {same}/{tot} = {same/max(1,tot)*100:.1f}%')


if __name__ == '__main__':
    main(*sys.argv[1:])
