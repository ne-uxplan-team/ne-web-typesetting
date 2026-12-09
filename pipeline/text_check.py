"""원고 글 검사 (12/9, dev-hr) — 원고를 바꾸는 저장 길마다 같은 기준. GAP-07 · GAP-32 (docs/spec/09_구현_차이.md).

부르는 곳: 교정툴 저장 (pipeline/proofing_link.py) · /api/q-save · /api/item-save · /api/typo-fix (server/serve_parts/api.py) ·
/api/collab '올리기' (server/serve_parts/collab.py) · Claude MCP 미리 검사 (tools/mcp/server.py). 규칙은 여기 한 곳.

한 문항 덩어리 (원고 본문 또는 해설 item) 를 고치기 전 · 뒤로 받아 비교 — **이번 고침이 새로 만든 문제만** 봄 (원고에 원래 있던 것은 저장을 막지 않음).
돌려줌: [{판, q, 칸, 경로, 말, 막음, 종류}] — 막음 True 가 하나라도 있으면 부르는 쪽이 저장 전에 거절 (Blocked).

✋ 막음
- 꾸밈 태그: <b> <i> <u> <mark> <br> 만 · 여닫이 짝 (차례까지) · 속성 없음 (app/pages/book-editor.html findMarks 를 서버로 옮김)
- 안내문 표 (27 · 28번만): <table> <tr> <th> <td> 속성 없음 · 첫 행 <th> 머리행 · 나머지 <td> · 행마다 칸 수 같음 (병합 없음) · 칸 안 = 글 + <mark> (pipeline/suneung_ipgu.py TBL)
- 문항 자리 (type · q_number · group_range · 세트 하위 문항) · 선지 개수 · 선지 순서 · 배점 (points)
- 정답 (answer · answer_index): Claude 길만 막음. 사람 길 (교정툴 · 문항 고치기) 은 경고 (12/9 — 교정툴 1208 판 해설 머리에 정답 고르기가 있음)
- Claude 길: MCP 막은 칸 (CLAUDE_LOCKED) 전부
- 빈 배경지식 (제목 · 내용 모두 빔) — [+ 배경지식] 만 누르고 저장하면 지면에 빈 상자가 찍혀서
📋 경고 (저장은 됨)
- 보이지 않는 글자: &nbsp; · U+00A0 · 폭 없는 공백 (U+200B~200D · U+FEFF) · 줄 끝 공백
- 서체에 없는 글자: 그 책 고른 서체 세트로 (server/serve_parts/fontcheck.빠진글자 — /api/font-check 와 같은 판정). 서체 파일이 하나라도 없으면 (Render 등) 건너뜀
- 정답 바뀜 (사람 길) — '해설 · 오답 분석 다시 확인'
ℹ 서식만 바뀜 (글은 같고 태그만 다름) → 부르는 쪽이 이력 종류를 '서식' 으로 (format_only)
"""
import os, re, sys, json, html

ALLOWED_TAGS = ('b', 'i', 'u', 'mark', 'br')
# Claude (MCP · /api/collab 도구 Claude) 가 못 고치는 칸 — 정답 · 번호 · 배점 · 분류 · 도표 값 (docs/명세/01_정책서.md 1-3, 12/7). tools/mcp/server.py 도 이것을 씀
CLAUDE_LOCKED = {'type', 'q_number', 'group_range', 'q_type', 'q_type_code', 'answer', 'answer_index', 'points', 'engine_type', 'band', 'genre',
                 'chart_image', 'source_data'}
STRUCT_KEYS = ('type', 'q_number', 'group_range')
ANSWER_KEYS = ('answer', 'answer_index')
TABLE_ITEMS = {27, 28}                                                   # 안내문 표를 쓰는 번호 (원고팀 규약 11/30)
ENGLISH_FIELDS = {'passage', 'passage_blocks', 'choices', 'summary_passage', 'given_sentence', 'sentence', 'term'}   # 영문 본문 서체로 찍히는 칸 (짐작 — 나머지는 한글 서체)
FONT_EN = ('영문 본문 보통',)
FONT_KO = ('한글 명조 보통', '한글 고딕 보통')
CAP = 2000                                                               # 이력에 남기는 칸 글 길이

