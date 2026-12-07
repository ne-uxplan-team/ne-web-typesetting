#!/usr/bin/env python3
"""오타 · 맞춤법 · 띄어쓰기 검사 (시제품 2026-11-24) — 회 원고 (BB DB) 전체 글 칸을 이 컴퓨터 안에서만 검사해 의심 목록을 냄.

★ 개발 · 운영 검토 필요: 지금은 '내부 규칙' 검사기 하나 (원고를 밖으로 보내지 않음). 한국어 맞춤법 · 띄어쓰기 · 문맥까지 제대로 하려면
  사내 설치형 맞춤법 엔진 · 회사 승인 AI API 등을 백엔드가 붙여야 함 — 검사기 = 아래 검사기들 목록 (같은 꼴 [{…}] 을 돌려주면 갈아 끼움).
  자세히 문서/맞춤법_검사.md

검사 (내부 규칙):
- 기계: 띄어쓰기 두 칸 · 문장부호 앞 띄어쓰기 · 괄호 짝 · 같은 낱말 두 번
- 영어 철자: 운영체제 낱말 사전 (맥 /usr/share/dict/words — 옛 사전이라 요즘 낱말은 없음) + 이 원고 어휘 · 두 번 넘게 쓴 낱말 · 대문자 낱말은 통과
- 한국어: 자주 틀리는 표기 목록 · 띄어쓰기 몇 꼴 (할수있다 · 것같다)
- 표기 통일: 숫자 + 단위 붙여쓰기 / 띄어쓰기가 한 회에 섞임 → 적은 쪽을 알림
결과 하나 = {경로, 이름, 문항, 종류, 글 (찾은 글), 제안, 앞, 뒤, 열쇠 (무시용)}

    import matchum_geomsa as MG;  MG.검사(회차) → [...]
"""
import os, re, json, html
from collections import Counter
import bbdb

DICT = next((p for p in ('/usr/share/dict/words', '/usr/dict/words') if os.path.exists(p)), None)
KO_RULES = [                                                         # (틀린 꼴, 바른 꼴) — 거의 늘 틀리는 것만 (문맥 따라 맞을 수 있는 것은 뺌)
    ('몇일', '며칠'), ('몇 일', '며칠'), ('금새', '금세'), ('웬지', '왠지'), ('왠만', '웬만'), ('왠일', '웬일'), ('어떻해', '어떡해'), ('됬', '됐'),
    ('할께', '할게'), ('할껄', '할걸'), ('갯수', '개수'), ('희안', '희한'), ('설겆이', '설거지'), ('오랫만', '오랜만'), ('일일히', '일일이'),
    ('깨끗히', '깨끗이'), ('곰곰히', '곰곰이'), ('틈틈히', '틈틈이'), ('번번히', '번번이'), ('낱낱히', '낱낱이'), ('어의없', '어이없'), ('역활', '역할'),
    ('뒷처리', '뒤처리'), ('윗층', '위층'), ('구지', '굳이'), ('않되', '안 되'), ('않돼', '안 돼'), ('안됬', '안 됐'), ('바껴', '바뀌어'), ('되요', '돼요'),
    ('되서', '돼서'), ('어짜피', '어차피'), ('짜집기', '짜깁기'), ('통채로', '통째로'), ('으례', '으레'), ('곱배기', '곱빼기'), ('널부러', '널브러'),
]
KO_SPACE = [                                                         # (찾을 꼴 정규식, 바른 꼴 만들기) — 띄어쓰기
    (re.compile(r'([가-힣]*[을를]?[가-힣])수(있|없)'), lambda m: None),   # 자리 표시 — 아래 _ko_space 에서
]
UNITS = ['달러', '원', '명', '개', '년', '세', '퍼센트', '킬로미터', '미터', '시간', '분', '초', '일', '월']
IRREG = set("""arose awoke awoken was were bore borne beat beaten became begun began bent bet bid bit bitten bled blew blown broke broken bred brought
built burnt burst bought cast caught chose chosen clung came cost crept cut dealt dug dove did done drew drawn dreamt drank drunk drove driven ate eaten fell fallen fed felt
fought found fled flung flew flown forbade forbidden forgot forgotten forgave forgiven froze frozen got gotten gave given went gone ground grew grown hung had heard hid hidden
hit held hurt kept knelt knew known laid led leapt left lent let lay lain lit lost made meant met mistook mistaken paid proved proven quit read rode ridden rang rung rose risen
ran said saw seen sought sold sent set shook shaken shed shone shot showed shown shrank shrunk shut sang sung sank sunk sat slept slid slung spoke spoken sped spent spun spat
split spread sprang sprung stood stole stolen stuck stung stank stunk strode struck strung strove striven swore sworn swept swam swum swung took taken taught tore torn told
thought threw thrown thrust trod trodden understood undertook undertaken underwent undergone woke woken wore worn wove woven wept won wound withdrew withdrawn wrung wrote written
overtook overtaken overcame overcome undid undone mislaid misled outgrew outgrown overheard oversaw overseen overthrew overthrown rebuilt redid redone rewrote rewritten
foresaw foreseen withheld withstood upheld""".split())
_word = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def _plain(raw):
    return bbdb._plain(raw)[0]


