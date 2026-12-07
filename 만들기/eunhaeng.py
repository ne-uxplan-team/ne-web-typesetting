#!/usr/bin/env python3
"""문제은행 — 문항을 '원고팀 꼴'(샘플 원고 JSON 과 같은 꼴: 본문 문항 + 해설 문항)으로 모아 둠 (2026-11-16)

은행은 둘 — 섞지 않음 (원칙: DX 는 시연에만, 실제 출간에는 닿지 않게):
  실제 은행  _work/문제은행/실제.json        원고팀(개발팀) JSON 만 — 회 원고 (회차 + 번호 + 버전) · 번호별 예비 문항
  시연 은행  _work/문제은행_시연/시연.json   수능 DX 기출만 (참고 자료 · 기출 저작물) — 편집기 '시연 모드'에서만 읽음. 저장 · 출고 안 됨
  (둘 다 git 밖 — .gitignore 의 _work/)

쓰는 법:
  python3 만들기/eunhaeng.py --넣기 <본문.json> <해설.json> [--날짜 2026-11-20]
      회 원고 (회차 = 본문 JSON '회차', 예: FINAL-02). 같은 회차가 다시 오면 다음 버전 (v2 …) — 지문이 같아도 최신 버전으로 바꿔 끼우고
      옛 버전은 기록으로만. 바뀐 것 (지문 · 선지 · 정답 · 해설) 비교 목록. 받은 파일은 _work/원고/받음/ 에 두고 권 설정(원고/권_파이널.json)
      그 회 자리에 연결 + 엔진 입력(BB) 만듦 → 편집기 회차 탭이 열림
  python3 만들기/eunhaeng.py --예비 <본문.json> <해설.json>
      번호별 예비 문항 — 회에 붙이지 않고 번호(= 유형)에 붙임. 18번 예비는 어느 회 18번에도 끼울 수 있음
  python3 만들기/eunhaeng.py --시연     시연 은행 다시 만듦 (수능 DX → 원고팀 꼴)
  python3 만들기/eunhaeng.py            실제 은행이 없으면 권 설정의 원고로 처음 만듦 · 있으면 요약만

- 낱문항 18~40 만 (장문 41~45 는 묶음째라 뺌). 묶음(31~34 · 36~37 · 38~39) 자리에 끼울 때는 그 자리 묶음 지시문 · 발문 칸 꼴을 따름
"""
import os, re, sys, json, glob, copy, time, shutil, hashlib, argparse, subprocess, unicodedata as U
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, '만들기')); sys.path.insert(0, os.path.join(ROOT, '도구'))
import suneung_ipgu as SI, json_bb
REAL = os.path.join(ROOT, '_work/문제은행/실제.json')
DEMO = os.path.join(ROOT, '_work/문제은행_시연/시연.json')
GOT = os.path.join(ROOT, '_work/원고/받음')
DX = os.path.join(ROOT, '자료/참고_수능DX/2. 파싱결과-ver-0629/out')
KWON = os.path.join(ROOT, '원고/권_파이널.json')
CIRC = '①②③④⑤'
NAME = {}                                                               # 유형 코드 → 원고팀 유형 이름 (샘플 원고 해설 머리와 같은 말)
for k, v in SI.TYPE_CODE.items():
    NAME.setdefault(v, k)
rel = lambda p: os.path.relpath(p, ROOT).replace(os.sep, '/')
load = lambda p: json.load(open(p, encoding='utf-8'))


def key(o):
    return hashlib.sha1(json.dumps(o.get('지문'), ensure_ascii=False).encode()).hexdigest()[:12]


def flat(o):
    return re.sub(r'<[^>]+>', '', ' '.join(b.get('내용', '') for b in o.get('지문') or []))


def kwon():
    return load(KWON)


def save_kwon(K):                                                       # 권 설정은 git 안 (책조립틀) — 그 파일 꼴 그대로 (indent 1)
    open(KWON, 'w', encoding='utf-8').write(json.dumps(K, ensure_ascii=False, indent=1))


def base_paths():                                                       # 끼워 보기 바탕 = 1회 원고
    r = next(x for x in kwon()['회'] if x.get('원고'))['원고']
    return os.path.join(ROOT, r['본문']), os.path.join(ROOT, r['해설'])


