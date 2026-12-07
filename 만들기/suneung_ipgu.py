#!/usr/bin/env python3
"""원고 입구 — 원고팀 수능 JSON (있는 그대로) → 원고 약속 suneung-1.0 (E, 2026-11-16 · 문서/입력약속_suneung-1.0.md)

층 (내신백신 v2 와 같은 짜임 — 문서/세_틀_안내.md): 원고 입구(이 파일) → 원고 약속(suneung-1.0) → 조립표 + 권 설정(원고/파이널/) → 포맷 폴더(포맷/) → 엔진.
- 꼴은 내신백신 v2 계약 naesin-1.0 2단계 (문항 · 선택지 · 조각 · 글 조각) 그대로 + 수능 확장 (회 · 묶음 · 장문 · 지문 구분 · 도표 · 유형 · 배점 · 해설 코너).
- 원고팀 칸 이름은 바꾸라고 하지 않음 — 여기서 읽어 뜻으로 바꿈. 원고 속 디자인 지시는 뜻으로만:
    '주어진 문장(상자)' → 상자 '주어진 문장' · '요약문(↓ 아래 상자)' → 상자 '요약문' · <mark>(연한 하늘색) → 꾸밈 '하이라이트' ·
    '묶음 지시문만 찍고 개별 문항은 번호만' → 조립표 규칙 (묶음 '공통 지시')
- 원고 넣을 때 검사: 빠진 칸 · 모르는 칸 · 3점 (두 곳) · 정답 짝 · 그림 → 패킷 '검사' · '경고'

    import suneung_ipgu as SI;  packet = SI.make(본문_json, 해설_json, 그림폴더)
"""
import os, re, html

CIRC = '①②③④⑤'
CONTRACT = 'suneung-1.0'
# 유형 = 영문 코드 + 한글 이름 — 수능 DX q_type_code 와 맞댐 (F, 문서/수능DX_활용.md). 장문은 문항마다 코드 (번호로)
TYPE_CODE = {'목적': 'purpose', '심경 변화': 'mood_change', '필자의 주장': 'claim', '함축 의미 추론': 'implied_meaning', '요지': 'gist',
             '주제': 'topic', '제목': 'title', '도표': 'graph', '내용 불일치': 'bio_match', '내용 일치': 'bio_match',
             '안내문 불일치': 'notice_mismatch', '안내문 일치': 'notice_match', '어법': 'grammar', '어휘': 'vocabulary',
             '빈칸 추론': 'blank_inference', '흐름과 무관한 문장': 'irrelevant_sentence', '글의 순서': 'order',
             '주어진 문장의 위치': 'insertion', '요약문 완성': 'summary'}
LONG_CODE = {41: 'long_set_title', 42: 'long_set_vocab', 43: 'narrative_order', 44: 'narrative_reference', 45: 'narrative_match'}
CODE_SAME = {'blank_word': 'blank_inference', 'blank_phrase': 'blank_inference', 'blank_clause': 'blank_inference'}   # 원고팀 새 형식 빈칸 코드 → 문제은행 · DX 코드
TYPE_UNSURE = {'bio_match': "DX '내용 일치/불일치 (인물)' — 인물이 아닌 글이면 다른 코드일 수 있음 (확인 필요)"}
BOX = {'주어진 글': '주어진 글', '주어진 문장(상자)': '주어진 문장', '요약문(↓ 아래 상자)': '요약문'}
INLINE = {'도표', '어법', '어휘', '흐름과 무관한 문장', '주어진 문장의 위치'}          # 답 자리가 지문 안 (선지 줄 없음)
KNOWN = {'본문': {'회차', '제목', '편', '서식 안내', '문항'},
         '문항': {'번호', '발문', '지문', '선지', '각주', '배점', '도표', '묶음 지시문', '공통 발문', '문항'},
         '지문': {'구분', '내용'}, '도표': {'이미지'},
         '해설': {'회차', '제목', '편', '서식 안내', '정답표', '문항'}, '머리': {'번호', '정답', '유형', '번호·정답', '유형코드'},
         '코너': {'라벨', '내용', '항목', '표', '흐름표', '흐름표 구분', '안내 문구', '제목', '선지 해석', '요약문 해석', '문항', '번호'}}
