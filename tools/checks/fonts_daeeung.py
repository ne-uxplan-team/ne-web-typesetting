#!/usr/bin/env python3
"""서체 대응 — PDF 에 박힌 서체(PostScript 이름) ↔ Document fonts 파일 ↔ IDML Fonts.xml.

쓰는 법: python3 도구/fonts_daeeung.py <Document fonts 폴더> <결과.json> <PDF> [<PDF> ...]
"""
import sys, os, re, json, glob
from collections import Counter
import fitz
from fontTools.ttLib import TTFont, TTCollection


def file_names(path):
    out = []
    try:
        fonts = TTCollection(path).fonts if path.lower().endswith('.ttc') else [TTFont(path, lazy=True)]
    except Exception as e:
        return [{'error': str(e)}]
    for f in fonts:
        n = f['name']
        g = lambda i: (n.getDebugName(i) or '')
        out.append({'ps': g(6), 'family': g(1), 'style': g(2), 'full': g(4), 'typo_family': g(16), 'typo_style': g(17),
                    'glyphs': len(f.getGlyphOrder())})
    return out


def main(fdir, out, *pdfs):
    files = {}
    for p in sorted(glob.glob(os.path.join(fdir, '*'))):
        if os.path.splitext(p)[1].lower() in ('.otf', '.ttf', '.ttc'):
            for r in file_names(p):
                files.setdefault(r.get('ps'), []).append({'file': os.path.basename(p), **r})
    used = Counter()
    for pdf in pdfs:
        d = fitz.open(pdf)
        for pg in d:
            for b in pg.get_text('dict')['blocks']:
                for l in b.get('lines', []):
                    for s in l['spans']:
                        used[(os.path.basename(pdf), re.sub(r'^[A-Z]{6}\+', '', s['font']))] += len(s['text'])
    rows = []
    for (pdf, ps), n in sorted(used.items(), key=lambda kv: -kv[1]):
        hit = files.get(ps)
        if not hit:  # PyMuPDF 는 이름을 줄여 줄 때가 있음 — 앞부분으로 찾기
            hit = [v for k, vs in files.items() if k and (k.startswith(ps) or ps.startswith(k)) for v in vs]
        rows.append({'pdf': pdf, 'ps': ps, 'chars': n, 'files': [h['file'] for h in hit] if hit else [],
                     'family': hit[0]['family'] if hit else None, 'style': hit[0]['style'] if hit else None})
    json.dump({'files': files, 'used': rows}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for r in rows:
        print(f"{r['pdf'][-14:]:14} {r['ps']:34} {r['chars']:7}  {r['family'] or '-'} {r['style'] or ''}  {r['files'][:2]}")


if __name__ == '__main__':
    main(*sys.argv[1:])
