#!/usr/bin/env python3
"""원고 약속 suneung-1.0 → BB 꼴 (지금 엔진 heullim.js 입력) — 맞춤 다리 (2026-11-16, E 에서 고침)

입구는 한 곳: `python3 만들기/pdf_bb.py --본문 <본문.json> --해설 <정답 및 해설.json>`
    원고팀 JSON → 만들기/suneung_ipgu.py (원고 입구 · 검사) → suneung-1.0 패킷 (_work/원고/FINAL_<회>.suneung.json, 원고 약속 정본)
               → 이 파일 to_bb() → _work/원고/BB_FINAL_<회>.json (엔진 입력)
엔진이 suneung-1.0 을 바로 읽게 되면 (12월 흘리기 합치기 — 결정.md) 이 다리는 지움.

임시 (확인 필요 — 문서/원고팀_요청.md):
- 빈칸 길이: 밑줄 글자 수 → mm (BLANK_MM). 요약문 (A)(B) = 25 mm (SYNC 40번 실측과 같음)
- 25번 도표: 그림이 없으면 그림 자리만 (SYNC 그림 자리 89.4 × 68.6 mm)
- 하이라이트 (원고 <mark>): 해설 2도라 하늘색 못 씀 → 해설-별색-20 하이라이트 (엔진 굵은 밑줄 = 형광펜)
- 해설 '표' · '흐름표' · 오답 '항목': 표 부품이 아직 없어 줄글 단락으로
"""
CIRC = '①②③④⑤'
FIGURE = {'w': 89.4, 'h': 68.6}                                         # SYNC 1회 25번 그림 자리 (pdf_bb.py 실측)
KKUM = {'밑줄': 'u', '굵게': 'b', '기울임': 'i', '하이라이트': 'mark'}
KIND = {'제목': '제목', '글': '들여쓰기', '줄글': '문단'}


def BLANK_MM(n):                                                        # 밑줄 글자 수 → 빈칸 길이 (임시: SYNC 31번 30 mm 기준)
    return max(25.0, min(60.0, round(n * 2.6, 1)))


def 풀기(x):
    """부품 안 글 조각 목록 [{t, 꾸밈}] → BB runs (깊이 상관없이)"""
    if isinstance(x, list):
        if x and all(isinstance(p, dict) and ('t' in p or '빈칸' in p) for p in x):
            return runs(x)
        return [풀기(v) for v in x]
    if isinstance(x, dict):
        return {k: 풀기(v) for k, v in x.items()}
    return x


def runs(ps):
    out = []
    for p in ps or []:
        if '빈칸' in p:
            b = p['빈칸']
            out.append({'blank': 25.0, 'label': b['이름']} if b.get('이름') else {'blank': BLANK_MM(b.get('밑줄') or 10)})
            continue
        r = {'text': p['t']}
        for k in p.get('꾸밈', []):
            r[KKUM[k]] = True
        out.append(r)
    return out


def passage(조각):
    out, bid = [], 0
    for c in 조각:
        if c['종류'] == '줄':
            if c['꼴'] == '순서':                                         # (A)(B)… 단락 — 이름 + 여기까지 들여쓰기
                out.append({'kind': '문단', 'runs': [{'text': c['표'] + ' '}, {'here': True}] + runs(c['글'])})
            elif c['꼴'] == '표':                                          # 안내문 표 (<table>) — 머리행 · 칸마다 runs
                rows = [[runs(x) for x in r] for r in c['표']['행']]
                flat = [y for i, r in enumerate(rows) for y in ([{'text': '\n'}] if i else []) + [z for j, x in enumerate(r) for z in ([{'text': ' / '}] if j else []) + x]]
                out.append({'kind': '표', '머리': c['표']['머리'], 'rows': rows, 'runs': flat})   # runs = 줄글로 이은 것 (교정 목록 · 표를 모르는 곳)
            else:
                out.append({'kind': KIND[c['꼴']], 'runs': runs(c['글'])})
        elif c['종류'] == '상자':
            for r in c['줄']:
                out.append({'kind': KIND[r['꼴']], 'runs': runs(r['글']), 'box': c['내용'], 'box_id': bid})
            bid += 1
    return out


def to_bb(P):
    unc = list(P['경고'])
    items, groups = [], []
    for g in P['묶음']:
        a, b = g['범위']
        groups.append({'id': f"FINAL{P['회']:02d}-G{a}-{b}", 'from': a, 'to': b, 'stem': runs(g['지시']),
                       'passage': passage(g.get('조각', [])), 'footnotes': [runs(c['글']) for c in g.get('조각', []) if c['종류'] == '주석']})
    for i in P['문항']:
        q = int(i['번호'])
        o = {'id': f"FINAL{P['회']:02d}-{q}", 'q_number': q, 'stem': runs(i['발문조각']), 'passage': passage(i['조각']),
             'choices': [{'label': CIRC.index(c['번호']) + 1, 'runs': runs(c['조각'])} for c in i['선택지']],
             'footnotes': [runs(c['글']) for c in i['조각'] if c['종류'] == '주석'], 'points': i['배점']}
        if i.get('묶음'):
            o['group_ref'] = f"FINAL{P['회']:02d}-G{i['묶음'].replace('~', '-')}"
        fig = next((c for c in i['조각'] if c['종류'] == '도표'), None)
        if fig:
            o['figure'] = {'src': fig['그림'] if fig['있음'] else None, '원고_이미지': fig['그림'], **FIGURE}
        o['answer'] = CIRC.index(i['정답']) + 1 if i.get('정답') else None
        if i.get('유형'):
            o['type_tag'], o['유형코드'] = i['유형']['이름'], i['유형']['코드']
        h = i.get('해설') or {}
        if h.get('머리정답'):
            o['해설정답'] = CIRC.index(h['머리정답']) + 1
        if '코너' in h:
            ex = {}
            for c in h['코너']:
                ex.setdefault(c['라벨'], []).extend({'runs': runs(p)} for p in c['문단'])
                if set(c['꼴']) & {'표', '흐름표'}:
                    unc.append(f"{q}번 해설 {'/'.join(sorted(set(c['꼴']) & {'표', '흐름표'}))} → 줄글 (표 부품 없음)")
            o['explanation'] = ex
            o['explanation_parts'] = [{'라벨': c['라벨'], '부품': 풀기(c.get('부품') or [])} for c in h['코너']]   # 해설 디자인틀 1차 — 부품 그대로 (2026-11-20)
        elif '같이' in h:
            o['explanation'] = {'_같이': h['같이']}
        if not o['choices']:
            o['choices_in'] = 'passage'
        items.append(o)
    nums = sorted(int(i['번호']) for i in P['문항'])
    heads = sorted(int(i['번호']) for i in P['문항'] if i.get('해설'))
    return {'schema_version': 0, 'artifact': f"FINAL_set{P['회']:02d}_packet", 'extraction_mode': f"json → {P['계약']} → BB (만들기/suneung_ipgu.py · json_bb.py)",
            'source': P['출처'], 'set': P['회'], '회차': P['회차'], '계약': P['계약'], '원고검사': P['검사'], 'groups': groups, 'items': items,
            'answer_key': {k: CIRC.index(v) + 1 for k, v in P['정답표'].items()},
            'scope': {'item_count': len(items), 'group_count': len(groups), 'answer_count': len(P['정답표']),
                      '번호_본문': nums, '번호_해설': heads, '번호_정답표': sorted(int(k) for k in P['정답표'])},
            'uncertainties': list(dict.fromkeys(unc))}
