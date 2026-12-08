#!/usr/bin/env python3
"""피그마 플러그인 만들기 — 포맷/기본_SYNC (스타일 · 색 · 서체 · 컴포넌트) → 도구/figma_plugin/code.js

쓰는 법: python3 도구/figma_plugin/build.py
code.js = (기본 세팅에서 뽑은 DATA) + src.js (플러그인 동작). 기본 세팅을 바꾸면 이것만 다시 돌리고 피그마에서 플러그인을 다시 실행.
- 저작물(SYNC 지문)은 넣지 않는다 — 견본 글은 이 파일의 SAMPLE (우리가 쓴 글).
"""
import os, sys, json, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('만들기')); sys.path.insert(0, HERE); import format_dir as _FD
BUILD = f'편집기/포맷/기본_SYNC/권_{_FD.name()}'                 # 권 포맷마다 만든 파일 (2026-11-17)
F = ne_paths.at('포맷/기본_SYNC')
sys.path.insert(0, ne_paths.at('만들기'))
import format_dir as FD
L = lambda n: FD.load(n)                        # 고른 포맷 파이널 (물려받고 덮어쓴 값)

# 텍스트 스타일 묶음 (10) — 역할 → 묶음. 간격만 있는 역할(상자 앞뒤)은 엔진 규칙이라 뺀다
GROUPS = [
    ('1 번호', ['문항 번호', '묶음 번호', '해설 문항 번호', '쪽 번호', '회 안 쪽 번호', '회 번호 (컴포넌트 글)']),
    ('2 발문', ['지시문', '지시문 영어', '묶음 지시문', '배점', '배점 안내']),
    ('3 영어 지문', ['영어 본문', '영어 본문 뒤 간격', '영어 들여쓰기', '영어 들여쓰기 뒤0', '영어 제목', '요약문 (A)(B)', '안내문 본문']),
    ('4 선택지', ['선택지 한글', '선택지 영어', '원문자']),
    ('5 주석 · 도표', ['주석 영어', '주석 한글', '도표 제목', '도표 글']),
    ('6 머리 · 쪽', ['쪽 머리 글', '회 표지 글', '회 머리 글', '하시라 글', '해설 회 머리 번호', '해설 회 머리 글',
                  '도비라 교시', '도비라 부제', '도비라 과목', '도비라 회', '도비라 표 라벨', '도비라 표 줄표', '도비라 안내', '도비라 안내 기호', '도비라 확인문구']),
    ('7 해설 머리', ['해설 정답표', '빠른 정답', '해설 문항 머리', '해설 문항 머리 (묶음 앞)', '해설 유형 꼬리표', '해설 칸 제목', '해설 칸 제목 (구문)', '해설 칸 제목 (어휘)']),
    ('8 해설 본문', ['해설 본문', '해설 본문 가운데', '해석', '키워드 풀이 전략', '한 문장 주제', '한 문장 주제 강조']),
    ('9 구문 · 어휘 · 오답', ['구문', '구문 영어', '구문 영어 굵게', '구문 영어 기울임', '구문 행 번호', '어휘', '어휘 영어',
                         '오답 분석 영어', '오답 분석 해석', '오답 분석 설명', '오답 분석 표시']),
    ('10 글자 꾸밈', ['밑줄', '영어 기울임', '영어 굵게']),
]
SKIP = {'상자 앞뒤 (먹선 상자)', '상자 앞뒤 (이메일 틀)', '해설 칸 제목 (구문)', '해설 칸 제목 (어휘)'}   # 간격만 다른 것 · 간격만 있는 것