_TAG = re.compile(r'<[^>]*>?')
_INVISIBLE = [(re.compile(r'&nbsp;|&#160;|&#xa0;', re.I), '&nbsp; (붙는 빈칸)'), (re.compile(' '), 'U+00A0 (붙는 빈칸)'),
              (re.compile('[​-‍]'), '폭 없는 공백 (U+200B~200D)'), (re.compile('﻿'), 'U+FEFF (폭 없는 공백)'),
              (re.compile(r'[ \t]+(?=<br\s*/?>|\n|$)', re.I), '줄 끝 공백')]

_NAME = {'stem': '발문', 'passage': '지문', 'choices': '선지', 'footnote': '각주', 'term': '낱말', 'meaning': '뜻', 'summary_passage': '요약문',
         'vocabulary': '어휘', 'choice_translations': '선지 해석', 'explanation': '문제 해설', 'interpretation': '해석', 'syntax_notes': '구문 해설',
         'sentence': '문장', 'note': '설명', 'line': '행', 'flow_table': '흐름표', 'order_table': '순서 표', 'insertion_guide': '삽입 표', 'background': '배경지식',
         'title': '제목', 'text': '내용', 'distractor_rationale': '오답 분석', 'summary_interpretation': '요약문 해석', 'correction': '고칠 낱말',
         'label': '단계', 'cell': '내용', 'content': '내용', 'clues': '주요 단서', 'given_sentence': '주어진 문장', 'before': '앞', 'after': '뒤',
         'passage_blocks': '지문 덩어리', 'answer': '정답 글', 'answer_index': '정답 번호', 'points': '배점', 'type_label': '유형 이름'}   # bbdb.NAME 과 같은 말


class Blocked(ValueError):
    """막음이 있는 저장 — 부르는 쪽은 이 글 (문항 · 칸 · 문제) 로 400"""
    def __init__(self, issues):
        self.issues = [x for x in issues if x.get('막음')]
        super().__init__('저장하지 않았어요 — 고쳐야 할 곳: ' + ' / '.join(line(x) for x in self.issues[:8]) + (f' 외 {len(self.issues) - 8}개' if len(self.issues) > 8 else ''))


# ---------- 글 하나 ----------
def plain(s):
    """꾸밈 · 이름 글자를 뺀 화면 글 (서식만 바뀐 것을 알아보려고)"""
    s = re.sub(r'<br\s*/?>', ' ', str(s or ''), flags=re.I)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', '', s))).strip()


def _marks(t):
    """꾸밈 태그 — 첫 문제 글 하나 (없으면 None). findMarks (app/pages/book-editor.html) 와 같은 규칙"""
    stack = []
    for m in _TAG.finditer(t):
        tag = m.group(0)
        if re.fullmatch(r'<br\s*/?>', tag, re.I):
            continue
        k = re.fullmatch(r'<(/?)(b|i|u|mark)>', tag)
        if not k:
            if re.fullmatch(r'</?(b|i|u|mark|br)\b[^>]*>', tag, re.I):
                return f'태그에 속성 · 대문자를 쓸 수 없어요 {tag[:40]} — <b> <i> <u> <mark> <br> 그대로'
            return f'쓸 수 없는 태그 {tag[:40]} — <b> <i> <u> <mark> <br> 만 돼요'
        if not k.group(1):
            stack.append(k.group(2))
        elif (stack.pop() if stack else None) != k.group(2):
            return f'<{k.group(2)}> 의 짝이 안 맞아요 — 열고 닫는 차례를 확인해 주세요'
    return f'<{stack[-1]}> 를 열고 안 닫았어요 — </{stack[-1]}> 를 넣어 주세요' if stack else None


