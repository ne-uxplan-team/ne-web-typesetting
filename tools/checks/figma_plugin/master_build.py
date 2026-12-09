#!/usr/bin/env python3
"""살아 있는 마스터 (2026-11-18 밤 명진) — 엔진이 짠 1회 쪽 자료 → 피그마에서 스타일 · 부품으로 짤 '마스터' 데이터 (플러그인 [마스터 만들기]).

쓰는 법: python3 도구/figma_plugin/master_build.py --받기   → 8802 서버의 조판.html 에서 1회 쪽 자료 (R.pages) 를 _work/피그마판/마스터/1회_쪽.json 으로 (서버가 켜져 있어야)
         build.py 가 build() 를 불러 code.js 에 MASTER 로 넣음.
바꾸는 규칙 (엔진 → 피그마):
  쪽          = 225 × 300 프레임 · 회 표지 = 부품 회_표지 인스턴스 · 회 첫 쪽 = 부품 쪽_머리.첫쪽 인스턴스 · 그 밖 = 부품 쪽_머리 (쪽=짝수 · 홀수) 인스턴스 (쪽 번호 글 바꿈)
  글상자      = 세로 오토 레이아웃 (폭 고정 · 높이 자동) · 단락 = 텍스트 스타일 글 (단락 앞뒤 간격 = 사이 칸)
  글 조각 덮어씀 (서체 · 크기 · 굵기) = 같은 값의 텍스트 스타일로 (① → 원문자 · 18. → 문항 번호 · [31~34] → 묶음 번호 · 한글 뜻 → 주석 한글 …) · 굵게 · 기울임 · 밑줄 · 크기만 다른 것 = 그 자리만
  탭 · '여기까지 들여쓰기' (피그마에 없음) = 가로 줄: 18.⇥발문 · ①⇥선지 · (A)⇥단락 · 선지 2 · 5열 = 칸
  상자 (글 속 글상자) = 안쪽 여백 + 선 (색 스타일) 프레임 · 그림 묶음 (화살표 등) = 벡터 · 교사용 체크는 뺌 (학생용 마스터)
  한 글이 두 단으로 이어지는 쪽 (회 첫 쪽) = '흐름' — 플러그인이 피그마에서 글 높이를 재서 단 사이로 나눔 (낱말 끝 · 피그마는 글상자 사이로 못 흘림)
"""
import os, sys, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
sys.path.insert(0, HERE)
import pan_build as PB
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
DUMP = ne_paths.at('_work/피그마판/마스터/1회_쪽.json')
쪽들 = tuple(range(8, 22))                                              # 견본 = 1회 전체 (회 표지 + 시험지 13쪽, 책 8 ~ 21쪽 — 2026-11-19 명진: 전엔 8 ~ 11쪽만)
LABEL = {'문항': 8, '선지': 4.7, '단락': 7.5}                            # mm — 지시문 탭 8 · 선지 번호 칸 4.7 (엔진 PDF ① → 글 잰 값, 2026-11-19 — 스타일 들여쓰기 4.3 이면 ① 11.5 pt + 빈칸이 안 들어가 붙음) · (A)(B)(C) 단락 탭 7.5 (스타일.json)


def 받기():
    import asyncio
    from playwright.async_api import async_playwright
    async def go():
        async with async_playwright() as p:
            b = await p.chromium.launch(channel='chrome'); pg = await b.new_page(viewport={'width': 1400, 'height': 1000})
            await pg.goto('http://localhost:8802/편집기/typeset.html?part=q&book=파이널')
            await pg.wait_for_function('window.조판 && window.조판.R', timeout=120000)
            os.makedirs(os.path.dirname(DUMP), exist_ok=True)
            open(DUMP, 'w', encoding='utf-8').write(await pg.evaluate('JSON.stringify({pages: window.조판.R.pages})'))
            await b.close()
    asyncio.run(go())


