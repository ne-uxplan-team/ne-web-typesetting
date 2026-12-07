#!/usr/bin/env python3
"""피그마 디자인 시스템 판 → 엔진 디자인틀 반영 (2026-11-18) — 플러그인 [엔진으로 내보내기 (본문 | 해설)] 파일 (엔진용_디자인시스템판_<덩어리>.json) 을 포맷/파이널_1차 와 맞대어 바뀐 값만 넣는다.
덩어리 (2026-11-18 오후): 본문 파일 → 포맷/파이널_1차/본문/ · 해설 파일 → 해설/ (이름 앞 '해설/' 를 떼고) · 공통 색 (먹 단계 · 종이) → 공통/색.json (둘 다 바뀜).

쓰는 법: python3 만들기/figma_pan_import.py <엔진용_디자인시스템판.json>          → 검사 + 바뀐 값 목록 (미리 보기)
         python3 만들기/figma_pan_import.py <파일> --적용                      → 디자인틀에 저장 + 포맷/파이널_1차/변경기록.json
         python3 만들기/figma_pan_import.py <파일> --바꿈                     → 파일은 안 고치고 검사 + 바꿀 칸 [{파일, 경로, 전, 후}] JSON (웹 교재 시스템 [피그마 파일 넣기] — serve.py 가 적용 · 기록 · 되돌리기)
         (--그래도 = 이름 안 맞음 · 직접 값 · 확인 필요가 있어도 나머지를 적용 — 확인 필요 서체는 그래도 안 넣음. 쓰지 않는 것이 좋음)
그다음: python3 만들기/template_build.py → 다시 찍기.
반영 전 검사 (먼저 보여 줌): ① 이름 안 맞음 (스타일 · 색 · 컴포넌트 이름이 엔진 키가 아님 / 판에 있던 이름이 빠짐) ② 직접 값 (컴포넌트 안 글에 텍스트 스타일 없음 · 색 스타일 없는 면 · 선)
반영하는 값 (판 규칙 — 간격 규칙 · 넘침 사다리 · 쪽 배치는 읽지 않음):
  텍스트 스타일 크기 · 행간 · 자간 · 첫 줄 들여쓰기 → 스타일.json › 역할 (쪽_머리.첫쪽.<칸> 은 컴포넌트/쪽_머리.json 덮어씀)
    내어쓰기 (엔진 첫 줄 음수 — 선택지 등) 는 피그마가 0 이상만 받아 0 으로 나감 → 0 으로 돌아오면 엔진 값을 지킴 (바뀐 값으로 세지 않음, 설명란에 엔진 값)
  색 스타일 화면색 → 색.json › 토큰 › 화면 (CMYK · 별색 이름은 그대로 — 인쇄 값은 따로)
  컴포넌트 안쪽 여백 · 선 굵기 · 크기 → 지문_상자 (먹선 · 편지 · 안내문) · 도표_자리 높이 (판 디자인 요소 = 그래픽만 — 선지 · 주석 · 문항 머리 · 묶음 지시문은 엔진 규칙)
  텍스트 스타일 글꼴 · 굵기 → 스타일.json › 덮어쓰기 › 역할 (서체명 · 굵기) — 피그마 서체를 서체 세트 피그마 이름표에서 거꾸로 찾음 (2026-11-18)
    허용 목록 (공통/서체.json › 허용 IDML 서체 + 대체) 밖이거나 서체 목록에 없는 서체는 반영 안 함 — '확인 필요' 로 멈추고 서체 이름을 보여 줌
  수정 코멘트 (판 위 새빨강 글 + 가장 가까운 부품 · 스타일) 는 보고에 목록으로만 — 값으로 바꾸지 않음 (사람 · Claude 가 읽고 반영)
  옛 해설 스타일 ('해설/' 없는 해설 이름 — 덩어리 나누기 전 판) 이 본문 파일에 있으면 멈추지 않고 '옛 해설 스타일 — 무시함' 경고만
"""
import os, sys, re, json, argparse, datetime
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('만들기')); sys.path.insert(0, ne_paths.at('도구/figma_plugin'))
import pan_build
FMT = ne_paths.at('포맷/파이널_1차')
PX = 72 / 25.4


def J(p):
    return json.load(open(p, encoding='utf-8'))


def W(p, d):
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def mm(px):
    return round(px / PX, 2)


W5 = ('보통', '굵게', '가늘게', '기울임', '굵은기울임')