# '흐름표 구분' ('▼') = 흐름표 단계 사이 표시 — 디자인 지시라 뜻(단계가 차례로 이어짐)만 읽고 모양은 컴포넌트 (흐름표)
DIV = {'본문', '주어진 글', '주어진 문장(상자)', '요약문(↓ 아래 상자)', '(A)', '(B)', '(C)', '(D)', '(E)'}


# ---------------------------------------------------------------- 글 → 글 조각 (naesin-1.0 2단계 꼴 + 꾸밈)
def pieces(s, 요약=False):
    """HTML 표시 → [{t, 꾸밈}] · 빈칸 ____ → {빈칸: {정답: null, 밑줄: 글자 수}} · 요약문 (A)(B) → {빈칸: {이름}}"""
    out, st = [], {'b': 0, 'i': 0, 'u': 0, 'mark': 0}
    NAME = {'b': '굵게', 'i': '기울임', 'u': '밑줄', 'mark': '하이라이트'}
    for tok in re.split(r'(<[^>]+>)', s or ''):
        if not tok:
            continue
        m = re.fullmatch(r'<(/?)(b|i|u|mark)>', tok)
        if m:
            st[m.group(2)] += -1 if m.group(1) else 1
            continue
        if tok.startswith('<'):
            continue
        for part in re.split(r'(_{4,}|\((?:A|B)\))' if 요약 else r'(_{4,})', html.unescape(tok)):
            if not part:
                continue
            if re.fullmatch(r'_{4,}', part):
                out.append({'빈칸': {'정답': None, '밑줄': len(part)}}); continue
            if 요약 and re.fullmatch(r'\((A|B)\)', part):
                out.append({'빈칸': {'정답': None, '이름': part[1]}}); continue
            p = {'t': part}
            k = [NAME[x] for x in ('u', 'b', 'i', 'mark') if st[x]]
            if k:
                p['꾸밈'] = k
            out.append(p)
    return out


TBL = re.compile(r'<table\b[^>]*>(.*?)</table>', re.S | re.I)   # 안내문 표 (27 · 28 — 원고팀 규약 11/30: 첫 행 <th> = 머리행, 나머지 <td>, 칸 병합 · 속성 없음, 칸 안 글 + <mark> 만)


def table_of(h):
    """<table> 안 → {'머리': 첫 행이 모두 <th>, '행': [[칸 html]]}"""
    rows, head = [], False
    for i, tr in enumerate(re.findall(r'<tr\b[^>]*>(.*?)</tr>', h, re.S | re.I)):
        cells = re.findall(r'<(th|td)\b[^>]*>(.*?)</\1>', tr, re.S | re.I)
        if i == 0 and cells and all(t.lower() == 'th' for t, _ in cells):
            head = True
        rows.append([c.strip() for _, c in cells])
    return {'머리': head, '행': rows}


def segs(s):
    """글 → [('글', html) | ('표', {머리, 행})] — 표 태그 앞뒤로 나눔"""
    out, at = [], 0
    for m in TBL.finditer(s or ''):
        out.append(('글', s[at:m.start()])); out.append(('표', table_of(m.group(1)))); at = m.end()
    out.append(('글', (s or '')[at:]))
    return out


def lines(s):
    """줄 (<br>) 로 나눔 — 표는 줄마다 ' / ' 로 이은 줄글 (표 부품을 모르는 옛 길 · 해설 줄글 대신)"""
    s = TBL.sub(lambda m: '<br>' + '<br>'.join(' / '.join(r) for r in table_of(m.group(1))['행']) + '<br>', s or '')
    return re.split(r'<br\s*/?>', s)


def 표조각(t):
    return {'머리': t['머리'], '행': [[pieces(c) for c in r] for r in t['행']]}


def plain(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s or ''))


