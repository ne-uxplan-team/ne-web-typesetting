#!/usr/bin/env python3
"""디자인 시스템 판 데이터 — 피그마 판 1차 (자료/참고_피그마판/) 꼴 그대로, 이름 · 값은 엔진 디자인틀 (포맷/파이널_1차) · 영역은 IDML (2026-11-18).

build.py 가 부름 → code.js 의 const PAN. 따로 돌리면 짝표만: python3 도구/figma_plugin/pan_build.py --짝표
판 규칙: 이름 = 엔진 키 (스타일 · 컴포넌트) · 컴포넌트 안 글 = 텍스트 스타일만 · 색 = 색 스타일만 · 간격 규칙 · 넘침 사다리 · 쪽 배치는 넣지 않음.
- 오른쪽 지면 = master_v1_print.pdf 8쪽 그림 (회사 안 — 플러그인 안에만, 인터넷 안 씀) + 번호 영역. 영역 = 가칭 판의 대략 영역에 들어오는 IDML 개체 테 (도구/idml_yeongyeok.py) — 없으면 인쇄 PDF 글 자리.
- 견본 글 = 우리가 쓴 글 (지면 그림 밖에는 원고 · 기출 글을 넣지 않음).
"""
import os, glob, sys, json, base64, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('만들기')); sys.path.insert(0, ne_paths.at('도구'))
import format_dir as FD
import fitz

REF = ne_paths.at('자료/참고_피그마판/피그마판_1차.json')
MASTER_PDF = ne_paths.at('자료/디자인틀_1차/master_v1/master_v1_print.pdf')
IDML_DIR = ne_paths.at('_work/idml_master_v1')
MENU_DIR = ne_paths.at('_work/피그마판/메뉴')   # 고치는 법 메뉴 그림 = 명진 님 피그마 화면 캡처를 자른 것 (git 밖)


def menu_images():
    """고치는 법 그림 — 채우기 칸 · 글씨체 칸 + 텍스트 스타일 목록 · 텍스트 스타일 편집 창 (없으면 빈 것 — 글만)"""
    import base64
    from PIL import Image
    out = {}
    for f in sorted(glob.glob(os.path.join(MENU_DIR, '*.png'))):
        w, h = Image.open(f).size
        out[os.path.basename(f)[:-4]] = {'b64': base64.b64encode(open(f, 'rb').read()).decode(), 'w': w, 'h': h}
    return out
MM = 72 / 25.4                                                         # mm → pt (= 피그마 px, 1 pt = 1 px)

# 서체 줄: (가칭, 엔진 키, 스타일 역할, 덮어씀) — 엔진 키 = 스타일 역할 이름, 또는 컴포넌트 칸 (쪽_머리.첫쪽.<칸>)
FONT_ROWS = [
    ('회 머리 · 시험명', '쪽_머리.첫쪽.부제', '쪽 머리 글', 'sub'), ('회 머리 · 영어 영역', '쪽_머리.첫쪽.과목', '쪽 머리 글', 'subj'),
    ('회 머리 · 제 n 회', '쪽_머리.첫쪽.회', '쪽 머리 글', 'hoe'), ('쪽 머리 · 영어 영역', '쪽 머리 글', '쪽 머리 글', None),
    ('큰 쪽 번호', '회 안 쪽 번호', '회 안 쪽 번호', None), ('교시 · 아래 쪽 번호', '쪽 번호', '쪽 번호', None),
    ('문항 번호', '문항 번호', '문항 번호', None), ('발문', '지시문', '지시문', None), (None, '지시문 영어', '지시문 영어', None),
    ('묶음 지시문', '묶음 지시문', '묶음 지시문', None), (None, '묶음 번호', '묶음 번호', None),
    ('영어 지문', '영어 들여쓰기 뒤0', '영어 들여쓰기 뒤0', None), ('영어 선지', '선택지 영어', '선택지 영어', None),
    ('한글 선지', '선택지 한글', '선택지 한글', None), ('원문자', '원문자', '원문자', None),
    ('주석', '주석 영어', '주석 영어', None), (None, '주석 한글', '주석 한글', None),
    ('안내문 제목', '영어 제목', '영어 제목', None), ('안내문 항목 머리', '안내문 본문', '안내문 본문', None),
    (None, '요약문 (A)(B)', '요약문 (A)(B)', None), ('도표 제목', '도표 제목', '도표 제목', None),
    # 도비라 (회 표지, master_v1_section 11/18) — 새 굵기: 나눔고딕 ExtraBold · Gothic A1 Bold · Noto Sans KR Regular / Bold
    (None, '도비라 교시', '도비라 교시', None), (None, '도비라 부제', '도비라 부제', None), (None, '도비라 과목', '도비라 과목', None),
    (None, '도비라 회', '도비라 회', None), (None, '도비라 표 라벨', '도비라 표 라벨', None), (None, '도비라 표 줄표', '도비라 표 줄표', None),
    (None, '도비라 안내', '도비라 안내', None), (None, '도비라 안내 기호', '도비라 안내 기호', None), (None, '도비라 확인문구', '도비라 확인문구', None),
]
CHAR_ROWS = [   # 문자 스타일 (부품 아님): (가칭, 엔진 키, 스타일 역할, 텍스트 스타일 만듦?, 견본, 엔진 자리)
    ('밑줄', '밑줄', '영어 들여쓰기 뒤0', False, 'underlined words', '컴포넌트/밑줄 (한글 3 pt · 영어 3.5 pt 아래 · 0.4 pt)'),
    ('빈칸', '빈칸_밑줄', '영어 들여쓰기 뒤0', False, 'focused on ______ visibility', '컴포넌트/빈칸_밑줄 (0.4 pt · 기준선 아래 0.89 · (A)(B) 1.15 · 폭 = 정답 길이)'),
    ('지문 속 ①~⑤', '원문자', '원문자', False, 'is ① ahead of ② the rest', '스타일 원문자 (나눔명조 11.5 — 지문 속도 같음, 합성 빈 글자)'),
    ('(a)~(e)', '영어 본문', '영어 들여쓰기 뒤0', False, '(a) she said that (b) he', '스타일 영어 본문 그대로 (엔진 따로 없음) · 밑줄 칠 때 밑줄'),
    ('단락 (A)(B)(C)', '순서', '영어 들여쓰기 뒤0', False, '(A)\tAt the same level of', '간격 갈래 순서 — 영어 본문 + 탭 7.5 mm + 여기까지 들여쓰기 · 단락 뒤 2 mm'),
    ('기울임', '영어 기울임', '영어 기울임', False, 'The Daily Courier', '스타일 영어 기울임 (STIX Two Text Italic — IDML body_지문_italic)'),
]
# 디자인 요소 13: (번호, 가칭, 엔진 키, 변형 칸, [변형], 엔진 파일, 늘어남)
PARTS = [
    (1, '회 머리', '쪽_머리.첫쪽', None, [], '컴포넌트/쪽_머리.json › 엔진값 › 첫쪽 · 첫쪽글', False),
    (2, '쪽 틀', '쪽_머리', '쪽', ['짝수', '홀수'], '컴포넌트/쪽_머리.json · 지면.json › 쪽머리_자리 · 가운데_세로선 · 쪽번호_자리', False),
    (3, '문항 머리', '문항_번호', '배점', ['없음', '3점'], '컴포넌트/문항_번호.json · 스타일 문항 번호 · 지시문', True),
    (4, '묶음 지시문', '묶음_지시', None, [], '스타일 묶음 번호 · 묶음 지시문 (컴포넌트 파일은 기본_SYNC/묶음_지시.json)', True),
    (5, '지문 상자', '지문_상자', '종류', ['먹선', '편지', '장문', '장문 표기', '요약문 지문'], '컴포넌트/지문_상자.json › 엔진값 › 먹선 · 편지 · 장문', True),
    (6, '요약문 상자', '지문_상자.요약문', None, [], '컴포넌트/지문_상자.json › 엔진값 › 화살표 · 먹선', True),
    (7, '안내문 상자', '지문_상자.안내문', None, [], '컴포넌트/지문_상자.json › 엔진값 › 안내문 (표 = 원고 대기)', True),
    (8, '도표 자리', '도표_자리', None, [], '컴포넌트/도표_자리.json', False),
    (9, '선지', '선지_칸', '열', ['1', '2', '5', '요약 짝'], '컴포넌트/선지_칸.json', True),
    (10, '주석', '주석', '개수', ['1', '여럿'], '컴포넌트/주석.json', True),
    (11, '교사용 정답 체크', '교사용_체크', None, [], '컴포넌트/교사용_체크.json (수능 SYNC IDML 부품)', False),
    (12, '회 표지(도비라)', '회_표지', None, [], '컴포넌트/회_표지.json › 엔진값 › 요소 (도비라 master_v1_section 11/18 · 왼쪽 쪽 x − 5 mm)', False),
    (13, '해설 부품', '해설', None, [], '새로 필요 — 해설 디자인틀 대기', False),
]
ITEM_SAMPLE = {'영어 본문': 'Every spring, our reading club plants flowers.', '하시라': '수능 파이널 독해 모의고사', '해설 본문': '글쓴이는 행사 일정을 알리고 있다.',
               '해설 영어': 'The quick brown fox', '해설 칸 제목': '문제 해설', '해설 문항 머리': '18 ④', '해설 문항 번호': '18'}