def 서체판():
    """(피그마 이름표, 서체 목록 이름들, 허용 서체) — 피그마 이름표 = 판이 쓴 세트 (pan_build 와 같은 세트 D) › '<서체역할> <굵기>' · '<서체명> (<서체역할>) <굵기>' → {family, style}"""
    SET = J(ne_paths.at('편집기/포맷/기본_SYNC/권_파이널_1차/세트.json'))
    FIG = next(x for x in SET['세트'] if x['id'] == 'D')['피그마']
    CAT = [n for n, c in J(ne_paths.at('포맷/기본_SYNC/서체세트/_서체목록.json'))['서체'].items() if not c.get('_없음')]
    T = J(os.path.join(FMT, '공통/서체.json'))
    ok = list((T.get('허용') or {}).get('IDML서체', {})) + [x['무엇으로'] for x in T.get('대체') or []]
    return FIG, CAT, ok


def 허용(fam, ok):                                                      # 피그마 서체 이름 ↔ IDML 서체 이름 (빈칸 · 18pt 차이, 영어 · 한글 이름)
    n = lambda x: re.sub(r'\s|18pt', '', {'NanumMyeongjo': '나눔명조', 'NanumGothic': '나눔고딕'}.get(x, x)).lower()
    return any(n(fam).startswith(n(k)) or n(k).startswith(n(fam)) for k in ok)


