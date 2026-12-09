#!/usr/bin/env python3
"""원고팀 새 형식 (영문 칸 · 2026-11-24 '01_본문_FINAL-01.json' · '02_해설_FINAL-01.json') → 원고팀 옛 꼴 (우리말 칸 — suneung_ipgu 가 읽는 꼴).

새 형식은 수능 DX 와 같은 영문 칸 (set · items · q_number · stem · passage · passage_blocks · choices …) 이고 해설은 칸으로 나뉨
(explanation · interpretation · syntax_notes · flow_table · order_table · insertion_guide · background · distractor_rationale …).
여기서 옛 꼴로 옮기면 그 뒤 (suneung_ipgu → json_bb → 엔진) 는 그대로. 엔진 · 디자인틀은 손대지 않음.

새 형식에 없는 것 — 짐작으로 채우고 경고에 적음:
- 배점 (3점): 칸 없음 → 원고팀이 넣기로 함 (11/24). 들어오면 points / 배점 칸을 읽음
- 공통 지시 묶음 [36~37] · [38~39]: 칸 없음 → 이어진 두 문항의 발문 · 유형이 같고 첫 번호가 36 · 38 이면 묶음

    import suneung_sae as SS;  본문, 해설, 경고 = SS.to_old(새_본문, 새_해설)
"""
import re

C = '①②③④⑤'
LAB = {'anchor': '주어진 글', 'given_sentence': '주어진 문장(상자)', 'body': '본문'}
PAIR_START = (36, 38)                                       # 공통 지시 묶음 첫 번호 (수능 시험지 꼴)


def is_new(d):
    """새 형식인지 — 영문 칸 (set · items · q_number)"""
    return isinstance(d, dict) and isinstance(d.get('items'), list) and bool(d['items']) and 'q_number' in d['items'][0] and '문항' not in d


def _blocks(o):
    out = []
    for b in o.get('passage_blocks') or []:
        k = LAB.get(b['label']) or (f"({b['label']})" if re.fullmatch(r'[A-E]', b['label']) else '본문')
        out.append({'구분': k, '내용': b['passage']})
    if o.get('passage'):
        out.append({'구분': '본문', '내용': o['passage']})
    if o.get('summary_passage'):
        out.append({'구분': '요약문(↓ 아래 상자)', '내용': o['summary_passage']})
    return out


def _foot(o): return [f"* {f['term']}: {f['meaning']}" for f in o.get('footnote') or []]
def _ch(o): return [f'{C[i]} {x}' for i, x in enumerate(o.get('choices') or [])]
def _ans(o): return C[o['answer_index'] - 1] if isinstance(o.get('answer_index'), int) and 1 <= o['answer_index'] <= 5 else None
def _pts(o, 세트=None):
    """배점 — points / 배점 칸, 없으면 교정툴 1208 꼴 _report.three_point {value, source} (12/9). value: true · 3 = 3점, 세트는 3점 번호 목록 (세트 = 하위 문항이 든 세트 덩어리)"""
    p = o.get('points') or o.get('배점')
    if p:
        return p
    for x, q in ((o, None), (세트, o.get('q_number'))):
        v = ((x or {}).get('_report') or {}).get('three_point')
        v = v.get('value') if isinstance(v, dict) else None
        if v is True or v in (3, '3') or (isinstance(v, list) and q is not None and q in v):
            return 3
    return None