def put(A, H, q, 본문, 해설):
    """원고팀 원고(본문 A · 해설 H)의 q번 자리에 은행 문항을 끼움 — 묶음 자리는 그 자리 발문 · 묶음 지시문 · 배점 칸 꼴을 따름"""
    q = str(q)
    i = next(k for k, o in enumerate(A['문항']) if o['번호'] == q)
    old, new = A['문항'][i], copy.deepcopy(본문)
    new['번호'] = q
    new.pop('묶음 지시문', None)
    three = '[3점]' in (new.get('발문') or '') or new.get('배점') in (3, '[3점]')
    if '묶음 지시문' in old or old.get('발문') is None:                   # 공통 지시 묶음 자리: 개별 문항은 번호만
        if '묶음 지시문' in old:
            new = {'번호': q, '묶음 지시문': old['묶음 지시문'], **{k: v for k, v in new.items() if k != '번호'}}
        new['발문'] = None; new['배점'] = '[3점]' if three else None
    A['문항'][i] = new
    j = next(k for k, h in enumerate(H['문항']) if h['머리'].get('번호') == q)
    h = copy.deepcopy(해설); h['머리']['번호'] = q
    H['문항'][j] = h
    for r in H['정답표']:
        if r['번호'] == q: r['정답'] = h['머리']['정답']


def check(본문, 해설):
    """문항 하나를 1회 원고의 같은 유형 자리에 끼워 콘텐츠틀 입구 · BB 다리까지 돌려 봄 → 그 번호 경고"""
    bp, hp = base_paths()
    A, H = load(bp), load(hp)
    code = SI.TYPE_CODE.get(해설['머리'].get('유형'))
    slot = next((h['머리']['번호'] for h in H['문항'] if '번호' in h['머리'] and SI.TYPE_CODE.get(h['머리'].get('유형')) == code), None)
    if not slot:
        return ['1회 원고에 같은 유형 자리 없음']
    put(A, H, slot, 본문, 해설)
    P = SI.make(A, H, os.path.dirname(bp))
    json_bb.to_bb(P)
    return [w for w in P['경고'] if re.match(rf'{slot}번', w) and '그림' not in w]


def rows_from(A, H, **meta):
    """원고팀 원고 한 벌 → 은행 줄 (낱문항 18~40)"""
    heads = {h['머리']['번호']: h for h in H['문항'] if '번호' in h['머리']}
    out = []
    for o in A['문항']:
        if not re.fullmatch(r'\d+', o['번호']) or not 18 <= int(o['번호']) <= 40 or o['번호'] not in heads:
            continue
        h = heads[o['번호']]
        b = {k: v for k, v in o.items() if k != '묶음 지시문'}
        code = SI.TYPE_CODE.get(h['머리'].get('유형'))
        if not code:
            continue
        three = '[3점]' in (b.get('발문') or '') or b.get('배점') in (3, '[3점]')
        text = flat(b)
        r = {'번호': int(o['번호']), '지문키': key(b), '유형코드': code, '유형': h['머리'].get('유형'), '배점': 3 if three else 2,
             '정답': h['머리'].get('정답'), '첫줄': text[:110].strip(), '글자수': len(text), '본문': b, '해설': h, **meta}
        try: r['검사'] = check(b, h)
        except Exception as e: r['검사'] = [f'입구에서 멈춤: {e}']
        out.append(r)
    return out


# ---------------------------------------------------------------- 실제 은행
def real():
    return load(REAL) if os.path.exists(REAL) else {'_': '실제 문제은행 — 원고팀(개발팀) JSON 만. 만들기/eunhaeng.py', '회원고': {}, '회문항': {}, '옛문항': [], '예비': {}, '비교': []}


def save_real(R):
    os.makedirs(os.path.dirname(REAL), exist_ok=True)
    R['만든 때'] = time.strftime('%Y-%m-%d %H:%M')
    R['요약'] = {'회': {c: f"v{v['최신']} · {len(R['회문항'].get(c, []))}문항" for c, v in R['회원고'].items()},
                '예비': {n: len(L) for n, L in sorted(R['예비'].items(), key=lambda t: int(t[0]))}, '옛문항': len(R['옛문항'])}
    json.dump(R, open(REAL, 'w', encoding='utf-8'), ensure_ascii=False)
    print(json.dumps(R['요약'], ensure_ascii=False))