SAMPLE = {   # 우리가 쓴 견본 글
    '쪽_머리.첫쪽.부제': '2027학년도 수능 SYNC 파이널 모의고사', '쪽_머리.첫쪽.과목': '영어 영역', '쪽_머리.첫쪽.회': '제 1 회', '쪽 머리 글': '영어 영역',
    '회 안 쪽 번호': '2', '쪽 번호': '제 3 교시 · - 9 -', '문항 번호': '18.', '지시문': '다음 글의 목적으로 가장 적절한 것은?', '지시문 영어': 'Winter Star Night',
    '묶음 지시문': '다음 빈칸에 들어갈 말로 가장 적절한 것을 고르시오.', '묶음 번호': '[31~34]', '영어 들여쓰기 뒤0': 'Every year, many students join the reading club in spring.',
    '선택지 영어': '① nervous → relieved', '선택지 한글': '① 행사 일정을 문의하려고', '원문자': '① ② ③ ④ ⑤', '주석 영어': '* repel: 쫓아버리다', '주석 한글': '쫓아버리다',
    '도비라 교시': '제 3 교시', '도비라 부제': '2027학년도 수능 SYNC 파이널 모의고사', '도비라 과목': '영어 영역', '도비라 회': '제 1 회', '도비라 표 라벨': '성명 · 수험 번호',
    '도비라 표 줄표': '―', '도비라 안내': '문제지의 해당란에 성명과 수험 번호를 정확히 쓰시오.', '도비라 안내 기호': '◯', '도비라 확인문구': '햇볕이 유달리 맑은 하늘의 푸른 길을 밟고',
    '영어 제목': 'Spring Reading Festival', '안내문 본문': 'When: October 1 to October 31, 2026', '요약문 (A)(B)': '(A)        (B)', '도표 제목': 'Weekly Reading Time by Grade (2026)',
}


def L(n, 덩=None):
    with FD.use('파이널_1차'):
        return FD.load(n, 덩어리=덩)


def TPL(덩):                                                             # 덩어리마다 템플릿 (조판이 읽는 것과 같은 것)
    return json.load(open(ne_paths.at(f'편집기/포맷/기본_SYNC/권_파이널_1차/세트_D/template_{덩}.json'), encoding='utf-8'))


def figma_font(T, P, role, ov=None):
    s = dict(T['단락스타일'].get(role) or T['문자스타일'].get(role)); s.update(ov or {})
    key = f"{s['서체']} {s['굵기']}"
    f = P.get(key) or P.get(f"{s['서체']} 보통")
    return s, f


