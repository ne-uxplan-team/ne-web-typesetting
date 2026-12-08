#!/usr/bin/env python3
"""회차 흐름 — 인쇄 PDF 에서 쪽마다 단 · 문항 번호 · 지면 유형을 읽는다.

쓰는 법:  python3 도구/pdf_heureum.py <책: sync|cedu|pyeong> <PDF> <결과.json> [쪽범위]
문항 번호는 책마다 정한 서체 · 크기로 찾는다 (아래 BOOKS). 좌표는 재단선 왼쪽 위 기준 mm.
"""
import sys, re, json
import fitz

PT2MM = 25.4 / 72

BOOKS = {
    # 수능 SYNC: #문제 번호 (DIN Pro Bold 19pt), 재단 = PDF TrimBox
    'sync': {'qfont': r'DINPro-Bold', 'qsize': (18.5, 19.5), 'qtext': r'^(\d{2})\s*$',
             'origin': 'trimbox', 'width_mm': 225, 'hoe': {'font': r'PyeongChang-Bold', 'size': (39, 40.5)}},
    # 쎄듀 수능실감: AGaramondPro-BoldItalic 16pt '18.', 재단 = 재단선 표시 (-1.68, -1.68) 쪽 좌표 — PDF 상자 값과 다름
    'cedu': {'qfont': r'AGaramondPro-BoldItalic', 'qsize': (15.5, 16.5), 'qtext': r'^(\d{2})\.\s*$',
             'origin': (-1.68, -1.68), 'width_mm': 227,
             'inner_page': {'font': r'AGaramondPro-Bold$', 'size': (29, 31)}, 'hoe': {'font': r'OTMGothicB', 'size': (21, 22), 'text': r'제\s*(\d+)\s*회'}},
    # 평가원 문제지 (A3 4단 꼴 — 참고)
    'pyeong': {'qfont': r'.*', 'qsize': (0, 0), 'qtext': r'^(\d{2})\.\s*$', 'origin': (0, 0), 'width_mm': 297, 'hoe': None},
}

TYPES = [  # (유형, 발문 낱말) — 앞에서부터 처음 맞는 것
    ('목적', r'목적'), ('심경', r'심경|심정'), ('주장', r'주장'), ('함축', r'밑줄 친.*의미'),
    ('요지', r'요지'), ('주제', r'주제'), ('제목', r'제목'), ('도표', r'도표|그래프'),
    ('안내문', r'안내문'), ('내용일치', r'내용과 일치|일치하지 않는'), ('어법', r'어법'),
    ('어휘', r'낱말의 쓰임|낱말로 가장|쓰임이 적절'), ('요약', r'요약'), ('빈칸', r'빈칸'), ('무관', r'관계 ?없는'),
    ('순서', r'순서'), ('삽입', r'들어가기에'),
    ('지칭', r'가리키는 대상'), ('내용일치', r'윗글에 관한 내용'), ('장문', r'물음에 답하시오'),
]
BUNDLE = re.compile(r'\[\s*(\d{2})\s*[~～∼〜]\s*(\d{2})\s*\]')


def kind(prompt):
    for k, pat in TYPES:
        if re.search(pat, prompt):
            return k
    return '?'


def near_text(lines, x, y, mid, width, me):
    """번호 오른쪽 · 같은 단 · 아래 9mm 안 글 (재단 안 본문 폭 안만, 회 띠 빼기)."""
    near = sorted([(yy, xx, t['text']) for xx, yy, t in lines
                   if x < xx < width - 15 and (xx < mid) == (x < mid) and -2 < yy - y < 11.5 and t is not me],
                  key=lambda r: (round(r[0]), r[1]))
    return ''.join(t for _, _, t in near).replace('\x07', '').replace('\t', ' ')[:160].strip()


def spans(pg):
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if s['text'].strip():
                    yield s


