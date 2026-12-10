#!/usr/bin/env python3
"""BB DB 흉내 (시제품, 2026-11-24) — 원고팀 새 형식 JSON 을 'BB DB' 로 두고, 조판 지면에서 고친 오탈자를 그 DB JSON 칸에 바로 써 넣음.

진짜 BB 서버 대신 이 폴더 안 파일: _work/BB_DB/<회차>/ 본문.json · 해설.json (원고팀 새 형식 그대로) · 이력.jsonl (누가 · 언제 · 어느 칸 · 전 → 후)
고친 뒤: DB → 옛 꼴 (만들기/suneung_sae.py) → 입구 (suneung_ipgu) → 엔진 입력 BB_r<n>.json (고칠 때마다 새 번호 — 화면이 새 파일을 읽게).
엔진 · 디자인틀은 손대지 않음. 칸 찾기 = 지면에서 고른 글 + 앞뒤 글 (같은 줄) 로 DB 글 칸을 찾음 (엔진에 출처 표시를 달지 않음).

쓰는 법:
  python3 만들기/bbdb.py --넣기 <새 형식 본문.json> <해설.json>     → DB 만들고 BB_r0.json
  import bbdb;  bbdb.찾기(회차, 문항, 글, 앞, 뒤) · bbdb.고치기(회차, 경로, 글, 앞, 뒤, 바꿀, 누가)
"""
import os, re, sys, json, html, time, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('만들기'))
import suneung_sae as SS, suneung_ipgu as SI, json_bb
DBROOT = ne_paths.at('_work', 'BB_DB')
그림폴더 = ne_paths.at('자료', '샘플_1회')

# 화면에 찍히지 않는 칸 (값 · 분류 · 출처) — 오탈자 찾기에서 뺌
SKIP = {'type', 'q_number', 'q_type', 'q_type_code', 'genre', 'band', 'topic_phrase', 'engine_type', 'origin_passage', 'answer', 'answer_index',
        'sample_answer', 'mc_sa', 'chart_image', 'source_data', 'render_code', 'source_title', 'source_url', 'added_marker', 'set', 'guide',
        'group_range', 'shared', 'sent_idx', 'modified', 'awkward', 'choice_translations_shown', 'points', '배점',
        'sources'}                                                        # 배경지식 출처 (URL) — 지면에 안 찍힘
NAME = {'stem': '발문', 'passage': '지문', 'choices': '선지', 'footnote': '각주', 'term': '낱말', 'meaning': '뜻', 'summary_passage': '요약문',
        'vocabulary': '어휘', 'choice_translations': '선지 해석', 'explanation': '문제 해설', 'interpretation': '해석', 'syntax_notes': '구문 해설',
        'sentence': '문장', 'note': '설명', 'line': '행', 'flow_table': '흐름표', 'order_table': '순서 표', 'insertion_guide': '삽입 표', 'background': '배경지식',
        'title': '제목', 'text': '내용', 'distractor_rationale': '오답 분석', 'summary_interpretation': '요약문 해석', 'correction': '고칠 낱말',
        'label': '단계', 'cell': '내용', 'content': '내용', 'clues': '주요 단서', 'given_sentence': '주어진 문장', 'before': '앞', 'after': '뒤', 'problems': '문항'}


def 폴더(회차): return os.path.join(DBROOT, 회차)
def rel(p): return ne_paths.rel(p).replace(os.sep, '/')
def 읽기(회차): return tuple(json.load(open(os.path.join(폴더(회차), f), encoding='utf-8')) for f in ('본문.json', '해설.json'))


