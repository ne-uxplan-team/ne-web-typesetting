#!/usr/bin/env python3
"""1교 전달 묶음 — 교정지 · 교정 목록 · 2교 바뀐 곳 · 기록 (2026-11-12, 우리 안 — 제작 프로세스 확정 전)

  python3 만들기/gyojeong.py 묶음  --회 01 [--단계 1교] [--원고 <엔진 입력 — 없으면 권 설정 그 회 지금 원고>]   → _work/교정/<단계>/
        학생용 · 교사용 · 해설: 조판 → 인쇄용(출고) + 교정지(슬러그 · 재단 표시) + 쪽지도 + 기록(지문 · 점검표)
  python3 만들기/gyojeong.py 목록  <주석 단 교정지.pdf …> [--원고 …]    → 교정목록.csv · .md · .json  (주석 → 회차 · 문항 · 칸)
  python3 만들기/gyojeong.py 2교   --전 _work/교정/1교 --후 _work/교정/2교 [--목록 …]  → 2교 교정지에 바뀐 곳만 표시 + 반영 상태표

내신백신 v2 에서 가져온 것 (읽기만 — 2026-11-12):
  · 재단 표시 · 슬러그 10 mm 판 (편집기/index.html 87–101 · serve.py add_boxes 45–55) → 여기서는 pymupdf 로 그림
  · 엔진 지문 (출고.py engine_stamp 38–44 · 엔진.json) → 원고 · 포맷 지문을 더함
  · 바뀐 곳 판정 (앱_편집.js itemsOf · diffItems 260–315: 같은 높이 0.8 mm · 붙은 글 4 mm · 자리 0.6 mm, 바뀜 / 지움 / 자리)
    → 브라우저 SVG 대신 PDF 글줄로 (파이썬으로 옮김) · 표시 꼴 (serve.py add_changes 99–150: 주황 테두리 + 12% · 빨강 점선 · 하늘 점선 · 번호 · 앞에 목록 쪽)
새로 짠 것: 슬러그 글 · 주석 읽기 · 콘텐츠/조판/질문 나누기 짐작 · 반영 상태표 · 점검표 · 같은 입력 → 같은 결과 확인.
"""
import os, sys, re, csv, json, glob, time, hashlib, argparse, subprocess, unicodedata
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
import fitz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MM = 72 / 25.4
SLUG = 10                                                             # 재단선 바깥 여백 mm (내신백신과 같음)
BLEED = 3
FONT = os.path.join(ROOT, '편집기/포맷/기본_SYNC/fonts/NotoSansKR-Medium.otf')
PANS = {'학생용': ('문제지', False), '교사용': ('문제지', True), '해설': ('해설', False)}
CIRC = '①②③④⑤'


_KF = None
def put(pg, xy, text, fontsize=7, color=(0, 0, 0)):
    """한글 글자 넣기 — fontname='korea' 의 insert_text 는 라틴 글자를 전각 폭으로 벌려 찍어서, 같은 글꼴(cjk)을 TextWriter 로 씀"""
    global _KF
    _KF = _KF or fitz.Font('cjk')
    tw = fitz.TextWriter(pg.rect, color=color)
    tw.append(xy, text, font=_KF, fontsize=fontsize)
    tw.write_text(pg)