SAMPLE = {   # 견본 한 줄 — 우리가 쓴 글 (SYNC 지문 아님)
    '숫자': '18 19 20 · 0123456789', '영어 본문': 'The quick brown fox jumps over the lazy dog near the riverbank.',
    '영어 고딕': 'Survey Results 2026 · Rate (%) · Group A', '한글 명조': '① 우연한 변화가 마을을 되살렸다',
    '한글 고딕': '다음 글의 목적으로 가장 적절한 것은?', '제목 고딕': '제 1 회 영어 영역', '원문자': '① ② ③ ④ ⑤',
}
ROLE_SAMPLE = {'해석': '여러분과 몇 가지 즐거운 소식을 나누게 되어 기쁩니다.', '구문': '[3행] 주어 + 동사 + 목적어 구조',
               '어휘': 'charity 자선 단체   region 지역', '해설 칸 제목': '문제 해설', '해설 유형 꼬리표': '글의 목적',
               '배점': '[3점]', '배점 안내': '* 3점 문항에만 점수가 표시되어 있습니다.', '묶음 지시문': '[31~34] 다음 빈칸에 들어갈 말로 가장 적절한 것을 고르시오.',
               '주석 영어': '*ingest: (음식 · 약 등을) 섭취하다', '쪽 머리 글': '영어 영역', '회 표지 글': '제 1 회', '하시라 글': '수능 파이널 독해 모의고사',
               '해설 정답표': '18 ④  19 ②  20 ③', '빠른 정답': '18 ④ 19 ② 20 ③ 21 ②', '밑줄': 'underlined words', '요약문 (A)(B)': '(A)          (B)'}
STYLE_NAMES = {'Regular', 'Medium', 'Bold', 'Light', 'DemiLight', 'SemiBold', 'Italic', 'Bold Italic', 'Thin', 'Black'}


def face(s):
    """'Noto Sans KR Medium (…)' → {family, style}"""
    s = re.sub(r'\s*\(.*$', '', s).strip()
    for st in sorted(STYLE_NAMES, key=len, reverse=True):
        if s.endswith(' ' + st):
            return {'family': s[:-len(st) - 1], 'style': st}
    return {'family': s, 'style': 'Regular'}