def _table(inner):
    """<table> 안 → 규약 위반 글 목록"""
    out = []
    for tag in _TAG.findall(inner):
        if not re.fullmatch(r'</?(tr|th|td|mark)>', tag):
            out.append(f'표 안에 쓸 수 없는 태그 {tag[:40]} — <tr> <th> <td> <mark> 만 · 속성 (칸 병합 등) 없이'); break
    rows = re.findall(r'<tr>(.*?)</tr>', inner, re.S)
    if re.sub(r'<tr>.*?</tr>', '', inner, flags=re.S).strip():
        out.append('표 안 <tr> 밖에 글이 있어요')
    cells = [re.findall(r'<(th|td)>(.*?)</\1>', r, re.S) for r in rows]
    if not rows:
        out.append('표에 줄 (<tr>) 이 없어요')
    elif not all(t == 'th' for t, _ in cells[0]) or not cells[0]:
        out.append('표 첫 줄은 모두 <th> (머리행) 여야 해요')
    if any(t != 'td' for r in cells[1:] for t, _ in r):
        out.append('표 둘째 줄부터는 <td> 만 써요')
    if len({len(r) for r in cells}) > 1:
        out.append('표 줄마다 칸 수가 달라요 (칸 병합 없이)')
    for r, c in zip(rows, cells):
        if re.sub(r'<(th|td)>.*?</\1>', '', r, flags=re.S).strip():
            out.append('표 줄 안 칸 밖에 글이 있어요'); break
    return out


def text_issues(s, q=None):
    """글 하나 → [(막음, 종류, 말)]. q = 문항 번호 (표는 27 · 28번만)"""
    if not isinstance(s, str):
        return []
    out = []
    import suneung_ipgu as SI                                            # 안내문 표 규약 (TBL) 한 곳
    rest = s
    for m in SI.TBL.finditer(s):
        if not m.group(0).startswith('<table>'):
            out.append((True, '표', '<table> 에 속성을 쓸 수 없어요'))
        if q is not None and q not in TABLE_ITEMS:
            out.append((True, '표', f'표는 {" · ".join(map(str, sorted(TABLE_ITEMS)))}번 안내문에서만 써요'))
        out += [(True, '표', x) for x in _table(m.group(1))]
        rest = rest.replace(m.group(0), ' ', 1)
    bad = _marks(rest)
    if bad:
        out.append((True, '태그', bad))
    for rx, nm in _INVISIBLE:
        n = len(rx.findall(s))
        if n:
            out.append((False, '보이지 않는 글자', f'{nm} {n}곳 — 지면에서 안 보이거나 줄바꿈이 틀어질 수 있어요'))
    return out


# ---------- 문항 덩어리 비교 ----------
def _walk(o, p, out):
    """글 잎 [(경로, 글)] — dict 열쇠 (어휘 낱말) 도 글로"""
    if isinstance(o, str):
        out.append((p, o))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            _walk(v, p + [i], out)
    elif isinstance(o, dict):
        for k, v in o.items():
            if p and p[-1] == 'vocabulary':
                out.append((p + [k, '__key__'], k))
            _walk(v, p + [k], out)
    return out


def _get(o, p):
    try:
        for k in p:
            o = o[k]
        return o
    except (KeyError, IndexError, TypeError):
        return None


def qlabel(item):
    if not isinstance(item, dict):
        return None
    return item.get('q_number') if item.get('q_number') is not None else list(item.get('group_range') or []) or None


