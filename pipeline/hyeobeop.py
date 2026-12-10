"""교정 협업 (시연용 · 2026-11-25) — 승인 대기 교정 · 반영 결과 · 교정 단계 확정 · 팀원 본 쪽을 회마다 JSON 파일 하나에.

파일: _work/협업/<권>_<회>.json (git 밖 — 협업 기록). 메모는 지금처럼 편집 상태 (_work/편집/<권>_<회>.json › 메모) 에.
엔진 · 디자인틀 · 원고 JSON 구조 · 출력 (판 나누기) 은 건드리지 않음. 반영 = 원고 수정 (bbdb.칸저장) · 문제 교체 (serve._build) 와 같은 길.
사람 · 권한은 시연용 (로그인 없음) — 진짜 사용자 · 권한은 나중에 백엔드 (회사 로그인).
"""
import os, re, json, time, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
DIR = ne_paths.at('_work', '협업')
단계들 = ['1교', '2교', '3교', '최종']
_사람 = json.load(open(ne_paths.at('편집기/users.json'), encoding='utf-8'))   # 시연용 사용자 — 화면과 같은 파일 (편집기/users.json)
사용자들 = _사람['사용자들']
_역할이름 = {'최고관리자': '최고관리자', '관리자': 'PM/팀장', '교정자': '편집자', '디자이너': '디자이너'}
for _u in 사용자들:                                                       # 12/7 직급 · 역할 → '역할' 하나. 최고관리자 = 권한은 관리자와 같음 (app/ui/header.js 와 같게)
    _u['역할이름'] = _역할이름.get(_u.get('역할'), _u.get('역할'))
    if _u.get('역할') == '최고관리자':
        _u['최고관리자'], _u['역할'] = True, '관리자'
다른사람 = _사람['다른사람']                                              # 시연 처음 데이터에만 (바꿔 들어갈 수는 없음)
전체쪽 = 30                                                               # 1회 = 문제지 14 + 해설 16 (본 쪽 셈)
함께 = {}                                                                 # 지금 같은 교재를 보는 사람 {이름: (권, 시각)} — 서버 메모리 (새로 켜면 비움)


def 파일(권='파이널', 회='01'):
    return os.path.join(DIR, f"{권}_{int(회):02d}.json")


def 읽기(권='파이널', 회='01'):
    p = 파일(권, 회)
    if not os.path.exists(p):
        return 초기화(권, 회, 원고는그대로=True)
    return json.load(open(p, encoding='utf-8'))


