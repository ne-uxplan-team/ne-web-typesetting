#!/usr/bin/env python3
"""IDML 실측 — 풀어 둔 IDML 폴더에서 판형 · 마스터 · 쪽 요소 · 스타일 · 색 · 서체를 재서 JSON 하나로.

쓰는 법:  python3 -I 도구/idml_silcheuk.py <풀어 둔 IDML 폴더> <결과.json>
값은 모두 IDML 원래 단위(pt)와 mm 를 함께 적는다. 좌표는 쪽 왼쪽 위 기준 mm.
"""
import sys, os, re, json, glob
from collections import Counter, defaultdict
import xml.etree.ElementTree as ET

PT2MM = 25.4 / 72


def mm(v):
    return None if v is None else round(float(v) * PT2MM, 2)


def mat(s):
    return [float(x) for x in s.split()] if s else [1, 0, 0, 1, 0, 0]


def mul(a, b):  # a 다음 b (IDML: 점 * a * b)
    return [a[0]*b[0]+a[1]*b[2], a[0]*b[1]+a[1]*b[3],
            a[2]*b[0]+a[3]*b[2], a[2]*b[1]+a[3]*b[3],
            a[4]*b[0]+a[5]*b[2]+b[4], a[4]*b[1]+a[5]*b[3]+b[5]]


def inv(m):
    a, b, c, d, e, f = m
    det = a*d - b*c
    ia, ib, ic, id_ = d/det, -b/det, -c/det, a/det
    return [ia, ib, ic, id_, -(e*ia + f*ic), -(e*ib + f*id_)]


def ap(m, x, y):
    return (x*m[0] + y*m[2] + m[4], x*m[1] + y*m[3] + m[5])


def path_pts(el):
    pts = []
    for pp in el.iter('PathPointType'):
        x, y = pp.get('Anchor').split()
        pts.append((float(x), float(y)))
    return pts


def short(ref):
    if not ref:
        return ref
    return ref.split('/', 1)[1] if '/' in ref else ref


# ---------- 스타일 ----------
PROPS = ['AppliedFont', 'FontStyle', 'PointSize', 'Leading', 'Tracking', 'HorizontalScale', 'VerticalScale',
         'FirstLineIndent', 'LeftIndent', 'RightIndent', 'SpaceBefore', 'SpaceAfter', 'Justification',
         'FillColor', 'FillTint', 'StrokeColor', 'Underline', 'BaselineShift', 'Capitalization', 'Position',
         'KerningMethod', 'AutoLeading', 'LastLineIndent', 'DropCapCharacters', 'DropCapLines',
         'RuleAbove', 'RuleBelow', 'SingleWordJustification', 'Composer', 'GridAlignment',
         'MinimumWordSpacing', 'DesiredWordSpacing', 'MaximumWordSpacing', 'MinimumLetterSpacing',
         'DesiredLetterSpacing', 'MaximumLetterSpacing', 'Hyphenation', 'KeepLinesTogether', 'KeepWithNext',
         'StartParagraph', 'Skew', 'CharacterAlignment', 'TabList', 'BulletsAndNumberingListType', 'AppliedLanguage']


def el_props(el):
    d = {}
    for k in PROPS:
        if el.get(k) is not None:
            d[k] = el.get(k)
    pr = el.find('Properties')
    if pr is not None:
        for k in ('AppliedFont', 'Leading', 'BasedOn'):
            c = pr.find(k)
            if c is not None and c.text:
                d['BasedOn' if k == 'BasedOn' else k] = c.text
        tl = pr.find('TabList')
        if tl is not None:
            tabs = []
            for t in tl.findall('ListItem'):
                pos = t.find('Position')
                al = t.find('Alignment')
                tabs.append({'pos_mm': mm(pos.text) if pos is not None else None,
                             'align': al.text if al is not None else None})
            if tabs:
                d['TabList'] = tabs
    return d


def load_styles(root):
    st = ET.parse(os.path.join(root, 'Resources/Styles.xml')).getroot()
    out = {}
    for kind, tag in (('para', 'ParagraphStyle'), ('char', 'CharacterStyle'), ('obj', 'ObjectStyle'),
                      ('cell', 'CellStyle'), ('table', 'TableStyle')):
        for el in st.iter(tag):
            d = el_props(el)
            out[el.get('Self')] = {'kind': kind, 'name': el.get('Name'), 'own': d,
                                   'based': d.get('BasedOn')}
            if kind == 'obj':
                for k in ('FillColor', 'StrokeColor', 'StrokeWeight', 'FillTint'):
                    if el.get(k):
                        out[el.get('Self')]['own'][k] = el.get(k)
                tfp = el.find('TextFramePreference')
                if tfp is not None:
                    out[el.get('Self')]['own']['TextFramePreference'] = dict(tfp.attrib)
    return out