def field_name(item, p):
    """경로 → '42번 문제 해설' · '선지 3' · '어휘 › bend' 같은 이름"""
    parts, i = [], 0
    while i < len(p):
        k = p[i]
        if k == 'problems' and i + 1 < len(p) and isinstance(p[i + 1], int):
            sub = _get(item, p[:i + 2]) or {}
            parts.append(f"{sub.get('q_number', p[i + 1] + 1)}번"); i += 2; continue
        if k == '__key__':
            parts[-1:] = [f'{parts[-1]} (낱말)'] if parts else ['낱말']
        elif isinstance(k, int):
            parts[-1:] = [f'{parts[-1]} {k + 1}'] if parts else [str(k + 1)]
        elif i and p[i - 1] == 'vocabulary':
            parts.append(str(k))
        else:
            parts.append(_NAME.get(k, k))
        i += 1
    return ' › '.join(parts) or '문항'


def _leaves(item):
    """문항 덩어리 → [(경로, 잎 문항)] — 단독은 [([], item)], 세트는 하위 문항마다"""
    if isinstance(item, dict) and isinstance(item.get('problems'), list):
        return [([], item)] + [(['problems', i], x) for i, x in enumerate(item['problems']) if isinstance(x, dict)]
    return [([], item)]


def _qnum(item, p):
    """경로가 가리키는 문항 번호 (세트 하위면 그 번호)"""
    if len(p) >= 2 and p[0] == 'problems' and isinstance(p[1], int):
        return (_get(item, p[:2]) or {}).get('q_number')
    return item.get('q_number') if isinstance(item, dict) else None


def _font_family(p):
    return FONT_EN if any(isinstance(k, str) and k in ENGLISH_FIELDS for k in p) else FONT_KO