def 서체찾기(FIG, CAT, frole, fam, sty, cur):
    """피그마 서체 → (서체명 | None, 굵기) — 지금 서체명 → 기본 서체역할 → 서체 목록 다른 서체 차례로. 없으면 None"""
    base = frole.split(' (')[-1].rstrip(')') if '(' in frole else frole
    for nm in ([cur] if cur else []) + [None] + [x for x in CAT if x != cur]:
        for w in W5:
            f = FIG.get(f'{nm} ({base}) {w}' if nm else f'{base} {w}')
            if f and f['family'] == fam and f['style'] == sty: return nm, w
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('파일'); ap.add_argument('--적용', action='store_true'); ap.add_argument('--그래도', action='store_true'); ap.add_argument('--바꿈', action='store_true'); ap.add_argument('--고름', help='이 글 (정규식) 이 곳 · 칸에 든 바뀐 값만 넣음 — 옛 판 값이 섞인 파일에서 디자이너가 고친 것만 (2026-11-23). 정본은 옮기지 않음')
    a = ap.parse_args()
    X = J(a.파일)
    if X.get('꼴') != '수능파이널-디자인시스템판-내보내기/2':
        raise SystemExit(f"판 내보내기 파일이 아님 ({X.get('꼴')}) — 예전 시스템 시트는 만들기/figma_import.py")
    덩 = X['덩어리']; DIR = os.path.join(FMT, 덩)
    P0 = pan_build.build(with_images=False); P = P0[덩]
    known_s = {s['name']: s for s in P['styles'] + [c for c in P['chars'] if c['make']]}
    공통 = {c['name'] for c in P0['공통']['colors']}
    known_c = {c['name']: c for c in P['colors'] + P0['공통']['colors']}
    known_p = {p['name']: p for p in P['parts']}
    옛해설 = {x['name'].removeprefix('해설/') for x in P0['해설']['styles']} if 덩 == '본문' else set()   # 덩어리 나누기 전 판이 '해설/' 없이 만든 해설 스타일
    # ① 이름
    bad, 경고, 확인 = [], [], []
    for s in X['styles']:
        if s['name'] in 옛해설 and s['name'] not in known_s: 경고.append(f"텍스트 스타일 '{s['name']}' — 옛 해설 스타일 — 무시함"); continue
        if s['name'] not in known_s: bad.append(f"텍스트 스타일 '{s['name']}' — 엔진 키 아님")
    for c in X['colors']:
        if c['name'] not in known_c: bad.append(f"색 스타일 '{c['name']}' — 색.json 토큰 아님")
    got_p = {}
    for c in X['comps']:
        if c['name'] not in known_p: bad.append(f"컴포넌트 '{c['name']}' — 엔진 키 아님"); continue
        got_p.setdefault(c['name'], {})[c['variant']] = c
        p = known_p[c['name']]
        if c['variant'] and c['variant'].split('=', 1)[-1] not in p['variants']: bad.append(f"컴포넌트 '{c['name']}' 변형 '{c['variant']}' — 판에 없던 변형")
    for n in known_s:
        if n not in {s['name'] for s in X['styles']}: bad.append(f"텍스트 스타일 '{n}' 빠짐")
    for n in known_c:
        if n not in {c['name'] for c in X['colors']}: bad.append(f"색 스타일 '{n}' 빠짐")
    for n in known_p:
        if n not in got_p: bad.append(f"컴포넌트 '{n}' 빠짐")
    direct = X.get('직접값', [])
    # ② 값 견줌
    S = J(os.path.join(DIR, '스타일.json')); C = J(os.path.join(DIR, '색.json')); C0 = J(os.path.join(FMT, '공통/색.json'))
    CP = {n: J(os.path.join(DIR, f'컴포넌트/{n}.json')) for n in ('쪽_머리', '지문_상자', '도표_자리') if os.path.exists(os.path.join(DIR, f'컴포넌트/{n}.json'))}   # 해설은 아직 없음 (해설 부품 임시)
    head, box, chart = (CP.get(n) for n in ('쪽_머리', '지문_상자', '도표_자리'))
    ch = []                                                            # (곳, 칸, 전, 후, 쓰기 함수)
    FIG, CAT, ok = 서체판(); TT = pan_build.TPL(덩)
    for s in X['styles']:
        k = known_s.get(s['name'])
        if not k: continue
        fam, sty = s['font']['family'], s['font']['style']
        if (fam, sty) != (k['font']['family'], k['font']['style']):        # 글꼴 · 굵기 → 덮어쓰기 › 역할 › 서체명 · 굵기 (허용 목록 안만)
            전, 후, role = f"{k['font']['family']} {k['font']['style']}", f'{fam} {sty}', k['role']
            hit = 서체찾기(FIG, CAT, (TT['단락스타일'].get(role) or TT['문자스타일'].get(role) or {}).get('서체', ''), fam, sty, (S.get('덮어쓰기', {}).get(role) or {}).get('서체명'))
            if s['name'].startswith('쪽_머리.첫쪽.'): 확인.append(f"스타일 {s['name']}: 서체 '{후}' — 회 머리 글 서체는 '쪽 머리 글' 스타일에서 (회 머리 칸은 크기 · 행간 · 자간만)")
            elif not 허용(fam, ok): 확인.append(f"스타일 {s['name']}: 서체 '{후}' — 허용 목록 (IDML 서체 + 대체) 밖")
            elif not hit: 확인.append(f"스타일 {s['name']}: 서체 '{후}' — 서체 목록 · 세트에 없는 글꼴 · 굵기")
            else:
                def wr(v, role=role, nm=hit[0], w=hit[1]):
                    D = S.setdefault('덮어쓰기', {}).setdefault(role, {})
                    if nm: D['서체명'] = nm
                    else: D.pop('서체명', None)
                    D['굵기'] = w
                ch.append((f"스타일 {s['name']} (스타일.json › 덮어쓰기 › {role})", '서체', 전, f"{후} (= {hit[0] or '기본 서체'} · {hit[1]})", wr))
        ind = round(s.get('paragraphIndent') or 0, 2)                  # 첫 줄 들여쓰기 — 내어쓰기 (엔진 음수) 는 피그마에 0 으로 가므로 0 이 오면 엔진 값 그대로 (바뀐 값 아님)
        if not (k.get('hang') is not None and ind == 0) and abs(ind - (k.get('indent') or 0)) > 0.05 and not s['name'].startswith('쪽_머리.첫쪽.'):
            def wr(v, role=k['role']): S['역할'].setdefault(role, {})['첫줄들여쓰기'] = round(v / PX, 2)
            ch.append((f"스타일 {s['name']} (스타일.json › 역할 › {k['role']})", '첫 줄 들여쓰기 pt', k.get('indent') or 0, ind, wr))
        lead = s['lineHeight'].get('value') if s['lineHeight'].get('unit') == 'PIXELS' else None
        track = round(s['letterSpacing']['value'] * 10)
        r2 = lambda v: round(v, 2) if isinstance(v, (int, float)) else v   # 피그마 숫자 오차 (7.300000190734863) 무시 (2026-11-23)
        new = {'크기': r2(s['size']), '행간': r2(lead), '자간': track}
        old = {'크기': k['size'], '행간': k['lead'], '자간': k['track']}
        for f in ('크기', '행간', '자간'):
            if r2(new[f]) != r2(old[f]) and not (f == '행간' and new[f] is None and old[f] is None):
                if s['name'].startswith('쪽_머리.첫쪽.'):
                    칸 = s['name'].split('.')[-1]
                    def wr(v, 칸=칸, f=f):
                        H = head['엔진값']['첫쪽']
                        for t in H['글줄'] + H['꼬리표']:
                            if t['칸'] == 칸: t.setdefault('덮어씀', {})[f] = v
                    ch.append((f"스타일 {s['name']} (컴포넌트/쪽_머리 덮어씀)", f, old[f], new[f], wr))
                else:
                    role = k['role']
                    def wr(v, role=role, f=f): S['역할'].setdefault(role, {})[f] = v
                    ch.append((f"스타일 {s['name']} (스타일.json › 역할 › {role})", f, old[f], new[f], wr))
    for c in X['colors']:
        k = known_c.get(c['name'])
        if k and k.get('rgb') and c.get('rgb') and c['rgb'].lower() != k['rgb'].lower():
            gong = c['name'] in 공통
            def wr(v, t=k.get('token', c['name']), D=C0 if gong else C): D.setdefault('토큰', {}).setdefault(t, {})['화면'] = v
            ch.append((f"색 {c['name']} ({'공통' if gong else 덩}/색.json › 토큰 › 화면{' — 본문 · 해설 둘 다' if gong else ''})", '화면', k['rgb'], c['rgb'], wr))
    if box:
        부품값(box, chart, got_p, ch)
    if a.바꿈:                                                         # 웹 — 고친 값만 계산해 돌려줌 (쓰기는 serve.py apply_changes: 변경 기록 · 되돌리기 · template_build)
        import copy
        files = {os.path.join(DIR, '스타일.json'): S, os.path.join(DIR, '색.json'): C, os.path.join(FMT, '공통/색.json'): C0, **{os.path.join(DIR, f'컴포넌트/{n}.json'): d for n, d in CP.items()}}
        before = {f: copy.deepcopy(d) for f, d in files.items()}
        for w, f, o, n, fn in ch:
            if fn: fn(n)
        out = []
        for f, d in files.items():
            for path, o, n in 차이(before[f], d): out.append({'파일': ne_paths.rel(f).replace(os.sep, '/'), '경로': path, '전': o, '후': n})
        print(json.dumps({'보고': 보고글(X, bad, direct, ch, a, 경고, 확인), '바꿈': out, '막힘': bool(bad or direct or 확인)}, ensure_ascii=False))
        return
    보고(X, bad, direct, ch, a, 경고, 확인)
    if not a.적용:
        return
    if a.고름:                                                         # 골라 넣기 — 고른 칸만, 막힘은 보고만 (고른 칸은 사람이 본 것)
        rx = re.compile(a.고름); ch = [x for x in ch if x[4] and rx.search(f"{x[0]} {x[1]}")]
        print('고른 칸: ' + ' · '.join(f"{w} {f} {o}→{n}" for w, f, o, n, fn in ch))
    elif (bad or direct or 확인) and not a.그래도:
        raise SystemExit('반영 안 함 — ' + ('확인 필요 서체: ' + ' / '.join(확인) + ' — ' if 확인 else '') + '이름 안 맞음 · 직접 값 · 확인 필요를 먼저 풀고 다시 내보내기 (그래도 넣으려면 --그래도 — 확인 필요 서체는 안 넣음)')
    for w, f, o, n, fn in ch:
        if fn: fn(n)
    W(os.path.join(DIR, '스타일.json'), S); W(os.path.join(DIR, '색.json'), C); W(os.path.join(FMT, '공통/색.json'), C0)
    for n, d in CP.items(): W(os.path.join(DIR, f'컴포넌트/{n}.json'), d)
    lp = os.path.join(FMT, '변경기록.json'); log = J(lp) if os.path.exists(lp) else []
    log.append({'때': datetime.datetime.now().isoformat(timespec='seconds'), '곳': f'피그마 디자인 시스템 판 · {덩}', '파일': X.get('파일'),
                '바뀜': [{'곳': w, '칸': f, '전': o, '후': n} for w, f, o, n, fn in ch if fn]})
    W(lp, log)
    if not a.고름:
        import jeongbon; jeongbon.반영됨('피그마 판 (figma_pan_import --적용)', 덩)   # 이 반영부터 피그마가 정본 (2026-11-23) — 직접 고친 곳은 jeongbon 검사가 알림
    print(f"반영 {sum(1 for x in ch if x[4])} 칸 → 포맷/파이널_1차/{덩} (+ 공통) · 변경기록.json — 그다음 python3 만들기/template_build.py")