def regions(ref):
    """가칭 판 대략 영역 → IDML 개체 테. 규칙: 개체 넓이의 60 % 넘게 영역 (3 mm 넉넉히) 안에 든 인쇄 개체를 모아 합 (영역보다 아주 큰 개체는 뺌).
    부품마다 덧규칙: 쪽 틀 = 머리 띠 (머리선 위 개체) · 문항 머리 = 번호 틀 + 옆 발문 틀 · 묶음 · 선지 = '[' · '①' 로 시작하는 글 틀.
    IDML 개체가 없으면 (주석처럼 지문 이야기 안 글) 인쇄 PDF 글 조각 합."""
    import idml_yeongyeok as IY
    if not os.path.isdir(IDML_DIR):
        import zipfile; zipfile.ZipFile(ne_paths.at('자료/디자인틀_1차/master_v1/master_v1.idml')).extractall(IDML_DIR)
    I = IY.run(IDML_DIR)
    D = fitz.open(MASTER_PDF)
    area = lambda b: max(0.01, (b[2] - b[0]) * (b[3] - b[1]))
    inter = lambda a, b: max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    union = lambda bs: [min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)]
    out = {}
    for e in ref['디자인 요소']:
        n = e['번호']
        for g in e['지면']:
            pg, R = str(g['쪽']), g['영역_mm']
            Rp = [R[0] - 3, R[1] - 3, R[2] + 3, R[3] + 3]
            P = [it for it in I.get(pg, []) if it['인쇄']]
            if n == 2 and R[1] < 30:                                  # 쪽 틀 머리 띠 = 머리선 (y 27.5) 까지
                its = [it for it in P if it['mm'][3] <= 28]
            elif n in (3,):                                           # 문항 머리 = 번호 틀 (NN.) + 같은 높이 옆 발문 틀
                its = [it for it in P if re.fullmatch(r'\d{2}\.', it['글'].strip()) and inter(it['mm'], Rp) > 0]
                its += [it for it in P for h in its[:1] if it['종류'] == 'TextFrame' and abs(it['mm'][0] - h['mm'][2]) < 0.6 and abs(it['mm'][1] - h['mm'][1]) < 1.5]
            elif n in (4, 9):                                         # 묶음 · 선지 틀 = 글 머리로
                head = '[' if n == 4 else '①'
                cand = [it for it in P if it['종류'] == 'TextFrame' and it['글'].lstrip().startswith(head)]
                its = [it for it in cand if inter(it['mm'], Rp) > 0]
                if not its and cand:                                  # 대략 영역이 빗나감 → 그 쪽에서 가장 가까운 틀 (출처에 적음)
                    c = ((R[0] + R[2]) / 2, (R[1] + R[3]) / 2)
                    its = [min(cand, key=lambda it: abs((it['mm'][0] + it['mm'][2]) / 2 - c[0]) + abs((it['mm'][1] + it['mm'][3]) / 2 - c[1]))]
                    its[0] = {**its[0], 'id': its[0]['id'] + ' (대략 영역과 달라 가장 가까운 틀)'}
            else:
                its = [it for it in P if inter(it['mm'], Rp) >= 0.6 * area(it['mm']) and area(it['mm']) <= 3 * area(Rp)
                       and not (n == 5 and it['글'].lstrip().startswith('['))]   # 지문 상자 영역에 묶음 지시 틀은 빼기
            if its:
                bx, src = union([it['mm'] for it in its]), 'IDML ' + ' · '.join(it['id'] for it in its[:6]) + (' …' if len(its) > 6 else '')
            else:                                                     # IDML 개체 테 없음 → 인쇄 PDF 글 조각
                p = D[int(pg) - 1]
                sp = [[v / MM for v in s['bbox']] for b in p.get_text('dict')['blocks'] for l in b.get('lines', []) for s in l['spans'] if s['text'].strip()]
                sp = [b for b in sp if inter(b, Rp) >= 0.6 * area(b)]
                bx, src = (union(sp), '인쇄 PDF 글 자리') if sp else (R, '가칭 판 대략값 (못 맞춤)')
            out.setdefault(n, []).append({'쪽': int(pg), 'mm': [round(v, 2) for v in bx], '대략': R, '출처': src})
    return out


BB_1 = ne_paths.at('_work/원고/BB_FINAL_01.json')
OUR_PDF = ne_paths.at('_work/조판/문제지_01.pdf')
OUR_HAE = ne_paths.at('_work/조판/해설_01.pdf')                     # 엔진 1회 해설 (판 다시 그리기 전에 새로 찍음 — 2026-11-23)
ANS_PDF = ne_paths.at('자료/디자인틀_1차/해설_ans/master_v1_ans_print.pdf')   # 동료 해설 1차 마스터 인쇄 PDF (판 오른쪽 지면)
해설_부품_스타일 = ['answer_헤드_회차숫자', 'answer_헤드_회차한글', 'answer_헤드_제목', 'answer_헤드_제목B', 'answer_페이지_한글', 'answer_페이지_숫자',
    'answer_정답박스', 'answer_정답박스_문제번호', 'answer_문제헤드_번호', 'answer_문제헤드_답', 'answer_문제헤드_유형_문자', 'answer_라벨_문자', 'answer_라벨_색반전',
    'answer_배경지식제목', 'answer_배경지식본문', 'answer_안내문제목', 'answer_해석_들여쓰기', 'answer_본문_하이픈', 'answer_본문_점문자', 'answer_요약문',
    'answer_요약문_선지머리', 'answer_요약문_선지', 'answer_해설흐름표_1열', 'answer_단서표_영문', 'answer_오답분석_영문', 'answer_오답분석_영문_문자', 'answer_오답분석_한글',
    'answer_오답분석_풀이', 'answer_행수_숫자', 'answer_행수_행', 'answer_본문_원문자', 'answer_본문_영어숫자', 'answer_본문_한글',
    'answer_구문해설_어휘_한글', 'answer_페이지_텍스트', 'answer_페이지번호', 'answer_본문_한글B', 'answer_본문_영어B', 'answer_본문_영어_이탤릭', 'answer_본문_한글_밑줄',
    'answer_본문_한글형광펜', 'answer_본문_한글B_형광펜', 'answer_본문_영어숫자_형광펜', 'answer_여러문항_본문번호']   # 뒤 11 = 2026-11-23 동료 검수 '판에 없음' (readme 4-3)   # 해설 부품 안 글 = 텍스트 스타일만 (판 규칙)


