#!/usr/bin/env python3
"""회 틀 버티기 시험 (F, 2026-11-16) — 수능 DX JSON (다른 팀 · 기출 저작물) → suneung-1.0 → BB → 회 조립표 · 기본_SYNC 로 문제지 조판만.

쓰는 법: python3 도구/dx_hoeteul.py        → _work/수능DX시험/ (BB · 조판 PDF · 결과.json) — 내부 시험만: 출고 · 커밋 · 공유 금지
- 18~45 만 (1~17 듣기 빼고) · 도표 그림 없음 → 그림 자리 · out_llm/ 정답 · 해설은 쓰지 않음 (Claude 가 푼 값 — 공식 아님)
- 같은 문항이 두 파일에 있는 것(중복)은 시험지 하나만 고름 (아래 PICK)
- 보는 것: 회마다 13쪽에 들어가는지 (넘침 경고) · 넘친 문항 · 쪽마다 남는 높이 (엔진 결과 '채움')
"""
import os, re, sys, json, glob, subprocess, unicodedata as U
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('만들기'))
import suneung_ipgu as SI, json_bb
DX = ne_paths.at('자료/참고_수능DX/2. 파싱결과-ver-0629/out')
OUT = ne_paths.at('_work/수능DX시험')
PICK = ['수능/2026학년도_수능_영어_문제지_nnn.json', '수능/2024_수능_시험지_nnn.json', '수능/2023학년도 대학수학능력시험 시험지_nnn.json',
        '2025 시행 (2026학년도)/2025년 6월 고3 모의고사 시험지_nnn.json', '2025 시행 (2026학년도)/2025년 9월 고3 모의고사 시험지_nnn.json',
        '2024 시행 (2025학년도)/2024년 6월 고3 모의평가 시험지_nnn.json']
LABEL = {'anchor': '주어진 글', 'given_sentence': '주어진 문장(상자)', 'body': '본문'}


def blocks(o):
    """DX 지문 → 원고팀 꼴 지문 [{구분, 내용}] (suneung_ipgu.body 가 그대로 읽음)"""
    out = []
    for b in o.get('passage_blocks') or []:
        k = LABEL.get(b['label']) or (f"({b['label']})" if re.fullmatch(r'[A-E]', b['label']) else '본문')
        out.append({'구분': k, '내용': re.sub(r'\s*(홀수형|짝수형)\s*$', '', b['passage'])})
    if o.get('passage'):
        out.append({'구분': '본문', '내용': o['passage']})
    if o.get('summary_passage'):
        out.append({'구분': '요약문(↓ 아래 상자)', '내용': re.sub(r'__\((A|B)\)__', r'(\1)', o['summary_passage'])})
    return out


def problem(o, ctx, gref=None):
    q = o['q_number']
    ans = CIRC[o['answer_index'] - 1] if isinstance(o.get('answer_index'), int) and 1 <= o['answer_index'] <= 5 else None
    stem = o.get('stem') or ''
    p = 3 if (o.get('points') == 3 or '[3점]' in stem) else 2
    it = {'종류': '문항', '번호': str(q), '회차': ctx['회차'], '발문': SI.plain(stem), '발문조각': SI.pieces(re.sub(r'\s*\[3점\]', '', stem)), '배점': p,
          '묶음': gref, '유형': {'코드': o.get('q_type_code'), '이름': o.get('q_type')}, '정답': ans,
          '조각': SI.body(blocks(o), ctx['경고'], q) + ([{'종류': '주석', '글': SI.pieces(o['footnote'])}] if o.get('footnote') else []),
          '선택지': [{'번호': CIRC[i], '글': SI.plain(c), '조각': SI.pieces(c), '정답': CIRC[i] == ans} for i, c in enumerate(o.get('choices') or [])]}
    if o.get('q_type_code') == 'graph':
        it['조각'].insert(0, {'종류': '도표', '그림': None, '있음': False})
    it['선택지꼴'] = '①' if it['선택지'] else '지문 안'
    return it


CIRC = '①②③④⑤'