def 쓰기(D, 권='파이널', 회='01'):
    os.makedirs(DIR, exist_ok=True)
    p = 파일(권, 회); t = p + '.tmp'
    json.dump(D, open(t, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(t, p)
    return D


def 지금(): return time.strftime('%Y-%m-%d %H:%M:%S')
def 지금단계(D): return next((s['이름'] for s in D['단계'] if s['상태'] == '진행 중'), '최종')


def 지금교이름(권='파이널', 회='01'):
    """교 정보 기준 = 이 협업 파일 '단계' 하나 (12/7). 교정지 PDF · 교정툴이 읽기만 함. 파일이 없으면 None (읽기 와 달리 새로 만들지 않음)"""
    p = 파일(권, 회)
    if not os.path.exists(p):
        return None
    try:
        return 지금단계(json.load(open(p, encoding='utf-8')))
    except Exception:
        return None


def 관리자인가(누가):
    """PM (users.json 역할 '관리자') 인지 — 웹조판 협업 확정 (serve_parts/collab.py) · 교정툴 교 마감 (proofing/tool/app/server.py) 이 같이 씀 (12/7).
    켜기 파일로 이름을 고정한 PC (NE_USER) 면 그 이름일 때만. 로그인 전이라 스스로 고른 이름 기준 — 진짜 권한은 나중에 회사 로그인"""
    고정 = os.environ.get('NE_USER', '').strip()
    if not 누가 or (고정 and 누가 != 고정):
        return False
    return next((u for u in 사용자들 if u['이름'] == 누가), {}).get('역할') == '관리자'


# ---------- 시연 처음 데이터 ----------
def _심기(회차):
    """받은 원고로 돌린 뒤 교정 거리 두 곳을 심음 (원고에 없어서) — 24번 해설 해석 첫 '할 수' → '할수' · 21번 발문 '의미하는 바로' → '의미하는'"""
    import bbdb
    A, H = (json.load(open(os.path.join(bbdb.폴더(회차), f), encoding='utf-8')) for f in ('받은_본문.json', '받은_해설.json'))
    bbdb.쓰기(회차, A, H)
    심은 = []
    for 경로, 전, 후 in ((['해설', 6, 'interpretation'], '할 수', '할수'), (['본문', 3, 'stem'], '의미하는 바로', '의미하는')):
        D = A if 경로[0] == '본문' else H
        x = D['items'][경로[1]]
        for k in 경로[2:-1]: x = x[k]
        if 전 in x[경로[-1]]:
            x[경로[-1]] = x[경로[-1]].replace(전, 후, 1); 심은.append(f"{bbdb.이름(회차, 경로)}: '{전}' → '{후}'")
    bbdb.쓰기(회차, A, H)
    return 심은, bbdb.기록비우기(회차)


def _교정(id, 누가, 문항, 칸이름, 전, 후, 회차=None, 경로=None, 종류='글', 시각='', 은행=None, 판='본문'):
    """교정 한 줄 — 글: 경로 (BB DB 칸) 의 전체 글에서 전 → 후 한 곳. 교체: 은행 id"""
    c = {'id': id, '누가': 누가, '문항': 문항, '칸이름': 칸이름, '종류': 종류, '전': 전, '후': 후, '판': 판, '상태': '대기', '시각': 시각 or 지금()}
    if 종류 == '글':
        import bbdb
        x = None
        A, H = bbdb.읽기(회차); x = (A if 경로[0] == '본문' else H)['items'][경로[1]]
        for k in 경로[2:]: x = x[k]
        c.update(경로=경로, 전체전=x, 전체후=x.replace(전, 후, 1))
    else:
        c['은행'] = 은행
    return c


def 초기화(권='파이널', 회='01', 원고는그대로=False):
    """처음 상태 — 1교 진행 중 · 2교 · 3교 · 최종 남음 (12/7: 시연용 '1 · 2교 확정 (김명진 11/20 · 11/24) · 3교 진행 중' 을 없앰 — 실제 작업은 1교부터).
    교정 · 팀원 · 반영기록은 빈 채로. 원고는그대로 = 파일만 처음 만들 때 (원고 · 편집 상태는 그대로). 아니면 [시연 초기화] — 원고를 받은 원고로 돌림 · 메모 · 문제 교체 · 확정을 처음으로"""
    # 12/7 시연 사람 (이OO · 김OO · 박OO) · 시연 교정 c1~c5 · 원고에 오타 심기 (_심기) 를 뺌 (사용자 — 시안 데이터 정리). 팀원은 실제로 연 사람만 쌓임
    import bbdb
    r = bbdb.권회(권, int(회)); 회차 = r.get('BB_DB')
    if not 원고는그대로 and 회차:                                         # [초기화] = 원고를 받은 원고로만 돌림 (오타는 심지 않음)
        A, H = (json.load(open(os.path.join(bbdb.폴더(회차), f), encoding='utf-8')) for f in ('받은_본문.json', '받은_해설.json'))
        bbdb.쓰기(회차, A, H)
    D = {'권': 권, '회': f"{int(회):02d}", '회차': 회차, '전체쪽': 전체쪽,
         '단계': [{'이름': '1교', '상태': '진행 중'}, {'이름': '2교', '상태': '남음'}, {'이름': '3교', '상태': '남음'}, {'이름': '최종', '상태': '남음'}],
         '팀원': {}, '교정': [], '반영기록': [], '심은 교정 거리': [], '만든 때': 지금()}
    return 쓰기(D, 권, 회)


def 기록수(권='파이널', 회='01'):
    """12/10 다시 넣기 확인 창 — 이 회 협업 기록 건수 {교정, 반영기록, 팀원}. 읽기만 (파일이 없으면 0 · 새로 만들지 않음)"""
    p = 파일(권, 회)
    if not os.path.exists(p):
        return {'교정': 0, '반영기록': 0, '팀원': 0}
    D = json.load(open(p, encoding='utf-8'))
    return {'교정': len(D.get('교정') or []), '반영기록': len(D.get('반영기록') or []), '팀원': len(D.get('팀원') or {})}


def 기록비우기(권, 회, 보관폴더):
    """12/10 원고 다시 넣기 [교정 기록 비우기] — 협업 파일을 보관폴더/협업_<권>_<회>.json 에 복사한 뒤 교정 · 반영기록 = [] · 팀원 = {}.
    단계 (1교 진행 중 등) · 판쪽수 · 다른 칸은 그대로. 복사가 실패하면 아무것도 안 바꿈 (예외). 돌려줌 = 비운 건수 (기록수 꼴)"""
    import shutil
    p = 파일(권, 회)
    if not os.path.exists(p):
        return {'교정': 0, '반영기록': 0, '팀원': 0}
    n = 기록수(권, 회)
    os.makedirs(보관폴더, exist_ok=True)
    shutil.copy2(p, os.path.join(보관폴더, f"협업_{권}_{int(회):02d}.json"))
    D = json.load(open(p, encoding='utf-8'))
    D.update(교정=[], 반영기록=[], 팀원={})
    쓰기(D, 권, 회)
    return n


def 처음메모(권='파이널', 회='01'):
    """초기화 때 편집 상태 › 메모 — 12/7 시연 메모 2건 (김OO · 박OO) 뺌 (사용자 — 시안 데이터 정리). 빈 메모로 시작"""
    return {}


# ---------- 교정자: 올리기 · 제출 · 본 쪽 ----------
def 교정올리기(D, 누가, q):
    """교정 줄을 만듦 (상태 '대기'). 12/7 부터 바로 반영이 기본 — 부르는 쪽 (serve_parts/collab.py '올리기') 이 곧바로 반영() 함. q: {종류 글|교체, 문항, 바뀜 [{경로, 이름, 전, 후}] | 은행 · 출처}"""
    import bbdb
    n = max([int(c['id'][1:]) for c in D['교정'] if c['id'][1:].isdigit()] + [0])
    새 = []
    if q.get('종류') == '교체':
        D['교정'] = [c for c in D['교정'] if not (c['상태'] == '대기' and c['누가'] == 누가 and c['종류'] == '교체' and c['문항'] == q['문항'])]   # 같은 문항 다시 고르면 바꿔 끼움
        새.append({'id': f'c{n + 1}', '누가': 누가, '문항': q['문항'], '칸이름': '문제 교체', '종류': '교체', '전': '원래 문항',
                  '후': q.get('출처') or q['은행'], '은행': q['은행'], '판': '본문', '상태': '대기', '시각': 지금(), '교': 지금단계(D)})
    else:
        for i, b in enumerate(q.get('바뀜') or []):
            전, 후, 앞 = bbdb._다른곳(b['전'], b['후'])                          # 원문 (꾸밈 표시 포함) 끼리 — 원고 수정 창이 JSON 원문이라 (11/25)
            if not 전.strip() or not 후.strip():                              # 넣기 · 지우기만 = 앞 낱말을 붙여 보이게 ('had sent' → 'had already sent' 처럼)
                k = 앞[-12:].split(' ', 1)[-1] if ' ' in 앞[-12:] else 앞[-12:]
                전, 후 = k + 전, k + 후
            이름 = b.get('이름') or bbdb.이름(D['회차'], b['경로'])
            칸 = 이름.split(' · ', 2)[-1] if 이름.count(' · ') >= 2 else 이름
            칸 = re.sub(r'^선지 ([1-5])$', lambda m: '선지 ' + '①②③④⑤'[int(m[1]) - 1], 칸)
            새.append({'id': f'c{n + 1 + i}', '누가': 누가, '문항': q['문항'], '칸이름': 칸, '종류': '글', '전': 전 or '(없음)', '후': 후 or '(지움)',
                      '판': '해설' if b['경로'][0] == '해설' else '본문', '경로': b['경로'], '전체전': b['전'], '전체후': b['후'], '상태': '대기', '시각': 지금(), '교': 지금단계(D)})
    if not 새: raise ValueError('올릴 교정이 없어요')
    D['교정'] += 새
    t = D['팀원'].setdefault(누가, {'상태': '보는 중', '본쪽': [], '마지막': ''})
    t['마지막'] = 지금(); t['상태'] = '보는 중'
    return 새


def 제출(D, 누가):
    t = D['팀원'].setdefault(누가, {'상태': '보는 중', '본쪽': [], '마지막': ''})
    t.update(상태='제출함', 제출=지금(), 마지막=지금())
    for c in D['교정']:
        if c['누가'] == 누가: c['제출'] = True
    return sum(1 for c in D['교정'] if c['누가'] == 누가)


def 본쪽(D, 누가, 쪽들, 판쪽수=None):
    """12/7 고침 — 쪽 = '판:쪽 번호' (문제지:6 · 해설:3, 교사용 = 문제지). 예전엔 문제지 1~14 · 해설 +14 로 셌는데 쪽 번호가 책 쪽 (문제지 5~18 · 해설 2~) 이라 섞였음.
    판쪽수 = 조판 화면이 짠 그 판 쪽 수 {판: n} → 전체 = 문제지 + 해설 (고정 30 대신)"""
    t = D['팀원'].setdefault(누가, {'상태': '보는 중', '본쪽': [], '마지막': ''})
    새 = {str(x) for x in 쪽들 if re.fullmatch(r'(문제지|해설):\d+', str(x))}
    t['본쪽'] = sorted({x for x in t.get('본쪽') or [] if isinstance(x, str)} | 새)   # 옛 숫자 기록은 버림 (판을 몰라 셀 수 없음)
    for 판, n in (판쪽수 or {}).items():
        if 판 in ('문제지', '해설') and str(n).isdigit() and int(n) > 0:
            D.setdefault('판쪽수', {})[판] = int(n)
    t['마지막'] = 지금()
    if t['상태'] != '제출함': t['상태'] = '보는 중'


def 전체(D):
    """본 쪽 분모 = 문제지 + 해설 쪽 수 (교사용은 문제지와 같은 쪽이라 뺌, 12/7). 아직 안 짠 판은 예전 값 (문제지 14 · 해설 16)"""
    n = {'문제지': 14, '해설': 16, **(D.get('판쪽수') or {})}
    return n['문제지'] + n['해설']


# ---------- PM: 반영 · 반영 안 함 · 되돌리기 · 단계 확정 ----------
def 반영(D, ids, 누가, 교체반영):
    """고른 교정을 원고에 — 글 = bbdb.칸저장 (원고 수정과 같은 길), 교체 = 교체반영(문항, 은행 id | None) (문제 교체와 같은 길). 교체된 문항의 글 교정은 막음"""
    import bbdb
    out, 막힘 = [], []
    바꾼 = {c['문항'] for c in D['교정'] if c['종류'] == '교체' and c['상태'] == '반영됨'}
    for c in [c for c in D['교정'] if c['id'] in ids and c['상태'] == '대기']:
        if c['종류'] == '교체':
            교체반영(c['문항'], c['은행']); 바꾼.add(c['문항'])
        else:
            if c['문항'] in 바꾼:
                막힘.append(f"{c['문항']}번 {c['칸이름']} — 문제가 교체돼서 승인할 수 없어요"); continue
            try:
                bbdb.칸저장(D['회차'], [{'경로': c['경로'], '전': c['전체전'], '후': c['전체후']}], 누가, '교정 반영 (Claude)' if c.get('도구') == 'Claude' else '교정 반영')   # 12/7 Claude 표시
            except ValueError as e:
                막힘.append(f"{c['문항']}번 {c['칸이름']} — {e}"); continue
        c.update(상태='반영됨', 처리=누가, 처리시각=지금()); out.append(c['id'])
    if out and D['팀원']:
        pass
    return out, 막힘


def 교(D, c):
    """그 교정이 몇 교 때 것인가 — 12/7 부터 줄에 '교' 를 적음. 옛 줄은 시각으로 짐작"""
    return c.get('교') or 그때교(D, c.get('시각'))


def 반영안함(D, ids, 누가, 사유='', 교체반영=None):
    """PM 이 고름 (12/7 — 바로 반영이 기본, PM 은 '반영 안 함' 만). 반영됨 → 원고를 고치기 전 글로 되돌리고 '반영 안 함' · 대기 (12/7 전 옛 줄) → 그대로 '반영 안 함'.
    막음: 확정한 교의 교정 · 그 뒤에 같은 칸을 또 고친 교정 (칸저장의 '전 값' 확인). 사유 = 한 줄 (선택) — 올린 사람 내 작업에 보임. 돌려줌 (뺀 id, 막힘 글)"""
    import bbdb
    out, 막힘 = [], []
    지금교 = 지금단계(D)
    for c in [c for c in D['교정'] if c['id'] in ids and c['상태'] in ('대기', '반영됨')]:
        이름 = f"{c['문항']}번 {c.get('칸이름', '')}".strip()
        if c['상태'] == '반영됨':
            if 교(D, c) != 지금교:
                막힘.append(f"{이름} — {교(D, c)} 를 확정해서 뺄 수 없어요"); continue
            try:
                if c['종류'] == '교체':
                    교체반영(c['문항'], None)
                elif c['종류'] == '문항':
                    bbdb.문항저장(D['회차'], [{'판': c['경로'][0], '차례': c['경로'][1], '전': c['전체후'], '후': c['전체전']}], 누가)
                else:
                    bbdb.칸저장(D['회차'], [{'경로': c['경로'], '전': c['전체후'], '후': c['전체전']}], 누가, '반영 안 함')
            except ValueError:
                막힘.append(f"{이름} — 그 뒤에 다시 고쳐져서 뺄 수 없어요. 조판 화면에서 직접 고쳐 주세요"); continue
        c.update(상태='반영 안 함', 처리=누가, 처리시각=지금(), 사유=(사유 or '').strip()[:200]); out.append(c['id'])
    return out, 막힘


def 되돌리기(D, id, 누가, 교체반영):
    """반영됨 → 대기 (원고도 반영 전 글로) · 반영 안 함 → 대기"""
    import bbdb
    c = next(c for c in D['교정'] if c['id'] == id)
    if c['상태'] == '반영됨':
        if c['종류'] == '교체':
            교체반영(c['문항'], None)
        elif c['종류'] == '문항':                                         # 문항 JSON 통째 (PM 직접 수정 — 칸을 더하거나 값을 바꾼 것)
            bbdb.문항저장(D['회차'], [{'판': c['경로'][0], '차례': c['경로'][1], '전': c['전체후'], '후': c['전체전']}], 누가)
        else:
            bbdb.칸저장(D['회차'], [{'경로': c['경로'], '전': c['전체후'], '후': c['전체전']}], 누가, '교정 되돌림')
    if c.get('직접'):                                                     # PM 직접 수정은 되돌리면 끝 (다시 승인 대기로 가지 않음)
        c.update(상태='되돌림', 처리=누가, 처리시각=지금()); return c
    c['상태'] = '대기'; c.pop('처리', None); c.pop('처리시각', None); c.pop('사유', None)
    return c


def _잎(a, b, p, out):
    """두 값의 바뀐 잎 [(경로, 전, 후)] — 구조가 다르면 None 을 넣음"""
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b): out.append(None); return
        for k in a: _잎(a[k], b[k], p + [k], out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out.append(None); return
        for i, (x, y) in enumerate(zip(a, b)): _잎(x, y, p + [i], out)
    elif a != b:
        out.append((p, a, b) if isinstance(a, str) and isinstance(b, str) else None)


def 직접수정기록(D, recs, 누가):
    """PM 이 원고 수정 창 (JSON 원문) 에서 바로 반영한 것 → 교정 목록에 '반영됨' 줄 (11/25 명진: 승인 대기 교정 = 원고 수정 기록, 한 목록)"""
    import bbdb
    n = max([int(c['id'][1:]) for c in D['교정'] if c['id'][1:].isdigit()] + [0])
    새 = []
    for r in recs:
        판, i = r['경로'][0], r['경로'][1]
        q = int(str(r.get('이름', '0')).split('번')[0].split('~')[0] or 0)
        잎 = []; _잎(r['전체전'], r['전체후'], [판, i], 잎)
        공통 = {'누가': 누가, '문항': q, '상태': '반영됨', '제출': True, '처리': 누가, '처리시각': 지금(), '시각': 지금(), '직접': True, 'BB묶음': r.get('묶음'), '판': 판, '교': 지금단계(D)}
        if 잎 and None not in 잎:
            for p, a, b in 잎:
                n += 1; 전, 후, 앞 = bbdb._다른곳(a, b)
                if not 전.strip() or not 후.strip():
                    k = 앞[-12:].split(' ', 1)[-1] if ' ' in 앞[-12:] else 앞[-12:]; 전, 후 = k + 전, k + 후
                이름 = bbdb.이름(D['회차'], p); 칸 = 이름.split(' · ', 2)[-1] if 이름.count(' · ') >= 2 else 이름
                칸 = re.sub(r'^선지 ([1-5])$', lambda m: '선지 ' + '①②③④⑤'[int(m[1]) - 1], 칸)
                c = {**공통, 'id': f'c{n}', '종류': '글', '칸이름': 칸, '전': 전 or '(없음)', '후': 후 or '(지움)', '경로': p, '전체전': a, '전체후': b}
                if _claude칸(r, p[2:]):
                    c['Claude제안'] = True                                # 12/10 교정툴 [Claude로 맞추기] 제안을 받아 저장한 칸 (pipeline/proofing_link.py _claude표시)
                새.append(c)
        else:
            n += 1
            새.append({**공통, 'id': f'c{n}', '종류': '문항', '칸이름': '문항 JSON', '전': '(문항 JSON)', '후': '(칸 · 값 고침)', '경로': [판, i], '전체전': r['전체전'], '전체후': r['전체후'],
                       **({'Claude제안': True} if r.get('Claude') else {})})
    D['교정'] += 새
    return 새


def _claude칸(r, p):
    """12/10 이력 줄 r 의 Claude 제안 칸 열쇠 (Claude키) 에 이 칸 경로 p (문항 안) 가 드는지 — 세트 하위 문항은 problems.<n> 다음 열쇠로"""
    ks = r.get('Claude키') or []
    if not ks:
        return False
    p = list(p)
    while len(p) >= 2 and p[0] == 'problems' and isinstance(p[1], int):
        p = p[2:]
    return bool(p) and str(p[0]) in ks


def 묶음되돌림(D, 묶음들, 누가):
    """조판 화면 [한 단계 되돌리기] 로 BB DB 묶음이 되돌려지면 그 직접 수정 줄도 '되돌림'"""
    for c in D['교정']:
        if c.get('BB묶음') in 묶음들 and c['상태'] == '반영됨':
            c.update(상태='되돌림', 처리=누가, 처리시각=지금())


def 단계확정(D, 누가):
    """지금 단계 확정 → 다음 단계 진행 중. 12/7: 막지 않음 (교정은 이미 반영 · 열린 메모는 화면이 한 번 묻고 넘어감). 확정한 교의 교정은 그 뒤 '반영 안 함' 못 함"""
    i = next(i for i, s in enumerate(D['단계']) if s['상태'] == '진행 중')
    D['단계'][i].update(상태='확정', 누가=누가, 날=time.strftime('%Y-%m-%d'))
    if i + 1 < len(D['단계']):
        D['단계'][i + 1]['상태'] = '진행 중'
        if D['단계'][i + 1]['이름'] != '최종':                             # 다음 교 = 팀원 본 쪽 새로
            for t in D['팀원'].values(): t.update(상태='보는 중', 본쪽=[]); t.pop('제출', None)
    return D['단계'][i]['이름']


def 그때교(D, 시각):
    """그 시각에 진행 중이던 교 — 확정된 교의 날짜를 차례로 넘지 않은 첫 교, 다 넘었으면 지금 단계 (11/25: '3교 · 수정자 김명진 · 11/25')"""
    날 = str(시각 or '')[:10]
    for s in D.get('단계', []):
        if s.get('상태') == '확정' and s.get('날') and 날 and 날 <= s['날']: return s['이름']
    return 지금단계(D)


def 요약(D, 메모들):
    """화면용 — 단계 · 이번 교 반영된 교정 · 뺀 교정 · 열린 메모 · 팀원 표 (12/7 바로 반영. 대기 = 12/7 전 옛 승인 대기 줄만)"""
    지금교 = 지금단계(D)
    이번 = [c for c in D['교정'] if c.get('제출') and 교(D, c) == 지금교]
    대기 = [c for c in D['교정'] if c['상태'] == '대기' and c.get('제출')]
    열린 = [m for m in 메모들 if m.get('상태') != '확인' and not m.get('지움')]
    팀 = []
    for 이름, t in D['팀원'].items():
        n = sum(1 for x in t.get('본쪽') or [] if isinstance(x, str))      # 12/7 '판:쪽' 만 셈
        팀.append({'이름': 이름, '상태': t['상태'], '본쪽': min(n, 전체(D)), '전체쪽': 전체(D),
                  '교정': sum(1 for c in 이번 if c['누가'] == 이름 and c['상태'] in ('반영됨', '대기')), '뺌': sum(1 for c in 이번 if c['누가'] == 이름 and c['상태'] == '반영 안 함'),
                  '메모': sum(1 for m in 메모들 if m.get('작성자') == 이름 and not m.get('지움')), '마지막': t.get('마지막', '')})
    return {'지금단계': 지금교, '반영': sum(1 for c in 이번 if c['상태'] == '반영됨'), '뺌': sum(1 for c in 이번 if c['상태'] == '반영 안 함'),
            '대기': len(대기), '열린메모': len(열린), '승인대기': len(열린), '팀원': 팀}
