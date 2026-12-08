#!/usr/bin/env python3
"""문서 표 채우기 — 문서/*.md 안의 <!--표:이름--> … <!--/표--> 사이를 실측 JSON(_work/실측/)에서 다시 만든다.

쓰는 법: python3 도구/munseo_pyo.py            (문서/ 의 모든 .md)
실측 JSON 은 먼저 만든다: idml_silcheuk.py · pdf_heureum.py · fonts_daeeung.py · seoche_geulja.py
"""
import os, re, json, glob
from collections import defaultdict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
W = ne_paths.at('_work/실측')
MM = 25.4 / 72


def J(n):
    return json.load(open(os.path.join(W, n), encoding='utf-8'))


def f(v, nd=2):
    if v in (None, ''):
        return ''
    try:
        x = float(v)
    except Exception:
        return str(v)
    return ('%.*f' % (nd, x)).rstrip('0').rstrip('.')


def mmv(v):
    return '' if v in (None, '') else f(float(v) * MM)


def short(c):
    if not c:
        return ''
    c = c.split('/', 1)[1] if '/' in c else c
    return c.replace('%3a', ':')


def style_table(src, kind):
    d = J(src + '.json')
    rows = [s for s in d['styles'] if s['kind'] == kind and s['used_ranges'] > 0
            and not s['name'].startswith('$ID/[No')]
    rows.sort(key=lambda s: -s['used_ranges'])
    out = ['| 스타일 (IDML 이름) | 서체 · 굵기 | 크기/행간 pt | 자간 | 장평 | 첫줄 · 왼 들여 mm | 앞 · 뒤 간격 mm | 정렬 | 색 | 쓰임: 범위 수 · 쪽 수 |',
           '|---|---|---|---|---|---|---|---|---|---|']
    for s in rows:
        r = s['resolved']
        font = (r.get('AppliedFont', '') + ' ' + r.get('FontStyle', '')).strip()
        size = f(r.get('PointSize')) + ('/' + f(r.get('Leading')) if r.get('Leading') else '')
        ind = ' · '.join(x for x in (mmv(r.get('FirstLineIndent')), mmv(r.get('LeftIndent'))) if x)
        sp = ' · '.join(x for x in (mmv(r.get('SpaceBefore')) or '0', mmv(r.get('SpaceAfter')) or '0'))
        col = short(r.get('FillColor')) + (f" {f(r.get('FillTint'))}%" if r.get('FillTint') not in (None, '-1', '100') else '')
        extra = []
        if r.get('Underline') == 'true':
            extra.append('밑줄')
        if r.get('BaselineShift') not in (None, '0', '-0'):
            extra.append('기준선 ' + f(r.get('BaselineShift')) + 'pt')
        name = s['name'].replace('|', '/') + (' (' + ', '.join(extra) + ')' if extra else '')
        out.append(f"| {name} | {font} | {size} | {f(r.get('Tracking'))} | {f(r.get('HorizontalScale'))} | {ind} | {sp} | "
                   f"{(r.get('Justification') or '').replace('Align', '').replace('Justified', 'J')} | {col} | {s['used_ranges']} · {s['n_pages']} |")
    return '\n'.join(out)


def color_table(src):
    d = J(src + '.json')
    by_style = defaultdict(list)
    for s in d['styles']:
        if s['used_ranges'] > 0 and s['resolved'].get('FillColor'):
            by_style[short(s['resolved']['FillColor'])].append(s['name'])
    local = defaultdict(int)
    for r in d['text_color_use']:
        local[r['color']] += r['chars']
    items = defaultdict(list)
    for r in d['item_color_use']:
        items[r['color']].append(f"{r['where']} {r['count']}")
    out = ['| 색 견본 | 종류 | CMYK | 단락 · 문자 스타일 색 | 글자에 직접 (자) | 쪽 위 요소 (개) |', '|---|---|---|---|---|---|']
    for k, c in d['colors'].items():
        sk = short(k)
        if c['model'] in ('Gradient',) or c.get('name') in ('$ID/', '') or c.get('swatch_visible') == 'false':
            continue
        val = c.get('value') or (f"{c.get('base')} {c.get('tint')}%" if c['model'] == 'Tint' else '')
        val = ' '.join(f(x, 1) for x in val.split()) if c.get('value') else val
        out.append(f"| {c['name']} | {c['model']} | {val} | {', '.join(by_style.get(sk, []))} | {local.get(sk, '') or ''} | {', '.join(items.get(sk, []))} |")
    return '\n'.join(out)