# ---------------------------------------------------------------- 본문
def body(blocks, warn, q):
    """지문 [{구분, 내용}] → 조각 [줄 · 상자 · 순서 줄]"""
    out = []
    for b in blocks or []:
        k, s = b.get('구분'), b.get('내용') or ''
        if k not in DIV:
            warn.append(f'{q}번 지문 구분 모름: {k!r} (줄글로)')
        if re.fullmatch(r'\([A-E]\)', k or ''):
            out.append({'종류': '줄', '꼴': '순서', '표': k, '글': pieces(s)}); continue
        ls = []                                                          # 줄 (글) · 표 (안내문 <table>) 차례대로
        for kind, x in segs(s):
            if kind == '표': ls.append(x)
            else: ls += [l for l in re.split(r'<br\s*/?>', x) if plain(l).strip()]
        letter = len(ls) > 1 and isinstance(ls[0], str) and plain(ls[0]).strip().startswith('Dear')
        rows = []
        for j, l in enumerate(ls):
            if isinstance(l, dict):
                rows.append({'종류': '줄', '꼴': '표', '표': 표조각(l)}); continue
            title = len(ls) > 1 and j == 0 and re.fullmatch(r'\s*<b>[^<]*</b>\s*', l)
            rows.append({'종류': '줄', '꼴': '제목' if title else ('글' if len(ls) == 1 else '줄글'), '글': pieces(l, 요약=(BOX.get(k) == '요약문'))})
        box = BOX.get(k) or ('편지' if letter else None)
        if box:
            out.append({'종류': '상자', '공통': False, '내용': box, '줄': rows})
        else:
            out.extend(rows)
    return out


def choices(list_, answer):
    out = []
    for c in list_ or []:
        m = re.match(r'\s*([①②③④⑤])\s*(.*)', c, re.S)
        if m:
            out.append({'번호': m.group(1), '글': plain(m.group(2)), '조각': pieces(m.group(2)), '정답': m.group(1) == answer})
    return out


def unknown(d, kind, where, warn):
    for k in set(d) - KNOWN[kind]:
        warn.append(f'{where}: 모르는 칸 {k!r} (읽지 않음)')


def item(o, q, ctx):
    warn, chk = ctx['경고'], ctx['검사']
    unknown(o, '문항', f'{q}번', warn)
    for b in o.get('지문') or []:
        unknown(b, '지문', f'{q}번 지문', warn)
    raw = o.get('발문') or ''
    p_stem = 3 if '[3점]' in raw else None
    p_field = {'[3점]': 3, None: None}.get(o.get('배점'), o.get('배점'))
    if p_stem and o.get('배점') is not None and p_field != 3:
        warn.append(f"{q}번 3점 표기가 다름 — 발문 끝 '[3점]' / 배점 칸 {o.get('배점')!r}"); chk['3점 두 곳 같음'] = False
    stem = re.sub(r'\s*\[3점\]\s*', ' ', raw).strip()
    ans = ctx['정답'].get(q)
    it = {'종류': '문항', '번호': str(q), '회차': ctx['회차'], '발문': plain(stem) or None, '발문조각': pieces(stem),
          '배점': 3 if (p_stem or p_field == 3) else 2, '묶음': ctx['묶음'](q),
          '조각': body(o.get('지문'), warn, q) + [{'종류': '주석', '글': pieces(f)} for f in o.get('각주') or []],
          '선택지': choices(o.get('선지'), ans), '정답': ans}
    if o.get('도표'):
        unknown(o['도표'], '도표', f'{q}번 도표', warn)
        name = o['도표'].get('이미지')
        have = bool(name and ctx['그림폴더'] and os.path.exists(os.path.join(ctx['그림폴더'], name)))
        it['조각'].insert(0, {'종류': '도표', '그림': name, '있음': have})
        if not have:
            warn.append(f"{q}번 도표 그림 '{name}' 없음 — 그림 자리만"); chk['그림 모두 있음'] = False
    it['선택지꼴'] = '①' if it['선택지'] else '지문 안'
    if it['선택지'] and len(it['선택지']) != 5:
        warn.append(f'{q}번 선택지 {len(it["선택지"])}개'); chk['빠진 칸 없음'] = False
    if not it['조각'] and not it['묶음']:
        warn.append(f'{q}번 지문 없음'); chk['빠진 칸 없음'] = False
    if it['발문'] is None and not it['묶음']:
        warn.append(f'{q}번 발문 없음'); chk['빠진 칸 없음'] = False
    if ans is None:
        warn.append(f'{q}번 정답 없음 (정답표)'); chk['정답 짝 맞음'] = False
    elif it['선택지'] and not any(c['정답'] for c in it['선택지']):
        warn.append(f'{q}번 정답 {ans} 이 선택지에 없음'); chk['정답 짝 맞음'] = False
    return it