def real_samples():
    """엔진에 조판한 샘플 1회 (원고팀 JSON → BB) 에서 부품마다 견본 글 (2026-11-18 명진: 1회분으로 디자인 시스템 1차 채움). 회사 안 원고 — code.js 는 git 밖"""
    if not os.path.exists(BB_1): return {}
    b = json.load(open(BB_1, encoding='utf-8')); it = {o['q_number']: o for o in b['items']}
    pl = lambda rs: ''.join(r.get('text', '') if 'text' in r else ('______' if r.get('blank') is not None else ('\t' if r.get('tab') else '')) for r in (rs or [])).replace('`', '·')
    cut = lambda t, n=260: t if len(t) <= n else t[:n].rsplit(' ', 1)[0] + ' …'
    ch = lambda q: [pl(c['runs']) for c in it[q].get('choices', [])]
    g = {x['from']: x for x in b['groups']}
    K = json.load(open(ne_paths.at('원고/권_파이널.json'), encoding='utf-8'))
    r = {
        '문항_번호': {'없음': ['18.', pl(it[18]['stem'])], '3점': ['21.', pl(it[21]['stem']) + ' [3점]'], '_': '1회 18 · 21번'},
        '묶음_지시': [f"[{g[31]['from']}~{g[31]['to']}] ", pl(g[31]['stem']), '1회 31~34'],
        '편지': [pl(p['runs']) for p in it[18]['passage'] if p.get('box') == '편지'],
        '먹선': cut(pl(next(p for p in it[36]['passage'] if p.get('box'))['runs'])), '장문': cut(pl(g[41]['passage'][0]['runs']), 320),
        '장문 표기': ['(A)', cut(pl(g[43]['passage'][0]['runs']).replace('(A) ', '', 1), 260)], '요약문 지문': cut(pl(it[40]['passage'][0]['runs'])),
        '요약문': pl(next(p for p in it[40]['passage'] if p.get('box') == '요약문')['runs']),
        '안내문': [pl(p['runs']) for p in it[27]['passage'][:5]],
        '선지': {'1': ch(18), '2': ch(19), '5': ch(42), '요약 짝': ch(40)},
        '주석': {'1': [pl(f) for f in it[40]['footnotes']], '여럿': [pl(f) for f in it[34]['footnotes']]},
        '확인문구': next((x.get('확인문구') for x in K['회'] if x['회'] == 1), None),
        '서체': {'지시문': pl(it[18]['stem']), '지시문 영어': 'Winter Constellation Night', '영어 본문': cut(pl(it[19]['passage'][0]['runs']), 60), '영어 들여쓰기 뒤0': cut(pl(it[20]['passage'][0]['runs']), 60),
                '선택지 영어': '① ' + ch(19)[0], '선택지 한글': '① ' + ch(18)[0], '주석 영어': pl(it[34]['footnotes'][0]), '주석 한글': '약해짐', '영어 제목': pl(it[27]['passage'][0]['runs']),
                '안내문 본문': pl(it[27]['passage'][2]['runs']), '묶음 지시문': pl(g[31]['stem']), '요약문 (A)(B)': '(A)', '문항 번호': '18.'},
        '출처': {'문항_번호': '1회 18 · 21번', '묶음_지시': '1회 31~34', '지문_상자': '1회 36 (먹선) · 18 (편지) · 41~42 (장문) · 43 (장문 표기) · 40 (요약문 지문)', '지문_상자.요약문': '1회 40번',
                 '지문_상자.안내문': '1회 27번', '선지_칸': '1회 18 (1열) · 19 (2열) · 42 (5열) · 40 (요약 짝)', '주석': '1회 40 (1개) · 34 (여럿)', '회_표지': '1회 확인 문구 (권 설정)'},
    }
    return r


_PS = {}
def ps_name(tpl, role):                                                 # 스타일이 쓰는 서체 파일의 PostScript 이름 (인쇄 PDF 글 조각 이름과 같음 — 해설 2026-11-23)
    s = tpl['단락스타일'].get(role) or tpl['문자스타일'].get(role) or {}
    f = (tpl['서체'].get(f"{s.get('서체')} {s.get('굵기')}") or {}).get('파일')
    if not f: return None
    if f not in _PS:
        p = ne_paths.at('편집기/포맷/기본_SYNC/권_파이널_1차/fonts', f)
        try:
            from fontTools.ttLib import TTFont
            _PS[f] = str(TTFont(p, lazy=True)['name'].getDebugName(6))
        except Exception:
            _PS[f] = None
    return _PS[f]


def font_marks(items, styles, pages, pdf=MASTER_PDF, tpl=None):
    """서체 번호 (판 표시만 — 엔진 데이터엔 안 넣음): 서체 표 순서대로 T1, T2 … · 지면 (디자이너 인쇄 PDF) 에서 그 서체가 가장 또렷하게 쓰인 한 줄.
    고르는 법: 쪽 순서대로 ① 줄 글자 80 % 넘게 그 서체 (PostScript 이름) · 크기 (±0.15 pt, 장평 줄인 글은 크기 × 0.975 로도) 이고 12 자 넘는 첫 줄 (읽는 차례)
    ② 없으면 짧은 줄도 ③ 그래도 없으면 그 서체 글 조각 하나 (① 같은 원문자). 테 = 그 글 자리 (mm). 다 없으면 '지면 없음' (번호 없음)"""
    D = fitz.open(pdf); out, n = [], 0
    def find(want, size, mode):
        ok = lambda x: x['font'].split('+')[-1] == want and (min(abs(x['size'] - size), abs(x['size'] - size * 0.975)) <= 0.15 or (tpl and abs(x['size'] - size) <= size * 0.02))   # 해설 = 2 % 까지 (평창체 26 pt → PDF 25.74)
        for pg in pages:
            for b in D[pg - 1].get_text('dict')['blocks']:
                for l in b.get('lines', []):
                    sp = [x for x in l['spans'] if x['text'].strip()]
                    if not sp: continue
                    mine = [x for x in sp if ok(x)]
                    if not mine: continue
                    tot = sum(len(x['text'].strip()) for x in sp); got = sum(len(x['text'].strip()) for x in mine)
                    if mode == '조각' or (got >= 0.8 * tot and (mode == '짧은' or tot >= 12)):
                        m = mine[:1] if mode == '조각' else mine
                        bb = [min(x['bbox'][0] for x in m), min(x['bbox'][1] for x in m), max(x['bbox'][2] for x in m), max(x['bbox'][3] for x in m)]
                        return {'쪽': pg, 'mm': [round(v / MM, 2) for v in bb], '글': ''.join(x['text'] for x in m).strip()[:40]}
        return None
    for it in items:
        st = next((x for x in styles if x['name'] == it['대표']), None); hit = None
        if st and (not it['대기'] or tpl):
            f = st['font']; fam = f['family'].replace(' ', ''); sty = f['style']
            want = (fam + sty) if 'Nanum' in fam and sty != 'Regular' else fam if 'Nanum' in fam else f'{fam}-{sty}'
            if tpl: want = ps_name(tpl, st['role']) or want            # 해설 = 서체 파일 이름표로 (D-DIN · 엘리스 · 평창체는 피그마 이름과 PDF 이름이 다름)
            hit = find(want, st['size'], '긴') or find(want, st['size'], '짧은') or find(want, st['size'], '조각')
        if hit: n += 1
        out.append({'항목': it['항목'], 'T': f'T{n}' if hit else None, **(hit or {'쪽': None})})
    return out


def page_images(pages, scale=2.0, pdf=MASTER_PDF, first=1):
    D = fitz.open(pdf); out = {}
    for n in pages:
        pg = D[n - first]
        if pdf != MASTER_PDF:                                             # 우리 크롬 PDF = 도련 포함 → 재단 225 × 300 만
            ox, oy = (pg.rect.width - 225 * MM) / 2, (pg.rect.height - 300 * MM) / 2
            pix = pg.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False, clip=fitz.Rect(ox, oy, ox + 225 * MM, oy + 300 * MM))
        else:
            pix = pg.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        out[n] = base64.b64encode(pix.tobytes('jpeg', jpg_quality=82)).decode()
    return out


