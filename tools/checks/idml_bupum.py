#!/usr/bin/env python3
"""부품 치수 — IDML 이야기(Story) 안에 박힌 틀(지문 상자 · 이메일 틀 · 도표 등)을 담은 단락 스타일별로 잰다.

쓰는 법: python3 도구/idml_bupum.py <풀어 둔 IDML 폴더> <결과.json>
치수는 틀 자기 좌표(PathPoint) 상자 × ItemTransform 배율 (mm). 같은 꼴은 묶어 셈.
"""
import sys, os, glob, json
from collections import Counter, defaultdict
import xml.etree.ElementTree as ET

PT2MM = 25.4 / 72
TAGS = ('TextFrame', 'Rectangle', 'GraphicLine', 'Polygon', 'Oval', 'Group')


def short(r):
    return r.split('/', 1)[1] if r and '/' in r else r


def size(el):
    pts = [tuple(map(float, p.get('Anchor').split())) for p in el.iter('PathPointType')]
    if not pts:
        return None
    m = [float(x) for x in (el.get('ItemTransform') or '1 0 0 1 0 0').split()]
    w = (max(p[0] for p in pts) - min(p[0] for p in pts)) * abs(m[0])
    h = (max(p[1] for p in pts) - min(p[1] for p in pts)) * abs(m[3])
    return round(w * PT2MM, 1), round(h * PT2MM, 1)


def main(root, out):
    stat = defaultdict(Counter)
    first_text = {}
    for sf in glob.glob(os.path.join(root, 'Stories/*.xml')):
        st = ET.parse(sf).getroot().find('Story')
        for psr in st.iter('ParagraphStyleRange'):
            ps = short(psr.get('AppliedParagraphStyle'))
            for csr in psr.findall('CharacterStyleRange'):
                for el in csr:
                    if el.tag not in TAGS:
                        continue
                    sz = size(el) if el.tag != 'Group' else None
                    if el.tag == 'Group':
                        kids = [k for k in el if k.tag in TAGS]
                        sz = max((size(k) or (0, 0) for k in kids), default=None)
                    tfp = el.find('TextFramePreference')
                    key = (ps, el.tag, sz, short(el.get('StrokeColor')), el.get('StrokeWeight'),
                           short(el.get('FillColor')), el.get('CornerOption') or '', el.get('CornerRadius') or '',
                           short(el.get('AppliedObjectStyle')),
                           tfp.get('InsetSpacing') if tfp is not None else '')
                    stat[ps][key] += 1
    rows = []
    for ps, c in stat.items():
        for k, n in c.most_common(6):
            rows.append({'para': k[0], 'tag': k[1], 'wh_mm': k[2], 'stroke': k[3], 'stroke_w': k[4], 'fill': k[5],
                         'corner': k[6], 'corner_r': k[7], 'obj_style': k[8], 'inset_pt': k[9], 'count': n})
    rows.sort(key=lambda r: (-sum(stat[r['para']].values()), -r['count']))
    json.dump(rows, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for r in rows:
        print(r)


if __name__ == '__main__':
    main(*sys.argv[1:])