def main(book, path, out, rng=None):
    cfg = BOOKS[book]
    doc = fitz.open(path)
    lo, hi = (1, len(doc)) if not rng else (int(x) for x in rng.split('-'))
    pages = []
    pages_bundles_all = []
    for i in range(lo - 1, hi):
        pg = doc[i]
        if cfg['origin'] == 'trimbox':
            ox, oy = pg.trimbox.x0, pg.trimbox.y0
        else:
            ox, oy = cfg['origin']
        mid = cfg['width_mm'] / 2
        allsp = list(spans(pg))
        lines = []
        for s in allsp:
            x, y = (s['bbox'][0] - ox) * PT2MM, (s['bbox'][1] - oy) * PT2MM
            lines.append((x, y, s))
        qs, bundles, hoe = [], [], None
        for x, y, s in lines:
            if re.search(cfg['qfont'], s['font']) and cfg['qsize'][0] <= s['size'] <= cfg['qsize'][1]:
                m = re.match(cfg['qtext'], s['text'])
                if m:
                    # 발문 = 같은 단, 번호 줄 아래위 8mm 안 글 (번호 오른쪽)
                    col = 'L' if x < mid else 'R'
                    prompt = near_text(lines, x, y, mid, cfg['width_mm'], s)
                    qs.append({'q': int(m.group(1)), 'col': col, 'x': round(x, 1), 'y': round(y, 1),
                               'type': kind(prompt), 'prompt': prompt.strip()})
            h = cfg.get('hoe')
            if h and re.search(h['font'], s['font']) and h['size'][0] <= s['size'] <= h['size'][1]:
                mh = re.search(h.get('text', r'(\d+)'), s['text'])
                if mh:
                    hoe = int(mh.group(1))
        # 묶음 지시문은 줄 단위로 ('[', '31', '~', '34', ']' 조각이 나뉜 책이 있음)
        for b in pg.get_text('dict')['blocks']:
            for l in b.get('lines', []):
                lt = ''.join(t['text'] for t in l['spans'])
                mb = BUNDLE.search(lt)
                if mb and int(mb.group(1)) >= 18 and l['spans']:
                    x, y = (l['bbox'][0] - ox) * PT2MM, (l['bbox'][1] - oy) * PT2MM
                    bp = (lt[mb.end():] + ' ' + near_text(lines, x + 12, y, mid, cfg['width_mm'], None)).strip()
                    bundles.append({'from': int(mb.group(1)), 'to': int(mb.group(2)), 'col': 'L' if x < mid else 'R',
                                    'y': round(y, 1), 'prompt': bp[:160], 'type': kind(bp)})
        # 회 안 쪽 번호 (시험지형: 쪽 위 바깥 큰 숫자) — 책마다 서체 · 크기
        inner = None
        ip = cfg.get('inner_page')
        if ip:
            for x, y, s in lines:
                if re.search(ip['font'], s['font']) and ip['size'][0] <= s['size'] <= ip['size'][1] and y < 30 \
                        and re.fullmatch(r'\s*\d{1,2}\s*', s['text']):
                    inner = int(s['text'])
        qs.sort(key=lambda r: (r['col'], r['y']))
        pages_bundles_all.extend(bundles)
        alltext = ' '.join(s['text'] for s in allsp)
        ref = re.search(r'정답 및 해설\s*p\.\s*(\d+)', alltext)
        pages.append({'page': i + 1, 'hoe_mark': hoe, 'inner_page': inner, 'qs': qs, 'bundles': bundles,
                      'answer_ref': int(ref.group(1)) if ref else None,
                      'n_chars': len(alltext)})
    # 묶음 지시문 [31~34] 등의 유형을 그 안 문항에 (발문이 따로 없는 문항만)
    cur_b = []
    for p in pages:
        for b in p['bundles']:
            cur_b = [x for x in cur_b if not (x['from'] <= b['from'] <= x['to'])] + [b]
        for q in p['qs']:
            for b in cur_b:
                if b['from'] <= q['q'] <= b['to']:
                    q['bundle'] = f"{b['from']}~{b['to']}"
                    if q['type'] == '?':
                        q['type'] = b['type']
    # 회 나누기: 회 표시가 있는 쪽부터 다음 표시 전까지
    cur = None
    for p in pages:
        if p['hoe_mark']:
            cur = p['hoe_mark']
        p['hoe'] = cur
    json.dump({'book': book, 'pdf': path, 'pages': pages}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(out, len(pages), '쪽')


if __name__ == '__main__':
    main(*sys.argv[1:])