def ours_pages(with_images):
    """엔진 조판 샘플 1회 (회 표지 + 시험지 13쪽 = 책 8 ~ 21쪽) — 판 오른쪽 아래 비교 줄"""
    if not os.path.exists(OUR_PDF): return {}
    n = len(fitz.open(OUR_PDF))
    return {'첫쪽': 8, '쪽수': n, 'images': page_images(list(range(1, n + 1)), 1.5, OUR_PDF) if with_images else {}}


_높이 = {}
def 위아래(s):                                                          # 서체 파일 hhea 위 · 아래 · 줄 사이 (em) — 피그마 글 상자 안 기준선 자리 셈 (2026-11-19 회 표지 글이 기준선에서 어긋남)
    k = f"{s.get('서체')} {s.get('굵기') or 'Regular'}"
    if k not in _높이:
        _높이[k] = None
        파일 = (TPL('본문')['서체'].get(k) or {}).get('파일')
        if 파일 and os.path.exists(ne_paths.at('편집기/포맷/기본_SYNC/권_파이널_1차/fonts', 파일)):
            from fontTools.ttLib import TTFont
            t = TTFont(ne_paths.at('편집기/포맷/기본_SYNC/권_파이널_1차/fonts', 파일), lazy=True); h, u = t['hhea'], t['head'].unitsPerEm
            _높이[k] = [round(h.ascent / u, 4), round(-h.descent / u, 4), round(h.lineGap / u, 4)]
    return _높이[k]


def 간격표():                                                           # 간격 규칙 G1~G14 (판 참고 표 — 값 = 디자인틀 간격.json, 엔진과 같음 · 2026-11-19 명진: 동료가 검수할 때 보게)
    E = L('컴포넌트/간격.json', '본문').get('엔진값', {}); G = E.get('규칙', {}); M = E.get('문항사이', {})
    v = lambda k: f"{G[k]:g} mm" if isinstance(G.get(k), (int, float)) else '—'
    return [['G1', '머리선 → 그 단 첫 줄', '5 mm (선 → 첫 글상자 위)'], ['G2', '발문 → 지문', v('발문>지문')], ['G3', '발문 → 선지 (지문 없음)', v('발문>선지')],
            ['G4', '지문 → 선지', v('지문>선지')], ['G5', '상자 (편지 · 도표 · 상자 지문) → 선지 · 지문', v('상자>선지')], ['G6', '발문 · 묶음 발문 → 상자', v('발문>상자')],
            ['G7', '묶음 발문 → 첫 문항 번호', v('묶음>번호만')], ['G8', '번호만 있는 줄 → 지문 · 상자', v('번호만>상자')], ['G9', '묶음 발문 → (A) 표기', v('묶음>표기상자')],
            ['G10', '(A)~(D) 표기 → 상자 지문', v('표기>상자')], ['G11', '상자 지문 → 다음 표기', v('표기상자>표기상자')], ['G12', '상자 지문 → 다음 문항 발문', v('상자>발문')],
            ['G13', '상자 → 화살표 칸 → 상자 (40번)', '8 mm (선 → 선)'],
            ['G14', '문항 사이 (같은 단 · 단을 넘어 흐르는 쪽도)', f"남는 높이를 고르게 나눠 마지막 문항을 단 아래에 · 최소 {M.get('최소')} · 최대 {M.get('최대')} mm"]]


def 해설견본(role):                                                     # 해설 서체 표 견본 글 (스타일 이름 대신) — 역할 이름으로 고름
    r = role
    for keys, t in ((('회차숫자',), '01'), (('회차한글',), '회'), (('페이지_숫자', '페이지번호'), '12'), (('페이지_텍스트', '페이지_한글'), '수능 파이널 독해 모의고사'),
                    (('헤드제목', '헤드_제목'), '파이널 모의고사'), (('라벨',), '문제 해설'), (('문제헤드_답',), '①'), (('문제헤드_유형',), '글의 목적'),
                    (('문제헤드', '정답박스_문제번호', '여러문항_본문번호'), '18'), (('점문자',), '• 글머리'), (('행수_숫자',), '3'), (('행수_행',), '행'),
                    (('원문자', '정답박스', '선지해석', '요약문_선지', '오답분석_영문'), '① a single key  ② few options'), (('이탤릭',), 'a single key'),
                    (('영어', '영문', '단서표'), 'a single key 1956'), (('흐름표_삼각형',), '▼'), (('배경지식제목', '안내문제목'), '배경지식'),
                    (('형광펜',), '형광펜 핵심 문장'), (('밑줄',), '밑줄 친 부분'), (('한글B', '_B'), '굵은 한글 강조')):
        if any(k in r for k in keys): return t
    return '글쓴이는 지역 축제 참여를 독려하고 있다.'


def 해설간격표():                                                       # 해설 간격 규칙 J1~J11 (+ 마스터에 없던 짝) — 값 = 해설_세트 › 간격 (엔진과 같음). 2026-11-23 동료 검수: 해설 판에 본문 G 표가 나왔음
    G = (L('컴포넌트/해설_세트.json', '해설') or {}).get('엔진값', {}).get('간격', {})
    v = lambda k: f"{G[k]:g} mm" if isinstance(G.get(k), (int, float)) else '—'
    J = [('J1', '정답표 → 첫 문항 머리 (번호)', '정답표>머리'), ('J2', '문항 머리 선 → 라벨', '머리>라벨'), ('J3', '라벨 → 내용', '라벨>글'), ('J4', '내용 → 다음 라벨', '글>라벨'),
         ('J5', '라벨 → 표 · 상자 선', '라벨>표'), ('J6', '내용 → 표', '글>표'), ('J7', '표 → 내용', '표>글'), ('J8', '내용 → 배경지식 상자', '글>상자'),
         ('J9', '해석 → 요약 화살표', '글>화살표'), ('J10', '세트 사이 (내용 → 다음 문항 머리)', '글>머리'), ('J11', '상자 → 다음 문항 머리', '상자>머리'),
         ('+', '표 → 라벨 (마스터에 없던 짝 · 확정)', '표>라벨'), ('+', '상자 → 라벨 (확정)', '상자>라벨'), ('+', '표 → 다음 문항 머리 (확정)', '표>머리'), ('+', '요약문 상자 → (A)(B) 머리', '표>요약머리')]
    return [[r, n, v(k)] for r, n, k in J]


def 도표값(E):                                                          # 도표 자리 값 + 가안 도표 SVG (디자인틀 › 도표_자리 › 가안 — 파일은 _work/원고/, git 밖 · 회사 안 · 플러그인 안에만)
    E = dict(E); G = E.get('가안') or {}
    f = ne_paths.at('_work/원고', G.get('그림') or '')
    if G.get('그림') and os.path.exists(f): E['가안svg'] = open(f, encoding='utf-8').read()
    return E