def resolve(styles, sid, seen=None):
    seen = seen or set()
    s = styles.get(sid)
    if not s or sid in seen:
        return {}
    seen.add(sid)
    base = s['based']
    r = {}
    if base and base in styles:
        r = resolve(styles, base, seen)
    r = dict(r)
    for k, v in s['own'].items():
        if k != 'BasedOn':
            r[k] = v
    return r


# ---------- 쪽 · 요소 ----------
ITEM_TAGS = {'TextFrame', 'Rectangle', 'GraphicLine', 'Oval', 'Polygon', 'Group'}


def walk_items(el, parent_m, out, depth=0):
    for ch in el:
        if ch.tag not in ITEM_TAGS:
            if ch.tag in ('Table',):
                continue
            continue
        m = mul(mat(ch.get('ItemTransform')), parent_m)
        rec = {'tag': ch.tag, 'id': ch.get('Self'), 'depth': depth,
               'layer': ch.get('ItemLayer'), 'story': ch.get('ParentStory'),
               'fill': short(ch.get('FillColor')), 'fill_tint': ch.get('FillTint'),
               'stroke': short(ch.get('StrokeColor')), 'stroke_w': ch.get('StrokeWeight'),
               'stroke_tint': ch.get('StrokeTint'), 'stroke_type': short(ch.get('StrokeType')),
               'obj_style': short(ch.get('AppliedObjectStyle')),
               'corner': ch.get('CornerOption'), 'corner_r': ch.get('CornerRadius'),
               'visible': ch.get('Visible'), 'name': ch.get('Name')}
        pts = path_pts(ch) if ch.tag != 'Group' else []
        if pts:
            tp = [ap(m, x, y) for x, y in pts]
            rec['spread_box'] = [min(p[0] for p in tp), min(p[1] for p in tp),
                                 max(p[0] for p in tp), max(p[1] for p in tp)]
        if ch.tag == 'TextFrame':
            tfp = ch.find('TextFramePreference')
            if tfp is not None:
                rec['cols'] = tfp.get('TextColumnCount')
                rec['col_gutter'] = tfp.get('TextColumnGutter')
                rec['inset'] = tfp.get('InsetSpacing')
                rec['valign'] = tfp.get('VerticalJustification')
            rec['prev'] = ch.get('PreviousTextFrame')
            rec['next'] = ch.get('NextTextFrame')
        for img in ch.iter('Link'):
            rec['link'] = img.get('LinkResourceURI')
            break
        out.append(rec)
        if ch.tag == 'Group':
            walk_items(ch, m, out, depth + 1)
        else:
            # 상자 안에 든 그림 · 그룹(붙여 넣기 안쪽)
            for sub in ch:
                if sub.tag in ITEM_TAGS:
                    walk_items(ch, m, out, depth + 1)
                    break


def page_list(spread_el):
    pages = []
    allp = spread_el.findall('Page')
    for i, p in enumerate(allp):
        gb = [float(x) for x in p.get('GeometricBounds').split()]
        pm = mat(p.get('ItemTransform'))
        mp = p.find('MarginPreference')
        side = ('L' if i == 0 else 'R') if len(allp) == 2 else ''
        pages.append({'name': p.get('Name'), 'side': side, 'self': p.get('Self'), 'master': p.get('AppliedMaster'),
                      'm': pm, 'gb': gb,
                      'margin': dict(mp.attrib) if mp is not None else None})
    return pages


def assign(items, pages):
    """요소 상자의 가운데가 들어가는 쪽에 붙이고 쪽 기준 mm 로."""
    for it in items:
        b = it.get('spread_box')
        if not b:
            continue
        cx, cy = (b[0]+b[2])/2, (b[1]+b[3])/2
        best = None
        for pg in pages:
            im = inv(pg['m'])
            x, y = ap(im, cx, cy)
            gb = pg['gb']
            d = 0 if (gb[1] - 30 <= x <= gb[3] + 30) else min(abs(x-gb[1]), abs(x-gb[3]))
            if best is None or d < best[0]:
                best = (d, pg)
        pg = best[1]
        im = inv(pg['m'])
        x0, y0 = ap(im, b[0], b[1])
        x1, y1 = ap(im, b[2], b[3])
        it['page'] = pg['name']
        it['side'] = pg['side']
        it['box_mm'] = [mm(min(x0, x1)), mm(min(y0, y1)), mm(max(x0, x1)), mm(max(y0, y1))]
        it['wh_mm'] = [round(it['box_mm'][2]-it['box_mm'][0], 2), round(it['box_mm'][3]-it['box_mm'][1], 2)]


