"""교정툴 (proofing/) ↔ 조판 원고 잇기 (2026-12-07).

교정툴이 자기 사본 (proofing/data/) 대신 조판 원고 (_work/BB_DB/<회차>/ 본문.json · 해설.json) 를 바로 읽고 씀 — 원고는 한 벌.
- 읽기: 본문 + 해설 → 교정툴 회차 꼴 {set, guide, items: [봉투]} (proofing/tool/scripts/merge_split.py 의 merge 그대로)
- 교정툴만 쓰는 칸 (_report · _answer_key · _trace · graph_image · id …) 은 원고에 넣지 않고 옆 파일 _work/교정툴/<회차>.json 에
- 쓰기: 연 때 원고와 비교해 고친 칸만 지금 원고에 얹음 (그 사이 같은 칸을 다른 사람이 고쳤으면 거절).
  쓰기 전에 글 검사 (pipeline/text_check.py, 12/9 — 막음이면 거절 · 경고는 응답 '검사') ·
  문항마다 bbdb 이력 한 줄 (종류 '교정툴' · 서식만 바뀌면 '서식' · 칸마다 전 · 후 글 = '칸들') · 반영 한 번 = 묶음 하나 (조판 화면 [되돌리기] 단위) · 교정 목록 '반영됨' (hyeobeop.직접수정기록) · 엔진 입력 BB_r<n> 다시 지음
- 승인 대기는 아직 안 거침 (12/7 — 바로 쓰고 기록만). 문제 교체가 있는 회의 편집 상태 (_교체반영) 는 다시 짜지 않음 — 조판 화면을 다시 열면 맞음
"""
import os, re, sys, json, copy, time, shutil, hashlib, threading
import ne_paths, bbdb
import text_check as TC                                                  # 12/9 글 검사 — 저장 길마다 같은 기준

SIDE = ne_paths.at('_work', '교정툴')                                  # 교정툴 옆 파일 · 코멘트 · 교 · 내보내기
sys.path.insert(0, os.path.join(ne_paths.ROOT_S, 'proofing', 'tool', 'scripts'))
import merge_split                                                       # noqa: E402 — 본문 · 해설 → 한 회차 (교정툴과 같은 규칙)

ID = ('type', 'q_number', 'group_range')
# 원고팀 새 형식에서 어느 파일 칸인지 (원고에 아직 없는 칸을 교정툴이 새로 넣을 때만 씀 — 있는 칸은 있는 쪽으로)
본문칸 = {'answer', 'answer_index', 'band', 'chart_image', 'choice_translations', 'choices', 'engine_type', 'footnote', 'genre', 'mc_sa', 'origin_passage',
       'passage', 'passage_blocks', 'points', 'render_code', 'sample_answer', 'shared', 'source_data', 'source_title', 'source_url', 'stem',
       'summary_passage', 'topic_phrase', 'type_label', 'vocabulary'}   # type_label: 해설 머리 유형 이름을 고친 값 (교정툴 1208 판, 12/9 — q_type 옆 · 없으면 q_type)
해설칸 = {'background', 'choice_translations_shown', 'correction', 'distractor_rationale', 'explanation', 'flow_table', 'insertion_guide',
       'interpretation', 'order_table', 'summary_interpretation', 'syntax_notes'}
교정툴칸 = {'graph_image', 'id'}                                        # 교정툴만 씀 (+ _ 로 시작하는 칸)
읽기만 = {'chart_image'}                                                # 조판은 원고 그림 이름 그대로 — 교정툴이 바꾼 값은 옆 파일에만

_SNAP = {}                                                               # 연 때 원고 {base: (본문, 해설)} — 고친 칸만 골라내려고 (서버를 다시 켜면 비움)
_LOCK = threading.Lock()


def 회차들():
    """본문 · 해설이 다 있는 BB DB 회차"""
    if not os.path.isdir(bbdb.DBROOT):
        return []
    return sorted(c for c in os.listdir(bbdb.DBROOT)
                  if all(os.path.isfile(os.path.join(bbdb.DBROOT, c, f)) for f in ('본문.json', '해설.json')))


def 권회(회차):
    """이 회차를 쓰는 권 · 회 (권 설정 › 회 › BB_DB) — 조판 지면 보기 · 교정 목록용. 없으면 None"""
    for p in sorted(ne_paths.P('원고').glob('권_*.json')):
        try:
            K = json.loads(p.read_text(encoding='utf-8'))
        except Exception:  # noqa: BLE001
            continue
        for r in K.get('회') or []:
            if r.get('BB_DB') == 회차:
                return {'권': p.stem[len('권_'):], '회': f"{int(r['회']):02d}", '교재명': K.get('교재명') or p.stem[len('권_'):]}
    return None