def style_rec(name, role, s, f, 가칭=None, sample=None, desc_key=None):
    lead = s['행간'] if isinstance(s['행간'], (int, float)) else None
    ind = round((s.get('첫줄') or 0) * MM, 2)                           # 첫 줄 들여쓰기 pt — 피그마는 0 이상만 (내어쓰기 = 음수 → 0, 설명란에 엔진 값)
    hang = f" · 내어쓰기 {ind} pt (엔진 값, 피그마에선 표시 안 됨)" if ind < 0 else ''
    return {'name': name, 'role': role, 'font': f, 'weight': s.get('굵기'), 'size': s['크기'], 'lead': lead, 'track': s.get('자간') or 0, 'scale': s.get('장평') or 100,
            'indent': max(0, ind), 'hang': ind if ind < 0 else None, 'underline': False, 'sample': sample or name, '가칭': 가칭, '위아래': 위아래(s),
            'desc': f"엔진 키 {desc_key or role} (스타일 '{role}') · {f['family']} {f['style']} {s['크기']} pt · 행간 {s['행간']} · 자간 {s.get('자간') or 0} · 장평 {s.get('장평') or 100} % (장평은 피그마에 없음 — 엔진 값){hang}"}


def items_of(S, T, P, styles, pre=''):
    """서체 표 = 교재 시스템 › 서체 (항목 · 서체 · 굵기 · 크기 · 행간 · 자간 · 견본, 대표 = 항목 첫 역할) — 대표 스타일이 없으면 더함"""
    have = {x['name'] for x in styles}
    items = []
    for name, it in S['항목'].items():
        if name.startswith('_'): continue
        rep = it['역할'][0]
        s0, f0 = figma_font(T, P, rep)
        if pre + rep not in have:
            styles.append(style_rec(pre + rep, rep, s0, f0, sample=SAMPLE.get(rep, ITEM_SAMPLE.get(name, rep)), desc_key=f"{rep} (항목 '{name}' 대표)")); have.add(pre + rep)
        sub = [x['name'] for x in styles if x['role'] in it['역할'] and x['name'] != pre + rep]
        if name == '제목 · 머리': sub += [x['name'] for x in styles if x['name'].startswith('쪽_머리.첫쪽.')]
        shown = (S.get('덮어쓰기', {}).get(rep) or {}).get('서체명') or f0['family']   # 교재 시스템 표와 같은 서체 이름
        rows = []                                                       # 판 서체 표 = 스타일마다 제 값 한 줄 (항목은 교재 시스템에서 같이 움직이는 묶음일 뿐 — 서체 · 크기는 스타일마다 다를 수 있음)
        for x in [y for y in styles if y['name'] == pre + rep] + [y for n in dict.fromkeys(sub) for y in styles if y['name'] == n]:
            rows.append({'style': x['name'], '서체': (S.get('덮어쓰기', {}).get(x['role']) or {}).get('서체명') or x['font']['family'], '굵기': x.get('weight') or '보통',
                         '크기': x['size'], '행간': x['lead'] if x['lead'] is not None else '—', '자간': x['track'] or '—', 'sample': x['sample'], '들여쓰기주의': x.get('hang') is not None})
        items.append({'묶음': it['묶음'], '항목': name, '대표': pre + rep, '서체': shown, 'rows': rows, '굵기': s0['굵기'], '크기': s0['크기'],
                      '행간': s0['행간'] if isinstance(s0['행간'], (int, float)) else '—', '자간': s0.get('자간') or '—', '대기': it['묶음'] == '해설', '판스타일': list(dict.fromkeys(sub)),
                      '들여쓰기주의': [x['name'] for x in styles if x['name'] in [pre + rep, *sub] and x.get('hang') is not None],   # 내어쓰기 (엔진 음수 → 피그마 0) — 들여쓰기 칸 건드리지 않기
                      'sample': SAMPLE.get(rep, ITEM_SAMPLE.get(name, rep))})
    return items


# 판 디자인 요소 = 디자이너가 꼭 확인할 그래픽만 (2026-11-18 밤 명진) — 선 · 면 · 상자. 번호는 _목록.json 그대로 (오른쪽 지면 번호와 짝)
# 문항 머리 · 묶음 지시문 · 선지 · 주석 은 글 (서체) + 엔진 규칙이라 판에서 뺌 · 밑줄 · 빈칸 밑줄 (선) 은 더함
그래픽 = ('쪽_머리.첫쪽', '쪽_머리', '지문_상자', '지문_상자.요약문', '지문_상자.안내문', '도표_자리', '교사용_체크', '회_표지')
선부품 = [(13, '밑줄', '밑줄'), (14, '빈칸 밑줄', '빈칸_밑줄')]


def parts_of(덩):                                                       # 디자인 요소 = 덩어리 › 컴포넌트/_목록.json (교재 시스템 화면과 같은 목록)
    pre = '해설/' if 덩 == '해설' else ''
    return [{'번호': x['번호'], '가칭': x['이름'], 'name': pre + x['키'], 'key': x['키'], 'prop': x.get('변형칸'), 'variants': x.get('변형') or [], 'src': f"{덩}/컴포넌트/{x['파일']} · {x.get('출처', '')}",
             'grow': x.get('늘어남'), '상태': x.get('상태', ''), '쓰는곳': x.get('쓰는곳', ''), '글': x.get('글') or [], '색': x.get('색') or [],
             '새로필요': x.get('상태') == '대기', '맞추는중': x.get('상태') != '받음'} for x in L('컴포넌트/_목록.json', 덩)['목록']]


def lines_of(comp):                                                     # 밑줄 · 빈칸 밑줄 — 글 아래 선 (컴포넌트/밑줄 · 빈칸_밑줄, IDML 값)
    return [{'번호': n, '가칭': 가칭, 'name': key, 'key': key, 'prop': None, 'variants': [], 'src': f"본문/컴포넌트/{key}.json · {comp[key].get('_출처', '')}",
             'grow': False, '상태': '받음', '쓰는곳': '문제지', '글': ['영어 본문', '지시문'], '색': ['먹-100'], '새로필요': False, '맞추는중': False} for n, 가칭, key in 선부품]