def build():
    if not os.path.exists(DUMP):
        return None
    pages = {p['쪽']: p for p in json.load(open(DUMP, encoding='utf-8'))['pages']}
    T = PB.TPL('본문'); C = PB.L('색.json', '본문'); 바꿈 = C['바꿈'].get('문제지', {})
    S = {**T['문자스타일'], **T['단락스타일']}
    plate = {s['role']: s['name'] for s in PB.build(with_images=False)['본문']['styles'] if not s['name'].startswith('쪽_머리.첫쪽.')}
    by_val = {}                                                        # (서체, 크기, 굵기) → 판 텍스트 스타일 (글 조각 덮어씀 → 스타일)
    for role, name in plate.items():
        s = S.get(role)
        if s: by_val.setdefault((s['서체'], s['크기'], s.get('굵기', '보통')), name)
    색 = lambda c: None if not c else 바꿈.get(c.split(':', 1)[1], c.split(':', 1)[1]) if ':' in c else c
    정렬 = lambda a: {'CenterAlign': 'CENTER', 'RightAlign': 'RIGHT', 'LeftAlign': 'LEFT', 'LeftJustified': 'JUSTIFIED', '가운데': 'CENTER', '오른쪽': 'RIGHT', '양쪽': 'JUSTIFIED', '왼쪽': 'LEFT'}.get(a)

    def 조각(pa):                                                       # 글 조각 → [{글, 스타일?, 굵게?, 기울임?, 밑줄?, 크기?}]
        base = S.get(pa['스타일'], {}); out = []
        for g in pa['글조각']:
            t = g.get('글')
            if not isinstance(t, str) or not t: continue
            t = t.replace('\x07', '')
            ov = g.get('덮어씀') or {}; r = {'글': t}
            if '서체' in ov or '크기' in ov:
                k = (ov.get('서체', base.get('서체')), ov.get('크기', base.get('크기')), ov.get('굵기', base.get('굵기', '보통')))
                if k in by_val and by_val[k] != plate.get(pa['스타일']): r['스타일'] = by_val[k]
                elif '크기' in ov and ov['크기'] != base.get('크기'): r['크기'] = ov['크기']
            if ov.get('굵기') in ('굵게',) and '스타일' not in r: r['굵게'] = True
            if ov.get('굵기') == '기울임': r['기울임'] = True
            if ov.get('밑줄'): r['밑줄'] = True
            out.append(r)
        return out

    def 자르기(runs, sep):                                              # 글 조각 줄을 sep 글자에서 둘로
        a, b, hit = [], [], False
        for r in runs:
            if hit or sep not in r['글']: (b if hit else a).append(r); continue
            x, y = r['글'].split(sep, 1); hit = True
            if x: a.append({**r, '글': x})
            if y: b.append({**r, '글': y})
        return a, b

    def 단락(pa, w):
        st = pa['스타일']; ov = pa.get('덮어씀') or {}; base = S.get(st, {})
        앞 = ov.get('앞', base.get('앞', 0)) or 0; 뒤 = ov.get('뒤', base.get('뒤', 0)) or 0
        nodes = []
        for g in pa['글조각']:
            o = g.get('개체')
            if o:
                n = 개체(o, w)
                if n: nodes.append({**n, '앞': 앞, '뒤': 뒤})
        runs = 조각(pa)
        if not runs: return nodes
        name = plate.get(st, st); al = 정렬(ov.get('정렬')) or 정렬(base.get('정렬'))
        글 = ''.join(r['글'] for r in runs)
        m = re.match(r'^(\d+\.)\t', 글)
        if m:                                                          # 문항 머리 — 번호 ⇥ 발문
            a, b = 자르기(runs, '\t')
            return nodes + [{'k': '줄', '이름': '문항 머리', '앞': 앞, '뒤': 뒤, '칸': [{'w': LABEL['문항'], '스타일': name, '글': a}, {'스타일': name, '글': b, '정렬': al}]}]
        if re.match(r'^\(?[A-C]\)\t', 글):                                # (A)(B)(C) 단락
            a, b = 자르기(runs, '\t')
            return nodes + [{'k': '줄', '이름': '단락 ' + a[0]['글'].strip(), '앞': 앞, '뒤': 뒤, '칸': [{'w': LABEL['단락'], '스타일': name, '글': a}, {'스타일': name, '글': b, '정렬': al}]}]
        if re.match(r'^[①②③④⑤]', 글):                                    # 선지 — 한 줄에 하나 · 둘 · 다섯
            cells, rest = [], runs
            if '……' in 글:                                              # (A)(B) 짝 선지 (40번 — A ⇥ …… ⇥ B) = 한 칸 (탭은 글 안에 그대로, 2026-11-19)
                num, txt = 자르기(runs, ' ')
                return nodes + [{'k': '선지', '이름': '선지 1칸', '앞': 앞, '뒤': 뒤, '스타일': name, '번호폭': LABEL['선지'], '칸': [{'번호': [dict(r, 글=r['글'] + ' ') for r in num], '글': txt}], '열': 1}]
            while rest:
                c, rest = 자르기(rest, '\t') if any('\t' in r['글'] for r in rest) else (rest, [])
                num, txt = 자르기(c, ' ') if c and ' ' in ''.join(r['글'] for r in c)[:3] else (c[:1], c[1:])
                cells.append({'번호': [dict(r, 글=r['글'] + ' ') for r in num], '글': txt})
            n = len(cells)
            return nodes + [{'k': '선지', '이름': f'선지 {n}칸', '앞': 앞, '뒤': 뒤, '스타일': name, '번호폭': LABEL['선지'], '칸': cells, '열': n}]
        return nodes + [{'k': '글', '스타일': name, '글': runs, '정렬': al, '앞': 앞, '뒤': 뒤}]

    def 개체(o, w):
        t = o.get('종류')
        if t == 'TextFrame':
            iw = (o.get('w') or w)
            pad = o.get('안여백') or [0, 0, 0, 0]
            kids = [n for pa in o.get('문단', []) for n in 단락(pa, iw - pad[1] - pad[3])]
            deco = [개체(d, iw) for d in (o.get('꾸밈') or [])]
            return {'k': '틀', '이름': '상자', 'w': iw, '안여백': pad, '선': 색(o.get('선')), '굵기': o.get('선굵기') or 0, '채움': 색(o.get('채움')), '안': kids, '꾸밈': [d for d in deco if d],
                    **({'x': o['x'], 'y': o['y']} if o.get('x') is not None else {})}
        if t == 'Group':
            items = o.get('항목') or []
            if any((i.get('채움') or i.get('선')) == '교사용-별색' for i in items): return None   # 교사용 정답 체크 — 학생용 마스터엔 안 넣음
            return {'k': '그림', '이름': '그림 묶음', 'w': o.get('w') or w, 'h': o.get('h') or 0, '안': [n for n in (개체(i, o.get('w') or w) for i in items) if n]}
        if t in ('Polygon', 'GraphicLine'):
            return {'k': '벡터', '경로': o['경로'], '채움': 색(o.get('채움')), '선': 색(o.get('선')), '굵기': o.get('선굵기') or 0, 'x': o.get('x') or 0, 'y': o.get('y') or 0}
        if t == 'Rectangle':
            g = o.get('그라디언트')
            x = w - o['오른쪽'] - (o.get('w') or 0) if o.get('오른쪽') is not None else (o.get('x') or 0)   # 오른쪽에서 잰 자리 (편지 창 단추)
            return {'k': '사각', 'x': x, 'y': o.get('y') or 0, 'w': o.get('w') or w, 'h': o.get('h') or 0, '선': 색(o.get('선')), '굵기': o.get('선굵기') or 0,
                    '채움': '지문_상자.편지.띠' if g else 색(o.get('채움')), '모서리': o.get('모서리') or 0, '그림자리': bool(o.get('그림'))}
        return None

    G = PB.L('지면.json')['문제지']

    def 쪽(p):
        no = p['쪽']; 회안 = no - 8; out = []
        frs = p['글상자']
        if p['마스터'] == '빈':
            return {'쪽': no, '이름': f'{no}쪽 · 회 표지', '종류': '표지', '노드': [{'k': '부품', '이름': '회_표지', 'x': 0, 'y': 0}]}
        첫 = any(f.get('종류') == 'Rectangle' and f.get('y', 99) < 40 for f in frs)
        if 첫:                                                          # 회 첫 쪽 — 회 머리 부품 + 아래 쪽 번호 (책 쪽, 쪽 틀 부품과 같은 자리 · 스타일)
            n = G['쪽번호_자리']
            첫틀 = {'k': '부품', '이름': '쪽_틀.첫쪽', 'x': 0, 'y': 0, '글바꿈': {'쪽 번호': f'- {no} -'},    # 쪽 틀 · 첫쪽 = 첫 쪽 머리 + 단 구분선 + 아래 쪽 번호 (짝 · 홀 쪽 틀처럼 한 부품, 2026-11-19)
                    '틀': {'머리': {'x': 20, 'y': 14}, '쪽번호': {'x': n['가운데']['x']['왼쪽쪽' if no % 2 == 0 else '오른쪽쪽'], 'y': n['가운데']['y'][0], 'w': n['가운데']['폭'], '글': f'- {no} -'}, '선': None}}
            out.append(첫틀)
        else: out.append({'k': '부품', '이름': '쪽_머리', '변형': '쪽=짝수' if no % 2 == 0 else '쪽=홀수', 'x': 0, 'y': 0, '글바꿈': {'회 안 쪽 번호': str(회안), '쪽 번호': f'- {no} -'}})   # 위 = 회 안 쪽 · 아래 = 책 쪽
        story = {}
        for f in frs:
            t = f.get('종류')
            if t == 'GraphicLine':
                xs = list(map(float, re.findall(r'[-\d.]+', f['경로'])))
                if xs[1] == xs[3] and xs[1] < 45: continue                # 머리선 = 부품 안
                if xs[0] == xs[2]:                                          # 단 구분선 = 쪽 틀 부품 안 (첫 쪽 = 쪽_틀.첫쪽 부품에 자리 · 굵기를 넘김)
                    if 첫 and 첫틀['틀']['선'] is None: 첫틀['틀']['선'] = {'x': xs[0], 'y1': min(xs[1], xs[3]), 'y2': max(xs[1], xs[3]), '굵기': f.get('선굵기') or 0, '색': 색(f.get('선'))}
                    continue
                out.append({'k': '벡터', '이름': '단 구분선' if xs[0] == xs[2] else '선', '경로': f['경로'], '선': 색(f.get('선')), '굵기': f.get('선굵기') or 0, 'x': 0, 'y': 0, '쪽좌표': True})
            elif t == 'Rectangle' and f.get('y', 99) < 40: continue          # 회 머리 꼬리표 = 부품 안
            elif t == 'TextFrame':
                st = [pa['스타일'] for pa in f.get('문단', [])]
                if st and all(s in ('쪽 머리 글', '회 안 쪽 번호', '쪽 번호') for s in st): continue   # 머리 · 쪽 번호 = 부품 안
                if f.get('story'):
                    story.setdefault(f['story'], []).append(f); continue
                out.append({'k': '틀', '이름': '단', 'x': f['x'], 'y': f['y'], 'w': f['w'], 'h': f.get('h'), '안여백': [0, 0, 0, 0], '안': [n for pa in f.get('문단', []) for n in 단락(pa, f['w'])]})
        for fs in story.values():                                      # 두 단으로 이어지는 글 — 플러그인이 피그마에서 실제 글 높이를 재서 단 사이로 나눔 (단락 가운데는 낱말 끝에서)
            head = next(f for f in fs if f.get('문단'))
            out.append({'k': '흐름', '이름': '흐름', '단': [{'x': f['x'], 'y': f['y'], 'w': f['w'], 'h': f['h']} for f in sorted(fs, key=lambda f: f['x'])],
                        '안': [n for pa in head['문단'] for n in 단락(pa, head['w'])]})
        return {'쪽': no, '이름': f'{no}쪽 · 시험지 {회안}쪽', '종류': '첫쪽' if 첫 else ('짝수' if no % 2 == 0 else '홀수'), '노드': out}

    단 = G['단']
    마스터 = [{'이름': f'{n} 쪽 (마스터)', '종류': n, '노드': [{'k': '부품', '이름': '쪽_머리', '변형': f'쪽={n}', 'x': 0, 'y': 0},
              *[{'k': '틀', '이름': nm, 'x': (G['여백']['바깥'] if n == '짝수' else G['여백']['안쪽']) + i * (단['폭'] + 단['간격']), 'y': 32.5, 'w': 단['폭'], '안여백': [0, 0, 0, 0], '안': [], '빈단': True}
                for i, nm in enumerate(('왼단', '오른단'))]]} for n in ('짝수', '홀수')]
    문사 = (PB.L('컴포넌트/간격.json', '본문').get('엔진값', {}) or {}).get('문항사이', {})   # 문항 사이 최소 · 최대 — 플러그인이 피그마 글 높이로 다시 나눔 (2026-11-19)
    return {'판형': {'w': 225, 'h': 300}, '라벨': LABEL, '문항사이': {'최소': 문사.get('최소'), '최대': 문사.get('최대')}, '쪽': [쪽(pages[n]) for n in 쪽들 if n in pages], '마스터': 마스터,
            '바탕': '엔진 1회 조판 (원고 FINAL-01 · 디자인틀 파이널_1차) — 자리 · 글 = 엔진, 서체 · 크기 · 색 = 판 스타일'}


if __name__ == '__main__':
    if '--받기' in sys.argv: 받기()
    d = build()
    print('없음 — --받기 먼저' if not d else json.dumps({'쪽': [(p['이름'], p['종류'], len(p['노드'])) for p in d['쪽']], '마스터': [m['이름'] for m in d['마스터']]}, ensure_ascii=False))