def _협업교정(회차):
    """이 회차 협업 교정 목록 _work/협업/<권>_<회>.json › 교정 (읽기만, 줄 그대로). 파일이 없거나 못 읽으면 빈 목록"""
    kh = 권회(회차)
    if not kh:
        return []
    f = os.path.join(ne_paths.at('_work', '협업'), f"{kh['권']}_{kh['회']}.json")
    if not os.path.isfile(f):
        return []
    try:
        return json.load(open(f, encoding='utf-8')).get('교정', [])
    except Exception:  # noqa: BLE001
        return []


def 교정기록(name):
    """12/8 이 회차 협업 교정 목록 (읽기만) — 교정툴 '지난 교정' 메모에 왜 지금 원고에 없는지 (반영 안 함 · 누가 · 사유 / 되돌림 / 다음 고침) 붙이려고.
    협업 파일이 없으면 빈 목록 (새로 만들지 않음)"""
    try: 회차 = 회차이름(name)
    except Exception:  # noqa: BLE001 — 없는 회차
        return []
    keep = ('id', '누가', '문항', '칸이름', '경로', '상태', '처리', '처리시각', '사유', '시각', '교', '종류')
    return [{k: c.get(k) for k in keep if k in c} for c in _협업교정(회차)]


# 12/9 교정툴 밖에서 고친 것 (Claude · 사람 '올리기' · 조판 화면 원고 수정 창) 도 교정툴 '지난 교정' 메모로 — 교정툴은 _report.edits 만 그리므로
# 연 문서에만 그 꼴로 끼움 (옆 파일엔 안 씀 · 저장 때 SRC 표시로 걸러 냄). 교정툴 저장에서 온 줄 (이력 종류 '교정툴' · '서식') 은 이미 _report.edits 에 있음
SRC = '협업:'                                                            # 끼운 기록 표시 — {'src': '협업:c15'}
_도구이름 = {'Claude': 'Claude 교정'}                                     # 메모 머리 '<누가> · Claude 교정 · 해석 · 1교 · 시각' (who 는 누가 그대로 — 교정툴이 반영 안 함 사유를 누가 · 시각으로 찾음)
_교번호 = {'1교': '1', '2교': '2', '3교': '3', '최종': '4'}


def _utc(시각):
    """협업 시각 (이 PC 한국 시각 'YYYY-MM-DD HH:MM:SS') → 교정툴 기록 꼴 UTC ISO ('…T…000Z' — 교정툴은 at 을 글자 순으로도 견줌)"""
    import datetime as dt
    try:
        t = dt.datetime.strptime(str(시각)[:19], '%Y-%m-%d %H:%M:%S') - dt.timedelta(hours=9)
    except Exception:  # noqa: BLE001
        return ''
    return t.strftime('%Y-%m-%dT%H:%M:%S.000Z')


def _밖교정(doc, 회차, A, H):
    """협업 교정 목록 중 교정툴 밖에서 온 글 칸 교정 → 그 봉투 _report.edits 꼴 {path, before, after, at, by, who, gyo, src} 로 끼움 (doc 만 바꿈).
    같은 기록 (src 같음 · 또는 같은 칸 · 같은 고친 글) 이 이미 있으면 건너뜀. 넣는 자리 = 시각 차례 (있던 기록 차례는 그대로)"""
    목록 = _협업교정(회차)
    if not 목록:
        return 0
    종류 = {}                                                            # BB 묶음 → 이력 종류 (교정툴 저장인지)
    for r in bbdb.이력(회차):
        if r.get('묶음'):
            종류[r['묶음']] = r.get('종류')
    봉투 = {_key(e): e for e in doc['items']}
    n = 0
    for c in 목록:
        경로 = c.get('경로') or []
        if c.get('종류') != '글' or len(경로) < 3 or c.get('제출') is False or c.get('상태') == '대기':
            continue                                                     # 문항 통째 (칸을 짚을 수 없음) · 안 올린 것 · 아직 반영 전
        if c.get('직접') and 종류.get(c.get('BB묶음')) in ('교정툴', '서식'):
            continue                                                     # 교정툴 저장 — 교정툴이 이미 _report.edits 에 적음
        판, i, tail = 경로[0], 경로[1], 경로[2:]
        D = A if 판 == '본문' else H if 판 == '해설' else None
        if D is None or not isinstance(i, int) or not 0 <= i < len(D.get('items') or []):
            continue
        env = 봉투.get(_key(D['items'][i]))
        if env is None:
            continue
        x = env
        try:
            for k in tail:
                x = x[k]
        except (KeyError, IndexError, TypeError):
            continue                                                     # 지금 문서에 없는 칸
        path, src = '.'.join(map(str, tail)), SRC + str(c.get('id'))
        edits = env.setdefault('_report', {}).setdefault('edits', [])
        if any(e.get('src') == src or (e.get('path') == path and e.get('after') == c.get('전체후')) for e in edits):
            continue
        at = _utc(c.get('시각'))
        e = {'path': path, 'before': c.get('전체전'), 'after': c.get('전체후'), 'at': at,
             'by': _도구이름.get(c.get('도구')) or ('조판 화면 고침' if c.get('직접') else '교정 올림'),
             'who': str(c.get('누가') or ''), **({'gyo': _교번호[c['교']]} if c.get('교') in _교번호 else {}), 'src': src}
        k = next((j for j, y in enumerate(edits) if str(y.get('at') or '') > at), len(edits))
        edits.insert(k, e)
        n += 1
    return n