def to_old(A, H):
    note = []
    probs = [o for o in A['items'] if o['type'] == 'problem']
    pair = {}
    for a, b in zip(probs, probs[1:]):
        if a['q_number'] in PAIR_START and b['q_number'] == a['q_number'] + 1 and a.get('stem') == b.get('stem') and a.get('q_type') == b.get('q_type'):
            pair[a['q_number']] = b['q_number']
    if pair:
        note.append('공통 지시 묶음 ' + ' · '.join(f'{a}~{b}' for a, b in pair.items()) + ' = 짐작 (새 형식에 칸 없음)')
    second = set(pair.values())

    본문 = {'회차': A.get('set'), '제목': '수능 SYNC 파이널 모의고사', '편': '문제', '문항': []}
    for o in A['items']:
        if o['type'] == 'problem':
            q = o['q_number']
            stem = o.get('stem') or ''
            if _pts(o) in (3, '3') and '[3점]' not in stem: stem += ' [3점]'
            m = {'번호': str(q), '발문': stem}
            if q in pair: m = {'번호': str(q), '묶음 지시문': f"[{q}~{pair[q]}] {o.get('stem')}", '발문': None, '배점': '[3점]' if _pts(o) in (3, '3') else None}
            if q in second: m['발문'] = None; m['배점'] = '[3점]' if _pts(o) in (3, '3') else None
            if o.get('chart_image'): m['도표'] = {'이미지': o['chart_image']}
            m['지문'] = _blocks(o)
            if _foot(o): m['각주'] = _foot(o)
            if o.get('choices'): m['선지'] = _ch(o)
        else:
            a, b = o['group_range']
            sub = []
            for p in o['problems']:
                st = p.get('stem') or ''
                if _pts(p, o) in (3, '3') and '[3점]' not in st: st += ' [3점]'
                sub.append({'번호': str(p['q_number']), '발문': st, **({'선지': _ch(p)} if p.get('choices') else {})})
            m = {'번호': f'{a}~{b}', '공통 발문': f'[{a}~{b}] 다음 글을 읽고, 물음에 답하시오.', '지문': _blocks(o), '문항': sub}
            if _foot(o): m['각주'] = _foot(o)
        본문['문항'].append(m)
    if not any(_pts(o) for o in probs):
        note.append('배점(3점) 칸 없음 — 3점 표시 없이 짜임 (원고팀이 넣기로 함 11/24)')

    AQ = {o['q_number']: o for o in probs}
    AQ.update({p['q_number']: p for o in A['items'] if o['type'] == 'set' for p in o['problems']})
    AS = {tuple(o['group_range']): o for o in A['items'] if o['type'] == 'set'}

    def flow(h):
        return {'안내 문구': '이 글의 전체적인 흐름은 다음과 같다.', '흐름표 구분': '▼',
                '흐름표': [{'단계': r['label'], '내용': r['cell'].replace('\n', '<br>') + (' (→ 문맥상 어색)' if r.get('awkward') else '')} for r in h['flow_table']]}

    def solve(h):
        c = {'라벨': '문제 해설', '내용': h.get('explanation') or ''}
        if h.get('flow_table'): c.update(flow(h))
        if h.get('order_table'):
            c['표'] = {'머리글': ['구분', '내용', '주요 단서'], '행': [[r['label'], r['content'], r['clues']] for r in h['order_table']]}
        if h.get('insertion_guide'):
            g = h['insertion_guide']
            c['표'] = {'행': [['주어진 문장', g['given_sentence']], ['주어진 문장의<br>앞뒤 내용 추론', f"(앞) {g['before']}<br>(뒤) {g['after']}"]]}
        return c

    def wrong(h, a):
        it = [{'선지': (f"{C[i]} {a['choices'][i]}" + (f" / {a['choice_translations'][i]}" if a.get('choice_translations') else '')) if a.get('choices') else C[i], '분석': '→ ' + r}
              for i, r in enumerate(h.get('distractor_rationale') or []) if r]
        return [{'라벨': '오답 분석', '항목': it}] if it else []

    def interp(h, pairs):
        c = {'라벨': '해석', '내용': h.get('interpretation') or ''}
        if h.get('summary_interpretation'): c['요약문 해석'] = h['summary_interpretation']
        sh = [f"{C[i]} {a['choice_translations'][i]}" for hh, a in pairs for i, s in enumerate(hh.get('choice_translations_shown') or []) if s and a.get('choice_translations')]
        if sh: c['선지 해석'] = sh
        return c

    def syn(h): return {'라벨': '구문 해설', '항목': [{'행': s.get('line') or '', '문장': s['sentence'], '설명': s['note']} for s in h.get('syntax_notes') or []]}
    def voc(a): return {'라벨': '어휘', '항목': [f'□ {k} {v}' for k, v in (a.get('vocabulary') or {}).items()]}
    def bg(h): return [{'라벨': '배경지식', '제목': h['background'].get('title'), '내용': h['background'].get('text')}] if h.get('background') else []

    해설 = {'회차': H.get('set'), '제목': '수능 SYNC 파이널 모의고사', '편': '정답 및 해설', '정답표': [], '문항': []}
    for h in H['items']:
        if h['type'] == 'problem':
            a = AQ[h['q_number']]
            해설['문항'].append({'머리': {'번호': str(h['q_number']), '정답': _ans(a), '유형': a.get('type_label') or a.get('q_type'), **({'유형코드': a['q_type_code']} if a.get('q_type_code') else {})},
                              '코너': [solve(h), *wrong(h, a), interp(h, [(h, a)]), syn(h), voc(a), *bg(h)]})
        else:
            g = tuple(h['group_range']); s = AS[g]; ps = [(p, AQ[p['q_number']]) for p in h['problems']]
            sol = []
            for p, a in ps:
                x = solve(p); x.pop('라벨'); x['번호'] = str(p['q_number']); sol.append(x)
            해설['문항'].append({'머리': {'번호·정답': [{'번호': str(p['q_number']), '정답': _ans(a)} for p, a in ps], '유형': ps[0][1].get('type_label') or ('단일 장문' if g[1] - g[0] == 1 else '순서 장문')},   # 12/9 교정툴 type_label (세트는 첫 문항 칸)
                              '코너': [{'라벨': '문제 해설', '문항': sol}, interp(h, ps), syn(h), voc(s), *bg(h)]})
    해설['정답표'] = [{'번호': str(q), '정답': _ans(a)} for q, a in sorted(AQ.items())]
    return 본문, 해설, note