def sh(*a):
    r = subprocess.run(a, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'})
    return r.stdout


def sha(path, n=12):
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()[:n]


def stamps(wongo):
    """원고 · 포맷 · 엔진 지문 (내신백신 engine_stamp 꼴 + 원고 · 포맷)"""
    fm = sorted(glob.glob(os.path.join(ROOT, '포맷/**/*.json'), recursive=True))
    eng = sorted(glob.glob(os.path.join(ROOT, '편집기/엔진/*.js'))) + [os.path.join(ROOT, p) for p in ('편집기/조판.html', '만들기/pdf_chulgo.py', '만들기/template_build.py', '만들기/gyojeong.py')]
    h = lambda files: hashlib.sha1(''.join(os.path.relpath(f, ROOT).replace(os.sep, '/') + sha(f) for f in files).encode()).hexdigest()[:8]
    return {'원고': {'파일': os.path.relpath(wongo, ROOT).replace(os.sep, '/'), '판': sha(wongo, 8)},
            '포맷': {'판': h(fm), '파일': {os.path.relpath(f, ROOT).replace(os.sep, '/'): sha(f) for f in fm}},
            '엔진': {'판': h(eng), '파일': {os.path.relpath(f, ROOT).replace(os.sep, '/'): sha(f) for f in eng}}}


# ---------------------------------------------------------------- 쪽 지도 (PDF 글줄 · 문항 번호)
def page_qnums(pg, pan):
    size = 19 if pan == '문제지' else 17
    out = []
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if abs(s['size'] - size) < 0.6 and re.fullmatch(r'\d{2}', s['text'].strip()):
                    out.append(int(s['text']))
    return out


def lines_of(pg, off):
    """글줄 묶기 (내신백신 itemsOf 꼴: 같은 높이 0.8 mm · 4 mm 안 붙은 글 = 한 줄) — 좌표 = 재단선 왼쪽 위 mm"""
    words = sorted(pg.get_text('words'), key=lambda w: (round(w[3], 1), w[0]))
    L = []
    for x0, y0, x1, y1, t, *_ in words:
        x0, y0, x1, y1 = [(v / MM) - off for v in (x0, y0, x1, y1)]
        c = L[-1] if L else None
        if c and abs(c['y1'] - y1) < 0.8 and x0 - c['x1'] < 4:
            c['t'] += ' ' + t; c['x1'] = max(c['x1'], x1); c['y0'] = min(c['y0'], y0)
        else:
            L.append({'t': t, 'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1})
    for l in L:
        l['s'] = re.sub(r'\s', '', l['t'])
    return L


def 쪽문항(r):
    """엔진 결과 (serve.py --pdf) → {PDF 쪽 자리 (0부터): {그 쪽에 머리가 있는 문항}} — 쪽 · 문항쪽 은 책 쪽 번호라 '쪽' 목록 자리로 바꿈"""
    쪽 = r.get('쪽') or []; out = {}
    for q, p in (r.get('문항쪽') or {}).items():
        i = 쪽.index(p) if p in 쪽 else (p - 1 if isinstance(p, int) else None)
        if i is not None: out.setdefault(i, set()).add(int(q))
    return out


def 머리들(pg, 문항들):
    """그 쪽 문항 번호 글 → {번호: 칸}. 있어야 할 문항 (엔진 문항쪽) 만, 번호마다 가장 큰 글 ('18' · '18.') — 디자인틀마다 크기 · 꼴이 달라도 (11/20.
    전엔 19 pt · 17 pt 로 박아 두어 디자인틀 1차 (14 pt '18.') 문제지 교정지에서 문항을 못 찾음 → 슬러그 '문항 —' · 메모 안 붙음 · 교정 목록 문항 빈칸. pdf_chulryeok.head_spans 와 같은 고침)"""
    best = {}
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                m = re.fullmatch(r'(\d{2})\.?', s['text'].strip())
                if m and int(m[1]) in 문항들 and s['size'] > best.get(int(m[1]), (0,))[0]:
                    best[int(m[1])] = (s['size'], fitz.Rect(s['bbox']))
    return {q: r for q, (_, r) in best.items()}


def memo_notes(pdf, edit_file, 기대):
    """권 편집기 메모 (문항마다 쌓인 교정 의견 · 답글) → 교정지 그 문항 번호 옆 아크로뱃 메모 (내신백신 v2 '교정지 PDF — 메모 넣기' 와 같은 생각)"""
    E = json.load(open(edit_file, encoding='utf-8')) if os.path.exists(edit_file) else {}
    memos = [m for m in (E.get('메모') or {}).values() if not m.get('지움')]
    if not memos:
        return 0
    d = fitz.open(pdf); n = 0
    heads = {}
    for i, pg in enumerate(d):
        for q, r in 머리들(pg, 기대.get(i, set())).items():
            heads.setdefault(q, (i, r))
    by = {}
    for m in memos:
        by.setdefault(int(m['문항']), []).append(m)
    for q, ms in by.items():
        if q not in heads:
            continue
        i, r = heads[q]
        for k, m in enumerate(sorted(ms, key=lambda m: m.get('시각', 0))):
            body = f"[{m.get('번호', '')} · {'확인' if m.get('상태') == '확인' else '확인 전'}] {m.get('작성자', '')}: {m.get('내용', '')}" + ''.join(f"\n  ↳ {x.get('작성자', '')}: {x.get('내용', '')}" for x in m.get('답글', []))
            a = d[i].add_text_annot(fitz.Point(r.x0 - 14, r.y0 + k * 9), body, icon='Comment')
            a.set_info(title=m.get('작성자', '편집기'), subject=f"{m.get('번호', '')} · {q}번 메모"); a.update(); n += 1
    d.saveIncr()
    return n


# ---------------------------------------------------------------- 교정지 (슬러그 · 재단 표시)
def proof(src, dst, info, pan, 기대=None):
    S = fitz.open(src)
    D = fitz.open()
    W, H = S[0].rect.width / MM, S[0].rect.height / MM                 # 크롬 PDF = 재단 + 도련 (231 × 306)
    pages = []
    for i, sp in enumerate(S):
        pg = D.new_page(width=(W + 2 * SLUG) * MM, height=(H + 2 * SLUG) * MM)
        pg.show_pdf_page(fitz.Rect(SLUG * MM, SLUG * MM, (SLUG + W) * MM, (SLUG + H) * MM), S, i)
        q = sorted(머리들(sp, 기대.get(i, set()))) if 기대 is not None else page_qnums(sp, info['판종류'])
        tl, tr = (SLUG + BLEED) * MM, (SLUG + W - BLEED) * MM
        tt, tb = (SLUG + BLEED) * MM, (SLUG + H - BLEED) * MM
        for (x, y) in ((tl, tt), (tr, tt), (tl, tb), (tr, tb)):          # 재단 표시 (모서리 — 도련 밖으로)
            dx = -1 if x == tl else 1; dy = -1 if y == tt else 1
            pg.draw_line((x, y + dy * (BLEED + 1) * MM), (x, y + dy * (BLEED + SLUG - 2) * MM), color=(0, 0, 0), width=0.25)
            pg.draw_line((x + dx * (BLEED + 1) * MM, y), (x + dx * (BLEED + SLUG - 2) * MM, y), color=(0, 0, 0), width=0.25)
        slug = f"수능 파이널 {info['회']}회 · {pan} · {info['단계']} · 쪽 {i + 1}/{len(S)} · 문항 {', '.join(map(str, q)) or '—'} · {info['날짜']} · 원고 {info['원고판']} · 포맷 {info['포맷판']} · 엔진 {info['엔진판']}"
        put(pg, (tl + 6 * MM, 5.5 * MM), slug, fontsize=6.5, color=(0, 0, 0))
        put(pg, (tl + 6 * MM, (2 * SLUG + H - 4) * MM), f"교정지 — 인쇄용 아님 · {os.path.basename(dst)}", fontsize=6, color=(.3, .3, .3))
        pg.set_trimbox(fitz.Rect(tl, tt, tr, tb)); pg.set_bleedbox(fitz.Rect(SLUG * MM, SLUG * MM, (SLUG + W) * MM, (SLUG + H) * MM))
        pages.append({'쪽': i + 1, '문항': q, '줄': lines_of(sp, BLEED)})
    D.save(dst)
    return pages


# ---------------------------------------------------------------- 점검표
def checks(BB, res, chulgo):
    items = BB['items']
    ex_ans = {o['q_number']: o.get('해설정답') for o in items}            # 해설 문항 머리 정답 ↔ 정답표 (회 첫 쪽)
    head_ok = all(ex_ans.get(int(q)) == a for q, a in BB['answer_key'].items())
    return {
        '넘침 0': all(not any('넘침' in w or '넘친 글상자' in w for w in r.get('경고', [])) for r in res.values()),   # 그린 뒤 넘친 글상자도 (2026-11-17)
        '회당 문항 28': len(items) == 28 and sorted(o['q_number'] for o in items) == list(range(18, 46)),
        '정답 ↔ 해설 대조 (정답표 = 문항 정답)': head_ok and all(o.get('explanation') for o in items),
        '1도 / 2도 판 검사': chulgo.get('판정'),
        '서체 대체 0': all(not any('서체 없음' in w for w in r.get('경고', [])) for r in res.values()),
        '쪽 수': {p: r.get('쪽수') for p, r in res.items()},
        **({'번호: 본문 = 해설 = 정답표': BB['scope']['번호_본문'] == BB['scope']['번호_해설'] == BB['scope']['번호_정답표']} if '번호_본문' in BB.get('scope', {}) else {}),
        '1회 = 14쪽 (표지 1 + 13)': res.get('학생용', {}).get('쪽수') == 14 and res.get('교사용', {}).get('쪽수') == 14,
        '빠진 글자 0 (대체 서체 없음)': not fallback_fonts(),
        '교사용 체크 수 = 문항 수': teacher_checks(BB, res.get('교사용', {})),
        '교사용 별색판에는 정답 체크만': teacher_plate_only(res.get('교사용', {})),
        '쓰인 서체 = IDML 서체 + 대체 목록': fonts_allowed(res),
        '맞춤 (넘침 맞춤 사다리)': [f"시험지 {m['회안쪽']}쪽 ({', '.join(map(str, m['문항']))}) 맞춤 {m['단계']}단계 · " + ' + '.join(f"{x['이름']} {x['값']}" for x in [*m.get('앞단계', []), m]) for m in (res.get('학생용', {}).get('맞춤') or [])] or '없음',
        '엔진에 책 고유 값 없음': engine_clean(),
        '피그마 정본 — 직접 고친 칸 0': (lambda d: True if not d else [f"{k}: {o!r} → {n!r}" for k, o, n in d[:8]])(__import__('jeongbon').검사()),   # 2026-11-23 — 정본 = IDML 이면 늘 통과
    }


def fonts_allowed(res):
    """서체 원칙 (2026-11-17) — PDF 에 박힌 서체 = 디자이너 IDML 서체만 · Type 3 0 · 다른 서체가 그린 글자 = 대체 목록 안 (만들기/seoche_heoyong.py, 포맷 › 서체.json › 허용 · 대체)"""
    import seoche_heoyong as SH
    H, _ = SH.rule()
    if not H:
        return '해당 없음 (허용 목록 없는 포맷)'
    pans = H.get('대상', [])
    f = SH.pdf_fonts([x for x in _RAW if os.path.basename(x).split('_')[0] in pans])
    d = SH.daeche([x for p in pans for x in (res.get(p, {}).get('대체글자') or [])])
    return f['판정'] is True and d['판정'] is True or {'PDF 서체': f, '대체': d}


def teacher_plate_only(r):
    """교사용 = 정답 체크만 (2026-11-17) — 교사용 별색으로 칠한 것이 체크뿐인가: 글 0 · 도형 (선 + 면) = 체크 수 (조판 화면 결과 '별색판' — 체크 모양은 선 (임시) 이나 채운 도형 (SYNC 부품))"""
    p, rec = r.get('별색판'), r.get('체크')
    return bool(p) and rec is not None and p['글'] == 0 and p['면'] + p['선'] == len(rec)


def engine_clean():
    """엔진 · 조판 화면 코드에 책 이름 · 코너 이름 · 글자 크기가 박혔는지 (도구/enjin_geomsa.py, 2026-11-17)"""
    sys.path.insert(0, os.path.join(ROOT, '도구'))
    import enjin_geomsa
    return not enjin_geomsa.find()


def teacher_checks(BB, r):
    """교사용 정답 체크 — 문항마다 꼭 하나 (선택지 줄 · 지문 속 원문자 · 장문 문항마다). 엔진 기록 (조판.html 결과 '체크') 으로 셈 (2026-11-17)"""
    rec = r.get('체크')
    if rec is None:
        return False
    per = {}
    for c in rec:
        per[c.get('문항')] = per.get(c.get('문항'), 0) + 1
    want = [o['q_number'] for o in BB['items']]
    return len(rec) == len(want) and all(per.get(q) == 1 for q in want)


FALLBACK = re.compile(r'AppleSDGothic|Helvetica|LastResort|Arial|AppleSymbols|STIX(General|Size|Variants|NonUnicode|Integrals)|PingFang|Hiragino|\.SF|Menlo|Courier|DejaVu')   # STIX Two Text 는 디자인틀 1차 서체 — 맥 대체 STIX 만 (2026-11-17)
_RAW = []
def fallback_fonts():
    """크롬 PDF 에 시스템 대체 서체가 박혔는지 — 세트 서체에 없는 글자가 있으면 크롬이 다른 서체로 그림 (= 빠진 글자)"""
    bad = {}
    for f in _RAW:
        for pg in fitz.open(f):
            for x in pg.get_fonts():
                if FALLBACK.search(x[3] or ''):
                    bad.setdefault(os.path.basename(f), set()).add(x[3])
    return {k: sorted(v) for k, v in bad.items()}


def bundle(a):
    out = os.path.join(ROOT, '_work/교정', a.단계); os.makedirs(out, exist_ok=True)
    wongo = os.path.join(out, f'원고_{a.단계}.json')                       # 그 단계 원고를 얼려 둠 (2교와 견줄 때 그대로)
    if os.path.abspath(os.path.join(ROOT, a.원고)) != wongo:
        open(wongo, 'wb').write(open(os.path.join(ROOT, a.원고), 'rb').read())
    a.원고 = os.path.relpath(wongo, ROOT).replace(os.sep, '/')
    BB = json.load(open(wongo, encoding='utf-8'))
    st = stamps(wongo)
    info = {'회': a.회, '단계': a.이름 or a.단계, '날짜': time.strftime('%Y-%m-%d'), '원고판': st['원고']['판'], '포맷판': st['포맷']['판'], '엔진판': st['엔진']['판']}
    res, maps = {}, {}
    for pan, (kind, tea) in PANS.items():
        raw = os.path.join(out, f'{pan}_조판.pdf'); _RAW.append(raw)
        extra = ['--본문쪽', str(res['학생용']['쪽'][0])] if kind == '해설' and (res.get('학생용') or {}).get('쪽') else []   # 해설 회 머리 「본문 p.N」
        r = json.loads(sh('python3', '편집기/serve.py', '--pdf', kind, raw, '--원고', a.원고, *(['--교사'] if tea else []), *extra) or '{}')
        res[pan] = r
        sh('python3', '만들기/pdf_chulgo.py', pan, raw, os.path.join(out, f'{pan}_인쇄용.pdf'), '--세트', r.get('세트') or 'B')
        maps[pan] = proof(raw, os.path.join(out, f'{a.단계}_교정지_{pan}.pdf'), {**info, '판종류': kind}, pan, 쪽문항(r))
        if getattr(a, '메모', ''):
            memo_notes(os.path.join(out, f'{a.단계}_교정지_{pan}.pdf'), os.path.join(ROOT, a.메모), 쪽문항(r))
    pg = json.loads(sh('python3', '도구/pan_geomsa.py', *[os.path.join(out, f'{p}_인쇄용.pdf') for p in PANS]).split('\n')[0] or '{}') if False else {}
    sh('python3', '도구/pan_geomsa.py', *[os.path.join(out, f'{p}_인쇄용.pdf') for p in PANS])
    chk = json.load(open(os.path.join(ROOT, '_work/판검사/결과.json'), encoding='utf-8'))
    rec = {'단계': a.단계, '이름': a.이름 or a.단계, '때': time.strftime('%Y-%m-%dT%H:%M:%S'), '지문': st, '세트': res['학생용'].get('세트'), '크롬': sorted({v.get('크롬') or '?' for v in res.values()}),
           '점검표': checks(BB, res, chk), '쪽지도': maps}
    json.dump(rec, open(os.path.join(out, '기록.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    eng = {'버전': info['엔진판'], '파일': st['엔진']['파일'], '시각': rec['때'], '크롬': rec['크롬']}
    json.dump(eng, open(os.path.join(out, '엔진.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'단계': a.단계, '지문': {k: v['판'] for k, v in st.items()}, '점검표': rec['점검표']}, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- 교정 목록 (주석 → 회차 · 문항 · 칸)
def fields(BB):
    """원고 칸 목록 — (문항, 칸 이름, 글)"""
    pl = lambda rs: ''.join(r.get('text', ' ') for r in (rs or []))
    out = []
    for g in BB['groups']:
        out.append((f"{g['from']}~{g['to']}", '묶음 지시문', pl(g['stem'])))
        for p in g['passage']:
            out.append((f"{g['from']}~{g['to']}", '지문', pl(p['runs'])))
    for o in BB['items']:
        q = o['q_number']
        out.append((q, '지시문', pl(o['stem'])))
        for p in o['passage']:
            out.append((q, '지문', pl(p['runs'])))
        for c in o['choices']:
            out.append((q, f"선택지 {CIRC[c['label'] - 1]}", pl(c['runs'])))
        for f in o['footnotes']:
            out.append((q, '주석', pl(f)))
        for sec, ps in (o.get('explanation') or {}).items():
            if sec.startswith('_'):
                continue
            for p in ps:
                out.append((q, f'해설 · {sec}', pl(p['runs'])))
    return [(q, k, t, re.sub(r'\s', '', t)) for q, k, t in out]


def guess(kind, content, under):
    c = content or ''
    if re.search(r'\?\s*$|질문|맞나요|확인 부탁|인가요', c):
        return '질문'
    if re.search(r'줄|간격|쪽|넘김|넘겨|단으로|단 넘|자간|행간|여백|붙여|벌어', c) and not re.search(r'→|오탈자|고쳐|바꿔', c):
        return '조판'
    if kind in ('StrikeOut', 'Replace', 'Caret', 'Underline', 'Squiggly') or re.search(r'→|오탈자|고쳐|바꿔|빼|넣어', c):
        return '콘텐츠'
    return '질문'


def collect(a):
    rec_dir = os.path.dirname(os.path.abspath(a.pdf[0]))
    rec = json.load(open(os.path.join(rec_dir, '기록.json'), encoding='utf-8'))
    BB = json.load(open(os.path.join(ROOT, rec['지문']['원고']['파일']), encoding='utf-8'))
    F = fields(BB)
    rows = []
    n = 0
    for path in a.pdf:
        pan = next((p for p in PANS if p in os.path.basename(path)), '?')
        maps = rec['쪽지도'].get(pan, [])
        d = fitz.open(path)
        for pi, pg in enumerate(d):
            off = SLUG + BLEED
            for an in pg.annots() or []:
                n += 1
                r = an.rect
                x0, y0, x1, y1 = [v / MM - off for v in (r.x0, r.y0, r.x1, r.y1)]
                info = an.info
                kind = an.type[1]
                row = {'번호': f'K-{n:03d}', '판': pan, '쪽': pi + 1, '회차': rec['지문']['원고']['파일'].split('_')[-1][:2],
                       '문항': '', '칸': '', '원래 글': '', '주석 종류': kind, '주석 내용': (info.get('content') or '').strip(),
                       '작성자': info.get('title') or '', '나누기(짐작)': '', '나누기(확정)': '', '상태': '열림', '메모': '',
                       '자리_mm': [round(v, 1) for v in (x0, y0, x1, y1)]}
                W = (pg.rect.width / MM) - 2 * off; H = (pg.rect.height / MM) - 2 * off
                if x1 < 0 or y1 < 0 or x0 > W or y0 > H:
                    row.update({'칸': '확인 필요 — 쪽 밖 (재단선 바깥)', '나누기(짐작)': '질문'}); rows.append(row); continue
                L = maps[pi]['줄'] if pi < len(maps) else []
                under = [l for l in L if l['x1'] > x0 - 0.5 and l['x0'] < x1 + 0.5 and l['y1'] > y0 - 0.5 and l['y0'] < y1 + 0.5]
                if not under:                                          # 메모(쪽지) — 가까운 줄
                    near = sorted(L, key=lambda l: abs((l['y0'] + l['y1']) / 2 - (y0 + y1) / 2) + max(0, l['x0'] - x1, x0 - l['x1']))
                    under = near[:1] if near and abs((near[0]['y0'] + near[0]['y1']) / 2 - (y0 + y1) / 2) < 8 else []
                txt = ' '.join(l['t'] for l in under)
                # 주석이 덮은 낱말만 (밑줄 · 취소선)
                words = [w for w in pg.get_text('words') if fitz.Rect(w[:4]).intersects(r)] if kind in ('StrikeOut', 'Underline', 'Highlight', 'Squiggly') else []
                exact = ' '.join(w[4] for w in words)
                key = re.sub(r'\s', '', txt)
                qs = maps[pi]['문항'] if pi < len(maps) else []
                best = None
                for q, k, t, ts in F:
                    if key and len(key) >= 4:
                        hit = key in ts or (len(key) > 12 and key[:12] in ts) or (len(key) > 12 and key[-12:] in ts)
                        if hit:
                            sc = (0 if (isinstance(q, int) and q in qs) or (isinstance(q, str) and any(str(x) in q for x in qs)) else 1, -len(key))
                            if best is None or sc < best[0]:
                                best = (sc, q, k, t)
                if best:
                    row.update({'문항': best[1], '칸': best[2], '원래 글': (exact or txt)[:120]})
                else:
                    row.update({'문항': ', '.join(map(str, qs)) or '', '칸': '확인 필요 — 원고 칸을 못 찾음', '원래 글': txt[:120]})
                row['나누기(짐작)'] = guess(kind, row['주석 내용'], exact or txt)
                rows.append(row)
    out = os.path.join(rec_dir, '교정목록')
    cols = ['번호', '판', '쪽', '회차', '문항', '칸', '원래 글', '주석 종류', '주석 내용', '작성자', '나누기(짐작)', '나누기(확정)', '상태', '메모']
    with open(out + '.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    json.dump(rows, open(out + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = ['# 교정 목록 — ' + rec['단계'], '', f"원고 {rec['지문']['원고']['판']} · 포맷 {rec['지문']['포맷']['판']} · 엔진 {rec['지문']['엔진']['판']}", '',
          '| 번호 | 판 · 쪽 | 문항 | 칸 | 원래 글 | 주석 | 나누기 (짐작 → 확정) | 상태 |', '|---|---|---|---|---|---|---|---|']
    for r in rows:
        md.append(f"| {r['번호']} | {r['판']} {r['쪽']} | {r['문항']} | {r['칸']} | {r['원래 글'][:40]} | {r['주석 종류']}: {r['주석 내용'][:50]} | {r['나누기(짐작)']} → {r['나누기(확정)'] or '?'} | {r['상태']} |")
    open(out + '.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    print(out + '.csv', len(rows), '개')
    for r in rows:
        print('  ', r['번호'], r['판'], r['쪽'], r['문항'], r['칸'], '|', r['원래 글'][:30], '|', r['나누기(짐작)'], '|', r['주석 내용'][:40])
    return rows


# ---------------------------------------------------------------- 2교 — 바뀐 곳 (diffItems 를 PDF 글줄로)
def diff_items(B, C):
    """B = 1교 줄들, C = 2교 줄들 (쪽마다) → [{쪽, 종류, 칸, 전, 후}] — 내신백신 diffItems 규칙"""
    out = []
    for pi in range(max(len(B), len(C))):
        b = B[pi] if pi < len(B) else []; c = C[pi] if pi < len(C) else []
        if [l['s'] for l in b] == [l['s'] for l in c]:
            if all(abs(x['x0'] - y['x0']) < .6 and abs(x['y0'] - y['y0']) < .6 for x, y in zip(b, c)):
                continue
        bs = {}
        for l in b: bs.setdefault(l['s'], []).append(l)
        used = set()
        for l in c:
            same = [x for x in bs.get(l['s'], []) if id(x) not in used]
            if same:
                x = min(same, key=lambda x: abs(x['y0'] - l['y0']) + abs(x['x0'] - l['x0'])); used.add(id(x))
                if abs(x['y0'] - l['y0']) > .6 or abs(x['x0'] - l['x0']) > .6:
                    out.append({'쪽': pi + 1, '종류': '자리', '칸': [l['x0'], l['y0'], l['x1'], l['y1']], '전': '', '후': l['t']})
            else:
                out.append({'쪽': pi + 1, '종류': '바뀜', '칸': [l['x0'], l['y0'], l['x1'], l['y1']], '전': '', '후': l['t']})
        gone = [x for x in b if id(x) not in used]
        for g in gone:
            ch = [o for o in out if o['쪽'] == pi + 1 and o['종류'] == '바뀜' and not o['전'] and abs(o['칸'][1] - g['y0']) < 3]
            if ch: ch[0]['전'] = g['t']
            else: out.append({'쪽': pi + 1, '종류': '지움', '칸': [g['x0'], g['y0'], g['x1'], g['y1']], '전': g['t'], '후': ''})
    return out


def second(a):
    R1 = json.load(open(os.path.join(ROOT, a.전, '기록.json'), encoding='utf-8'))
    R2 = json.load(open(os.path.join(ROOT, a.후, '기록.json'), encoding='utf-8'))
    BB1 = json.load(open(os.path.join(ROOT, R1['지문']['원고']['파일']), encoding='utf-8'))
    BB2 = json.load(open(os.path.join(ROOT, R2['지문']['원고']['파일']), encoding='utf-8'))
    F1 = {(str(q), k): ts for q, k, t, ts in fields(BB1)}; F2 = {(str(q), k): ts for q, k, t, ts in fields(BB2)}
    rows = json.load(open(os.path.join(ROOT, a.목록), encoding='utf-8')) if a.목록 else []
    for r in rows:                                                     # 반영 상태: 그 칸 원고가 바뀌었으면 '반영됨' (확인됨은 사람이)
        key = (str(r['문항']), r['칸'])
        if key in F1 and F1[key] != F2.get(key):
            r['상태'] = '반영됨'; r['반영'] = R2['단계']
    summary = {}
    for pan in PANS:
        ch = diff_items([p['줄'] for p in R1['쪽지도'][pan]], [p['줄'] for p in R2['쪽지도'][pan]])
        src = os.path.join(ROOT, a.후, f"{R2['단계']}_교정지_{pan}.pdf")
        dst = os.path.join(ROOT, a.후, f"{R2['단계']}_교정지_{pan}_바뀐곳.pdf")
        d = fitz.open(src); off = SLUG + BLEED
        col = {'바뀜': (1, .55, 0), '지움': (.85, .1, .1), '자리': (.2, .6, .9)}
        for i, c in enumerate(ch, 1):
            pg = d[c['쪽'] - 1]; x0, y0, x1, y1 = c['칸']
            rr = fitz.Rect((x0 + off - .6) * MM, (y0 + off - .6) * MM, (x1 + off + .6) * MM, (y1 + off + .6) * MM)
            s = pg.new_shape()
            s.draw_rect(rr)
            s.finish(color=col[c['종류']], fill=col[c['종류']] if c['종류'] == '바뀜' else None, fill_opacity=.12, width=.8, dashes=None if c['종류'] == '바뀜' else '[2 1] 0')
            s.draw_circle((rr.x0 - 3.2 * MM, rr.y0 + 1.6 * MM), 1.6 * MM); s.finish(color=col[c['종류']], fill=col[c['종류']])
            s.commit()
            pg.insert_text((rr.x0 - 4.1 * MM, rr.y0 + 2.4 * MM), str(i), fontsize=6, color=(1, 1, 1))
            a2 = pg.add_text_annot(rr.tl, f"쪽 {c['쪽']} · {c['종류']}\n전: {c['전']}\n후: {c['후']}", icon='Note')
            a2.set_info(title='엔진 (2교 비교)', subject=f'바뀐 곳 {i}'); a2.update()
        lp = d.new_page(0, width=d[0].rect.width, height=d[0].rect.height)   # 맨 앞 '바뀐 곳 목록'
        y = 30 * MM
        put(lp, (25 * MM, y), f"{R2['단계']} 바뀐 곳 — {pan} ({len(ch)}곳) · 1교 대비", fontsize=12); y += 10 * MM
        for i, c in enumerate(ch[:60], 1):
            put(lp, (25 * MM, y), f"{i}. 쪽 {c['쪽']} · {c['종류']} · 전: {c['전'][:40]} → 후: {c['후'][:40]}", fontsize=7); y += 5 * MM
        if rows:
            y += 5 * MM; put(lp, (25 * MM, y), '반영 상태 (교정 목록과 같은 번호)', fontsize=10); y += 7 * MM
            for r in rows:
                put(lp, (25 * MM, y), f"{r['번호']} · {r['판']} {r['쪽']}쪽 · {r['문항']} {r['칸']} · {r.get('나누기(확정)') or r['나누기(짐작)']} · {r['상태']}", fontsize=7); y += 5 * MM
        d.save(dst)
        json.dump(ch, open(os.path.join(ROOT, a.후, f'바뀐곳_{pan}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)   # 권 편집기 '바뀐 곳만' 이 쪽 위에 그림 (재단선 기준 mm)
        summary[pan] = {'바뀐곳': len(ch), '종류': {k: sum(1 for c in ch if c['종류'] == k) for k in ('바뀜', '지움', '자리')}, '쪽': sorted({c['쪽'] for c in ch}), 'pdf': os.path.relpath(dst, ROOT).replace(os.sep, '/')}
    json.dump(rows, open(os.path.join(ROOT, a.후, '반영상태.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'바뀐곳': summary, '반영상태': [(r['번호'], r['상태']) for r in rows]}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd')
    b = sp.add_parser('묶음'); b.add_argument('--회', default='01'); b.add_argument('--단계', default='1교'); b.add_argument('--이름', default='', help="교정 회차 + 원고 차례 (예: '1교 · FINAL-01 v2 (11/20)') — 슬러그 · 기록"); b.add_argument('--원고', default='', help='없으면 권 설정 › 그 회 지금 원고'); b.add_argument('--메모', default='', help='권 편집기 편집 파일 (_work/편집/<권>_<회>.json) — 메모를 교정지에')
    m = sp.add_parser('목록'); m.add_argument('pdf', nargs='+')
    s = sp.add_parser('2교'); s.add_argument('--전', default='_work/교정/1교'); s.add_argument('--후', default='_work/교정/2교'); s.add_argument('--목록', default='')
    a = ap.parse_args()
    if a.cmd == '묶음' and not a.원고:                                    # 권 설정 › 그 회 지금 원고 (BB DB 회 = DB 마지막 엔진 입력, 2026-11-24)
        import bbdb; a.원고 = bbdb.지금원고(회=int(a.회))
    {'묶음': bundle, '목록': collect, '2교': second}[a.cmd](a)