def 부품값(box, chart, got_p, ch):
    """본문 부품 — 지문 상자 안여백 · 선 굵기 · 도표 높이 (선지는 판에서 뺌 — 엔진 규칙, 2026-11-18 밤)"""
    E = box['엔진값']
    def pad_ch(name, var, tgt, where):
        c = got_p.get(name, {}).get(var)
        if not c: return
        new = dict(zip(('위', '오른', '아래', '왼'), map(mm, c['pad'])))
        for f in ('위', '오른', '아래', '왼'):
            if abs(new[f] - tgt[f]) > 0.05:
                def wr(v, tgt=tgt, f=f): tgt[f] = v
                ch.append((f"컴포넌트 {name} {var or ''} ({where})", f'안여백 {f}', tgt[f], new[f], wr))
    pad_ch('지문_상자', '종류=먹선', E['먹선']['안여백'], '지문_상자 › 먹선 › 안여백')
    pad_ch('지문_상자', '종류=편지', E['편지']['안여백'], '지문_상자 › 편지 › 안여백')
    pad_ch('지문_상자.안내문', None, E['안내문']['안여백'], '지문_상자 › 안내문 › 안여백')
    for var, tgt, f in (('종류=먹선', E['먹선'], None), ('종류=편지', E['편지'], '선굵기_pt')):
        c = got_p.get('지문_상자', {}).get(var)
        old = 0.4 if f is None else tgt[f]
        if c and not c['stroke']:                                     # 테를 안쪽 '테두리' 도형으로 옮겨 그린 판 (11/23 동료) — 그 선 굵기
            k = next((k for k in c.get('kids', []) if k.get('name') == '테두리' and k.get('stroke')), None)
            if k: c = {**c, 'stroke': k['stroke']}
        if c and abs(c['stroke'] - old) > 0.01:
            def wr(v, tgt=tgt, f=f):
                if f: tgt[f] = v
                else: tgt['선굵기_pt'] = {k: v for k in tgt['선굵기_pt']}
            ch.append((f"컴포넌트 지문_상자 {var}", '선 굵기 pt', old, round(c['stroke'], 2), wr))
    c = got_p.get('도표_자리', {}).get(None)
    if c and not (chart['엔진값'].get('가안') or {}).get('그림') and abs(mm(c['h']) - chart['엔진값']['높이']) > 0.05:   # 도표 그림이 있으면 높이 = 그림 크기 (빈 자리 높이와 견주지 않음, 2026-11-23)
        def wr(v): chart['엔진값']['높이'] = v
        ch.append(('컴포넌트 도표_자리 (도표_자리 › 높이)', '높이 mm', chart['엔진값']['높이'], mm(c['h']), wr))