# ---------- 이야기(Story) ----------
def story_info(path):
    root = ET.parse(path).getroot()
    story = root.find('Story')
    paras = []  # (단락 스타일, 글)
    char_use = Counter()
    color_use = Counter()
    local_over = Counter()
    for psr in story.iter('ParagraphStyleRange'):
        ps = short(psr.get('AppliedParagraphStyle'))
        txt = []
        for csr in psr.iter('CharacterStyleRange'):
            cs = short(csr.get('AppliedCharacterStyle'))
            t = ''.join((c.text or '') for c in csr.iter('Content'))
            n = len(t)
            char_use[(ps, cs)] += n
            fc = csr.get('FillColor')
            if fc:
                color_use[(short(fc), 'text', ps, cs)] += n
            for k in ('PointSize', 'Leading', 'Tracking', 'FontStyle', 'AppliedFont', 'FillColor',
                      'Underline', 'BaselineShift', 'HorizontalScale'):
                if csr.get(k) is not None:
                    local_over[(ps, k)] += 1
            txt.append(t)
        paras.append((ps, ''.join(txt)))
    tables = len(list(story.iter('Table')))
    cell_fill = Counter(short(c.get('FillColor')) for c in story.iter('Cell') if c.get('FillColor'))
    return {'paras': paras, 'char_use': char_use, 'color_use': color_use,
            'local_over': local_over, 'tables': tables, 'cell_fill': cell_fill}


