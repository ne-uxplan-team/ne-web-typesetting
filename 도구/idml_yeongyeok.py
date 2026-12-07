#!/usr/bin/env python3
"""IDML 영역 — 펼침면 XML 의 개체마다 쪽 안 자리 (mm) 를 낸다 (변환 행렬을 겹쳐 풀어서). 피그마 판 오른쪽 지면의 번호 영역을 IDML 값으로 (2026-11-18).

쓰는 법: python3 도구/idml_yeongyeok.py <풀어 둔 IDML 폴더> [결과.json]
결과: {쪽 이름: [{id, 종류, 레이어, 개체스타일, 글 (이야기 앞 40자), 단락스타일 (첫), mm: [x0, y0, x1, y1]}]} — 쪽 왼쪽 위 기준 mm.
인쇄 안 하는 레이어 (메모) 개체도 넣되 '레이어' 로 가름.
"""
import os, sys, re, json, glob
import xml.etree.ElementTree as ET

PT = 25.4 / 72
KINDS = {'Rectangle', 'TextFrame', 'Polygon', 'GraphicLine', 'Oval', 'Group'}


def mat(s):
    a = [float(x) for x in (s or '1 0 0 1 0 0').split()]
    return a


def mul(m, n):                                                        # m ∘ n (n 먼저)
    a, b, c, d, e, f = m; A, B, C, D, E, F = n
    return [a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f]


def ap(m, x, y):
    a, b, c, d, e, f = m
    return a * x + c * y + e, b * x + d * y + f


def stories(root):
    out = {}
    for p in glob.glob(os.path.join(root, 'Stories', '*.xml')):
        x = ET.parse(p).getroot()
        for st in x.iter('Story'):
            txt = ''.join(c.text or '' for c in st.iter('Content'))
            ps = next((e.get('AppliedParagraphStyle') for e in st.iter('ParagraphStyleRange')), '')
            cs = [e.get('AppliedCharacterStyle') for e in st.iter('CharacterStyleRange')]
            out[st.get('Self')] = {'글': txt[:60], '단락스타일': (ps or '').split('/')[-1], '문자스타일': sorted({(c or '').split('/')[-1] for c in cs} - {'$ID', '[No character style]', ''})[:4]}
    return out


def layers(root):
    x = ET.parse(os.path.join(root, 'designmap.xml')).getroot()
    return {l.get('Self'): (l.get('Name'), l.get('Printable') != 'false') for l in x.iter('{*}Layer')} | {l.get('Self'): (l.get('Name'), l.get('Printable') != 'false') for l in x.iter('Layer')}


def run(root):
    S, LY = stories(root), layers(root)
    pages = {}
    for sp in sorted(glob.glob(os.path.join(root, 'Spreads', '*.xml'))):
        x = ET.parse(sp).getroot().find('Spread')
        M0 = mat(x.get('ItemTransform'))
        P = []
        for pg in x.findall('Page'):
            gb = [float(v) for v in pg.get('GeometricBounds').split()]       # y0 x0 y1 x1 (쪽 안)
            m = mul(M0, mat(pg.get('ItemTransform')))
            (X0, Y0), (X1, Y1) = ap(m, gb[1], gb[0]), ap(m, gb[3], gb[2])
            P.append((pg.get('Name'), min(X0, X1), min(Y0, Y1), max(X0, X1), max(Y0, Y1)))
            pages.setdefault(pg.get('Name'), [])
        def walk(el, M, layer):
            for ch in el:
                tag = ch.tag
                if tag not in KINDS: continue
                m = mul(M, mat(ch.get('ItemTransform')))
                lay = ch.get('ItemLayer') or layer
                pts = [ap(m, *map(float, a.get('Anchor').split())) for a in ch.iter('PathPointType')] if tag != 'Group' else []
                if tag == 'Group':
                    walk(ch, m, lay)
                    sub = [it for it in ch.iter() if it.tag in KINDS - {'Group'}]
                    pts = []
                    for it in sub:                                      # 묶음 테 = 안 개체 모두 (변환은 아래 재귀에서 이미 — 여기선 대략 다시)
                        pass
                if not pts and tag != 'Group': continue
                if tag == 'Group':
                    kids = [r for r in pages_tmp if r['_부모'] == ch.get('Self')]
                    continue
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
                pg = next((p for p in P if p[1] <= cx <= p[3] and p[2] <= cy <= p[4]), None)
                if not pg: continue
                st = S.get(ch.get('ParentStory') or '', {})
                ln, pr = LY.get(lay, ('?', True))
                pages[pg[0]].append({'id': ch.get('Self'), '종류': tag, '레이어': ln, '인쇄': pr, '개체스타일': (ch.get('AppliedObjectStyle') or '').split('/')[-1],
                                     '글': st.get('글', ''), '단락스타일': st.get('단락스타일', ''), '문자스타일': st.get('문자스타일', []),
                                     'mm': [round((min(xs) - pg[1]) * PT, 2), round((min(ys) - pg[2]) * PT, 2), round((max(xs) - pg[1]) * PT, 2), round((max(ys) - pg[2]) * PT, 2)],
                                     '묶음': [a.get('Self') for a in []]})
        pages_tmp = []
        walk(x, M0, None)
    return pages


def group_bounds(root, gid):
    """묶음 (Group) 테 = 안 개체 테 합 — run() 결과에서 그 묶음 안 id 를 모아"""
    return None


if __name__ == '__main__':
    out = run(sys.argv[1])
    if len(sys.argv) > 2:
        json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k, v in out.items():
        print(k, len(v), '개체 (인쇄', sum(1 for x in v if x['인쇄']), ')')