def _ctx(P, a, b):
    return P[max(0, a - 18):a], P[b:b + 18]


def _morph(w, D):
    """낱말 꼴 바꿈 (복수 · 과거 · 진행 · 부사 · 비교) 을 떼어 사전에 있나"""
    w = w.lower()
    if w in D or w in IRREG: return True
    if w.endswith("n't") and (w[:-3] in D or w in ("won't", "can't", "shan't")): return True   # 줄임 꼴
    if "'" in w and w.split("'")[0] in D and w.split("'")[1] in ('s', 'll', 're', 've', 'd', 'm', 't'): return True
    for suf, rep in (("'s", ''), ("s'", 's'), ('ies', 'y'), ('ied', 'y'), ('ier', 'y'), ('iest', 'y'), ('ily', 'y'), ('es', ''), ('s', ''), ('ed', ''), ('ed', 'e'),
                     ('ing', ''), ('ing', 'e'), ('ly', ''), ('er', ''), ('er', 'e'), ('est', ''), ('est', 'e'), ('ness', ''), ('ment', ''), ('ful', ''), ('less', '')):
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            b = w[:-len(suf)] + rep
            if b in D: return True
            if len(b) > 2 and b[-1] == b[-2] and b[:-1] in D: return True    # stopped → stop
    if '-' in w: return all(_morph(x, D) for x in w.split('-') if x)
    return False