def 차이(a, b, path=()):                                                # 두 JSON 의 다른 칸 (경로, 전, 후) — 사전은 들어가 보고 나머지는 통째로
    if isinstance(a, dict) and isinstance(b, dict):
        for k in list(dict.fromkeys([*a, *b])):
            yield from 차이(a.get(k), b.get(k), path + (k,))
    elif a != b:
        yield list(path), a, b


def 보고(X, bad, direct, ch, a, 경고=(), 확인=()):
    print(json.dumps(보고글(X, bad, direct, ch, a, 경고, 확인), ensure_ascii=False, indent=1))


def 보고글(X, bad, direct, ch, a, 경고=(), 확인=()):
    return {'파일': X.get('파일'), '덩어리': X.get('덩어리'), '만든때': X.get('만든때'), '이름 안 맞음': bad, '직접 값': direct, '확인 필요': list(확인), '경고': list(경고),
            '수정 코멘트': [f"{c.get('곳') or '곳 모름'} — {c['글']}" for c in X.get('수정코멘트', [])],   # 검수자가 판에 쓴 새빨강 글 (반영은 사람 · Claude 가 읽고 — 값 자동 반영 아님)
            '바뀐 값': [{'곳': w, '칸': f, '전': o, '후': n, '반영': '안 함 (알림만)' if fn is None else ('함' if a.적용 else '미리 보기')} for w, f, o, n, fn in ch]}


if __name__ == '__main__':
    main()