def build(with_images=True):
    """판 데이터 = 공통 (먹 단계 · 종이 색 · 서체 파일) + 본문 (본책 섹션) + 해설 (해설 섹션, 이름 앞 '해설/') — 2026-11-18 덩어리 나눔"""
    ref = json.load(open(REF, encoding='utf-8'))
    SET = json.load(open(ne_paths.at('편집기/포맷/기본_SYNC/권_파이널_1차/세트.json'), encoding='utf-8'))
    P = next(x for x in SET['세트'] if x['id'] == 'D')['피그마']
    J = L('지면.json')
    # ---- 공통 — 색 (먹 단계 · 종이 = IDML 견본) · 서체 파일 (본문 · 해설 스타일이 쓰는 서체)
    C0 = L('공통/색.json'); TK0 = C0['토큰']
    common = [{'name': f'먹-{k}', 'group': '공통', 'rgb': TK0[f'먹-{k}']['화면'], 'desc': f"CMYK 0 0 0 {k} · IDML 색 견본 K{k} · 공통 (본문 · 해설)", 'short': f'K{k}', 'k': k}
              for k in (100, 75, 70, 60, 40, 35, 25, 15)]
    common.append({'name': '종이', 'group': '공통', 'rgb': TK0['종이']['화면'], 'desc': '종이 (먹 0) · 공통', 'short': 'K0', 'k': 0})
    # ---- 본문
    S, C, T = L('스타일.json', '본문'), L('색.json', '본문'), TPL('본문')
    comp = {n: L(f'컴포넌트/{n}.json', '본문') or {} for n in ('쪽_머리', '지문_상자', '선지_칸', '주석', '교사용_체크', '도표_자리', '밑줄', '빈칸_밑줄', '문항_번호', '회_표지')}
    head = comp['쪽_머리'].get('엔진값', {}); first = head.get('첫쪽', {})
    ov = {'sub': next(g['덮어씀'] for g in first['글줄'] if g['칸'] == '부제'), 'subj': next(g['덮어씀'] for g in first['글줄'] if g['칸'] == '과목'),
          'hoe': next((t['덮어씀'] for t in first.get('꼬리표') or [] if t['칸'] == '회'), {'크기': 14})}   # 꼬리표 「제 N 회」 를 뺐어도 (1차 피드백 T3-08, 11/30) 판 스타일 '쪽_머리.첫쪽.회' 는 예전 값 그대로 둠
    styles, pair_fonts = [], []
    for 가칭, key, role, o in FONT_ROWS:
        s, f = figma_font(T, P, role, ov.get(o) if o else None)
        styles.append(style_rec(key, role, s, f, 가칭, SAMPLE.get(key, key), key))
        if 가칭: pair_fonts.append([가칭, key])
    U = comp['밑줄'].get('엔진값', {})
    chars = []
    for 가칭, key, role, make, smp, where in CHAR_ROWS:
        s, f = figma_font(T, P, role, {'크기': 11.5} if role in ('영어 기울임',) else None)
        chars.append({'가칭': 가칭, 'name': key, 'make': make, 'role': role, 'font': f, 'size': 11.5 if key in ('밑줄', '영어 기울임') else s['크기'],
                      'lead': None, 'track': s.get('자간') or 0, 'underline': key == '밑줄', 'sample': smp, 'where': where, 'desc': f"엔진 키 {key} · {where}"})
    TK = C['토큰']
    d = TK['교사용-별색']
    colors = [{'name': '교사용-별색', 'group': '교사용', 'rgb': d['화면'], 'desc': f"별색 '{d['별색이름']}' {d.get('농도', 100)} % · 대체 CMYK {' '.join(map(str, d.get('대체CMYK') or []))} · 수능 SYNC",
               'short': f"별색 {d['별색이름']} · {d.get('농도', 100)}%", 'spot': True}]
    letter = comp['지문_상자']['엔진값']['편지']                         # 편지 제목줄 그라데이션 = 색 스타일 하나 (색 스타일만 규칙)
    band = next(c for c in letter['꾸밈'] if c['종류'] == '띠')
    colors.append({'name': '지문_상자.편지.띠', 'group': '부품 색', 'short': ' → '.join(f'K{k}' for _, k in band['멈춤']), 'gradient': [[p / 100, TK[f'먹-{k}']['화면']] for p, k in band['멈춤']],
                   '세로': band.get('방향') == '세로', 'desc': f"편지 제목줄 — 먹 농도 사이 {'세로 (위 → 아래)' if band.get('방향') == '세로' else '가로'} 그라데이션 " + ' → '.join(f'K{k}' for _, k in band['멈춤'])})
    allc = [x['name'] for x in common + colors]
    pair_colors = [[c['이름'], c['이름'] if c['이름'] in allc else ('없음 — IDML 견본에 K50 없음 (PDF 근사값) · 가까운 견본 먹-40 / 먹-60' if c['이름'] == '먹-50' else '?')] for c in ref['컬러']]
    B = comp['지문_상자']['엔진값']
    parts = [p for p in parts_of('본문') if p['key'] in 그래픽] + lines_of(comp)
    keep = {str(p['번호']) for p in parts}
    s_i, f_i = figma_font(T, P, '영어 기울임', {'크기': 11.5})            # 영어 기울임 = 서체 표 '영어 본문' 아래 줄 (기울임 서체 = 디자인 값 — 2026-11-23: 11/18 판이 만들고 남긴 스타일을 판이 다시 맡음)
    styles.append(style_rec('영어 기울임', '영어 기울임', s_i, f_i, sample='The Daily Courier', desc_key='영어 기울임 (지문 속 기울임 — STIX Two Text Italic, IDML body_지문_italic)'))
    있음 = {x['name'] for x in styles}
    for 항목, it in S['항목'].items():                                     # 서체 항목의 스타일 전부 = 텍스트 스타일 + 표 줄 (교재 시스템 서체 표와 같은 줄 — 2026-11-23 명진: 두 디자인 시스템이 같게)
        if 항목.startswith('_'): continue
        for role in it['역할']:
            if role in 있음 or not (T['단락스타일'].get(role) or T['문자스타일'].get(role)): continue
            s_r, f_r = figma_font(T, P, role); styles.append(style_rec(role, role, s_r, f_r, sample=SAMPLE.get(role, ITEM_SAMPLE.get(항목, role)))); 있음.add(role)
    items = items_of(S, T, P, styles)
    vals = {
        '먹선': {'안여백': B['먹선']['안여백'], '선_pt': 0.4},
        '편지': {'폭': letter['테폭'], '안여백': letter['안여백'], '선_pt': letter['선굵기_pt'], '선색': f"먹-{60 if letter['색역할'] == '회색_60' else 100}", '모서리': letter['모서리'],
                '띠': {'h': band['h'], '모서리': band.get('모서리')}, '단추': [c for c in letter['꾸밈'] if c['종류'] != '띠']},
        '장문': B['장문'], '화살표': B['화살표'], '안내문': {k: v for k, v in B['안내문'].items() if not k.startswith('_')},
        '도표': 도표값(comp['도표_자리'].get('엔진값', {})), '선지': comp['선지_칸'].get('엔진값', {}), '주석': comp['주석'].get('엔진값', {}),
        '체크': comp['교사용_체크'].get('엔진값', {}), '머리': head, '첫쪽글': comp['쪽_머리'].get('첫쪽글', {}),
        '지면': {'폭': 225, '높이': 300, '여백': J['문제지']['여백'], '단': J['문제지']['단'], '머리선': J['문제지']['쪽머리_자리']['선'], '가운데선': J['문제지']['가운데_세로선'],
                '쪽번호': J['문제지']['쪽번호_자리']['가운데'], '본문': J['문제지']['본문_글상자_높이']},
        '밑줄': U, '빈칸': comp['빈칸_밑줄'].get('엔진값', {}), '간격규칙': 간격표(),
        '표지': {**comp['회_표지'].get('엔진값', {}), '글': {k: v for k, v in comp['회_표지'].get('글', {}).items() if not k.startswith('_')}, '확인문구': '햇볕이 유달리 맑은 하늘의 푸른 길을 밟고'},
    }
    pages = ref['쓴 쪽']
    body = {'덩어리': '본문', '섹션': '본책', 'styles': styles, 'items': items, 'chars': chars, 'colors': colors, 'parts': parts, 'vals': vals, 'pages': pages,
            '뺀쪽': ref['뺀 쪽'], 'regions': {k: v for k, v in regions(ref).items() if str(k) in keep}, 'images': page_images(pages) if with_images else {},
            'real': real_samples(), 'ours': ours_pages(with_images), 'fontmarks': font_marks(items, styles, pages), '메뉴': menu_images() if with_images else {}}
    # ---- 해설 (이름 앞 '해설/' — 본문과 같은 역할 이름이 있어도 따로)
    SH, CH, TH = L('스타일.json', '해설'), L('색.json', '해설'), TPL('해설')
    hst = []
    항목역할 = [r for k, it in SH['항목'].items() if not k.startswith('_') for r in it['역할']]
    for role in dict.fromkeys(해설_부품_스타일 + 항목역할):               # 해설 스타일 = 서체 항목 역할 전부 + 부품이 쓰는 것 — 표를 짜기 전에 만들어야 항목 아래 줄로 나옴
        if '해설/' + role not in {x['name'] for x in hst} and (TH['단락스타일'].get(role) or TH['문자스타일'].get(role)):   # (2026-11-23 동료 검수: 11개가 판에 없음 — 전엔 표를 먼저 짜서 대표 한 줄만)
            s0, f0 = figma_font(TH, P, role); hst.append(style_rec('해설/' + role, role, s0, f0, sample=해설견본(role)))
    hitems = items_of(SH, TH, P, hst, '해설/')
    for it in hitems:                                                   # 견본 글 = 스타일 이름 대신 실제 같은 글
        for r in it['rows']: r['sample'] = 해설견본(r['style'].removeprefix('해설/'))
        it['sample'] = 해설견본(it['대표'].removeprefix('해설/'))
    def hdesc(t):
        d = CH['토큰'][t]
        if d.get('종류') != '별색':
            return {'desc': f"CMYK {' '.join(map(str, d.get('CMYK') or []))} · 해설 (쪽 번호 · 본문 p.N)", 'short': f"K{(d.get('CMYK') or [0, 0, 0, 0])[3]}", 'spot': False}
        return {'desc': f"별색 '{d['별색이름']}' {d.get('농도', 100)} % · 대체 CMYK {' '.join(map(str, d.get('대체CMYK') or []))}" + (" · 임시 칩 — 확정 전" if '임시' in str(d.get('_상태', '')) else ""),
                'short': f"별색 {d['별색이름']} · {d.get('농도', 100)}%", 'spot': True}
    hcol = [{'name': '해설/' + t, 'token': t, 'group': '정답 및 해설', 'rgb': CH['토큰'][t]['화면'], **hdesc(t)} for t in CH['토큰'] if t.startswith('해설-') or t == '먹-80']
    HK = (L('컴포넌트/해설_세트.json', '해설') or {}).get('엔진값', {})
    hpages = list(range(1, len(fitz.open(ANS_PDF)) + 1)) if os.path.exists(ANS_PDF) else []
    hours = {'첫쪽': 1, '쪽수': len(fitz.open(OUR_HAE)), 'images': page_images(list(range(1, len(fitz.open(OUR_HAE)) + 1)), 1.5, OUR_HAE) if with_images else {}} if os.path.exists(OUR_HAE) else {}
    hae = {'덩어리': '해설', '섹션': '해설', 'styles': hst, 'items': hitems, 'chars': [], 'colors': hcol, 'parts': parts_of('해설'), 'vals': {**vals, '해설': HK, '해설단폭': J['해설']['단']['폭'], '간격규칙': 해설간격표(), '간격머리': '잣대: 위가 글 = 마지막 줄 기준선 · 아래가 글 = 첫 줄 대문자 윗선 · 상자 · 표 · 라벨 = 선 · 면 바깥 끝. 해설 마스터 readme 6-1 규칙 열 (2026-11-20 확정)'}, 'pages': hpages, 'regions': {},
           'images': page_images(hpages, 2.0, ANS_PDF) if with_images and hpages else {}, 'real': {}, 'ours': hours, 'fontmarks': font_marks(hitems, hst, hpages, ANS_PDF, TH) if hpages else []}   # 지면 = 동료 해설 마스터 · 1회 조판 = 엔진 해설 (2026-11-23)
    fonts = sorted({(x['font']['family'], x['font']['style']) for x in styles + hst + chars})
    data = {'꼴': '수능파이널-디자인시스템판/2', 'built': '2026-11-18', 'title': '디자인 시스템', 'sub': '엔진 디자인틀과 1:1 · 동료 디자인 (master_v1_print) 기준 1차',
            'draft': '초안 11/18 — 이름 · 구역 확인용',
            '공통': {'섹션': '공통', 'colors': common, 'fonts': [{'family': a, 'style': b} for a, b in fonts]}, '본문': body, '해설': hae,
            '짝': {'서체': pair_fonts, '문자': [[c['가칭'], c['name']] for c in chars], '색': pair_colors, '부품': [[p['가칭'], p['name'] + (' (새로 필요)' if p['새로필요'] else '')] for p in parts]}}
    return data


if __name__ == '__main__':
    d = build(with_images=False)
    if '--짝표' in sys.argv:
        for k, v in d['짝'].items():
            print('##', k)
            for a, b in v: print(f'  {a} ↔ {b}')
        for n, rs in d['본문']['regions'].items():
            for r in rs: print(n, r['쪽'], r['mm'], r['출처'][:50])
