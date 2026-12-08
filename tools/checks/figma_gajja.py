#!/usr/bin/env python3
"""가짜 피그마 내보내기 — 피그마 없이 되읽기를 시험하려고, 플러그인이 만들 '엔진용_시스템시트.json' 을 기본 세팅에서 만든다.

쓰는 법: python3 도구/figma_gajja.py <결과.json> [--서체 '한글 고딕 보통=Pretendard Regular'] [--색 '해설-별색=#e8731a'] [--부품 교사용_체크]
  아무것도 안 고치면 = 피그마에 넣고 그대로 내보낸 것. 고친 칸만 다르게.
"""
import os, sys, json, argparse
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)


import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--서체'); ap.add_argument('--색'); ap.add_argument('--부품')
    a = ap.parse_args()
    s = open(ne_paths.at('도구/figma_plugin/code.js'), encoding='utf-8').read()
    D = json.loads(s[s.index('const DATA = ') + 13:s.index(';\n')])
    styles = [{'name': x['name'], 'font': x['font'], 'size': x['size'], 'lineHeight': {'value': x['lead'], 'unit': 'PIXELS'} if x['lead'] else {'unit': 'AUTO'},
               'letterSpacing': {'value': (x['track'] or 0) / 10, 'unit': 'PERCENT'}, 'underline': x['underline']} for x in D['styles']]
    if a.서체:
        key, fam = a.서체.split('=')
        fam, sty = fam.rsplit(' ', 1)
        for st, x in zip(styles, D['styles']):
            if f"{x['fontRole']} {x['weight']}" == key:
                st['font'] = {'family': fam, 'style': sty}
    colors = [{'name': c['name'], 'rgb': c['rgb'], 'description': c['desc']} for c in D['colors']]
    if a.색:
        n, v = a.색.split('=')
        for c in colors:
            if c['name'] == n: c['rgb'] = v
    comps = []
    for c in D['components']:
        nm = '해설/' if c['쓰는곳'].startswith('해설') else '문제지/'
        nm += c['파일'][:-5]
        nm = {'문제지/지문_상자': '문제지/상자', '문제지/빈칸_밑줄': '문제지/빈칸', '문제지/묶음_지시': '문제지/묶음_지시문', '해설/해설_회_머리': '해설/해설_머리_띠',
              '해설/해설_정답표': '해설/빠른_정답표', '해설/해설_문항_머리': '해설/문항_해설_머리', '해설/해설_칸_제목': '해설/소제목_표시', '문제지/도표_자리': None, '문제지/회_띠': None}.get(nm, nm)
        if not nm:
            continue
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" id="{nm}" width="20" height="10"><rect id="모양/임시" width="20" height="10" fill="none" stroke="#231F20"/></svg>'
        if nm == '문제지/교사용_체크':
            d = 'M0 3.6 L3 7.4 L8.2 0' if a.부품 != '교사용_체크' else 'M0 4 L2.6 7.4 L4 5.6 L8.2 0.6'   # 고친 꼴 = 꺾임 하나 더 (시험)
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" id="{nm}" width="8.2" height="7.4"><path id="모양/체크" d="{d}" fill="none" stroke="#33B3ED" stroke-width="1.2"/></svg>'
        comps.append({'name': nm, 'variant': None, 'w': 8.22 if 'xx' in nm else (8.22 if nm.endswith('체크') else 20), 'h': 7.37 if nm.endswith('체크') else 10, 'svg': svg})
    X = {'꼴': '수능파이널-시스템시트-내보내기/1', '파일': '가짜 (도구/figma_gajja.py)', '만든때': 'test', '세트': D['curSet'], 'styles': styles, 'colors': colors, 'comps': comps}
    json.dump(X, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(a.out, len(styles), len(colors), len(comps))


if __name__ == '__main__':
    main()