def _밖교정빼기(ex):
    """저장 때 옆 파일로 갈 교정툴 칸에서 _밖교정 이 끼운 기록을 뺌 (원본은 협업 교정 목록 — 옆 파일엔 교정툴 기록만)"""
    rp = ex.get('_report')
    if not isinstance(rp, dict) or not isinstance(rp.get('edits'), list):
        return
    rp['edits'] = [e for e in rp['edits'] if not str((e or {}).get('src') or '').startswith(SRC)]
    if not rp['edits']:
        del rp['edits']
    if not rp:
        del ex['_report']


def 지금교(회차):
    """① 협업 단계 (pipeline/hyeobeop.py — 교 정보 기준, 12/7) 의 지금 교. 교정툴은 자기 마감 횟수를 세지 않고 이것을 씀.
    → {이름: '1교'|'2교'|'3교'|'최종', n: 1~4, 끝: 최종 확정됨, 열린메모, 권, 회, 교재명} · 권 설정에 이 회차가 없으면 None"""
    kh = 권회(회차)
    if not kh:
        return None
    import hyeobeop as HB
    D = HB.읽기(kh['권'], kh['회'])
    이름 = HB.지금단계(D)
    끝 = next((s for s in D['단계'] if s['이름'] == '최종'), {}).get('상태') == '확정'
    열린 = 0
    try:                                                                 # 조판 메모 (편집 상태 › 메모) 중 확인 안 한 것 — 내 작업 '확인할 메모' 와 같은 셈
        E = json.load(open(ne_paths.at('_work', '편집', f"{kh['권']}_{kh['회']}.json"), encoding='utf-8'))
        열린 = sum(1 for m in (E.get('메모') or {}).values() if not m.get('지움') and m.get('상태') != '확인')
    except Exception:  # noqa: BLE001
        pass
    return {**kh, '이름': 이름, 'n': HB.단계들.index(이름) + 1 if 이름 in HB.단계들 else 1, '끝': 끝, '열린메모': 열린}


def 교보관(회차, n, 이름, 누가=''):
    """교 확정 때 그 교의 원고 (본문 + 해설 + 교정툴 칸) · 교정툴 코멘트를 보관 — _work/교정툴/교/<회차>_<n>교.json (+ comments/<회차>_<n>교.json).
    교정툴 [교 마감] (proofing/tool/app/server.py) · 내 작업 [n교 확정 · 최종 확정] (server/serve_parts/collab.py) 이 같이 부름 (12/7 — 어느 쪽에서 확정해도 같게). n: 1교 1 · … · 최종 4"""
    doc, _ = load(회차 + '.json')
    doc['_gyo'] = {'n': int(n), '이름': 이름, 'closed_at': time.strftime('%Y-%m-%dT%H:%M:%S'), 'by': str(누가 or '')[:40]}
    d = os.path.join(SIDE, '교')
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f'{회차}_{int(n)}교.json'); t = p + '.tmp'
    json.dump(doc, open(t, 'w', encoding='utf-8'), ensure_ascii=False, indent=2); os.replace(t, p)
    cp = os.path.join(SIDE, 'comments', f'{회차}.json')                 # 교정툴 코멘트 자리 (server.py comment_path 와 같음)
    if os.path.isfile(cp):
        os.makedirs(os.path.join(d, 'comments'), exist_ok=True)
        shutil.copy2(cp, os.path.join(d, 'comments', f'{회차}_{int(n)}교.json'))
    return p