def font_table():
    d = J('서체대응.json')
    agg = defaultdict(lambda: {'내지': 0, '정답': 0, 'files': [], 'family': None, 'style': None})
    for r in d['used']:
        a = agg[r['ps']]
        a['내지' if '내지' in r['pdf'] else '정답'] += r['chars']
        a['files'] = a['files'] or r['files']
        a['family'] = a['family'] or r['family']
        a['style'] = a['style'] or r['style']
    out = ['| PDF 서체 (PostScript) | 서체 이름 (파일 안 이름표) | Document fonts 파일 | 글자 수: 문제지 · 해설 |', '|---|---|---|---|']
    for ps, a in sorted(agg.items(), key=lambda kv: -(kv[1]['내지'] + kv[1]['정답'])):
        fl = ', '.join(a['files'][:1]) if a['files'] else '**없음**'
        if ps.endswith('-Bold') and a['files'] and 'Obl' in a['files'][0]:
            fl = '**없음** (앞이름 맞춤으로 BoldObl 이 잡힘 — 정확한 파일 아님)'
        out.append(f"| {ps} | {(a['family'] or '') + ' ' + (a['style'] or '')} | {fl} | {a['내지']} · {a['정답']} |")
    return '\n'.join(out)


def flow_pages(book, a, z):
    d = J(f'흐름_{book}.json')
    out = ['| 쪽 | 회 안 | 왼단 문항 (유형) | 오른단 문항 (유형) | 묶음 지시 | 지면 유형 |', '|---|---|---|---|---|---|']
    first = None
    for p in d['pages']:
        if not (a <= p['page'] <= z):
            continue
        first = first or p['page']
        L = ', '.join(f"{q['q']} ({q['type']})" for q in p['qs'] if q['col'] == 'L')
        R = ', '.join(f"{q['q']} ({q['type']})" for q in p['qs'] if q['col'] == 'R')
        B = ', '.join(f"[{b['from']}~{b['to']}] {b['col']}" for b in p['bundles'])
        n = len(p['qs'])
        kinds = set(q['type'] for q in p['qs'])
        if not p['qs']:
            t = '회 표지'
        elif any(q.get('bundle') in ('41~42', '43~45') for q in p['qs']):
            t = '장문 묶음 ' + ('[41~42]' if any(q['q'] == 41 for q in p['qs']) else '[43~45]') + ' — 왼단 지문 · 오른단 문항'
        elif n == 3:
            t = '1지문1문항 ×3'
        else:
            t = '1지문1문항 ×%d' % n
        for k in ('도표', '안내문', '빈칸', '순서', '삽입', '요약'):
            if k in kinds:
                t += ' · ' + k
        inner = p.get('inner_page') or ('표지' if not p['qs'] else p['page'] - first + 1)
        out.append(f"| {p['page']} | {inner} | {L} | {R} | {B} | {t} |")
    return '\n'.join(out)


def flow_summary(book):
    d = J(f'흐름_{book}.json')
    hoe = defaultdict(list)
    for p in d['pages']:
        if p['hoe']:
            hoe[p['hoe']].append(p)
    out = ['| 회 | 시작 쪽 | 끝 쪽 | 쪽 수 | 문항 | 정답 및 해설 p. |', '|---|---|---|---|---|---|']
    for h, ps in sorted(hoe.items()):
        qp = [p for p in ps if p['qs']]
        a = ps[0]['page']
        z = qp[-1]['page']
        qs = [q['q'] for p in qp for q in p['qs']]
        ref = ', '.join(str(p['answer_ref']) for p in ps if p['answer_ref'])
        out.append(f"| {h:02d}회 | {a} | {z} | {z - a + 1} | {len(qs)} ({min(qs)}~{max(qs)}) | {ref} |")
    return '\n'.join(out)


def flow_same(book):
    d = J(f'흐름_{book}.json')
    first = {}
    for p in d['pages']:
        if p['hoe'] and p['hoe'] not in first:
            first[p['hoe']] = p['page']
    pos = defaultdict(Counter)
    for p in d['pages']:
        for q in p['qs']:
            pos[q['q']][(p['page'] - first[p['hoe']] + 1, q['col'])] += 1
    nh = len(first)
    out = ['| 문항 | 가장 많은 자리 (회 안 쪽 · 단) | 그 자리 회 수 / %d | 다른 자리 |' % nh, '|---|---|---|---|']
    same = tot = 0
    for q in sorted(pos):
        (k, n), *rest = pos[q].most_common()
        same += n
        tot += sum(pos[q].values())
        out.append(f"| {q} | {k[0]}쪽 {'왼' if k[1] == 'L' else '오른'}단 | {n} | {', '.join(f'{a}쪽 {b} ×{c}' for (a, b), c in rest)} |")
    out.append(f"| **합** | | **{same} / {tot} = {same / tot * 100:.1f}%** | |")
    return '\n'.join(out)


