#!/usr/bin/env python3
"""SYNC 인쇄 PDF → BB 꼴 원고 JSON (패킷) — PDF판 입구 한 곳.

내신백신 v2 'PDF판 길'(만들기/pdf_part1.py · pdf_packet.py: 인쇄 PDF → 가상 BB 패킷)과 같은 생각: 샘플 BB JSON(11/13 예정)이
오기 전에, 인쇄 PDF 에서 원고를 되돌려 엔진을 먼저 돌린다. BB 스키마를 받으면 이 파일만 고친다 (엔진 · 포맷은 그대로).

쓰는 법:  python3 만들기/pdf_bb.py [--회 1]      → _work/원고/BB_SYNC_01.json (+ 그림/)
          python3 만들기/pdf_bb.py --본문 <본문.json> --해설 <정답 및 해설.json>   → _work/원고/BB_FINAL_01.json (★ JSON 입력, 2026-11-16 — 만들기/json_bb.py)
- 문제지 = 학생 PDF 회 쪽 (6~18) · 해설 = 정답 PDF 회 쪽 (2~12) — 쪽 범위는 _work/실측/흐름_sync.json 과 정답 PDF 회 머리에서
- 저작물(SYNC 지문 · 해설)이라 결과는 _work/ 에만 (git 밖)

패킷 꼴 (가정 — 문서/BB_가상스키마.md):
{ schema_version, artifact, source, set, items:[문항], groups:[묶음], answer_key{번호: 정답}, uncertainties:[] }
문항 { id, q_number, type, points, stem:[runs], group_ref, passage:[문단], choices:[{label, runs}], footnotes:[runs],
       answer, explanation:{문제 해설|오답 분석|해석|구문 해설|어휘|키워드 & 풀이 전략|한 문장 주제: [문단]}, type_tag }
문단 { kind: 문단|들여쓰기|가운데|표지|상자, box?: 편지|주어진 글|주어진 문장|요약문|지문, runs:[run] }
run  { text } · { text, i:true } · { text, b:true } · { text, u:true } · { blank: 길이mm, label? } · { tab:true }
"""
import os, re, sys, json, argparse
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
import fitz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
PDF = ne_paths.at('자료/SYNC_원본/독해15회/PDF/내지P/인쇄용/수능 SYNC 실전 독해 모의고사 15회_')
MM = 25.4 / 72
CIRC = '①②③④⑤'
INLINE = {'도표', '어법', '어휘', '무관', '삽입'}   # ①~⑤ 가 지문 안에 있는 유형 (선택지 줄 없음) — 유형은 _work/실측/흐름_sync.json
LABELS = ['문제 해설', '오답 분석', '해석', '구문 해설', '어휘', '키워드 & 풀이 전략', '한 문장 주제']


# ---------------------------------------------------------------- 글자 · 선 읽기
def hlines(pg, t):
    """가로 선 (밑줄 · 빈칸 · 상자 변) — mm"""
    out = []
    for d in pg.get_drawings():
        for it in d['items']:
            if it[0] == 'l':
                a, b = it[1], it[2]
                if abs(a.y - b.y) < 0.2 and abs(a.x - b.x) > 2:
                    out.append(((min(a.x, b.x) - t.x0) * MM, (max(a.x, b.x) - t.x0) * MM, (a.y - t.y0) * MM, d.get('width') or 0))
            elif it[0] == 're':
                r = it[1]
                if r.height * MM < 0.5 and r.width * MM > 2:
                    out.append(((r.x0 - t.x0) * MM, (r.x1 - t.x0) * MM, ((r.y0 + r.y1) / 2 - t.y0) * MM, r.height))
    return out