def main(root, outpath):
    dm = ET.parse(os.path.join(root, 'designmap.xml')).getroot()
    pref = ET.parse(os.path.join(root, 'Resources/Preferences.xml')).getroot()
    dp = pref.find('DocumentPreference')
    doc = {k: dp.get(k) for k in ('PageWidth', 'PageHeight', 'FacingPages', 'DocumentBleedTopOffset',
                                  'DocumentBleedBottomOffset', 'DocumentBleedInsideOrLeftOffset',
                                  'DocumentBleedOutsideOrRightOffset', 'PageBinding')}
    doc['mm'] = {'w': mm(dp.get('PageWidth')), 'h': mm(dp.get('PageHeight')),
                 'bleed': mm(dp.get('DocumentBleedTopOffset'))}
    gp = pref.find('GridPreference')
    if gp is not None:
        doc['baseline_grid'] = {k: gp.get(k) for k in ('BaselineStart', 'BaselineDivision', 'BaselineGridShown',
                                                     'DocumentGridSubdivision', 'BaselineGridRelativeOption')}
    doc['layers'] = [{k: l.get(k) for k in ('Self', 'Name', 'Visible', 'Printable', 'Locked')}
                     for l in dm.findall('Layer')]
    doc['conditions'] = [dict(c.attrib) for c in dm.iter('Condition')]
    doc['condition_sets'] = [dict(c.attrib) for c in dm.iter('ConditionSet')]
    doc['sections'] = [dict(s.attrib) for s in dm.iter('Section')]
    layer_name = {l['Self']: l['Name'] for l in doc['layers']}

    styles = load_styles(root)
    sname = {k: v['name'] for k, v in styles.items()}

    # 색 견본
    gr = ET.parse(os.path.join(root, 'Resources/Graphic.xml')).getroot()
    colors = {}
    for c in gr.iter('Color'):
        colors[c.get('Self')] = {'name': c.get('Name'), 'model': c.get('Model'), 'space': c.get('Space'),
                                 'value': c.get('ColorValue'), 'swatch_visible': c.get('Visible')}
    for t in gr.iter('Tint'):
        colors[t.get('Self')] = {'name': t.get('Name') or t.get('Self'), 'model': 'Tint',
                                 'base': short(t.get('BaseColor')), 'tint': t.get('TintValue')}
    for g in gr.iter('Gradient'):
        colors[g.get('Self')] = {'name': g.get('Name'), 'model': 'Gradient'}
    swatch_short = {short(k): v for k, v in colors.items()}
    strokes = [dict(s.attrib) for s in gr.iter('StrokeStyle')]

    # 서체
    fonts = []
    for fam in ET.parse(os.path.join(root, 'Resources/Fonts.xml')).getroot().iter('FontFamily'):
        for f in fam.findall('Font'):
            fonts.append({'family': fam.get('Name'), 'style': f.get('FontStyleName'),
                          'postscript': f.get('PostScriptName'), 'status': f.get('Status'),
                          'type': f.get('FontType')})

    # 마스터
    masters = {}
    for ms in glob.glob(os.path.join(root, 'MasterSpreads/*.xml')):
        sp = ET.parse(ms).getroot().find('MasterSpread')
        pages = page_list(sp)
        items = []
        walk_items(sp, [1, 0, 0, 1, 0, 0], items)  # 쪽 · 요소 모두 스프레드 안 좌표
        assign(items, pages)
        for it in items:
            it['layer_name'] = layer_name.get(it['layer'])
        masters[sp.get('Self')] = {'name': sp.get('Name'), 'file': os.path.basename(ms),
                                   'pages': [{'name': p['name'], 'side': p['side'], 'margin': p['margin']} for p in pages],
                                   'items': items}

    # 이야기
    stories = {}
    for sf in glob.glob(os.path.join(root, 'Stories/*.xml')):
        sid = os.path.basename(sf)[6:-4]
        stories[sid] = story_info(sf)

    # 쪽
    page_rows = []
    story_pages = defaultdict(set)
    item_color = Counter()
    for spf in [os.path.join(root, s.get('src')) for s in dm.iter('{http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging}Spread')]:
        sp = ET.parse(spf).getroot().find('Spread')
        pages = page_list(sp)
        items = []
        walk_items(sp, [1, 0, 0, 1, 0, 0], items)  # 쪽 · 요소 모두 스프레드 안 좌표
        assign(items, pages)
        for pg in pages:
            mine = [it for it in items if it.get('page') == pg['name'] and it.get('side') == pg['side']]
            for it in mine:
                it['layer_name'] = layer_name.get(it['layer'])
                if it.get('story'):
                    story_pages[it['story']].add(pg['name'])
                for k in ('fill', 'stroke'):
                    if it.get(k) and it[k] not in ('Swatch/None', 'None'):
                        item_color[(it[k], it['tag'] + '.' + k)] += 1
            page_rows.append({'page': pg['name'], 'side': pg['side'], 'master': pg['master'], 'spread': os.path.basename(spf),
                              'margin': pg['margin'], 'items': mine})

    # 스타일 쓰임
    para_count = Counter()
    para_pages = defaultdict(set)
    char_count = Counter()
    char_pages = defaultdict(set)
    char_chars = Counter()
    text_color = Counter()
    local = Counter()
    for sid, s in stories.items():
        pgs = story_pages.get(sid, set())
        for ps, t in s['paras']:
            para_count[ps] += 1
            para_pages[ps] |= pgs
        for (ps, cs), n in s['char_use'].items():
            char_count[cs] += 1
            char_chars[cs] += n
            char_pages[cs] |= pgs
        for k, n in s['color_use'].items():
            text_color[k] += n
        for k, n in s['local_over'].items():
            local[k] += n

    def pnum(x):
        try:
            return int(x)
        except Exception:
            return 9999

    def prange(ps):
        a = sorted(ps, key=pnum)
        return (a[0] + '~' + a[-1]) if a else ''

    style_rows = []
    for sid, s in styles.items():
        if s['kind'] not in ('para', 'char'):
            continue
        used = para_count[short(sid)] if s['kind'] == 'para' else char_count[short(sid)]
        style_rows.append({'id': sid, 'kind': s['kind'], 'name': s['name'], 'based': s['based'],
                           'used_ranges': used,
                           'chars': char_chars[short(sid)] if s['kind'] == 'char' else None,
                           'pages': prange(para_pages[short(sid)] if s['kind'] == 'para' else char_pages[short(sid)]),
                           'n_pages': len(para_pages[short(sid)] if s['kind'] == 'para' else char_pages[short(sid)]),
                           'resolved': resolve(styles, sid)})
    obj_rows = [{'id': k, 'name': v['name'], 'resolved': resolve(styles, k)} for k, v in styles.items() if v['kind'] == 'obj']

    out = {'source': root, 'doc': doc, 'fonts': fonts, 'colors': colors, 'stroke_styles': strokes,
           'masters': masters, 'styles': style_rows, 'object_styles': obj_rows,
           'text_color_use': [{'color': c, 'where': w, 'para': p, 'char': cs, 'chars': n}
                              for (c, w, p, cs), n in text_color.most_common()],
           'item_color_use': [{'color': c, 'where': w, 'count': n} for (c, w), n in item_color.most_common()],
           'local_overrides': [{'para': p, 'prop': k, 'count': n} for (p, k), n in local.most_common(80)],
           'pages': page_rows,
           'story_pages': {k: sorted(v, key=pnum) for k, v in story_pages.items()},
           'story_text': {sid: [[ps, t[:300]] for ps, t in s['paras']] for sid, s in stories.items()},
           'story_tables': {sid: s['tables'] for sid, s in stories.items() if s['tables']},
           'cell_fill': {sid: dict(s['cell_fill']) for sid, s in stories.items() if s['cell_fill']}}
    with open(outpath, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f'{outpath}: 쪽 {len(page_rows)} · 스타일 {len(style_rows)} · 색 {len(colors)} · 서체 {len(fonts)} · 이야기 {len(stories)}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