def _코멘트파일(회차):
    return os.path.join(SIDE, 'comments', f'{회차}.json')                # 교정툴 server.py comment_path 와 같은 자리


def _메모빼기(ex):
    """옆 파일 덩어리 하나 (top · items 의 값 · problems 아래) 에서 _report.edits 를 빼고 뺀 건수. 빈 _report 는 지움"""
    n = 0
    if not isinstance(ex, dict):
        return 0
    rp = ex.get('_report')
    if isinstance(rp, dict) and 'edits' in rp:
        n += len(rp.get('edits') or [])
        del rp['edits']
        if not rp:
            del ex['_report']
    for v in (ex.get('problems') or {}).values() if isinstance(ex.get('problems'), dict) else []:
        n += _메모빼기(v)
    return n


def 기록수(회차):
    """12/10 다시 넣기 확인 창 — 교정툴 지난 교정 메모 (옆 파일 _report.edits) · 코멘트 건수 {메모, 코멘트}. 읽기만"""
    import copy as _c
    side = _c.deepcopy(_옆읽기(회차))
    메모 = _메모빼기(side.get('top') or {}) + sum(_메모빼기(v) for v in (side.get('items') or {}).values())
    cp = _코멘트파일(회차)
    코멘트 = len(json.load(open(cp, encoding='utf-8')).get('comments') or []) if os.path.isfile(cp) else 0
    return {'메모': 메모, '코멘트': 코멘트}