def boxes(pg, t):
    """테 있는 상자 (지문 상자 · 편지 틀 · 요약문 상자 · 도표 틀) — mm [x0,y0,x1,y1]"""
    out = []
    for d in pg.get_drawings():
        r = d['rect']
        w, h = r.width * MM, r.height * MM
        if d.get('color') is not None and 50 < w < 100 and h > 8 and r.x0 >= t.x0 and r.x1 <= t.x1:   # 단 폭 안 상자만 (재단 표시 · 회 머리 빼기)
            out.append([(r.x0 - t.x0) * MM, (r.y0 - t.y0) * MM, (r.x1 - t.x0) * MM, (r.y1 - t.y0) * MM, len(d['items'])])
    # 네 변이 따로 그려진 상자: 같은 폭 가로 선 두 개 + 세로 선
    hs = [l for l in hlines(pg, t) if 50 < l[1] - l[0] < 100]
    for a in hs:
        for b in hs:
            if b[2] - a[2] > 8 and abs(a[0] - b[0]) < 0.5 and abs(a[1] - b[1]) < 0.5:
                cand = [a[0], a[2], a[1], b[2], 4]
                if not any(abs(c[0] - cand[0]) < 1 and abs(c[1] - cand[1]) < 1 and abs(c[3] - cand[3]) < 1 for c in out):
                    # 사이에 다른 같은 폭 선이 없을 때만 (요약문: 지문 상자 · 요약 상자 둘)
                    if not any(a[2] < c[2] < b[2] and abs(c[0] - a[0]) < 0.5 and abs(c[1] - a[1]) < 0.5 for c in hs):
                        out.append(cand)
    return out