def 검사(회차, 무시=()):
    칸 = bbdb.칸목록(회차, None)
    무시 = set(무시)
    out = []
    P = {i: _plain(c['글']) for i, c in enumerate(칸)}

    def 더(i, 종류, a, b, 제안, 열쇠=None):
        c, T = 칸[i], P[i]
        q = re.match(r'(\d+)', c['이름'])
        앞, 뒤 = _ctx(T, a, b)
        k = 열쇠 or f'{종류}|{T[a:b]}'
        if k in 무시: return
        out.append({'경로': c['경로'], '이름': c['이름'], '문항': int(q.group(1)) if q else None, '종류': 종류, '글': T[a:b], '제안': 제안, '앞': 앞, '뒤': 뒤, '열쇠': k})

    # 영어 사전 — 운영체제 사전 + 이 원고 어휘 · 두 번 넘게 쓴 낱말
    D = set()
    if DICT:
        D = {l.strip().lower() for l in open(DICT, encoding='utf-8', errors='ignore')}
    A, _ = bbdb.읽기(회차)
    for o in A['items']:
        for x in [o] + list(o.get('problems') or []):
            for k in (x.get('vocabulary') or {}):
                D.update(w.lower() for w in _word.findall(k))
    cnt = Counter(w.lower() for T in P.values() for w in _word.findall(T))
    seen_eng = set()
    for i, T in P.items():
        # 기계
        R0 = html.unescape(re.sub(r'<[^>]+>', '', 칸[i]['글']))          # 두 칸은 글 그대로에서 (화면 글 만들 때 한 칸으로 줄어듦)
        for m in re.finditer(r'(?<=\S)  +(?=\S)', R0):
            k = f"두 칸|{R0[max(0, m.start() - 12):m.end() + 12]}"
            if k not in 무시:
                q = re.match(r'(\d+)', 칸[i]['이름'])
                out.append({'경로': 칸[i]['경로'], '이름': 칸[i]['이름'], '문항': int(q.group(1)) if q else None, '종류': '띄어쓰기 두 칸', '글': ' ', '제안': '한 칸으로',
                            '앞': R0[max(0, m.start() - 18):m.start()], '뒤': R0[m.end():m.end() + 18], '열쇠': k})
        for m in re.finditer(r'(?<=[\w가-힣\)\]]) +([,.?!:;])(?=\s|$)', T): 더(i, '문장부호 앞 띄어쓰기', m.start(), m.end(), m.group(1))
        for m in re.finditer(r"\b([A-Za-z]{2,}|[가-힣]{2,}) \1\b", T, re.I):   # 줄바꿈 (<br> · \n) 을 사이에 둔 것은 표 · 줄 나눔이라 뺌 (28번 '코스⏎코스')
            R1 = re.sub(r'<[^>]+>', '', re.sub(r'<br\s*/?>', '\n', 칸[i]['글']))      # 꾸밈은 빼고 줄바꿈만 남긴 글 (28번 '<b>코스</b><br>코스 / 거리' = 소제목 + 표 머리)
            w_ = re.escape(m.group(1))
            if re.search(rf"{w_}[ \t]*\n\s*{w_}", R1, re.I) and not re.search(rf"{w_} {w_}", R1, re.I): continue
            더(i, '같은 낱말 두 번', m.start(), m.end(), m.group(1))
        for o, c_ in (('(', ')'), ('[', ']'), ('“', '”')):
            if T.count(o) != T.count(c_): 더(i, '괄호 · 따옴표 짝', 0, min(len(T), 24), f'{o} {T.count(o)}개 · {c_} {T.count(c_)}개', f'짝|{칸[i]["경로"]}|{o}')
        # 한국어 표기
        for bad, good in KO_RULES:
            for m in re.finditer(re.escape(bad), T): 더(i, '맞춤법', m.start(), m.end(), good)
        for m in re.finditer(r'([가-힣])(수)(있|없)', T):                  # 할수있다 → 할 수 있다 (앞 글자가 ㄹ 받침일 때)
            ch = m.group(1)
            if (ord(ch) - 0xAC00) % 28 == 8: 더(i, '띄어쓰기', m.start(), m.end(), f'{ch} 수 {m.group(3)}')
        for m in re.finditer(r'([가-힣])(것)(같)', T):                     # 하는것같다 → 하는 것 같다
            if m.group(1) not in '이그저무': 더(i, '띄어쓰기', m.start(), m.end(), f'{m.group(1)} 것 같')
        # 영어 철자
        if D:
            for m in _word.finditer(T):
                w = m.group(0)
                if len(w) < 3 or w[0].isupper() or cnt[w.lower()] >= 2 or _morph(w, D): continue
                if (w.lower(), i) in seen_eng: continue
                seen_eng.add((w.lower(), i)); 더(i, '영어 철자', m.start(), m.end(), '사전에 없는 낱말', f'영어 철자|{w.lower()}')
    # 표기 통일 — 숫자 + 단위 붙임 / 띄움이 섞임
    for u in UNITS:
        붙, 띄 = [], []
        for i, T in P.items():
            뒤 = r'(?![가-힣])' if len(u) > 1 else r'(?=[^가-힣]|[을를이가은는에의도만과와로]|$)'
            뒤 = r'' if len(u) > 1 else 뒤                                 # 두 글자 넘는 단위 (달러 · 퍼센트 …) 는 뒤에 조사가 와도 됨
            for m in re.finditer(rf'\d{u}{뒤}', T): 붙.append((i, m.start(), m.end()))
            for m in re.finditer(rf'\d {u}{뒤}', T): 띄.append((i, m.start(), m.end()))
        if 붙 and 띄:
            적은, 꼴 = (띄, f'숫자{u} (붙여 씀이 {len(붙)}곳)') if len(띄) <= len(붙) else (붙, f'숫자 {u} (띄어 씀이 {len(띄)}곳)')
            for i, a, b in 적은: 더(i, '표기 통일', a, b, 꼴)
    # 같은 칸 · 같은 글 · 같은 종류는 하나만
    uniq, seen = [], set()
    for r in out:
        k = (json.dumps(r['경로']), r['종류'], r['글'], r['앞'])
        if k not in seen: seen.add(k); uniq.append(r)
    return sorted(uniq, key=lambda r: (r['문항'] or 0, 0 if r['경로'][0] == '본문' else 1))


def 무시목록(회차):
    p = os.path.join(bbdb.폴더(회차), '검사_무시.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []


def 무시더하기(회차, 열쇠):
    L = 무시목록(회차)
    if 열쇠 not in L: L.append(열쇠)
    json.dump(L, open(os.path.join(bbdb.폴더(회차), '검사_무시.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return L