def 쓰기(회차, A, H):
    for f, d in (('본문.json', A), ('해설.json', H)):
        p = os.path.join(폴더(회차), f); t = p + '.tmp'
        json.dump(d, open(t, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(t, p)


def 이력(회차):
    p = os.path.join(폴더(회차), '이력.jsonl')
    return [json.loads(l) for l in open(p, encoding='utf-8')] if os.path.exists(p) else []


def 짓기(회차):
    """DB → 옛 꼴 · 입구 · 엔진 입력. 고칠 때마다 BB_r<n>.json (n = 이력 수)"""
    A, H = 읽기(회차)
    본문, 해설, note = SS.to_old(A, H)
    d = 폴더(회차)
    그림 = {}                                                             # 도표 데이터 → SVG (만들기/chart_svg.py) — 원고 그림 파일이 없을 때 DB 폴더에 그려 둠
    import chart_svg
    for o in A['items']:
        if o.get('chart_image') and o.get('source_data') and not os.path.exists(os.path.join(그림폴더, o['chart_image'])):
            svg = chart_svg.make(o['source_data'])
            if svg:
                f = f"도표_{o['q_number']}.svg"; open(os.path.join(d, f), 'w', encoding='utf-8').write(svg); 그림[str(o['q_number'])] = f
    for m in 본문['문항']:
        if m.get('번호') in 그림: m['도표'] = {'이미지': 그림[m['번호']]}
    for f, x in (('옮김_본문.json', 본문), ('옮김_해설.json', 해설)):   # 옮김 = 권 설정 › 회 › 원고 (문제 교체도 이걸로 짬) — 그린 도표 이름까지
        json.dump(x, open(os.path.join(d, f), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    P = SI.make(본문, 해설, d if 그림 else 그림폴더)
    B = json_bb.to_bb(P)
    그림이음(B, 회차)
    B['BB_DB'] = {'회차': 회차, '고친수': len(이력(회차)), '경고': note}
    있는 = [int(x) for x in re.findall(r'BB_r(\d+)\.json', ' '.join(os.listdir(d)))]
    n = max(있는) + 1 if 있는 else 0                                     # 있는 파일 다음 번호 (기록을 비워도 옛 번호와 겹치지 않게 — 11/24)
    out = os.path.join(d, f'BB_r{n}.json')
    json.dump(B, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    return rel(out)


def 미리짓기(회차, A, H, out):
    """저장 없이 미리 보기 (12/7, 교정 화면) — 짓기 와 같은 변환을 주어진 본문 · 해설 (A · H) 로. DB 파일 · 이력 · BB_r 번호 · 옮김 파일은 건드리지 않고 out 하나에만 씀.
    도표 그림은 DB 폴더에 이미 그려 둔 것만 씀 (새로 그리지 않음)"""
    본문, 해설, note = SS.to_old(A, H)
    d = 폴더(회차)
    그림 = {}
    for o in A['items']:
        f = f"도표_{o.get('q_number')}.svg"
        if o.get('chart_image') and o.get('source_data') and not os.path.exists(os.path.join(그림폴더, o['chart_image'])) and os.path.exists(os.path.join(d, f)):
            그림[str(o['q_number'])] = f
    for m in 본문['문항']:
        if m.get('번호') in 그림: m['도표'] = {'이미지': 그림[m['번호']]}
    P = SI.make(본문, 해설, d if 그림 else 그림폴더)
    B = json_bb.to_bb(P)
    그림이음(B, 회차)
    B['BB_DB'] = {'회차': 회차, '미리': True, '경고': note}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    t = out + '.tmp'
    json.dump(B, open(t, 'w', encoding='utf-8'), ensure_ascii=False); os.replace(t, out)
    return rel(out)


def 엔진입력(r):
    """권 설정 › 회 하나 (dict) → 지금 엔진 입력 경로. BB DB 회 = DB 의 마지막 BB_r<n> (원고 수정 · 되돌리기 반영), 아니면 엔진입력 칸"""
    db = r.get('BB_DB')
    if db and os.path.isdir(폴더(db)):
        L = sorted((f for f in os.listdir(폴더(db)) if re.fullmatch(r'BB_r\d+\.json', f)), key=lambda f: int(re.sub(r'\D', '', f)))
        if L: return rel(os.path.join(폴더(db), L[-1]))
    return r.get('엔진입력')


def 권회(권='파이널', 회=1):
    K = json.load(open(ne_paths.at('원고', f'권_{권}.json'), encoding='utf-8'))
    return next(r for r in K['회'] if r['회'] == int(회))


def 지금원고(권='파이널', 회=1):
    """도구 (출고 · 교정지 · 환경 확인) 가 --원고 를 안 받았을 때 — 권 설정이 가리키는 지금 원고"""
    return 엔진입력(권회(권, 회))


def 그림이음(B, 회차):
    """엔진 입력의 도표 그림이 DB 폴더에 있으면 — 엔진은 그림을 _work/원고/ 기준으로 읽음 → 거기서 본 자리로 · 크기 = 그림 판 (88.5 × 72.5 mm)"""
    import chart_svg
    d = 폴더(회차)
    for o in B.get('items', []):
        f = (o.get('figure') or {}).get('src')
        if f and '/' not in f and os.path.exists(os.path.join(d, f)):
            o['figure'].update({'src': os.path.relpath(os.path.join(d, f), ne_paths.at('_work', '원고')).replace(os.sep, '/'), 'w': chart_svg.W_MM, 'h': chart_svg.H_MM})
    return B


def 기록비우기(회차):
    """원고 수정 기록 (이력) 을 비움 — 이력 · 예전 엔진 입력은 _옛/<시각>/ 으로 치우고 지금 DB 로 새 BB_r0 (되돌리기는 여기서부터)"""
    d = 폴더(회차)
    old = [f for f in os.listdir(d) if re.fullmatch(r'BB_r\d+\.json|이력\.jsonl', f)]
    if old:
        keep = os.path.join(d, '_옛', time.strftime('%m%d_%H%M%S') + '_기록비움'); os.makedirs(keep, exist_ok=True)
        for f in old: shutil.move(os.path.join(d, f), os.path.join(keep, f))
    return 짓기(회차)


class 보관실패(RuntimeError):
    """다시 넣기 전 보관 (_옛/<시각>/) 을 못 함 — 아무것도 쓰지 않았음 (12/10 GAP-28)"""


보관할 = r'본문\.json|해설\.json|받은_(본문|해설)\.json|옮김_(본문|해설)\.json|도표_[^/\\]+\.svg|BB_r\d+\.json|이력\.jsonl'


def 새보관폴더(회차):
    """_옛/<시각>/ — 같은 초에 두 번이면 _2 · _3 … (만들어서 돌려줌). 못 만들면 OSError"""
    base = os.path.join(폴더(회차), '_옛', time.strftime('%m%d_%H%M%S'))
    p, n = base, 2
    while os.path.exists(p):
        p = f'{base}_{n}'; n += 1
    os.makedirs(p)
    return p


def 넣기(본문p, 해설p):
    """원고 넣기 · 다시 넣기 → (회차, 엔진 입력, 보관 폴더 | None).
    12/10 보관 먼저 (GAP-28): 회 폴더에 지금 파일이 있으면 전부 (본문 · 해설 · 받은_* · 옮김_* · 도표_*.svg · BB_r* · 이력) 를 _옛/<시각>/ 에 복사한 뒤에 새로 씀.
    복사가 실패하면 보관실패 — 아무것도 쓰지 않음. 그 뒤 BB_r* · 이력은 지금처럼 치움 (같은 <시각> 폴더에 이미 있음)"""
    A, H = (json.load(open(p, encoding='utf-8')) for p in (본문p, 해설p))
    if not (SS.is_new(A) and SS.is_new(H)): raise ValueError('원고팀 새 형식 (set · items · q_number) 이 아니에요')
    회차 = A.get('set') or H.get('set')
    d = 폴더(회차); os.makedirs(d, exist_ok=True)
    있는 = [f for f in os.listdir(d) if re.fullmatch(보관할, f) and os.path.isfile(os.path.join(d, f))]
    keep = None
    if 있는:
        try:
            keep = 새보관폴더(회차)
            for f in 있는: shutil.copy2(os.path.join(d, f), os.path.join(keep, f))
        except OSError as e:
            raise 보관실패(str(e)) from e
    쓰기(회차, A, H)
    for f in ('본문', '해설'): shutil.copy(본문p if f == '본문' else 해설p, os.path.join(d, f'받은_{f}.json'))   # 받은 그대로 (되돌리기용)
    old = [f for f in os.listdir(d) if re.fullmatch(r'BB_r\d+\.json|이력\.jsonl', f)]
    for f in old: os.remove(os.path.join(d, f))                          # 다시 넣기 = 새 출발 — 예전 엔진 입력 · 이력은 위에서 _옛/<시각>/ 에 보관함 (지우지 않음과 같음)
    return 회차, 짓기(회차), keep


# ---------- 글 칸 모으기 · 맞추기 ----------
def 칸들(회차, 문항=None):
    """화면에 찍히는 글 칸 [(경로, 글)] — 경로 = ['본문'|'해설', items 차례, 칸, …]. 문항이 있으면 그 문항 (묶음이면 묶음 전체)"""
    A, H = 읽기(회차); out = []
    def walk(x, path):
        if isinstance(x, str): out.append((path, x))
        elif isinstance(x, list):
            for i, v in enumerate(x): walk(v, path + [i])
        elif isinstance(x, dict):
            for k, v in x.items():
                if k in SKIP or (k == 'label' and 'passage_blocks' in path): continue
                walk(v, path + [k])
    for nm, D in (('본문', A), ('해설', H)):
        for i, o in enumerate(D['items']):
            qs = [o['q_number']] if 'q_number' in o else list(range(o['group_range'][0], o['group_range'][1] + 1))
            if 문항 is None or int(문항) in qs: walk(o, [nm, i])
    return out


def 이름(회차, path):
    A, H = 읽기(회차); o = (A if path[0] == '본문' else H)['items'][path[1]]
    q = o.get('q_number') or '~'.join(map(str, o['group_range']))
    parts = []
    for n, k in enumerate(path[2:]):
        if isinstance(k, int): parts[-1:] = [f'{parts[-1]} {k + 1}'] if parts else [str(k + 1)]
        elif k == 'problems': continue
        elif n and path[2 + n - 1] == 'vocabulary': parts.append(k)        # 어휘 낱말 = 칸 이름 그대로 (term · label 같은 낱말을 옮기지 않음)
        else: parts.append(NAME.get(k, k))
    return f"{q}번 · {path[0]} · {' › '.join(parts)}"


def _plain(raw):
    """원고 글 (HTML 꾸밈) → 화면 글 + 자리 짝 (화면 글 i 번째 = raw 의 m[i])"""
    out, m, i, sp = [], [], 0, False
    while i < len(raw):
        if raw[i] == '<':
            j = raw.find('>', i); j = len(raw) - 1 if j < 0 else j
            if re.match(r'<br\s*/?>', raw[i:j + 1], re.I) and not sp: out.append(' '); m.append(i); sp = True
            i = j + 1; continue
        if raw[i] == '&':
            e = re.match(r'&(#\d+|#x[0-9a-f]+|\w+);', raw[i:], re.I)
            if e:
                c = html.unescape(e.group(0)); out.append(c); m.append(i); i += len(e.group(0)); sp = False; continue
        c = raw[i]
        if c.isspace() or c == '­':
            if c != '­' and not sp: out.append(' '); m.append(i); sp = True
            i += 1; continue
        out.append(c); m.append(i); sp = False; i += 1
    m.append(len(raw))
    return ''.join(out), m


def 고름(s): return re.sub(r'\s+', ' ', (s or '').replace('­', ''))


def 찾기(회차, 문항, 글, 앞='', 뒤=''):
    """지면에서 고른 글 → DB 칸 후보 [{경로, 이름, 자리, 앞뒤}] — 앞 · 뒤 = 같은 줄 글 (고른 글 앞 · 뒤)"""
    글, 앞, 뒤 = 고름(글), 고름(앞)[-40:], 고름(뒤)[:40]
    if not 글.strip(): raise ValueError('고칠 글을 먼저 골라 주세요')
    def run(qq):
        hits = []
        for path, raw in 칸들(회차, qq):
            P, _ = _plain(raw)
            for mm in re.finditer(re.escape(글), P):
                p = mm.start()
                점수 = (P[:p].endswith(앞) if 앞 else 0) * 2 + (P[p + len(글):].startswith(뒤) if 뒤 else 0) * 2
                hits.append({'경로': path, '자리': p, '점수': 점수, '앞뒤': P[max(0, p - 30):p] + '【' + 글 + '】' + P[p + len(글):p + len(글) + 30]})
        return hits
    hits = run(문항) or run(None)
    if not hits: return []
    best = max(h['점수'] for h in hits)
    hits = [h for h in hits if h['점수'] == best]
    for h in hits: h['이름'] = 이름(회차, h['경로'])
    return hits


def 고치기(회차, 경로, 자리, 글, 바꿀, 누가=''):
    """DB 칸 (경로) 의 화면 글 자리 (자리) 에서 글 → 바꿀. 굵게 · 밑줄 경계를 걸치면 거절. 이력 · 새 엔진 입력"""
    A, H = 읽기(회차); D = A if 경로[0] == '본문' else H
    x = D['items'][경로[1]]
    for k in 경로[2:-1]: x = x[k]
    raw = x[경로[-1]]
    P, m = _plain(raw); 글 = 고름(글)
    if P[자리:자리 + len(글)] != 글: raise ValueError('그 사이 원고가 바뀌었어요 — 다시 골라 주세요')
    a, z = m[자리], m[자리 + len(글) - 1]
    b = raw.index(';', z) + 1 if raw[z] == '&' else z + 1                # 끝 글자가 &amp; 같은 이름 글자면 ; 까지
    if '<' in raw[a:b]: raise ValueError('굵게 · 밑줄 · 줄바꿈 경계에 걸친 글이에요 — 경계 안쪽만 골라 주세요')
    new = raw[:a] + html.escape(바꿀, quote=False) + raw[b:]
    x[경로[-1]] = new
    쓰기(회차, A, H)
    rec = {'번호': len(이력(회차)) + 1, '시각': time.strftime('%Y-%m-%d %H:%M:%S'), '누가': 누가, '경로': 경로, '이름': 이름(회차, 경로), '전': 글, '후': 바꿀,
           '앞뒤': P[max(0, 자리 - 30):자리] + '【' + 바꿀 + '】' + P[자리 + len(글):자리 + len(글) + 30]}
    with open(os.path.join(폴더(회차), '이력.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    return rec, 짓기(회차)


def 칸목록(회차, 문항):
    """문제 수정 판 — 그 문항 (묶음이면 묶음) 의 화면 글 칸 전부 [{경로, 이름, 글(원고 그대로 — 굵게 · 밑줄 꾸밈 포함), 판}]"""
    차례 = ['stem', 'passage_blocks', 'passage', 'summary_passage', 'footnote', 'choices', 'problems', 'explanation', 'correction', 'flow_table', 'order_table',
          'insertion_guide', 'distractor_rationale', 'interpretation', 'summary_interpretation', 'choice_translations', 'syntax_notes', 'vocabulary', 'background']
    해설쪽 = {'vocabulary', 'choice_translations'}                     # 본문 JSON 칸이지만 해설에 찍힘
    out = []
    for p, raw in 칸들(회차, 문항):
        if p[-1] == 'line': continue                                     # 구문 해설 행 번호 ('0행' — 원고팀 요청 중)
        if 'correction' in p: continue                                   # 고칠 낱말 (wrong · right) — 지면에 안 찍힘 (문제 해설 글 안에 있음)
        k = next((x for x in p[2:] if isinstance(x, str) and x in 차례), '')
        판 = '해설' if p[0] == '해설' or 해설쪽 & set(x for x in p if isinstance(x, str)) else '본문'
        out.append({'경로': p, '이름': 이름(회차, p), '글': raw, '판': 판, '_': (판 == '해설', 차례.index(k) if k else 99)})
    out.sort(key=lambda c: c['_'])                                       # 지면 차례 (sort 는 같은 칸 안 차례를 지킴)
    for c in out: del c['_']
    return out


def _다른곳(a, b):
    """두 글에서 바뀐 곳만 (앞뒤 같은 글 빼고) — 이력에 짧게"""
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]: i += 1
    j = 0
    while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]: j += 1
    return a[i:len(a) - j], b[i:len(b) - j], a[max(0, i - 20):i]


def 칸저장(회차, 바뀜, 누가='', 종류=''):
    """문제 수정 판에서 고친 칸들을 한 번에 — 바뀜 = [{경로, 전, 후}] (전 = 열 때 글: 그 사이 다른 사람이 고쳤으면 거절). 칸마다 이력 · 엔진 입력 한 번"""
    A, H = 읽기(회차); recs = []
    for c in 바뀜:
        경로 = c['경로']; D = A if 경로[0] == '본문' else H
        x = D['items'][경로[1]]
        for k in 경로[2:-1]: x = x[k]
        if x[경로[-1]] != c['전']: raise ValueError(f"{이름(회차, 경로)} — 그 사이 원고가 바뀌었어요. 다시 열어 주세요")
        if c['전'] == c['후']: continue
        x[경로[-1]] = c['후']
        전, 후, 앞 = _다른곳(_plain(c['전'])[0], _plain(c['후'])[0])
        recs.append({'경로': 경로, '이름': 이름(회차, 경로), '전': 전 or '(없음)', '후': 후 or '(지움)', '앞뒤': 앞})
        recs[-1].update({'전체전': c['전'], '전체후': c['후']})              # 되돌리기용 칸 글 전체
    if not recs: raise ValueError('바뀐 곳이 없어요')
    쓰기(회차, A, H)
    묶음 = f"b{int(time.time() * 1000)}"                                  # 한 번 [반영하기] = 묶음 하나 (되돌리기 단위)
    _이력쓰기(회차, [{**r, '묶음': 묶음, **({'종류': 종류} if 종류 else {})} for r in recs], 누가, recs)
    return recs, 짓기(회차)


def 받은원고로(회차, 문항, 누가='', 미리=False):
    """이 문항만 원고팀에게 받은 그대로 (받은_본문 · 받은_해설) — 다른 칸들을 한 번의 반영으로 저장 (그래서 [되돌리기] 로 다시 살릴 수 있음).
    미리 = 바뀔 칸 이름만 돌려줌 (확인 창)"""
    R = tuple(json.load(open(os.path.join(폴더(회차), f), encoding='utf-8')) for f in ('받은_본문.json', '받은_해설.json'))
    def 값(D2, 경로):
        x = D2[0 if 경로[0] == '본문' else 1]['items'][경로[1]]
        for k in 경로[2:]: x = x[k]
        return x
    바뀜 = []
    for p, raw in 칸들(회차, 문항):
        try: 원 = 값(R, p)
        except (KeyError, IndexError, TypeError): continue
        if isinstance(원, str) and 원 != raw: 바뀜.append({'경로': p, '전': raw, '후': 원})
    if 미리: return [{'경로': c['경로'], '이름': 이름(회차, c['경로']), '글': c['후']} for c in 바뀜]   # 화면이 칸에 채움 — 저장은 [수정 반영] 으로 (11/24 명진)
    if not 바뀜: raise ValueError(f'{문항}번은 이미 받은 원고 그대로예요')
    return 칸저장(회차, 바뀜, 누가, '받은 원고로')



# ---------- 문항 JSON 통째로 (11/25 명진 · 개발자: 서식 에디터 대신 원고 JSON 원문을 직접 고침) ----------
def 문항원문(회차, 문항, 받은=False):
    """그 문항 (묶음이면 묶음) 의 원고 JSON 덩어리 [{판, 차례, 글: dict}] — 본문 · 해설. 받은 = 원고팀에게 받은 그대로"""
    D2 = tuple(json.load(open(os.path.join(폴더(회차), f), encoding='utf-8')) for f in (('받은_본문.json', '받은_해설.json') if 받은 else ('본문.json', '해설.json')))
    out = []
    for nm, D in zip(('본문', '해설'), D2):
        for i, o in enumerate(D['items']):
            qs = [o['q_number']] if 'q_number' in o else list(range(o['group_range'][0], o['group_range'][1] + 1))
            if int(문항) in qs: out.append({'판': nm, '차례': i, '글': o})
    return out


def _같은틀(a, b):
    """문항 열쇠 (번호 · 묶음 · 종류) 가 그대로인가 — 다른 문항 자리로 옮기거나 지우지 못하게"""
    return all(a.get(k) == b.get(k) for k in ('type', 'q_number', 'group_range'))


def 문항저장(회차, 바뀜, 누가=''):
    """원고 JSON 덩어리를 통째로 바꿈 — 바뀜 = [{판, 차례, 전 (열 때 덩어리), 후}]. 한 번 = 묶음 하나 (되돌리기 단위)"""
    A, H = 읽기(회차); recs = []
    for c in 바뀜:
        D = A if c['판'] == '본문' else H
        i = int(c['차례']); now = D['items'][i]
        if now != c['전']: raise ValueError(f"{c['판']} {i + 1}번째 덩어리 — 그 사이 원고가 바뀌었어요. 다시 열어 주세요")
        if not isinstance(c['후'], dict): raise ValueError('문항 JSON 은 { … } 하나여야 해요')
        if not _같은틀(now, c['후']): raise ValueError('type · q_number · group_range 는 바꿀 수 없어요 (문항 자리는 문제 교체로)')
        if now == c['후']: continue
        D['items'][i] = c['후']
        q = now.get('q_number') or '~'.join(map(str, now.get('group_range', [])))
        recs.append({'경로': [c['판'], i], '이름': f"{q}번 · {c['판']} · 문항 JSON", '전': '(문항 JSON)', '후': '(문항 JSON 고침)', '앞뒤': '', '전체전': now, '전체후': c['후']})
    if not recs: raise ValueError('바뀐 곳이 없어요')
    쓰기(회차, A, H)
    묶음 = f"b{int(time.time() * 1000)}"
    _이력쓰기(회차, [{**r, '묶음': 묶음, '종류': '문항 JSON'} for r in recs], 누가, recs)
    return recs, 짓기(회차)


def _이력쓰기(회차, rows, 누가, out):
    n = len(이력(회차))
    with open(os.path.join(폴더(회차), '이력.jsonl'), 'a', encoding='utf-8') as f:
        for i, r in enumerate(rows):
            r = {'번호': n + i + 1, '시각': time.strftime('%Y-%m-%d %H:%M:%S'), '누가': 누가, **r}; out[i] = r
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def 되돌릴묶음(회차):
    """아직 되돌리지 않은 마지막 [반영하기] 묶음의 기록들 (없으면 [])"""
    L = 이력(회차)
    done = {r['되돌린묶음'] for r in L if r.get('되돌린묶음')}
    ids = [r['묶음'] for r in L if r.get('묶음') and r.get('전체전') is not None and r['묶음'] not in done]
    return [r for r in L if ids and r.get('묶음') == ids[-1]]


def 되돌리기(회차, 누가=''):
    """마지막 [반영하기] 를 되돌림 (그 칸들을 반영 전 글로). 그 뒤 같은 칸이 또 고쳐졌으면 거절. 여러 번 누르면 그 앞 반영도 차례로"""
    recs = 되돌릴묶음(회차)
    if not recs: raise ValueError('되돌릴 반영이 없어요')
    A, H = 읽기(회차); out = []
    for r in recs:
        경로 = r['경로']; D = A if 경로[0] == '본문' else H
        if len(경로) == 2:                                               # 문항 JSON 통째 (11/25)
            if D['items'][경로[1]] != r['전체후']: raise ValueError(f"{r['이름']} — 반영 뒤에 이 문항이 또 고쳐져서 되돌릴 수 없어요")
            D['items'][경로[1]] = r['전체전']
        else:
            x = D['items'][경로[1]]
            for k in 경로[2:-1]: x = x[k]
            if x[경로[-1]] != r['전체후']: raise ValueError(f"{r['이름']} — 반영 뒤에 이 칸이 또 고쳐져서 되돌릴 수 없어요")
            x[경로[-1]] = r['전체전']
        out.append({'경로': 경로, '이름': r['이름'], '전': r['후'], '후': r['전'], '앞뒤': r.get('앞뒤', ''), '되돌린묶음': r['묶음'], '종류': '되돌림'})
    쓰기(회차, A, H)
    _이력쓰기(회차, out, 누가, out)
    return out, 짓기(회차)


if __name__ == '__main__':
    for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')
    if len(sys.argv) == 4 and sys.argv[1] == '--넣기':
        print(json.dumps(dict(zip(('회차', '엔진입력', '보관'), 넣기(sys.argv[2], sys.argv[3]))), ensure_ascii=False))
    else:
        print(__doc__)