def page_lines(pg, mid):
    """쪽 → 줄 [{col, y(기준선 mm), x, items:[글자 | 빈칸]}] (같은 단 · 같은 기준선 줄은 합침)"""
    t = pg.trimbox
    raw = pg.get_text('rawdict', clip=t)
    HL = hlines(pg, t)
    rows = []
    for b in raw['blocks']:
        for l in b.get('lines', []):
            chars = []
            for s in l['spans']:
                for c in s['chars']:
                    ch = c['c']
                    if ch in '\x07\x08‌':
                        continue
                    x0, x1 = (c['bbox'][0] - t.x0) * MM, (c['bbox'][2] - t.x0) * MM
                    chars.append({'c': ch, 'x0': x0, 'x1': x1, 'base': (c['origin'][1] - t.y0) * MM,
                                  'font': s['font'], 'size': round(s['size'], 1), 'flags': s['flags'], 'color': s['color']})
            vis = [c for c in chars if c['c'].strip()]
            if not vis:
                continue
            y = sorted(c['base'] for c in vis)[len(vis) // 2]
            rows.append({'col': 'L' if vis[0]['x0'] < mid else 'R', 'y': y, 'chars': chars, 'parts': [chars]})
    rows.sort(key=lambda r: (r['col'], r['y'], r['chars'][0]['x0']))
    merged = []
    for r in rows:
        m = merged[-1] if merged else None
        if m and m['col'] == r['col'] and abs(m['y'] - r['y']) < 0.8:
            m['parts'].append(r['chars'])
        else:
            merged.append(r)
    for r in merged:   # 줄 안 글자는 PDF 차례 그대로 (fi 합자 등), 합친 줄끼리만 x 차례로
        r['parts'].sort(key=lambda cs: min(c['x0'] for c in cs if c['c'].strip()) if any(c['c'].strip() for c in cs) else 0)
        r['chars'] = [c for cs in r['parts'] for c in cs]
        vis = [c for c in r['chars'] if c['c'].strip()]
        r['x'] = vis[0]['x0']
        r['x1'] = vis[-1]['x1']
        # 밑줄 · 빈칸 (기준선 아래 0~2 mm 가로 선)
        r['blanks'] = []
        cx0, cx1 = (0, mid) if r['col'] == 'L' else (mid, 999)
        for (a, b, hy, w) in HL:
            if not (-0.2 <= hy - r['y'] <= 2.2) or b - a > 80 or a < cx0 - 1 or b > cx1 + 1:   # 같은 단 선만
                continue
            under = [c for c in r['chars'] if c['c'].strip() and c['x1'] > a + 0.3 and c['x0'] < b - 0.3]
            label = [c for c in under if c['base'] < r['y'] - 0.15 or re.match(r'[()A-D]', c['c'])]
            if under and len(label) < len(under):
                for c in under:
                    c['u'] = True
            else:
                for c in label:
                    c['lab'] = True                                         # 빈칸 위 표지 (A) — 본문 글자에서 뺌
                r['blanks'].append({'x0': a, 'x1': b, 'label': ''.join(c['c'] for c in label).strip('() ')})
    return merged


def to_runs(chars, blanks=(), drop=()):
    """글자 → run 목록 (서식 바뀜 · 빈칸 · 탭 · 큰 틈 = 탭)"""
    items = [('c', c) for c in chars]
    for b in sorted(blanks, key=lambda b: b['x0']):                     # 빈칸은 x 자리에 끼움 (글자 차례는 그대로)
        k = next((i for i, it in enumerate(items) if it[0] == 'c' and it[1]['x0'] >= b['x1'] - 0.5), len(items))
        items.insert(k, ('b', b))
    runs, prev = [], None
    for k, it in items:
        if k == 'b':
            runs.append({'blank': round(it['x1'] - it['x0'], 1), **({'label': it['label']} if it['label'] else {})})
            prev = None
            continue
        c = it
        if c.get('lab') or any(c is d for d in drop):
            continue
        ch = c['c']
        if ch in (' ', ' ') and runs and runs[-1].get('text', '').endswith((' ', ' ', ' ')):
            continue
        if prev and c['x0'] - prev['x1'] > 4.5 and ch.strip() and not any(r.get('blank') for r in runs[-1:]):
            runs.append({'tab': True})
        elif prev and (0.8 if not (prev['c'].isascii() and ch.isascii()) else 0.45) < c['x0'] - prev['x1'] <= 4.5 and ch.strip() and prev['c'].strip() and runs and 'text' in runs[-1]:
            runs[-1]['text'] += ' '                                         # 서체가 바뀌는 곳 등 빈칸 글자 없이 띄운 자리
        if ch == '\t':
            runs.append({'tab': True}); prev = c; continue
        if ch == '\x03':                                                   # 인디자인 '여기까지 들여쓰기' (PDF 에 \x03 으로 남음 — 학생 PDF 15쪽 '(A) ⁃For example')
            runs.append({'here': True}); continue
        st = {}
        f = c['font']
        if c['flags'] & 2 or re.search(r'Italic|Obl', f):
            st['i'] = True
        if c['flags'] & 16 or re.search(r'Bold|-Bd', f):
            st['b'] = True
        if c.get('u'):
            st['u'] = True
        last = runs[-1] if runs else None
        if last and 'text' in last and {k2: v for k2, v in last.items() if k2 != 'text'} == st:
            last['text'] += ch
        else:
            runs.append({'text': ch, **st})
        prev = c
    # 앞뒤 빈칸 정리
    if runs and 'text' in runs[0]:
        runs[0]['text'] = runs[0]['text'].lstrip()
    if runs and 'text' in runs[-1]:
        runs[-1]['text'] = runs[-1]['text'].rstrip()
    return [r for r in runs if r.get('text', 'x') != '']   # here · tab · blank 은 글 없음


def plain(runs):
    return ''.join(r.get('text', '\t' if r.get('tab') else '___') for r in runs)


def join_runs(a, b, space=None):
    """줄 이음. space = 앞 줄 끝에 빈칸 글자가 있었는지 (None = 모름 → 영어 낱말끼리면 띄움)"""
    if a and b and 'text' in a[-1] and 'text' in b[0]:
        t0, t1 = a[-1]['text'], b[0]['text']
        if space is None:
            space = bool(re.search(r'[A-Za-z.,;:!?”’)]$', t0) and re.match(r'[A-Za-z(“‘]', t1))
        if space and not t0.endswith(' '):
            a = a[:-1] + [{**a[-1], 'text': t0 + ' '}]
    return a + b


def ends_space(r):
    return bool(r['chars']) and not r['chars'][-1]['c'].strip()


# ---------------------------------------------------------------- 문제지
def first_font(r):
    v = [c for c in r['chars'] if c['c'].strip()]
    return v[0]['font'], v[0]['size'], ''.join(c['c'] for c in v[:8])


def read_exam(pages, fig_dir, set_no, qtype):
    doc = fitz.open(PDF + '내지(최종)학생용.pdf')
    items, groups, unc = [], [], []
    cur = grp = None
    mode = None
    for pno in pages:
        pg = doc[pno - 1]
        t = pg.trimbox
        mid = 112
        BX = boxes(pg, t)
        rows = page_lines(pg, mid)
        for col in ('L', 'R'):
            colleft = 18 if pno % 2 == 0 else 20
            if col == 'R':
                colleft += 97.5
            for r in [r for r in rows if r['col'] == col]:
                if r['y'] < 23.5 or r['y'] > 280:      # 쪽 머리 · 하시라 · 회 머리
                    continue
                font, size, head = first_font(r)
                if pno == pages[0] and r['y'] < 50:     # 회 시작 쪽 머리 (회 머리 · 배점 안내)
                    continue
                rowtxt = ''.join(c['c'] for c in r['chars'])
                three = '[3점]' in rowtxt
                if three:                                                   # 배점은 어느 줄에 있든 (발문 끝 · 지문 끝 · 선택지 줄) 그 문항
                    k = rowtxt.index('[3점]')
                    r['chars'] = r['chars'][:k] + r['chars'][k + 5:]
                    if not ''.join(c['c'] for c in r['chars']).strip():
                        (cur or grp or {})['_three'] = True
                        continue
                inbox = next((b for b in BX if b[0] - 0.5 <= r['x'] and r['x1'] <= b[2] + 0.5 and b[1] <= r['y'] <= b[3] + 0.5), None)
                m_item = re.match(r'^(\d{2})\s*$', ''.join(c['c'] for c in r['chars'] if 'DINPro-Bold' in c['font'] and c['size'] > 18).strip())
                if 'DINPro-Bold' in font and size > 18 and m_item:
                    q = int(m_item.group(1))
                    cur = {'id': f'SYNC{set_no:02d}-{q}', 'q_number': q, 'stem': [], 'passage': [], 'choices': [], 'footnotes': [],
                           'page': pno, 'col': col}
                    if grp and grp['from'] <= q <= grp['to']:
                        cur['group_ref'] = grp['id']
                    items.append(cur)
                    rest = [c for c in r['chars'] if not ('DINPro-Bold' in c['font'] and c['size'] > 18) and c['size'] >= 7.5]
                    cur['stem'] = to_runs(rest)
                    cur['_sp'] = ends_space(r)
                    if three:
                        cur['_three'] = True
                    mode = 'stem'
                    continue
                if 'DINPro-Bold' in font and 10 < size < 12 and head.startswith('['):
                    m = re.match(r'\[(\d+)\D+(\d+)\]', head + ''.join(c['c'] for c in r['chars'][8:14]))
                    txt = ''.join(c['c'] for c in r['chars'])
                    m = re.match(r'\s*\[(\d+)\D+(\d+)\]\s*', txt)
                    grp = {'id': f'SYNC{set_no:02d}-G{m.group(1)}-{m.group(2)}', 'from': int(m.group(1)), 'to': int(m.group(2)),
                           'stem': to_runs(r['chars'][len(m.group(0)):] if False else [c for c in r['chars'] if not ('DINPro' in c['font'])]),
                           'passage': [], 'footnotes': [], 'page': pno, 'col': col}
                    groups.append(grp)
                    cur = None
                    grp['_sp'] = ends_space(r)
                    mode = 'gstem'
                    continue
                gothic = font.startswith('YDVYGO') and size >= 9
                if mode in ('stem', 'gstem') and gothic and not inbox:
                    tgt = cur if mode == 'stem' else grp
                    tgt['stem'] = join_runs(tgt['stem'], to_runs([c for c in r['chars'] if c['size'] >= 7.5]), tgt.get('_sp'))
                    tgt['_sp'] = ends_space(r)
                    if three:
                        tgt['_three'] = True
                    continue
                owner = cur if cur else grp
                if three and owner is not None:
                    owner['_three'] = True
                if owner is None:
                    unc.append(f'{pno}쪽 {col} 주인 없는 줄: {head}')
                    continue
                if head[:1] in CIRC and owner.get('q_number') and qtype.get(owner['q_number']) in INLINE:
                    pass                                                   # 지문 안 ①~⑤ — 아래 지문 줄로
                elif head[:1] in CIRC and abs(r['x'] - colleft) < 1.0 and not inbox and font.startswith(('YDVYMjO', 'Times')) is not None and mode != 'passage_choice_inside':
                    # 선택지 줄 (한 줄에 둘 이상 있을 수 있음)
                    chs = r['chars']
                    starts = [i for i, c in enumerate(chs) if c['c'] in CIRC]
                    for k, i in enumerate(starts):
                        seg = chs[i + 1:(starts[k + 1] if k + 1 < len(starts) else len(chs))]
                        bl = [b for b in r['blanks'] if seg and seg[0]['x0'] - 1 <= b['x0'] <= seg[-1]['x1'] + 1]
                        owner.setdefault('choices', []).append({'label': CIRC.index(chs[i]['c']) + 1, 'runs': to_runs(seg, bl)})
                    owner['_csp'] = ends_space(r)
                    mode = 'choice'
                    continue
                if mode == 'choice' and owner.get('choices') and r['x'] > colleft + 3 and r['x'] < colleft + 6 and not inbox:
                    last = owner['choices'][-1]
                    last['runs'] = join_runs(last['runs'], to_runs(r['chars'], r['blanks']), owner.get('_csp'))
                    continue
                if font.startswith('Times') and size < 9 and head.lstrip().startswith('*'):
                    owner['footnotes'].append(to_runs(r['chars']))
                    continue
                if re.fullmatch(r'\(A\)\s*\(B\)(\s*\(C\))?', re.sub(r'\s+', '', ''.join(c['c'] for c in r['chars']))) and not inbox:
                    owner['choice_head'] = to_runs(r['chars'])
                    continue
                if mode == 'choice' and font.startswith('Times') and head.strip().startswith('(A)') and r['blanks'] == [] and r['x'] > colleft + 5:
                    owner['choice_head'] = to_runs(r['chars'])        # 요약 선택지 머리 '(A) (B)'
                    continue
                # 지문 줄
                if owner.get('q_number') == 25 and inbox and not font.startswith('Times'):
                    owner.setdefault('_fig', inbox)
                    continue
                if owner.get('q_number') == 25 and inbox and inbox[3] - inbox[1] > 40:
                    owner.setdefault('_fig', inbox)
                    continue
                mode = 'passage'
                left = (inbox[0] + 2) if inbox else colleft
                kind = '문단'
                dx = r['x'] - left
                cx = (r['x'] + r['x1']) / 2
                cc = ((inbox[0] + inbox[2]) / 2) if inbox else colleft + 44.75
                runs = to_runs(r['chars'], r['blanks'])
                P = owner['passage']
                prev = P[-1] if P else None
                boxid = ([round(v) for v in inbox[:4]] if inbox else None)
                gap = r['y'] - prev['_y'] if prev else 99
                lead = 6.0 if size >= 11 else 4.6
                if re.fullmatch(r'\s*\(([A-D])\)\s*', plain(runs)) and (dx > 8 or inbox):
                    kind = '표지'
                    inbox, boxid = None, None                                  # 문단 표지 (A)(B) 는 상자 밖
                elif dx > 8 and abs(cx - cc) < 4 and r['x1'] < (inbox[2] if inbox else colleft + 89.5) - 5:
                    kind = '가운데'
                elif 2.5 < dx < 6:
                    kind = '들여쓰기'
                right = (inbox[2] - 2) if inbox else colleft + 89.5
                short = prev is not None and prev.get('_x1', 999) < right - 6 and prev['kind'] not in ('가운데', '표지', '제목')
                new = (prev is None or short or prev.get('_box') != boxid or kind in ('들여쓰기', '가운데', '표지') or prev['kind'] in ('가운데', '표지')
                       or gap > lead * 1.45 or (font.startswith('Helvetica') != prev.get('_helv')))
                if new:
                    para = {'kind': kind, 'runs': runs, '_y': r['y'], '_box': boxid, '_helv': font.startswith('Helvetica'), '_sp': ends_space(r), '_x1': r['x1']}
                    if inbox:
                        para['box'] = '?'
                    if font.startswith('Helvetica'):
                        para['kind'] = '제목' if 'Bd' in font or 'Bold' in font else para['kind']
                    P.append(para)
                else:
                    prev['runs'] = join_runs(prev['runs'], runs, prev['_sp'])
                    prev['_y'] = r['y']
                    prev['_sp'] = ends_space(r)
                    prev['_x1'] = r['x1']
    # 상자 이름 (유형으로)
    BOXNAME = {18: '편지', 36: '주어진 글', 37: '주어진 글', 38: '주어진 문장', 39: '주어진 문장', 40: '요약문', 43: '주어진 글'}
    for o in items + groups:
        boxes_seen = []
        for p in o['passage']:
            if p.get('_box'):
                if p['_box'] not in boxes_seen:
                    boxes_seen.append(p['_box'])
                q = o.get('q_number') or o.get('from')
                nm = BOXNAME.get(q, '지문')
                if q == 40:
                    nm = '지문' if boxes_seen.index(p['_box']) == 0 else '요약문'
                p['box'] = nm
                p['box_id'] = boxes_seen.index(p['_box'])
        for p in o['passage']:
            for k in ('_y', '_box', '_helv', '_sp', '_x1'):
                p.pop(k, None)
        for k in ('_sp', '_csp'):
            o.pop(k, None)
    # 도표 그림 (25번) — 원본에서 잘라 냄 (검증용, git 밖)
    for o in items:
        if o.get('_fig'):
            b = o.pop('_fig')
            pg = doc[o['page'] - 1]
            t = pg.trimbox
            clip = fitz.Rect(t.x0 + b[0] / MM, t.y0 + b[1] / MM, t.x0 + b[2] / MM, t.y0 + b[3] / MM)
            os.makedirs(fig_dir, exist_ok=True)
            fn = f'q{o["q_number"]}_figure.png'
            pg.get_pixmap(dpi=300, clip=clip).save(os.path.join(fig_dir, fn))
            o['figure'] = {'src': '그림/' + fn, 'w': round(b[2] - b[0], 1), 'h': round(b[3] - b[1], 1)}
            o['passage'] = [p for p in o['passage'] if p.get('box') != '지문' or True]
    for o in items:
        st = plain(o['stem'])
        if '[3점]' in st or o.pop('_three', False):
            o['points'] = 3
            o['stem'] = strip_points(o['stem'])
        else:
            o['points'] = 2
    return items, groups, unc


def strip_points(runs):
    out = [({**r, 'text': r['text'].replace('[3점]', '')} if 'text' in r else r) for r in runs]
    out = [r for r in out if r.get('text', 'x') != '']
    while out and 'text' in out[-1] and not out[-1]['text'].strip():
        out.pop()
    if out and 'text' in out[-1]:
        out[-1] = {**out[-1], 'text': out[-1]['text'].rstrip()}
    return out


# ---------------------------------------------------------------- 해설
def read_answers(pages, set_no):
    doc = fitz.open(PDF + '정답(최종).pdf')
    key, expl, unc = {}, {}, []
    tags, heads = [], []
    cur = None
    sec = None
    for pno in pages:
        pg = doc[pno - 1]
        rows = page_lines(pg, 112)
        for col in ('L', 'R'):
            for r in [r for r in rows if r['col'] == col]:
                if r['y'] > 280:
                    continue
                vis = [c for c in r['chars'] if c['c'].strip()]
                txt = ''.join(c['c'] for c in r['chars']).strip()
                font, size = vis[0]['font'], vis[0]['size']
                # 정답표 (회 첫 쪽 위) — '18 ④ 19 ② …'
                if pno == pages[0] and r['y'] < 70 and re.search(r'\d{2}\s*[①-⑤]', txt):
                    for m in re.finditer(r'(\d{2})\s*([①-⑤])', txt):
                        key[int(m.group(1))] = CIRC.index(m.group(2)) + 1
                    continue
                if pno == pages[0] and r['y'] < 36:
                    continue
                big = [c for c in vis if c['font'] == 'DINPro-Bold' and c['size'] > 16]
                if big:
                    nums = re.findall(r'\d{2}', ''.join(c['c'] for c in big))
                    q = int(nums[0])
                    ans = re.findall(r'[①-⑤]', txt)
                    tag = ''.join(c['c'] for c in vis if c['font'].startswith('KoreanTITGD')).strip()
                    cur = {'q': [int(n) for n in nums], 'answer': [CIRC.index(a) + 1 for a in ans], 'type_tag': tag, 'sections': {}}
                    heads.append((pno, col, r['y'], cur))
                    for n in cur['q']:
                        expl[n] = cur
                    sec = None
                    continue
                if all(c['font'].startswith('KoreanTITGD') for c in vis):     # 유형 꼬리표 — 번호와 기준선이 달라 앞뒤가 바뀜: 끝에 높이로 짝지음
                    tags.append((pno, col, r['y'], txt))
                    continue
                if not cur:
                    continue
                white = [c for c in vis if c['color'] == 0xffffff]
                if white:
                    lab = ''.join(c['c'] for c in white).strip()
                    lab = next((L for L in LABELS if lab.startswith(L.split()[0])), lab)
                    sec = lab
                    rest = [c for c in r['chars'] if c['color'] != 0xffffff]
                    cur['sections'].setdefault(sec, [])
                    if ''.join(c['c'] for c in rest).strip():
                        cur['sections'][sec].append({'runs': to_runs(rest), '_y': r['y'], '_x': r['x'], '_sp': ends_space(r)})
                    continue
                if not sec:
                    continue
                P = cur['sections'][sec]
                runs = to_runs(r['chars'])
                prev = P[-1] if P else None
                gap = r['y'] - prev['_y'] if prev else 99
                indent = prev is not None and r['x'] - min(p['_x'] for p in P) > 2.5
                if prev and 0 < gap < 6.2 and not indent and not re.match(r'\s*\[\d+행', txt):
                    prev['runs'] = join_runs(prev['runs'], runs, prev['_sp'])
                    prev['_y'] = r['y']
                    prev['_sp'] = ends_space(r)
                else:
                    P.append({'runs': runs, '_y': r['y'], '_x': r['x'], '_sp': ends_space(r)})
    for (pno, col, y, txt) in tags:
        h = min((h for h in heads if h[0] == pno and h[1] == col), key=lambda h: abs(h[2] - y), default=None)
        if h and abs(h[2] - y) < 4:
            h[3]['type_tag'] = txt
        else:
            unc.append(f'해설 {pno}쪽 꼬리표 짝 없음: {txt}')
    out = {}
    for n, e in expl.items():
        out[n] = {'type_tag': e['type_tag'], 'answer': e['answer'], 'q_head': e['q'],
                  'sections': {k: [{'runs': p['runs']} for p in v] for k, v in e['sections'].items()}}
    return key, out, unc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--회', type=int, default=1)
    ap.add_argument('--본문', help='샘플 원고 JSON (원고팀 꼴) — 주면 PDF 대신 JSON 입력 (만들기/json_bb.py)')
    ap.add_argument('--해설', help='샘플 원고 정답 및 해설 JSON')
    ap.add_argument('--결과', help='결과 파일 (기본 _work/원고/BB_FINAL_<회>.json)')
    a = ap.parse_args()
    if a.본문:                                                          # JSON 입력 (2026-11-16 — 앞으로 실제 입력은 JSON 이 정본)
        import suneung_ipgu, json_bb                                    # 원고 입구 → 원고 약속 suneung-1.0 → BB (엔진 다리) — 문서/입력약속_suneung-1.0.md
        src = {'본문': ne_paths.rel(os.path.abspath(a.본문)).replace(os.sep, '/'), '해설': ne_paths.rel(os.path.abspath(a.해설)).replace(os.sep, '/')}
        P = suneung_ipgu.make(json.load(open(a.본문, encoding='utf-8')), json.load(open(a.해설, encoding='utf-8')), os.path.dirname(os.path.abspath(a.본문)), src)
        sp = ne_paths.at('_work/원고', f"FINAL_{P['회']:02d}.suneung.json")
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        json.dump(P, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(sp, '원고 검사', P['검사'])
        packet = json_bb.to_bb(P)
        out = a.결과 or ne_paths.at('_work/원고', f"BB_FINAL_{packet['set']:02d}.json")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump(packet, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(out, packet['scope'], '불확실', len(packet['uncertainties']))
        for u in packet['uncertainties']:
            print('  ', u)
        return
    n = a.회
    flow = json.load(open(ne_paths.at('_work/실측/흐름_sync.json'), encoding='utf-8'))
    exam_pages = [p['page'] for p in flow['pages'] if p['hoe'] == n and (p['qs'] or p['hoe_mark'])]
    starts = [2, 13, 23, 35, 46, 57, 69, 80, 92, 103, 114, 126, 137, 149, 160, 176]   # 정답 PDF 회 머리 쪽 (문서/회차_흐름.md 4절)
    ans_pages = list(range(starts[n - 1], starts[n]))
    outdir = ne_paths.at('_work/원고')
    os.makedirs(outdir, exist_ok=True)
    qtype = {q['q']: q['type'] for p in flow['pages'] if p['hoe'] == n for q in p['qs']}
    items, groups, unc = read_exam(exam_pages, os.path.join(outdir, '그림'), n, qtype)
    key, expl, unc2 = read_answers(ans_pages, n)
    for o in items:
        q = o['q_number']
        o['answer'] = key.get(q)
        e = expl.get(q)
        if e:
            o['explanation'] = e['sections'] if e['q_head'][0] == q else {'_같이': e['q_head'][0]}
            o['type_tag'] = e['type_tag']
            o['해설정답'] = e['answer'][e['q_head'].index(q)] if q in e['q_head'] and len(e['answer']) > e['q_head'].index(q) else None   # 해설 문항 머리에 찍힌 정답 (정답표와 맞대기용)
        else:
            unc.append(f'{q}번 해설 못 찾음')
        if not o['choices'] and qtype.get(q) not in INLINE:
            unc.append(f'{q}번 선택지 0')
        if qtype.get(q) in INLINE:
            o['choices_in'] = 'passage'
            if o['choices']:
                unc.append(f'{q}번 지문 안 선택지 유형인데 선택지 줄 {len(o["choices"])}')
        elif not o['choices']:
            pass
        elif len(o['choices']) != 5:
            unc.append(f'{q}번 선택지 {len(o["choices"])}개')
    packet = {'schema_version': 0, 'artifact': f'SYNC_set{n:02d}_packet', 'extraction_mode': 'pdf (만들기/pdf_bb.py)',
              'source': {'문제지': f'학생 PDF {exam_pages[0]}~{exam_pages[-1]}쪽', '해설': f'정답 PDF {ans_pages[0]}~{ans_pages[-1]}쪽'},
              'set': n, 'groups': groups, 'items': items, 'answer_key': key,
              'scope': {'item_count': len(items), 'group_count': len(groups), 'answer_count': len(key)},
              'uncertainties': unc + unc2}
    out = os.path.join(outdir, f'BB_SYNC_{n:02d}.json')
    json.dump(packet, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(out, packet['scope'], '불확실', len(packet['uncertainties']))
    for u in packet['uncertainties'][:20]:
        print('  ', u)


if __name__ == '__main__':
    main()