def item_issues(before, after, 판='', mode='human', 권=None):
    """한 문항 덩어리 고치기 전 · 뒤 → 새로 생긴 문제 [{판, q, 칸, 경로, 말, 막음, 종류}].
    mode: 'human' (교정툴 · 조판 화면 문항 고치기) | 'claude' (Claude MCP · /api/collab 도구 Claude). 권 = 서체 검사할 책 (없으면 서체 검사 안 함)"""
    before = before if isinstance(before, dict) else {}
    after = after if isinstance(after, dict) else {}
    q = qlabel(before) or qlabel(after)
    out = []

    def add(p, 막음, 종류, 말):
        out.append({'판': 판, 'q': q, '칸': field_name(after if _get(after, p) is not None else before, p), '경로': list(p), '말': 말, '막음': 막음, '종류': 종류})

    # 문항 자리 · 세트 하위 문항
    for k in STRUCT_KEYS:
        if before.get(k) != after.get(k) and (k in before or k in after):
            add([k], True, '문항 자리', f'{k} 는 바꿀 수 없어요 (문항 자리는 문제 교체로)')
    bp, ap = before.get('problems'), after.get('problems')
    if isinstance(bp, list) or isinstance(ap, list):
        if [x.get('q_number') for x in bp or [] if isinstance(x, dict)] != [x.get('q_number') for x in ap or [] if isinstance(x, dict)]:
            add(['problems'], True, '문항 자리', '세트 안 문항 (개수 · 번호 · 차례) 은 바꿀 수 없어요')
    # 잎 문항마다 값 칸
    for lp, a in _leaves(after):
        b = _get(before, lp) if lp else before
        if not isinstance(b, dict):
            continue
        for k in sorted(set(a) | set(b)):
            if k in ('problems',) + STRUCT_KEYS or a.get(k) == b.get(k):
                continue
            if k == 'choices':
                ca, cb = a.get(k), b.get(k)
                if not isinstance(ca, list) or not isinstance(cb, list) or len(ca) != len(cb):
                    add(lp + [k], True, '선지', '선지 개수는 바꿀 수 없어요')
                elif sorted(map(plain, ca)) == sorted(map(plain, cb)) and list(map(plain, ca)) != list(map(plain, cb)):
                    add(lp + [k], True, '선지', '선지 순서는 바꿀 수 없어요')
            elif k in ANSWER_KEYS:
                if mode == 'claude':
                    add(lp + [k], True, '정답', '정답은 고칠 수 없어요 — 사람에게 알려 주세요')
                elif k == 'answer_index' or a.get('answer_index') == b.get('answer_index'):   # 번호 · 글이 같이 바뀌면 한 줄
                    add(lp + [k], False, '정답', f"정답 바뀜 ({b.get(k)} → {a.get(k)}) — 해설 · 오답 분석 다시 확인" if k == 'answer_index'
                        else '정답 글 (answer) 바뀜 — 정답 선지 · 해설 · 오답 분석 다시 확인')
            elif k == 'points':
                add(lp + [k], True, '값', '배점 (3점) 은 교정에서 바꿀 수 없어요 — PM 에게 알려 주세요')
            elif mode == 'claude' and k in CLAUDE_LOCKED:
                add(lp + [k], True, '값', '고칠 수 없는 칸이에요 (정답 · 번호 · 배점 · 분류 · 도표 값) — 사람에게 알려 주세요')
            if k == 'background' and isinstance(a.get(k), dict):
                g = a[k]
                if not plain(g.get('title')) and not plain(g.get('text')) and not (isinstance(b.get(k), dict) and not plain(b[k].get('title')) and not plain(b[k].get('text'))):
                    add(lp + [k], True, '빈 배경지식', '배경지식 제목 · 내용이 다 비어 있어요 — 채우거나 [✕] 로 빼 주세요 (빈 상자가 지면에 찍혀요)')
    # 글 잎 — 이번에 새로 생긴 문제만
    font_new = {}
    for p, s in _walk(after, [], []):
        if p[-1] == '__key__':                                          # 어휘 낱말 — 전에도 같은 낱말이 있었으면 그대로
            old = s if isinstance(_get(before, p[:-2]), dict) and s in _get(before, p[:-2]) else None
        else:
            old = _get(before, p)
        if s == old:
            continue
        had = {(m, kind, msg) for m, kind, msg in text_issues(old if isinstance(old, str) else '', _qnum(after, p))}
        for m, kind, msg in text_issues(s, _qnum(after, p)):
            if (m, kind, msg) in had:
                continue
            if kind == '보이지 않는 글자':                                # 같은 종류가 원래 있었으면 (곳 수만 늘어도) 새 문제로 보지 않음
                if any(k2 == kind and msg.split(' ')[0] == x.split(' ')[0] for _, k2, x in had):
                    continue
            add(p, m, kind, msg)
        new = set(plain(s)) - set(plain(old) if isinstance(old, str) else '')
        if new:
            for fam in _font_family(p):
                font_new.setdefault(fam, {}).setdefault(tuple(p), set()).update(new)
    if 권 and font_new:
        miss = font_missing(권, {fam: ''.join(sorted({c for v in d.values() for c in v})) for fam, d in font_new.items()})
        for fam, chars in miss.items():
            for p, cs in font_new.get(fam, {}).items():
                hit = ''.join(sorted(set(chars) & cs))
                if hit:
                    add(list(p), False, '서체', f"'{hit}' 는 이 책 서체 ({fam.rsplit(' ', 1)[0]}) 에 없어요 — 출고 검사 (Type 3) 에서 걸려요")
    seen, uniq = set(), []                                               # 서체 두 벌 (명조 · 고딕) 이 같은 글자를 알리면 한 줄로
    for x in out:
        key = (x['판'], tuple(x['경로']), x['종류'], x['말'] if x['종류'] != '서체' else x['말'].split("'")[1])
        if key not in seen:
            seen.add(key); uniq.append(x)
    return uniq