# ---------------------------------------------------------------- 해설
def corner(c, warn, q):
    """코너 → {라벨, 꼴, 문단: [[글 조각]]} — 표 · 흐름표는 줄로 풀어 둠 (꼴로 표시 — 부품 받으면 엔진이 표로)"""
    unknown(c, '코너', f'{q}번 해설 코너', warn)
    P = lambda s: [pieces(l) for l in lines(s) if plain(l).strip()]
    paras, kinds = [], []
    if c.get('제목'):
        paras.append([{'t': plain(c['제목']), '꾸밈': ['굵게']}]); kinds.append('제목')
    if c.get('안내 문구'):
        paras += P(c['안내 문구'])
    for f in c.get('흐름표') or []:
        paras.append([{'t': plain(f.get('단계')) + '  ', '꾸밈': ['굵게']}] + pieces(re.sub(r'<br\s*/?>', ' ', f.get('내용') or ''))); kinds.append('흐름표')
    if isinstance(c.get('내용'), str):
        paras += P(c['내용'])
    if c.get('표'):
        t = c['표']; kinds.append('표')
        paras.append([{'t': ' · '.join(plain(h) for h in t.get('머리글', [])), '꾸밈': ['굵게']}])
        paras += [pieces(' · '.join(r)) for r in t.get('행', [])]
    for x in c.get('항목') or []:
        if isinstance(x, str):
            paras.append(pieces(x)); kinds.append('항목')
        elif '문장' in x:
            if str(x.get('행', '')).strip() in ('0행', '0'):
                warn.append(f"{q}번 구문 해설 줄 번호 '{x.get('행')}'")
            paras.append([{'t': x.get('행', ''), '꾸밈': ['밑줄'], '줄번호': True}, {'t': ' '}] + pieces(x['문장']))
            if x.get('설명'):
                paras.append(pieces(x['설명']))
            kinds.append('구문')
        elif '선지' in x:
            paras.append([{'t': plain(x['선지']), '꾸밈': ['굵게']}]); paras += P(x.get('분석')); kinds.append('오답')
    for k in ('선지 해석', '요약문 해석'):
        v = c.get(k)
        for s in ([v] if isinstance(v, str) else v or []):
            if isinstance(s, str):
                paras.append(pieces(s))
            else:
                paras += corner({kk: vv for kk, vv in s.items() if kk != '번호'}, warn, s.get('번호', q))['문단']
    for x in c.get('문항') or []:
        sub = corner({kk: vv for kk, vv in x.items() if kk != '번호'}, warn, q)['문단']
        if sub:
            sub[0] = [{'t': f"{x.get('번호')}  ", '꾸밈': ['굵게']}] + sub[0]
        paras += sub
    return {'라벨': c.get('라벨'), '꼴': sorted(set(kinds)) or ['글'], '문단': paras, '부품': parts(c, warn, q)}