def glyph_table():
    d = J('서체글자.json')
    out = ['| 서체 역할 | 1회 글자 (종 · 자) | 후보 | 라이선스 | 빠지는 글자 |', '|---|---|---|---|---|']
    for r, row in d['roles'].items():
        for c in row['candidates']:
            miss = '파일 없음' if c.get('missing_file') else (
                '없음 ✔' if not c['n_missing'] else ' '.join(f"{m['ch']} {m['U']} ×{m['count']}" for m in c['missing']))
            out.append(f"| {r} | {row['n_kinds']} · {row['n_chars']} | {c['name']} | {c['license']} | {miss} |")
    return '\n'.join(out)


def role_table():
    d = json.load(open(ne_paths.at('포맷/기본_SYNC/스타일.json'), encoding='utf-8'))['역할']
    out = ['| 묶음 | 역할 (우리 이름) | 종류 | SYNC 스타일 이름 | 서체역할 · 굵기 | 크기/행간 | 색역할 |', '|---|---|---|---|---|---|---|']
    for k, v in d.items():
        src = re.search(r"'([^']+)'", v.get('_출처', ''))
        out.append(f"| {v.get('묶음', '')} | {k} | {v.get('종류', '')} | {src.group(1) if src else '(스타일 없음 — PDF 측정)'} | "
                   f"{v.get('서체역할', '')} {v.get('굵기', '')} | {v.get('크기', '')}{'/' + str(v['행간']) if v.get('행간') else ''} | {v.get('색역할', '')} |")
    return '\n'.join(out)


def set_table():
    d = J('세트비교.json')
    out = ['| 세트 | 문제지 쪽 (원본 13 + 표지 1) | 문제지 영어 줄 % | 문제지 한글 줄 % | 해설 쪽 (원본 11) | 해설 영어 % | 해설 한글 % | 넘침 경고 | 빠진 글자 (원문자 · 기호 포함) | 라이선스 · 공유 |',
           '|---|---|---|---|---|---|---|---|---|---|']
    for r in d:
        miss = ', '.join(f'{k}: {v}' for k, v in r['빠진글자'].items()) or '없음 ✔'
        out.append(f"| **{r['이름']}** | {r['문제지_쪽']} | {r['문제지_영어%']} | {r['문제지_한글%']} | {r['해설_쪽']} | {r['해설_영어%']} | {r['해설_한글%']} | "
                   f"{r['문제지_경고'] + r['해설_경고']} | {miss} | {r['라이선스'][:90]}{'…' if len(r['라이선스']) > 90 else ''}{'' if r['공유'] else ' **⚠ PDF 공유 금지**'} |")
    return '\n'.join(out)


TABLES = {
    '세트비교': set_table,
    '역할대응': role_table,
    '스타일_내지_단락': lambda: style_table('내지', 'para'),
    '스타일_내지_문자': lambda: style_table('내지', 'char'),
    '스타일_정답_단락': lambda: style_table('정답', 'para'),
    '스타일_정답_문자': lambda: style_table('정답', 'char'),
    '색_내지': lambda: color_table('내지'),
    '색_정답': lambda: color_table('정답'),
    '서체': font_table,
    '흐름_sync_1회': lambda: flow_pages('sync', 6, 18),
    '흐름_cedu_1회': lambda: flow_pages('cedu', 9, 22),
    '흐름_sync_15회': lambda: flow_summary('sync'),
    '흐름_cedu_회': lambda: flow_summary('cedu'),
    '같은자리_sync': lambda: flow_same('sync'),
    '같은자리_cedu': lambda: flow_same('cedu'),
    '서체_글자': glyph_table,
}


def main():
    for md in glob.glob(ne_paths.at('문서/*.md')):
        s = open(md, encoding='utf-8').read()
        n = 0

        def rep(m):
            nonlocal n
            n += 1
            return f"<!--표:{m.group(1)}-->\n{TABLES[m.group(1)]()}\n<!--/표-->"
        s2 = re.sub(r'<!--표:(\w+)-->.*?<!--/표-->', rep, s, flags=re.S)
        if n:
            open(md, 'w', encoding='utf-8').write(s2)
            print(os.path.basename(md), '표', n)


if __name__ == '__main__':
    main()