def path_issues(item, 경로, 전, 후, 판='', mode='human', 권=None):
    """칸 하나 (경로 = item 안 경로) 를 고칠 때 — item 은 지금 원고 문항. 전 값이 다르면 그 칸 값을 그대로 씀 (그 사이 바뀜은 bbdb 가 거절)"""
    import copy
    b = copy.deepcopy(item); a = copy.deepcopy(item)
    x, y = b, a
    try:
        for k in 경로[:-1]:
            x, y = x[k], y[k]
        x[경로[-1]] = 전; y[경로[-1]] = 후
    except (KeyError, IndexError, TypeError):
        return [{'판': 판, 'q': qlabel(item), '칸': field_name(item, 경로), '경로': list(경로), '말': '원고에 없는 칸이에요', '막음': True, '종류': '칸'}]
    return item_issues(b, a, 판, mode, 권)


def check_db_changes(회차, 바뀜, mode='human', 권=None, 통째=False, 문항=None):
    """bbdb 저장 길 (/api/q-save · /api/item-save · /api/collab 올리기) 앞에서 — 지금 원고 (BB DB) 와 고친 뒤를 문항 덩어리로 비교.
    바뀜: 칸 = [{경로 [판, 차례, …], 후}] · 통째 = [{판, 차례, 후 (문항 dict)}]. 문항 = 그 문항 덩어리만 고치는지 확인 (Claude 길 — 경로가 다른 문항을 가리키면 막음).
    막음이 있으면 Blocked, 아니면 경고 목록"""
    import copy, bbdb
    A, H = bbdb.읽기(회차)
    issues, 덩 = [], {}
    자리 = {(d['판'], d['차례']) for d in bbdb.문항원문(회차, 문항)} if 문항 is not None else None
    for c in 바뀜 or []:
        try:
            판, 차례 = (c['판'], int(c['차례'])) if 통째 else (c['경로'][0], int(c['경로'][1]))
            now = (A if 판 == '본문' else H)['items'][차례] if 판 in ('본문', '해설') else None
        except (KeyError, IndexError, TypeError, ValueError):
            now = None
        if now is None:
            issues.append({'판': str(c.get('판') or (c.get('경로') or ['?'])[0]), 'q': 문항, '칸': '문항', '경로': [], '말': '원고에 없는 문항 자리예요', '막음': True, '종류': '칸'})
            continue
        if 자리 is not None and (판, 차례) not in 자리:
            issues.append({'판': 판, 'q': 문항, '칸': '문항', '경로': [], '말': f'{문항}번이 아닌 문항 자리를 고치려 해요', '막음': True, '종류': '칸'})
            continue
        if 통째:
            덩[(판, 차례)] = (now, c.get('후'))
            continue
        _, after = 덩.setdefault((판, 차례), (now, copy.deepcopy(now)))
        x, p = after, c['경로'][2:]
        try:
            for k in p[:-1]:
                x = x[k]
            if p[-1] not in (x if isinstance(x, dict) else range(len(x))):
                raise KeyError(p[-1])
            x[p[-1]] = c.get('후')
        except (KeyError, IndexError, TypeError):
            issues.append({'판': 판, 'q': qlabel(now), '칸': field_name(now, p), '경로': list(p), '말': '원고에 없는 칸이에요', '막음': True, '종류': '칸'})
    for (판, _), (now, after) in 덩.items():
        if not isinstance(after, dict):
            issues.append({'판': 판, 'q': qlabel(now), '칸': '문항', '경로': [], '말': '문항 JSON 은 { … } 하나여야 해요', '막음': True, '종류': '칸'})
            continue
        issues += item_issues(now, after, 판, mode, 권)
    if any(x['막음'] for x in issues):
        raise Blocked(issues)
    return issues