def parts(c, warn, q):
    """코너 → 부품 목록 (해설 디자인틀 1차, 2026-11-20 — 표 · 흐름표 · 선지 해석 · 요약문 · 오답 · 구문 · 어휘 꼴을 줄글로 풀지 않고 그대로).
    원고 칸 이름 = 원고팀 JSON 그대로 (문서/입력약속_suneung-1.0.md). 엔진이 디자인틀 부품으로 그림"""
    P = lambda s: [pieces(l) for l in lines(s) if plain(l).strip()]
    out = []
    if c.get('제목'):
        out.append({'꼴': '제목', '글': pieces(c['제목'])})
    if c.get('안내 문구'):
        out.append({'꼴': '안내', '문단': P(c['안내 문구'])})
    if c.get('흐름표'):
        out.append({'꼴': '흐름표', '구분': c.get('흐름표 구분'), '행': [{'단계': pieces(f.get('단계') or ''), '내용': P(f.get('내용'))} for f in c['흐름표']]})
    if c.get('표'):
        t = c['표']
        out.append({'꼴': '표', '머리글': [pieces(h) for h in t.get('머리글') or []] or None, '행': [[P(x) for x in r] for r in t.get('행') or []]})
    if isinstance(c.get('내용'), str):                                    # 안내문 해석 속 <table> = 문단 자리에 {'표': …} (해설 엔진이 안내문 상자 안 표로)
        out.append({'꼴': '글', '문단': [y for kind, x in segs(c['내용']) for y in ([{'표': 표조각(x)}] if kind == '표' else P(x))]})
    its = c.get('항목') or []
    if its and all(isinstance(x, str) for x in its):
        out.append({'꼴': '낱말목록', '항목': [pieces(x) for x in its]})
    elif its and all(isinstance(x, dict) and '문장' in x for x in its):
        out.append({'꼴': '구문', '항목': [{'행': str(x.get('행', '')), '문장': pieces(x['문장']), '설명': P(x.get('설명'))} for x in its]})
    elif its and all(isinstance(x, dict) and '선지' in x for x in its):
        out.append({'꼴': '오답', '항목': [{'선지': [pieces(s) for s in re.split(r'\s+/\s+', x['선지'], 1)], '분석': P(x.get('분석'))} for x in its]})
    elif its:
        warn.append(f"{q}번 해설 {c.get('라벨')} 항목 꼴 섞임 — 줄글로"); out.append({'꼴': '글', '문단': [pieces(x if isinstance(x, str) else ' '.join(map(str, x.values()))) for x in its]})
    if c.get('요약문 해석'):
        out.append({'꼴': '요약문', '글': pieces(c['요약문 해석'])})
    v = c.get('선지 해석')
    if v:
        if isinstance(v, list) and v and isinstance(v[0], dict):
            for s in v:
                out.append({'꼴': '선지풀이', '번호': s.get('번호'), '선지': [pieces(x) for x in s.get('선지 해석') or []], '요약': bool(c.get('요약문 해석'))})
        else:
            out.append({'꼴': '선지풀이', '선지': [pieces(x) for x in (v if isinstance(v, list) else [v])], '요약': bool(c.get('요약문 해석'))})
    for x in c.get('문항') or []:
        out.append({'꼴': '문항', '번호': x.get('번호'), '부품': parts({kk: vv for kk, vv in x.items() if kk != '번호'}, warn, q)})
    return out