def main():
    S, C, FT, K, J = L('스타일.json'), L('색.json'), L('서체.json'), L('컴포넌트/_목록.json'), L('지면.json')
    LST = json.load(open(ne_paths.at(BUILD + '/세트.json'), encoding='utf-8'))   # 서체 세트 (만들기/template_build.py 가 만듦)
    sets = {}
    for x in LST['세트']:
        SF = json.load(open(os.path.join(F, '서체세트', x['파일']), encoding='utf-8'))
        sets[x['id']] = {'이름': x['이름'], '공유': x['공유'], '서체': {k: v for k, v in x['피그마'].items() if v},
                         '덮어쓰기': {r: {'fontRole': o.get('서체역할'), 'weight': o.get('굵기')} for r, o in SF.get('글역할_덮어쓰기', {}).items()}}
    cur = LST['고른세트']
    def font_of(fr, w):
        F = sets[cur]['서체']
        return F.get(f'{fr} {w}') or F.get(f'{fr} 보통')
    role_group = {r: g for g, rs in GROUPS for r in rs}
    styles = []
    for role, v in S['역할'].items():
        if role in SKIP:
            continue
        g = role_group.get(role) or ('11 해설 1차' if role.startswith(('answer_', '어휘_')) else None)   # 해설 1차 마스터 스타일 (디자이너 이름 그대로, 2026-11-20)
        if not g:
            raise SystemExit(f'묶음 없는 역할: {role} — build.py GROUPS 에 넣기')
        fr, w = v.get('서체역할'), v.get('굵기') or '보통'
        if not fr:                                                   # 색만 있는 문자 스타일 — 둘레 글(해설 한글 고딕) 서체로
            fr, w = ('영문 본문', '보통') if role == '밑줄' else ('한글 고딕', '가늘게')
        o = sets[cur]['덮어쓰기'].get(role)
        if o:
            fr, w = o['fontRole'] or fr, o['weight'] or w
        fam = font_of(fr, w)
        size = v.get('크기')
        temp = not isinstance(size, (int, float))
        styles.append({'name': f"{g.split(' ', 1)[1]}/{role}", 'group': g, 'role': role, 'fontRole': fr, 'weight': w,
                       'baseRole': v.get('서체역할') or fr, 'baseWeight': v.get('굵기') or w,
                       'font': fam, 'size': size if not temp else 14, 'sizeTemp': temp,
                       'lead': v.get('행간') if isinstance(v.get('행간'), (int, float)) else None,
                       'track': v.get('자간') or 0, 'scale': v.get('장평'), 'underline': bool(v.get('밑줄')),
                       'color': v.get('색역할') or '먹',
                       'sample': ROLE_SAMPLE.get(role) or SAMPLE.get(fr) or role,
                       'source': v.get('_출처', v.get('_', ''))})
    # D (2026-11-16): ① 텍스트 스타일 이름 = 컴포넌트 요청 시트 이름 그대로 (포맷/파이널/컴포넌트_요청시트.json) — 값은 그 줄의 '지금 역할' 값에서
    REQ = json.load(open(ne_paths.at('포맷/파이널/컴포넌트_요청시트.json'), encoding='utf-8'))
    byrole = {s['role']: s for s in styles}
    req_styles = []
    for r in REQ['서체']:
        base = byrole.get(r['지금 역할']) or byrole['하시라 글']
        req_styles.append({**base, 'name': r['이름'], 'group': r['묶음'], 'use': r['쓰는 곳'],
                           'sizeTemp': base['sizeTemp'] or not r['지금 역할'], 'role': r['지금 역할'] or base['role'],
                           'sample': ROLE_SAMPLE.get(r['지금 역할']) or r['쓰는 곳']})
    styles = req_styles
    # 색 — 색.json 토큰 그대로 (판별: 먹 · 먹 농도 · 교사용 별색 · 해설 별색 · 농도). 피그마는 별색을 근사색으로만 (설명란에 별색 이름 · 대체 CMYK)
    def hx(h):
        h = h.lstrip('#'); return [round(int(h[i:i + 2], 16) / 255 * 100) for i in (0, 2, 4)]
    colors = []
    allowed = {t for p in C['판'].values() for t in p['허용토큰']}      # 권 파이널 판들에서 쓸 수 있는 토큰만 (시리즈 SYNC 4도 색은 빼고)
    for t, d in C['토큰'].items():
        if t not in allowed:
            continue
        kind = {'먹': '먹', '별색': '별색', '종이': '종이'}[d['종류']]
        if kind == '별색':
            desc = f"별색 '{d['별색이름']}' {d.get('농도', 100)}% · 대체 CMYK {' '.join(map(str, d.get('대체CMYK') or []))} · 피그마는 근사색 — 인쇄는 별색 판{' · 임시 칩 — 확정 전' if '임시' in str(d.get('_상태', '')) else ''}"
        else:
            desc = f"CMYK {' '.join(map(str, d['CMYK']))} · {d.get('쓰는곳', '')}"
        colors.append({'name': t, 'kind': kind, 'rgb': d['화면'], 'desc': desc})
    cmap = dict(C['바꿈']['문제지'])
    hs = dict(C['바꿈']['해설'])
    data = {'built': '2026-11-16', 'fontRow': sets[cur]['이름'], 'sets': sets, 'curSet': cur, 'styles': styles, 'colors': colors, 'styleColor': cmap, 'hsColor': hs,
            'components': K['목록'], '요청': {'요소': REQ['디자인 요소'], '함께': REQ['함께 받을 것'], '늘어나는': REQ['_늘어나는 부품']},
            '지면': {'폭': 225, '높이': 300, '위': J['문제지']['여백']['위'], '바깥': J['문제지']['여백']['바깥'], '안쪽': J['문제지']['여백']['안쪽'],
                   '단폭': J['문제지']['단']['폭'], '단간격': J['문제지']['단']['간격'], '해설위': J['해설']['여백']['위']}, 'groups': ['본문', '해설', '차례']}
    src = open(os.path.join(HERE, 'src.js'), encoding='utf-8').read()
    import pan_build                                                  # 디자인 시스템 판 (2026-11-18) — 엔진 디자인틀 · IDML 값 · 동료 지면 그림
    pan = pan_build.build()
    import master_build                                               # 살아 있는 마스터 (2026-11-18 밤) — 엔진 1회 조판 → 스타일 · 부품으로 짤 자료
    master = master_build.build()
    out = ('// 만든 파일 — 손으로 고치지 않는다. python3 도구/figma_plugin/build.py 가 src.js + pan.js + 포맷 으로 만듦\n'
           'const DATA = ' + json.dumps(data, ensure_ascii=False) + ';\n'
           'const PAN = ' + json.dumps(pan, ensure_ascii=False) + ';\n'
           'const MASTER = ' + json.dumps(master, ensure_ascii=False) + ';\n'
           + open(os.path.join(HERE, 'pan.js'), encoding='utf-8').read() + '\n' + open(os.path.join(HERE, 'master.js'), encoding='utf-8').read() + '\n' + src)
    open(os.path.join(HERE, 'code.js'), 'w', encoding='utf-8').write(out)
    print('code.js', len(out), '자 · 텍스트 스타일', len(styles), '· 색', len(colors))


if __name__ == '__main__':
    main()