def scan(item, 판='', 권=None):
    """지금 원고 문항 하나를 통째로 (전 = 없음) — 원고에 원래 있는 문제 목록 (보고용 · 저장과 무관). 문항 자리 · 정답 같은 '바뀜' 규칙은 안 봄"""
    out = []
    for lp, a in _leaves(item):
        g = a.get('background')
        if isinstance(g, dict) and not plain(g.get('title')) and not plain(g.get('text')):
            out.append({'판': 판, 'q': qlabel(item), '칸': field_name(item, lp + ['background']), '경로': lp + ['background'], '말': '배경지식이 비어 있어요', '막음': True, '종류': '빈 배경지식'})
    글 = _walk(item, [], [])
    for p, s in 글:
        for m, kind, msg in text_issues(s, _qnum(item, p)):
            out.append({'판': 판, 'q': qlabel(item), '칸': field_name(item, p), '경로': p, '말': msg, '막음': m, '종류': kind})
    if 권:
        fam = {}
        for p, s in 글:
            for f in _font_family(p):
                fam.setdefault(f, set()).update(plain(s))
        miss = font_missing(권, {f: ''.join(sorted(c)) for f, c in fam.items()})
        for p, s in 글:
            hit = ''.join(sorted({c for f in _font_family(p) for c in miss.get(f, '')} & set(plain(s))))
            if hit:
                out.append({'판': 판, 'q': qlabel(item), '칸': field_name(item, p), '경로': p, '말': f"'{hit}' 는 이 책 서체에 없어요", '막음': False, '종류': '서체'})
    return out


# ---------- 서체 ----------
_FONT = {}


def font_missing(권, 쓴글자):
    """{서체 이름: 글자} → {서체 이름: 없는 글자} (server/serve_parts/fontcheck.빠진글자). 서체 파일이 하나라도 없거나 못 읽으면 {} (Render · fontTools 없음)"""
    try:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if os.path.join(root, 'server') not in sys.path:
            sys.path.insert(0, os.path.join(root, 'server'))
        from serve_parts import fontcheck
        import fontTools  # noqa: F401
        if 권 not in _FONT:
            _FONT[권] = not fontcheck.검사(권).get('없음')
        if not _FONT[권]:
            return {}
        return fontcheck.빠진글자(권, None, 쓴글자).get('빠짐') or {}
    except Exception:  # noqa: BLE001 — 서체 검사는 경고만
        return {}


# ---------- 이력 · 화면 ----------
def line(x):
    """화면 · 오류 글 한 줄 — '22번 해설 › 문제 해설: …'"""
    q = x.get('q')
    q = '~'.join(map(str, q)) if isinstance(q, (list, tuple)) else q
    return f"{q}번 {x.get('판') or ''} › {x.get('칸')}: {x.get('말')}".replace('  ', ' ')


def check_lines(issues):
    """교정툴 화면 (setChecks · ERR 상자) 에 붙일 줄 — 막음 / 경고"""
    return [f"{'막음' if x['막음'] else '경고'} · {x.get('판') or ''} › {x.get('칸')}: {x.get('말')}" for x in issues]


def _cap(v):
    s = v if isinstance(v, str) else ('(없음)' if v is None else json.dumps(v, ensure_ascii=False))
    return s if len(s) <= CAP else s[:CAP] + f'… (+{len(s) - CAP}자)'


def changes(before, after):
    """이력용 — 칸마다 [{경로, 칸, 전, 후, 서식만}]. 글 칸은 글 그대로 (CAP 자까지), 칸을 더하거나 뺀 것은 JSON 글"""
    out = []

    def rec(a, b, p):
        if a == b:
            return
        if isinstance(a, dict) and isinstance(b, dict):
            for k in list(a) + [k for k in b if k not in a]:
                rec(a.get(k), b.get(k), p + [k])
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for i, (x, y) in enumerate(zip(a, b)):
                rec(x, y, p + [i])
        else:
            out.append({'경로': p, '칸': field_name(after if _get(after, p) is not None else before, p) if p else '문항',
                        '전': _cap(a), '후': _cap(b), '서식만': isinstance(a, str) and isinstance(b, str) and plain(a) == plain(b)})
    rec(before, after, [])
    return out


def format_only(chs):
    return bool(chs) and all(c['서식만'] for c in chs)