def 기록비우기(회차, 보관폴더):
    """12/10 원고 다시 넣기 [교정 기록 비우기] — 옆 파일 (_work/교정툴/<회차>.json) · 코멘트 (comments/<회차>.json) 를 보관폴더에 복사한 뒤
    옆 파일의 _report.edits (top · items · 하위 문항) 를 지우고 코멘트를 빈 목록으로. 다른 교정툴 칸 · 교 보관 (교/) 은 그대로.
    복사가 실패하면 아무것도 안 바꿈 (예외). 돌려줌 = 비운 건수 {메모, 코멘트}"""
    n = 기록수(회차)
    p, cp = 옆파일(회차), _코멘트파일(회차)
    os.makedirs(보관폴더, exist_ok=True)
    if os.path.isfile(p):
        shutil.copy2(p, os.path.join(보관폴더, f'교정툴_{회차}.json'))
    if os.path.isfile(cp):
        shutil.copy2(cp, os.path.join(보관폴더, f'교정툴_코멘트_{회차}.json'))
    with _LOCK:
        if os.path.isfile(p):
            side = _옆읽기(회차)
            _메모빼기(side.get('top') or {})
            for v in (side.get('items') or {}).values():
                _메모빼기(v)
            _옆쓰기(회차, side)
        if os.path.isfile(cp):
            t = cp + '.tmp'
            json.dump({'file': os.path.basename(cp), 'comments': []}, open(t, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(t, cp)
    return n


def 최초본(name):
    """교 대조 '최초본' (교정툴 1208 판 n=0, 12/9) — 원고팀에게 받은 그대로 (BB_DB/<회차>/받은_본문 · 받은_해설) 를 교정툴 회차 꼴로.
    교정툴 서버는 _work/교정툴/교/<회차>_최초본.json 이 있으면 그것을 먼저 씀. 받은 파일이 없거나 합칠 수 없으면 None (파일은 만들지 않음)"""
    try: 회차 = 회차이름(name)
    except Exception:  # noqa: BLE001
        return None
    ps = [os.path.join(bbdb.폴더(회차), f'받은_{f}.json') for f in ('본문', '해설')]
    if not all(os.path.isfile(p) for p in ps):
        return None
    A, H = (json.load(open(p, encoding='utf-8')) for p in ps)
    doc, problems = merge_split.merge(A, H)
    return None if problems else doc


def 도표그림(이름):
    """원고에 적힌 도표 그림 (chart_image) 파일이 없을 때 — 조판이 도표 수치 (source_data) 로 그린 SVG 자리 (bbdb.짓기 → BB_DB/<회차>/도표_<번호>.svg).
    교정툴 화면이 조판 지면과 같은 도표를 보게 (12/7). 없으면 None"""
    이름 = os.path.basename(str(이름 or ''))
    for c in 회차들():
        try:
            A, _ = bbdb.읽기(c)
        except Exception:  # noqa: BLE001
            continue
        for o in A.get('items') or []:
            for x in [o] + list(o.get('problems') or []):
                if str(x.get('chart_image') or '').split('/')[-1] == 이름:
                    p = os.path.join(bbdb.폴더(c), f"도표_{x.get('q_number')}.svg")
                    if os.path.isfile(p):
                        return p
    return None


def 회차이름(name):
    c = os.path.splitext(os.path.basename(str(name)))[0]
    if c not in 회차들():
        raise FileNotFoundError(name)
    return c


def _key(o):
    return o.get('q_number') if o.get('q_number') is not None else tuple(o.get('group_range') or [])


def _ks(k):
    return '-'.join(map(str, k)) if isinstance(k, tuple) else str(k)


def _base(A, H):
    return hashlib.sha1(json.dumps([A, H], ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:16]


def _기억(A, H):
    b = _base(A, H)
    _SNAP[b] = (copy.deepcopy(A), copy.deepcopy(H))
    while len(_SNAP) > 40:
        _SNAP.pop(next(iter(_SNAP)))
    return b


def 옆파일(회차):
    return os.path.join(SIDE, f'{회차}.json')


def _옆읽기(회차):
    p = 옆파일(회차)
    return json.load(open(p, encoding='utf-8')) if os.path.isfile(p) else {'top': {}, 'items': {}}


def _옆쓰기(회차, D):
    os.makedirs(SIDE, exist_ok=True)
    p = 옆파일(회차); t = p + '.tmp'
    json.dump(D, open(t, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(t, p)


def _덧입힘(env, ex):
    for k, v in (ex or {}).items():
        if k == 'problems' and isinstance(v, dict):
            for p in env.get('problems') or []:
                _덧입힘(p, v.get(str(p.get('q_number'))))
        else:
            env[k] = v


def load(name):
    """→ (교정툴 회차 문서, 덧 정보 {base, pair, typeset})"""
    회차 = 회차이름(name)
    A, H = bbdb.읽기(회차)
    doc, problems = merge_split.merge(A, H)
    if problems:
        raise ValueError('본문 · 해설을 합칠 수 없어요 — ' + ' / '.join(problems[:5]))
    side = _옆읽기(회차)
    for env in doc['items']:
        _덧입힘(env, side['items'].get(_ks(_key(env))))
    doc.update(side.get('top') or {})
    try:
        _밖교정(doc, 회차, A, H)                                         # 12/9 Claude · 올리기 · 조판 화면 고침도 '지난 교정' 메모로 (연 문서에만)
    except Exception as e:  # noqa: BLE001 — 메모만 못 붙임. 여는 것은 막지 않음
        print(f'[교정툴 잇기] 밖 교정 기록 못 붙임: {e}', file=sys.stderr)
    with _LOCK:
        base = _기억(A, H)
    return doc, {'base': base, 'pair': [f'_work/BB_DB/{회차}/본문.json', f'_work/BB_DB/{회차}/해설.json'], 'typeset': 지면(회차)}


def 지면(회차):
    """조판 지면 보기에 넘길 값 — 권 · 회 · 지금 엔진 입력 (권 설정의 엔진입력 칸은 BB_r0 그대로라 마지막 BB_r<n> 을 직접 줌)"""
    kh = 권회(회차)
    if not kh:
        return None
    return {**kh, '원고': bbdb.엔진입력({'BB_DB': 회차})}


def _나눔(env, b, h):
    """봉투 하나 → (새 본문 문항, 새 해설 문항, 교정툴만 칸). b · h = 연 때 원고 문항 (h 는 없을 수 있음)"""
    bn, hn, ex = copy.deepcopy(b), copy.deepcopy(h) if h is not None else None, {}
    for k, v in env.items():
        if k in ID:
            continue
        if k == 'problems' and isinstance(v, list) and isinstance(b.get('problems'), list):
            sub = {p.get('q_number'): p for p in v}
            hp = {p.get('q_number'): p for p in (h or {}).get('problems') or []}
            sex = {}
            bn['problems'] = []
            new_hp = []
            for bp in b['problems']:
                q = bp.get('q_number')
                if q not in sub:
                    raise ValueError(f'{q}번: 교정툴 원고에 이 하위 문항이 없어요')
                a1, a2, a3 = _나눔(sub[q], bp, hp.get(q))
                bn['problems'].append(a1)
                if a2 is not None:
                    new_hp.append(a2)
                if a3:
                    sex[str(q)] = a3
            if hn is not None and isinstance(h.get('problems'), list):
                hn['problems'] = new_hp
            if sex:
                ex['problems'] = sex
            continue
        if str(k).startswith('_') or k in 교정툴칸:
            ex[k] = v
        elif k in 읽기만:
            if v != b.get(k):
                ex[k] = v
        elif k in b:
            bn[k] = v
        elif h is not None and k in h:
            hn[k] = v
        elif k in 본문칸:
            bn[k] = v
        elif k in 해설칸 and hn is not None:
            hn[k] = v
        else:
            ex[k] = v
    for D, N in ((b, bn), (h, hn)):                                      # 교정툴에서 지운 칸
        if D is None:
            continue
        for k in list(D):
            if k not in ID and k not in 읽기만 and k != 'problems' and k not in env:
                N.pop(k, None)
    return bn, hn, ex


def _잎(a, b, p, out):
    """같은 꼴이면 바뀐 잎 [(경로, 전, 후)], 꼴이 다르면 None 을 넣음"""
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            out.append(None); return
        for k in a:
            _잎(a[k], b[k], p + [k], out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(None); return
        for i, (x, y) in enumerate(zip(a, b)):
            _잎(x, y, p + [i], out)
    elif a != b:
        out.append((p, a, b))


def _얹기(지금, 전, 후, 이름):
    """연 때 (전) → 고친 것 (후) 의 바뀐 칸만 지금 원고 문항 (지금) 에 얹은 새 문항. 같은 칸이 그 사이 바뀌었으면 거절"""
    잎 = []
    _잎(전, 후, [], 잎)
    if None in 잎:                                                       # 칸을 더하거나 뺌 (어휘 줄 추가 등) — 문항이 그 사이 그대로일 때만 통째로
        if 지금 != 전:
            raise ValueError(f'{이름} — 조판 쪽에서 그 사이 이 문항이 고쳐졌어요. 다시 불러온 뒤 고쳐 주세요')
        return copy.deepcopy(후)
    새 = copy.deepcopy(지금)
    for p, a, b in 잎:
        x = 새
        try:
            for k in p[:-1]:
                x = x[k]
            now = x[p[-1]]
        except (KeyError, IndexError, TypeError):
            raise ValueError(f'{이름} — 조판 쪽에서 그 사이 이 문항 꼴이 바뀌었어요. 다시 불러와 주세요')
        if now != a and now != b:
            raise ValueError(f'{이름} — 조판 쪽에서 그 사이 같은 칸이 고쳐졌어요. 다시 불러온 뒤 고쳐 주세요')
        x[p[-1]] = b
    return 새


def _칸열쇠(p):
    """칸 경로의 첫 열쇠 (세트 하위 문항이면 problems.<n> 다음) — 교정툴 경로와 조판 원고 경로를 칸 단위로 맞춰 보려고"""
    p = list(p or [])
    while len(p) >= 2 and p[0] == 'problems' and isinstance(p[1], int):
        p = p[2:]
    return str(p[0]) if p else ''


def _claude새칸(env, old):
    """12/10 이번 저장에서 새로 생긴 [Claude로 맞추기] 고침 → [(칸 열쇠, 칸 이름)].
    교정툴 _report.edits 중 by 'claude' (app/ui/proofing-design.js 가 넣음) 이고 옆 파일 (지난 저장) 에 아직 없던 것"""
    out = []
    def eds(x):
        r = x.get('_report') if isinstance(x, dict) else None
        return [e for e in (r.get('edits') or []) if isinstance(e, dict)] if isinstance(r, dict) else []
    def 표(x):
        return str(x.get('at')), json.dumps(x.get('path'), ensure_ascii=False)
    def walk(e, o):
        seen = {표(x) for x in eds(o)}
        for x in eds(e):
            if x.get('by') != 'claude' or 표(x) in seen:
                continue
            p = x.get('path')
            p = p if isinstance(p, list) else [int(s) if s.isdigit() else s for s in str(p or '').split('.') if s]
            out.append((_칸열쇠(p), TC.field_name(e, p) if p else '문항'))
        subs = o.get('problems') if isinstance(o, dict) else None
        for s in (e.get('problems') or []) if isinstance(e, dict) else []:
            if isinstance(s, dict):
                walk(s, subs.get(str(s.get('q_number'))) if isinstance(subs, dict) else None)
    walk(env, old)
    return out


def _고친원고(회차, doc, base):
    """교정툴 문서 → (고친 본문 A, 고친 해설 H, 바뀐 문항 recs, 옆 파일 side). 저장 · 미리 보기가 같이 씀 — 여기서는 아무것도 쓰지 않음 (_LOCK 안에서 부를 것)"""
    A, H = bbdb.읽기(회차)
    snap = _SNAP.get(base) if base else None
    if snap is None:
        if base and base != _base(A, H):
            raise ValueError('교정툴을 켠 뒤로 조판 쪽에서 원고가 바뀌었어요 — 다시 불러온 뒤 고쳐 주세요 (고친 것은 화면에 남아 있어요)')
        snap = (copy.deepcopy(A), copy.deepcopy(H))
    SA, SH = snap
    bi = {_key(o): i for i, o in enumerate(SA['items'])}
    hi = {_key(o): i for i, o in enumerate(SH['items'])}
    items = doc['items'] if isinstance(doc, dict) and isinstance(doc.get('items'), list) else doc
    side = {'top': {k: v for k, v in (doc.items() if isinstance(doc, dict) else []) if str(k).startswith('_')}, 'items': {}}
    recs, 검사 = [], []
    kh = 권회(회차)
    옛옆 = _옆읽기(회차).get('items') or {}                                 # 12/10 지난 저장 기록 — 이번에 새로 생긴 Claude 제안 고침을 가리려고
    for env in items:
        k = _key(env)
        if k not in bi:
            raise ValueError(f'{_ks(k)}번: 조판 원고에 없는 문항이에요')
        cl = _claude새칸(env, 옛옆.get(_ks(k)))
        n0 = len(recs)
        i, j = bi[k], hi.get(k)
        b, h = SA['items'][i], (SH['items'][j] if j is not None else None)
        bn, hn, ex = _나눔(env, b, h)
        _밖교정빼기(ex)                                                  # 12/9 연 때 끼운 밖 교정 기록은 옆 파일에 안 씀
        if ex:
            side['items'][_ks(k)] = ex
        for 판, 차례, 전, 후, D in (('본문', i, b, bn, A), ('해설', j, h, hn, H)):
            if 전 is None or 전 == 후:
                continue
            q = _ks(k).replace('-', '~')
            cur = D['items'][차례]
            if _key(cur) != k:
                raise ValueError(f'{q}번: 조판 원고의 문항 차례가 바뀌었어요 — 다시 불러와 주세요')
            새 = _얹기(cur, 전, 후, f'{q}번 {판}')
            if 새 != cur:
                D['items'][차례] = 새
                검사 += TC.item_issues(cur, 새, 판, 'human', (kh or {}).get('권'))   # 12/9 글 검사 — 이번 고침이 새로 만든 문제만 (pipeline/text_check.py)
                recs.append({'경로': [판, 차례], **_이력글(q, 판, TC.changes(cur, 새)), '전체전': cur, '전체후': 새})
        _claude표시(recs[n0:], cl)
    return A, H, recs, side, 검사


def _claude표시(rs, cl):
    """12/10 이 문항의 이력 줄에 Claude 제안 칸 — 'Claude' = 칸 이름들 (활동 기록 'Claude 제안 n칸'), 'Claude키' = 칸 열쇠 (교정 목록 줄마다 표시).
    칸 열쇠로 본문 · 해설 줄을 고르고, 못 맞춘 것은 첫 줄에"""
    if not cl or not rs:
        return
    남음 = list(cl)
    for r in rs:
        ks = {_칸열쇠(c.get('경로')) for c in r.get('칸들') or []}
        mine = [x for x in 남음 if x[0] in ks]
        남음 = [x for x in 남음 if x not in mine]
        if mine:
            r['Claude'] = [n for _, n in mine]; r['Claude키'] = sorted({kk for kk, _ in mine})
    if 남음:
        r = rs[0]
        r['Claude'] = r.get('Claude', []) + [n for _, n in 남음]; r['Claude키'] = sorted(set(r.get('Claude키', [])) | {kk for kk, _ in 남음})


def _이력글(q, 판, 칸들):
    """12/9 이력 한 줄 (문항 덩어리) 의 이름 · 전 · 후 — 전엔 '(교정툴 저장 전)' → '(교정툴 고침)' 자리 글만 남았음.
    다른 길 (bbdb.칸저장) 처럼 전 · 후 = 바뀐 곳 조각 (화면 글) · 앞뒤, 칸들 = 칸마다 전 · 후 글 그대로 (CAP 자까지 — 활동 기록 · 교정 목록에서 보이려고)"""
    짧게 = []
    for c in 칸들:
        a, b = c['전'], c['후']
        if c['서식만']:
            짧게.append((c['칸'], '(서식)', '(서식 바뀜)', ''))
        elif isinstance(a, str) and isinstance(b, str):
            x, y, 앞 = bbdb._다른곳(TC.plain(a), TC.plain(b))
            짧게.append((c['칸'], x or '(없음)', y or '(지움)', 앞))
    이름 = f"{q}번 · {판} · " + (칸들[0]['칸'] if len(칸들) == 1 else f"교정툴 ({len(칸들)}칸)")
    if len(짧게) == 1:
        _, 전, 후, 앞 = 짧게[0]
    else:
        전 = ' / '.join(f'{k}: {x}' for k, x, _, _ in 짧게)[:500] or '(교정툴 저장 전)'
        후 = ' / '.join(f'{k}: {y}' for k, _, y, _ in 짧게)[:500] or '(교정툴 고침)'
        앞 = ''
    return {'이름': 이름, '전': 전, '후': 후, '앞뒤': 앞, '칸들': 칸들, '서식만': TC.format_only(칸들)}


def 미리(name, doc, base=None, 누가=''):
    """저장 없이 미리 보기 (12/7 교정 화면) — 저장과 같은 계산으로 고친 원고를 만들어 엔진 입력만 _work/미리보기/<회차>_<사람>.json 에.
    원고 (DB) · 이력 · 교정 목록 · 옆 파일 · BB_r 번호는 그대로. 반환 {원고 (미리 보기 엔진 입력), 고친수}"""
    회차 = 회차이름(name)
    사람 = re.sub(r'[\\/:*?"<>|\s]', '_', str(누가 or '이름없음'))[:40]
    with _LOCK:
        A, H, recs, _, 검사 = _고친원고(회차, doc, base)
    if not recs:                                                         # 고친 게 없으면 지금 원고 그대로
        return {'원고': bbdb.엔진입력({'BB_DB': 회차}), '고친수': 0}
    out = os.path.join(ne_paths.at('_work', '미리보기'), f'{회차}_{사람}.json')
    return {'원고': bbdb.미리짓기(회차, A, H, out), '고친수': len(recs), '검사': 검사}   # 12/9 미리 보기는 막지 않고 검사만 같이


def save(name, doc, base=None, 누가=''):
    """교정툴 저장 → 조판 원고. 반환 {base, 반영, 원고 (엔진 입력), 기록, 검사}.
    12/9 글 검사 (pipeline/text_check.py) — 막음이 하나라도 있으면 아무것도 쓰지 않고 TC.Blocked (옆 파일도 그대로). 경고는 '검사' 로 돌려줌"""
    회차 = 회차이름(name)
    누가 = str(누가 or '교정툴')[:40]
    with _LOCK:
        A, H, recs, side, 검사 = _고친원고(회차, doc, base)
        if any(x['막음'] for x in 검사):
            raise TC.Blocked(검사)
        _옆쓰기(회차, side)
        엔진입력 = None
        if recs:
            bbdb.쓰기(회차, A, H)
            묶음 = f"b{int(time.time() * 1000)}"
            bbdb._이력쓰기(회차, [{**{k: v for k, v in r.items() if k != '서식만'}, '묶음': 묶음, '종류': '서식' if r['서식만'] else '교정툴'} for r in recs], 누가, recs)   # 12/9 서식만 바뀐 문항 = '서식'
            엔진입력 = bbdb.짓기(회차)
            kh = 권회(회차)
            if kh:                                                       # 교정 목록에 '반영됨' (조판 화면 원고 수정 창과 같은 길)
                try:
                    import hyeobeop as HB
                    HD = HB.읽기(kh['권'], kh['회'])
                    HB.직접수정기록(HD, recs, 누가)
                    HB.쓰기(HD, kh['권'], kh['회'])
                except Exception as e:  # noqa: BLE001 — 원고는 이미 반영. 목록만 못 씀
                    print(f'[교정툴 잇기] 교정 목록 기록 실패: {e}', file=sys.stderr)
        new_base = _기억(A, H)
    return {'base': new_base, '반영': len(recs), '원고': 엔진입력 or bbdb.엔진입력({'BB_DB': 회차}),
            '기록': [r['이름'] for r in recs], 'typeset': 지면(회차), '검사': 검사}
