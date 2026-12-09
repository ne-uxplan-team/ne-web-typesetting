#!/usr/bin/env python3
"""서체 세트 비교 — 세트마다 SYNC 1회 문제지 · 해설을 찍어 쪽 수 · 줄 나눔 % · 경고 · 빠진 글자 · 라이선스 표 + 첫 펼침 나란히 그림.

쓰는 법: python3 도구/seoche_set_bigyo.py [A B C]   → 문서/서체세트_비교.md 의 <!--표:세트비교--> (munseo_pyo 가 채움) 재료 _work/실측/세트비교.json
                                                     + _work/그림/세트비교_첫쪽.png (원본 | A | B | C)
"""
import os, sys, json, subprocess, re
import fitz
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('만들기')); import format_dir as _FD
BUILD = f'편집기/포맷/기본_SYNC/권_{_FD.name()}'                 # 권 포맷마다 만든 파일 (2026-11-17)
SRC = ne_paths.at('자료/SYNC_원본/독해15회/PDF/내지P/인쇄용/수능 SYNC 실전 독해 모의고사 15회_')
MM = 72 / 25.4
sys.path.insert(0, ne_paths.at('도구'))


def run(*a, env=None):
    return subprocess.run(a, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8', **(env or {})}).stdout


def pct(out):
    m = re.search(r'= ([\d.]+)%', out.splitlines()[-1]) if out.strip() else None
    return float(m.group(1)) if m else None


def missing_glyphs(sid):
    """1회 글자(서체 역할별, seoche_geulja 의 원본 서체 → 역할) × 그 세트 서체 파일 글자표"""
    import seoche_geulja as G
    chars = G.collect()
    old2new = {'영어 본문': '영문 본문', '숫자': '번호', '영어 고딕': '영문 고딕', '원문자': '원문자', '한글 명조': '한글 명조', '한글 고딕': '한글 고딕'}
    L = json.load(open(ne_paths.at(BUILD + '/세트.json'), encoding='utf-8'))
    S = next(x for x in L['세트'] if x['id'] == sid)
    T = json.load(open(ne_paths.at(f'{BUILD}/세트_{sid}/template.json'), encoding='utf-8'))
    out = {}
    for role, cs in chars.items():
        nr = old2new.get(role)
        if not nr:
            continue
        key = f'{nr} 보통'
        d = T['서체'].get(key)
        if not d:
            continue
        files = [d['파일']] + [p['파일'] for p in d.get('합성', [])]
        cmaps = [TTFont(ne_paths.at(BUILD + '/fonts', f), lazy=True).getBestCmap() for f in files]
        miss = [c for c in cs if not any(ord(c) in cm for cm in cmaps)]
        if miss:
            out[nr] = ''.join(sorted(miss))
    return out


def main(sets):
    res = []
    L = json.load(open(ne_paths.at(BUILD + '/세트.json'), encoding='utf-8'))
    for sid in sets:
        info = next(x for x in L['세트'] if x['id'] == sid)
        row = {'세트': sid, '이름': info['이름'], '라이선스': info['라이선스'], '공유': info['공유']}
        for pan, a in (('문제지', ('6', '2', '13')), ('해설', ('2', '1', '11'))):
            pdf = f'_work/조판/세트{sid}_{pan}_01.pdf'
            r = {} if os.environ.get('표만') else json.loads(run(sys.executable, ne_paths.at('편집기/serve.py'), '--pdf', pan, pdf, '--세트', sid, '--원고', '_work/원고/BB_SYNC_01.json') or '{}')   # SYNC 원본과 견주는 시험 — SYNC 원고로
            if os.environ.get('표만'):
                old = next((x for x in json.load(open(ne_paths.at('_work/실측/세트비교.json'), encoding='utf-8')) if x['세트'] == sid), {})
                r = {'쪽수': old.get(f'{pan}_쪽'), '경고': [0] * (old.get(f'{pan}_경고') or 0)}
            row[f'{pan}_쪽'] = r.get('쪽수')
            row[f'{pan}_경고'] = len(r.get('경고', []))
            row[f'{pan}_영어%'] = pct(run(sys.executable, ne_paths.at('도구/juldaejo.py'), pan, pdf, *a))
            row[f'{pan}_한글%'] = pct(run(sys.executable, ne_paths.at('도구/juldaejo.py'), pan, pdf, *a, env={'JUL_KO': '1'}))
        row['빠진글자'] = missing_glyphs(sid)
        res.append(row)
        print(row)
    json.dump(res, open(ne_paths.at('_work/실측/세트비교.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # 첫 펼침 나란히 (원본 6 · 7쪽 | 세트마다 우리 2 · 3째) — 그림은 git 밖
    S = fitz.open(SRC + '내지(최종)학생용.pdf')
    pix = [('SYNC original', [S[5].get_pixmap(dpi=45, clip=S[5].trimbox), S[6].get_pixmap(dpi=45, clip=S[6].trimbox)])]
    for sid in sets:
        O = fitz.open(f'{ROOT}/_work/조판/세트{sid}_문제지_01.pdf')
        cl = lambda pg: fitz.Rect(pg.rect.x0 + 3 * MM, pg.rect.y0 + 3 * MM, pg.rect.x1 - 3 * MM, pg.rect.y1 - 3 * MM)
        pix.append((f'set {sid}', [O[i].get_pixmap(dpi=45, clip=cl(O[i])) for i in (1, 2)]))
    W, H, G = pix[0][1][0].width, pix[0][1][0].height, 10
    doc = fitz.open(); pg = doc.new_page(width=(W * 2 + G) * 2 + G * 3, height=(H + 24) * 2 + G)
    for k, (lab, ps) in enumerate(pix):
        x0 = G + (k % 2) * (W * 2 + G * 2); y0 = (k // 2) * (H + 24 + G)
        pg.insert_text((x0, y0 + 16), lab, fontsize=12, fontname='helv')
        for j, p in enumerate(ps):
            r = fitz.Rect(x0 + j * W, y0 + 20, x0 + (j + 1) * W, y0 + 20 + H); pg.insert_image(r, pixmap=p); pg.draw_rect(r, color=(.6, .6, .6), width=.5)
    pg.get_pixmap(dpi=72).save(ne_paths.at('_work/그림/세트비교_첫쪽.png'))
    print('_work/그림/세트비교_첫쪽.png')


if __name__ == '__main__':
    main(sys.argv[1:] or ['A', 'B', 'C'])
