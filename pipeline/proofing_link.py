"""교정툴 (proofing/) ↔ 조판 원고 잇기 (2026-12-07).

교정툴이 자기 사본 (proofing/data/) 대신 조판 원고 (_work/BB_DB/<회차>/ 본문.json · 해설.json) 를 바로 읽고 씀 — 원고는 한 벌.
- 읽기: 본문 + 해설 → 교정툴 회차 꼴 {set, guide, items: [봉투]} (proofing/tool/scripts/merge_split.py 의 merge 그대로)
- 교정툴만 쓰는 칸 (_report · _answer_key · _trace · graph_image · id …) 은 원고에 넣지 않고 옆 파일 _work/교정툴/<회차>.json 에
- 쓰기: 연 때 원고와 비교해 고친 칸만 지금 원고에 얹음 (그 사이 같은 칸을 다른 사람이 고쳤으면 거절).
  문항마다 bbdb 이력 한 줄 (종류 '교정툴') · 반영 한 번 = 묶음 하나 (조판 화면 [되돌리기] 단위) · 교정 목록 '반영됨' (hyeobeop.직접수정기록) · 엔진 입력 BB_r<n> 다시 지음
- 승인 대기는 아직 안 거침 (12/7 — 바로 쓰고 기록만). 문제 교체가 있는 회의 편집 상태 (_교체반영) 는 다시 짜지 않음 — 조판 화면을 다시 열면 맞음
"""
import os, re, sys, json, copy, time, hashlib, threading
import ne_paths, bbdb

SIDE = ne_paths.at('_work', '교정툴')                                  # 교정툴 옆 파일 · 코멘트 · 교 · 내보내기
sys.path.insert(0, os.path.join(ne_paths.ROOT_S, 'proofing', 'tool', 'scripts'))
import merge_split                                                       # noqa: E402 — 본문 · 해설 → 한 회차 (교정툴과 같은 규칙)

ID = ('type', 'q_number', 'group_range')
# 원고팀 새 형식에서 어느 파일 칸인지 (원고에 아직 없는 칸을 교정툴이 새로 넣을 때만 씀 — 있는 칸은 있는 쪽으로)
본문칸 = {'answer', 'answer_index', 'band', 'chart_image', 'choice_translations', 'choices', 'engine_type', 'footnote', 'genre', 'mc_sa', 'origin_passage',
       'passage', 'passage_blocks', 'points', 'render_code', 'sample_answer', 'shared', 'source_data', 'source_title', 'source_url', 'stem',
       'summary_passage', 'topic_phrase', 'vocabulary'}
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


def save(name, doc, base=None, 누가=''):
    """교정툴 저장 → 조판 원고. 반환 {base, 반영, 원고 (엔진 입력), 기록}"""
    회차 = 회차이름(name)
    누가 = str(누가 or '교정툴')[:40]
    with _LOCK:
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
        recs = []
        for env in items:
            k = _key(env)
            if k not in bi:
                raise ValueError(f'{_ks(k)}번: 조판 원고에 없는 문항이에요')
            i, j = bi[k], hi.get(k)
            b, h = SA['items'][i], (SH['items'][j] if j is not None else None)
            bn, hn, ex = _나눔(env, b, h)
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
                    recs.append({'경로': [판, 차례], '이름': f'{q}번 · {판} · 교정툴', '전': '(교정툴 저장 전)', '후': '(교정툴 고침)', '앞뒤': '',
                                 '전체전': cur, '전체후': 새})
        _옆쓰기(회차, side)
        엔진입력 = None
        if recs:
            bbdb.쓰기(회차, A, H)
            묶음 = f"b{int(time.time() * 1000)}"
            bbdb._이력쓰기(회차, [{**r, '묶음': 묶음, '종류': '교정툴'} for r in recs], 누가, recs)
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
            '기록': [r['이름'] for r in recs], 'typeset': 지면(회차)}