def diff(old, new):
    """같은 회차 두 버전 — 번호마다 지문 · 선지 · 정답 · 해설 중 무엇이 바뀌었나"""
    o, n = {r['번호']: r for r in old}, {r['번호']: r for r in new}
    out = []
    for q in sorted(set(o) | set(n)):
        if q not in o: out.append({'번호': q, '바뀜': ['새 문항']}); continue
        if q not in n: out.append({'번호': q, '바뀜': ['빠짐']}); continue
        a, b = o[q], n[q]
        ch = [k for k, f in (('지문', lambda r: (r['본문'].get('지문'), r['본문'].get('각주'), r['본문'].get('발문'))), ('선지', lambda r: r['본문'].get('선지')),
                             ('정답', lambda r: r['정답']), ('해설', lambda r: r['해설'].get('코너'))) if f(a) != f(b)]
        if ch: out.append({'번호': q, '바뀜': ch})
    return out


def hoe_no(회차):
    return int(re.sub(r'\D', '', 회차 or '') or 0)


def link_kwon(회차, 본문p, 해설p, 버전, 날, 설정고침=True):
    """권 설정 그 회 자리에 원고 연결 + 엔진 입력(BB) 만들기 → 편집기 회차 탭이 열림.
    설정고침 False = 권 설정에 이미 연결된 그 원고 — 권 설정은 그대로 두고 엔진 입력만 (2026-11-23: 새 폴더 첫 세팅에 git 파일이 바뀌지 않게)"""
    K = kwon(); n = hoe_no(회차)
    r = next((x for x in K['회'] if x['회'] == n), None)
    if not r:
        raise SystemExit(f'권 설정에 {n}회 자리가 없음 ({회차})')
    bb = f'_work/원고/BB_FINAL_{n:02d}.json'
    if 설정고침:
        r.update({'회차': 회차, '원고': {'본문': rel(본문p), '해설': rel(해설p)}, '버전': 버전, '받은날': 날,
                  '약속': f'_work/원고/FINAL_{n:02d}.suneung.json', '엔진입력': bb, '상태': f'원고 v{버전} ({날})'})
        save_kwon(K)
    p = subprocess.run([sys.executable, os.path.join(ROOT, '만들기/pdf_bb.py'), '--본문', 본문p, '--해설', 해설p, '--결과', os.path.join(ROOT, bb)], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'})
    if p.returncode:
        raise SystemExit(p.stderr[-800:])
    sp = os.path.join(ROOT, '_work/원고', f'FINAL_{n:02d}.suneung.json')       # pdf_bb 는 회 번호로 약속 파일을 씀
    return bb, (load(sp).get('경고') if os.path.exists(sp) else [])


def add_hoe(본문p, 해설p, 날=None, 첫=False):
    A, H = load(본문p), load(해설p)
    회차 = A.get('회차')
    if not 회차 or not hoe_no(회차):
        raise SystemExit('본문 JSON 에 회차 (예: FINAL-02) 가 없음')
    R = real(); 날 = 날 or time.strftime('%Y-%m-%d')
    info = R['회원고'].setdefault(회차, {'버전들': [], '최신': 0})
    old = R['회문항'].get(회차, [])
    if info['버전들'] and load(os.path.join(ROOT, info['버전들'][-1]['본문'])) == A and load(os.path.join(ROOT, info['버전들'][-1]['해설'])) == H:
        print(f'{회차}: 마지막 버전 v{info["최신"]} 과 같음 — 새 버전 안 만듦'); return
    v = info['최신'] + 1
    r0 = next((x for x in kwon()['회'] if x['회'] == hoe_no(회차) and x.get('원고')), None)
    이미 = not 첫 and not info['버전들'] and r0 and load(os.path.join(ROOT, r0['원고']['본문'])) == A and load(os.path.join(ROOT, r0['원고']['해설'])) == H
    if 이미:                                                             # 은행이 비었고 권 설정에 이미 연결된 그 원고 (새 폴더 첫 세팅) — 그 자리 · 받은 날 그대로 v1, 권 설정은 안 고침
        본문p, 해설p = (os.path.join(ROOT, r0['원고'][k]) for k in ('본문', '해설'))
        날 = r0.get('받은날') or 날
    if 첫 or 이미:                                                               # 처음 만들기: 권 설정에 이미 연결된 원고 (샘플 원고) 를 그 자리 그대로 v1
        bp, hp = 본문p, 해설p
    else:
        os.makedirs(GOT, exist_ok=True)
        bp, hp = os.path.join(GOT, f'{회차}_v{v}_본문.json'), os.path.join(GOT, f'{회차}_v{v}_해설.json')
        shutil.copyfile(본문p, bp); shutil.copyfile(해설p, hp)
        for o in A['문항']:                                              # 도표 그림 — 받은 JSON 옆에 있으면 같이 (엔진은 원고 폴더에서 찾음)
            img = (o.get('도표') or {}).get('이미지')
            if img and os.path.exists(os.path.join(os.path.dirname(본문p), img)):
                shutil.copyfile(os.path.join(os.path.dirname(본문p), img), os.path.join(GOT, img))
    new = rows_from(A, H, 종류='회', 회차=회차, 버전=v, 받은날=날, 출처=f'{회차} v{v}')
    for r in new: r['id'] = f"{회차}-{r['번호']}-v{v}"
    ch = diff(old, new) if old else []
    R['옛문항'] += old                                                   # 옛 버전은 기록으로만 (후보에 안 뜸)
    R['회문항'][회차] = new
    info['버전들'].append({'버전': v, '받은날': 날, '본문': rel(bp), '해설': rel(hp), '문항': len(new), '바뀐 번호': [c['번호'] for c in ch]})
    info['최신'] = v
    if old: R['비교'].append({'회차': 회차, '전': f'v{v - 1}', '후': f'v{v}', '때': 날, '목록': ch})
    bb, warn = (None, []) if 첫 else link_kwon(회차, bp, hp, v, 날, 설정고침=not 이미)
    save_real(R)
    print(f'{회차} v{v} ({날}) · {len(new)}문항' + (f' · 엔진 입력 {bb}' if bb else ''))
    if old:
        print(f'  v{v - 1} → v{v} 바뀐 것: ' + (', '.join(f"{c['번호']}번 {'·'.join(c['바뀜'])}" for c in ch) or '없음'))
    for w in warn[:8]: print('  경고', w)


def add_spare(본문p, 해설p):
    A, H = load(본문p), load(해설p)
    R = real(); 날 = time.strftime('%Y-%m-%d'); src = A.get('회차') or A.get('제목') or os.path.basename(본문p)
    n = 0
    for r in rows_from(A, H, 종류='예비', 출처=f'예비 · {src}', 받은날=날):
        L = R['예비'].setdefault(str(r['번호']), [])
        r['id'] = f"예비-{r['번호']}-{r['지문키']}"
        L[:] = [x for x in L if x['지문키'] != r['지문키']] + [r]          # 같은 지문이 다시 오면 최신으로
        n += 1
    save_real(R)
    print(f'예비 {n}문항 ({src})')


def init():
    """실제 은행 처음 만들기 — 권 설정에 연결된 회 원고 (지금은 샘플 원고 FINAL-01) 를 v1 로"""
    K = kwon()
    for r in K['회']:
        if r.get('원고'):
            add_hoe(os.path.join(ROOT, r['원고']['본문']), os.path.join(ROOT, r['원고']['해설']), r.get('받은날') or '2026-11-13', 첫=True)
            r.setdefault('버전', 1); r.setdefault('받은날', '2026-11-13')
    save_kwon(K)


# ---------------------------------------------------------------- 시연 은행 (수능 DX 기출 → 원고팀 꼴) — 시연 모드에서만
def dx_to_wongo(path, name):
    import dx_hoeteul as DH
    d = load(path)
    A = {'회차': name, '제목': name, '편': '문제', '문항': []}
    H = {'회차': name, '제목': name, '편': '정답 및 해설', '정답표': [], '문항': []}
    seen, stems = set(), {}
    for o in d['items']:
        if o['type'] == 'shared_stem':
            a, b = map(int, re.split(r'[-~～]', str(o['q_number'])))
            stems[a] = re.sub(r'～', '~', o['stem']); continue
        if o['type'] != 'problem' or not isinstance(o.get('q_number'), int) or not 18 <= o['q_number'] <= 40 or o['q_number'] in seen:
            continue                                                    # 같은 시험 홀수형 · 짝수형 겹침 → 앞 것만
        q = o['q_number']; seen.add(q)
        code, ai = o.get('q_type_code'), o.get('answer_index')
        if code not in NAME or not (isinstance(ai, int) and 1 <= ai <= 5):
            continue
        stem = re.sub(r'\s*<u>_{3,}</u>\s*', ' ', o.get('stem') or '').strip()   # DX 파싱 찌꺼기 (빈 밑줄)
        if o.get('points') == 3 and '[3점]' not in stem: stem += ' [3점]'
        b = {'번호': str(q), '발문': stem}
        if q in stems: b['묶음 지시문'] = stems[q]
        if code == 'graph': b['도표'] = {'이미지': ''}
        b['지문'] = DH.blocks(o)
        if o.get('footnote'): b['각주'] = [s.strip() for s in re.split(r'\s(?=\*+\s)', o['footnote']) if s.strip()]
        if o.get('choices'): b['선지'] = [f'{CIRC[i]} {c}' for i, c in enumerate(o['choices'])]
        A['문항'].append(b)
        ans = CIRC[ai - 1]
        H['정답표'].append({'번호': str(q), '정답': ans})
        H['문항'].append({'머리': {'번호': str(q), '정답': ans, '유형': NAME[code]},
                          '코너': [{'라벨': '문제 해설', '내용': '(해설 없음 — 수능 DX 기출 시연 문항)'}]})
    return A, H


def build_demo():
    by, seen, skip = {}, set(), 0
    for f in sorted(glob.glob(os.path.join(DX, '**/*.json'), recursive=True)):
        name = re.sub(r'_nnn\.json$', '', os.path.basename(U.normalize('NFC', f)))
        try: A, H = dx_to_wongo(f, name)
        except Exception: skip += 1; continue
        for r in rows_from(A, H, 종류='시연', 출처=name):
            if r['지문키'] in seen: continue
            seen.add(r['지문키']); r['id'] = f"DX-{r['지문키']}"; r['원래번호'] = r['번호']
            by.setdefault(r['유형코드'], []).append(r)
    os.makedirs(os.path.dirname(DEMO), exist_ok=True)
    meta = {'_': '시연 은행 — 수능 DX 기출만 (참고 자료 · 기출 저작물). 편집기 시연 모드에서만 · 저장 · 출고 안 됨 · 커밋 · 공유 금지. 만들기/eunhaeng.py --시연',
            '만든 때': time.strftime('%Y-%m-%d %H:%M'), '수': sum(map(len, by.values())), '검사 통과': sum(not r['검사'] for L in by.values() for r in L), '못 읽은 파일': skip}
    json.dump({**meta, '은행': by}, open(DEMO, 'w', encoding='utf-8'), ensure_ascii=False)
    print(json.dumps(meta, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--넣기', nargs=2, metavar=('본문', '해설'), help='회 원고 (원고팀 JSON) — 회차 + 번호 + 버전')
    ap.add_argument('--예비', nargs=2, metavar=('본문', '해설'), help='번호별 예비 문항 (원고팀 JSON 꼴)')
    ap.add_argument('--날짜', help='받은 날 (기본 오늘)')
    ap.add_argument('--시연', action='store_true', help='시연 은행 다시 만듦 (수능 DX)')
    a = ap.parse_args()
    if a.시연: build_demo()
    elif a.넣기: add_hoe(*a.넣기, a.날짜)
    elif a.예비: add_spare(*a.예비)
    elif not os.path.exists(REAL): init()
    else: print(json.dumps(real().get('요약'), ensure_ascii=False))


if __name__ == '__main__':
    main()