# ---------------------------------------------------------------- 묶기
def make(본문, 해설, 그림폴더=None, source=None):
    warn = []
    chk = {'빠진 칸 없음': True, '모르는 칸 없음': True, '3점 두 곳 같음': True, '정답 짝 맞음': True, '그림 모두 있음': True, '본문 = 해설 번호': True}
    unknown(본문, '본문', '본문', warn); unknown(해설, '해설', '해설', warn)
    회차 = 본문.get('회차')
    if 해설.get('회차') != 회차:
        warn.append(f"회차가 다름 — 본문 {회차} / 해설 {해설.get('회차')}"); chk['본문 = 해설 번호'] = False
    key = {int(x['번호']): x['정답'] for x in 해설.get('정답표', [])}
    groups = []
    for o in 본문['문항']:
        if o.get('문항'):
            a, b = map(int, o['번호'].split('~'))
            groups.append({'종류': '묶음', '범위': [a, b], '꼴': '장문', '지시': pieces(re.sub(r'^\s*\[\d+~\d+\]\s*', '', o.get('공통 발문') or '')),
                           '조각': body(o.get('지문'), warn, o['번호']) + [{'종류': '주석', '글': pieces(f)} for f in o.get('각주') or []]})
        elif o.get('묶음 지시문'):
            m = re.match(r'\s*\[(\d+)~(\d+)\]\s*(.*)', o['묶음 지시문'], re.S)
            groups.append({'종류': '묶음', '범위': [int(m.group(1)), int(m.group(2))], '꼴': '공통 지시', '지시': pieces(m.group(3)),
                           '_조립표규칙': "원고 '묶음 지시문만 찍고 개별 문항은 번호만' → 묶음 첫 문항 위에 지시 한 번 (조립표)"})
    gof = lambda q: next((f"{g['범위'][0]}~{g['범위'][1]}" for g in groups if g['범위'][0] <= q <= g['범위'][1]), None)
    ctx = {'경고': warn, '검사': chk, '회차': 회차, '정답': key, '그림폴더': 그림폴더, '묶음': gof}
    items = []
    for o in 본문['문항']:
        for x in (o['문항'] if o.get('문항') else [o]):
            items.append(item(x, int(x['번호']), ctx))
    by = {int(i['번호']): i for i in items}
    heads = []
    for e in 해설.get('문항', []):
        m = e['머리']; unknown(m, '머리', '해설 머리', warn)
        hs = m.get('번호·정답') or [{'번호': m.get('번호'), '정답': m.get('정답')}]
        cs = [corner(c, warn, hs[0]['번호']) for c in e.get('코너', [])]
        for k, h in enumerate(hs):
            q = int(h['번호']); heads.append(q)
            if q not in by:
                warn.append(f'해설 {q}번 — 본문에 없음'); chk['본문 = 해설 번호'] = False; continue
            name = m.get('유형')
            code = LONG_CODE.get(q) if len(hs) > 1 else TYPE_CODE.get(name) or CODE_SAME.get(h.get('유형코드') or m.get('유형코드'), h.get('유형코드') or m.get('유형코드'))   # 원고에 영문 유형 코드가 있으면 (원고팀 새 형식 — 이름이 짧아짐 '함축 의미' 등, 2026-11-24)
            by[q]['유형'] = {'코드': code or None, '이름': name, **({'확인': TYPE_UNSURE[code]} if code in TYPE_UNSURE else {})}
            if not code:
                warn.append(f"{q}번 유형 '{name}' — 코드 짝 없음 (확인 필요)")
            if h.get('정답') != key.get(q):
                warn.append(f'{q}번 정답 짝 다름 — 해설 머리 {h.get("정답")} / 정답표 {key.get(q)}'); chk['정답 짝 맞음'] = False
            by[q]['해설'] = {'코너': cs, '머리정답': h.get('정답')} if k == 0 else {'같이': int(hs[0]['번호']), '머리정답': h.get('정답')}
    if sorted(by) != sorted(heads) or sorted(by) != sorted(key):
        chk['본문 = 해설 번호'] = False
        warn.append(f'번호가 다름 — 본문 {sorted(by)} / 해설 {sorted(heads)} / 정답표 {sorted(key)}')
    for q, i in by.items():
        if 'type' not in i and '유형' not in i:
            warn.append(f'{q}번 유형 없음'); chk['빠진 칸 없음'] = False
        if '해설' not in i:
            warn.append(f'{q}번 해설 없음'); chk['빠진 칸 없음'] = False
    chk['모르는 칸 없음'] = not any('모르는 칸' in w for w in warn)
    zero = [w for w in warn if "줄 번호 '0행'" in w]
    warn = [w for w in dict.fromkeys(warn) if w not in zero]
    if zero:
        qs = sorted({int(re.match(r'(\d+)', w).group(1)) for w in zero})
        warn.append(f"구문 해설 줄 번호 '0행' — {len(qs)}문항 ({', '.join(map(str, qs))}) · 원고에 줄 번호 없음 (원고팀_요청 5)")
    set_no = int(re.sub(r'\D', '', 회차 or '1') or 1)
    return {'계약': CONTRACT, '회차': 회차, '회': set_no, '출처': source or {}, '묶음': groups, '문항': items,
            '정답표': {str(k): v for k, v in sorted(key.items())}, '검사': chk, '경고': warn}