def to_suneung(path, name):
    d = json.load(open(path, encoding='utf-8'))
    ctx = {'경고': [], '회차': name}
    groups, items = [], []
    for o in d['items']:
        if o['type'] == 'shared_stem':
            a, b = map(int, re.split(r'[-~～]', str(o['q_number'])))
            if a < 18: continue
            groups.append({'종류': '묶음', '범위': [a, b], '꼴': '공통 지시', '지시': SI.pieces(re.sub(r'^\s*\[\d+\s*[~～-]\s*\d+\]\s*', '', o['stem']))})
        elif o['type'] == 'set':
            a, b = o['group_range']
            if a < 18: continue
            groups.append({'종류': '묶음', '범위': [a, b], '꼴': '장문', '지시': SI.pieces('다음 글을 읽고, 물음에 답하시오.'),
                           '조각': SI.body(blocks(o), ctx['경고'], f'{a}~{b}') + ([{'종류': '주석', '글': SI.pieces(o['footnote'])}] if o.get('footnote') else [])})
            for x in o['problems']:
                items.append(problem(x, ctx, f'{a}~{b}'))
        elif o['type'] == 'problem' and isinstance(o.get('q_number'), int) and 18 <= o['q_number'] <= 45:
            items.append(problem(o, ctx))
    for it in items:
        if not it['묶음']:
            q = int(it['번호']); it['묶음'] = next((f"{g['범위'][0]}~{g['범위'][1]}" for g in groups if g['범위'][0] <= q <= g['범위'][1]), None)
        if it['묶음'] and it['발문'] and any(g['꼴'] == '공통 지시' and f"{g['범위'][0]}~{g['범위'][1]}" == it['묶음'] for g in groups):
            it['발문조각'], it['발문'] = [], None                             # 공통 지시 묶음: 개별 문항은 번호만 (조립표 규칙)
    seen, uniq = set(), []
    for it in items:                                                    # 같은 번호 두 번 (DX 중복) → 앞 것만
        if it['번호'] in seen: ctx['경고'].append(f"{it['번호']}번 중복 — 앞 것만"); continue
        seen.add(it['번호']); uniq.append(it)
    nums = sorted(int(i['번호']) for i in uniq)
    if nums != list(range(18, 46)):
        ctx['경고'].append(f'번호 빠짐 · 넘침: {sorted(set(range(18, 46)) - set(nums))}')
    return {'계약': SI.CONTRACT, '회차': name, '회': 1, '출처': {'수능DX': ne_paths.rel(path).replace(os.sep, '/')}, '묶음': groups, '문항': sorted(uniq, key=lambda i: int(i['번호'])),
            '정답표': {i['번호']: i['정답'] for i in uniq if i['정답']}, '검사': {}, '경고': ctx['경고']}


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for rel in PICK:
        p = os.path.join(DX, rel)
        p = next((x for x in glob.glob(os.path.join(DX, '**/*.json'), recursive=True) if U.normalize('NFC', x) == U.normalize('NFC', p)), p)
        name = re.sub(r'_nnn\.json$', '', os.path.basename(U.normalize('NFC', rel)))
        P = to_suneung(p, name)
        B = json_bb.to_bb(P)
        bp = os.path.join(OUT, f'BB_{name}.json'); json.dump(B, open(bp, 'w', encoding='utf-8'), ensure_ascii=False)
        pdf = os.path.join(OUT, f'{name}.pdf')
        r = subprocess.run([sys.executable, ne_paths.at('편집기/serve.py'), '--pdf', '문제지', pdf, '--원고', ne_paths.rel(bp).replace(os.sep, '/')], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'})
        R = json.loads(r.stdout or '{}')
        warn = R.get('경고', [])
        over = [w for w in warn if '넘침' in w or '넘친 글상자' in w]   # 그린 뒤 넘친 글상자도 (2026-11-17)
        fill = R.get('채움', [])
        rows.append({'시험': name, '문항': len(B['items']), '쪽': R.get('쪽수'), '넘침': over, '넘친 문항': sorted({int(x) for w in over for x in re.findall(r'(\d+)', (re.search(r'\(([^)]*)\)', w) or [None, ''])[1])}),
                     '이어흐름 쪽': [f['회안쪽'] for f in fill if f.get('이어흐름')], '맞춤': [f"{m['회안쪽']}쪽 {m['단계']}단계 (" + ' + '.join(f"{x['이름']} {x['값']}" for x in [*m.get('앞단계', []), m]) + ")" for m in R.get('맞춤', [])], '포맷': os.environ.get('NB_FORMAT') or '켜진 포맷', '남음_mm': {f['회안쪽']: f['남음'] for f in fill}, '변환 경고': P['경고'][:6], '렌더 멈춤': R.get('멈춤')})
        print(name, '쪽', R.get('쪽수'), '넘침', len(over), over[:3], '맞춤', rows[-1]['맞춤'])
    json.dump(rows, open(os.path.join(OUT, '결과.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
