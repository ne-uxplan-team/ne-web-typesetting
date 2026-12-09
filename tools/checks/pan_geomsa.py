#!/usr/bin/env python3
"""판 검사 — 출고 PDF 의 잉크 판을 Ghostscript 판 나누기(tiffsep, 덮어찍기 반영)로 떠서 판 규칙을 확인.

쓰는 법: python3 도구/pan_geomsa.py <학생용.pdf> <교사용.pdf> <해설.pdf> [--dpi 72]   → 표 출력 + _work/판검사/결과.json
  학생용: 판이 먹 하나뿐 (Cyan · Magenta · Yellow · 별색 판에 점 0) · 리치 블랙 0 · RGB 연산 0 · 그림 흑백
  교사용: 먹 판이 학생용 먹 판과 픽셀 차이 0 + 교사용 별색 판 하나만 더 (그 밖 판 점 0)
  해설:   판이 먹 + 해설 별색 둘뿐 · 먹 100 글자 · 선 덮어찍기 · 별색 농도가 별색 판에 (중간 농도 점 있음)
"""
import os, sys, glob, json, re, subprocess, shutil, urllib.parse
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
import pikepdf
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ → 두 칸 위, 2026-12-02)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
W = ne_paths.at('_work/판검사')


def seps(pdf, tag, dpi):
    d = os.path.join(W, tag); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    subprocess.run([shutil.which('gs') or shutil.which('gswin64c') or 'gs', '-q', '-dNOPAUSE', '-dBATCH', '-sDEVICE=tiffsep', f'-r{dpi}', '-dUseTrimBox', '-o', os.path.join(d, 'p%03d.tif'), pdf], check=True)
    plates = {}
    for f in sorted(glob.glob(os.path.join(d, 'p*(*).tif'))):
        m = re.match(r'p(\d+)\((.+)\)\.tif', os.path.basename(f))
        ink = urllib.parse.unquote(m.group(2), encoding='utf-8', errors='replace')
        plates.setdefault(int(m.group(1)), {})[ink] = f
    return plates


def ink_used(f):
    im = Image.open(f).convert('L')            # tiffsep 판: 0 = 잉크 가득, 255 = 없음
    lo, hi = im.getextrema()
    h = im.histogram()
    mid = sum(h[16:240])                         # 중간 농도 점 (망점 %)
    return lo < 250, mid


def stream_checks(pdf):
    p = pikepdf.open(pdf); n = {'RGB연산': 0, '리치블랙': 0, '컬러그림': 0, 'K100': 0, '덮어찍기켬': 0}

    def walk(obj, depth=0):                      # 쪽 + 그 안 폼 XObject 까지 — 인쇄용은 재단선을 붙이려고 쪽 내용을 폼(/P) 하나로 감쌈 (2026-11-24: 쪽 겉만 봐서 덮어찍기를 못 찾던 것)
        res = obj.get('/Resources') or {}
        ext = res.get('/ExtGState') or {}
        for operands, op in pikepdf.parse_content_stream(obj):
            o = str(op)
            if o in ('rg', 'RG'): n['RGB연산'] += 1
            if o in ('k', 'K'):
                c, m, y, k = [float(x) for x in operands]
                if k > .9 and c + m + y > .01: n['리치블랙'] += 1
                if k > .999 and c + m + y < .001: n['K100'] += 1
            if o == 'gs':
                g = ext.get(operands[0]) if operands else None
                if g is not None and (g.get('/OP') is True or g.get('/op') is True) and str(operands[0]) != '/GSop': n['덮어찍기켬'] += 1   # /GSop = 재단선 · 맞춤표 (내용 아님)
        for nm, xo in (res.get('/XObject') or {}).items():
            if xo.get('/Subtype') == '/Image' and str(xo.get('/ColorSpace')) not in ('/DeviceGray',): n['컬러그림'] += 1
            elif xo.get('/Subtype') == '/Form' and depth < 6: walk(xo, depth + 1)
    for pg in p.pages: walk(pg.obj)
    return n


def summary(plates):
    inks = {}
    for pg, P in plates.items():
        for ink, f in P.items():
            used, mid = ink_used(f)
            a = inks.setdefault(ink, {'쪽': 0, '중간농도점': 0})
            if used: a['쪽'] += 1
            a['중간농도점'] += mid
    return inks


def main(stu, tea, hae, dpi=72):
    R = {}
    for tag, pdf in (('학생용', stu), ('교사용', tea), ('해설', hae)):
        R[tag] = {'판': summary(seps(pdf, tag, dpi)), '연산': stream_checks(pdf)}
    # 교사용 먹 판 = 학생용 먹 판
    S, T = seps(stu, '학생용', dpi), seps(tea, '교사용', dpi)
    diff = 0
    for pg in S:
        a, b = Image.open(S[pg]['Black']).convert('L'), Image.open(T[pg]['Black']).convert('L')
        diff += sum(1 for v in ImageChops.difference(a, b).getdata() if v > 0)
    R['교사용']['먹판차이_픽셀'] = diff
    used = lambda tag: sorted(k for k, v in R[tag]['판'].items() if v['쪽'])
    proc = {'Cyan', 'Magenta', 'Yellow'}
    R['판정'] = {
        '학생용: 먹 판 하나뿐': used('학생용') == ['Black'],
        '학생용: RGB 0 · 리치 블랙 0 · 컬러 그림 0': R['학생용']['연산']['RGB연산'] == 0 and R['학생용']['연산']['리치블랙'] == 0 and R['학생용']['연산']['컬러그림'] == 0,
        '교사용: 먹 판 = 학생용 (픽셀 차이 0)': diff == 0,
        '교사용: 먹 + 교사용 별색 판만': set(used('교사용')) - {'Black'} == {'교사용'},
        '해설: 먹 + 해설 별색 판만': not (set(used('해설')) & proc) and len(set(used('해설')) - {'Black'}) == 1,
        '해설: 별색 농도가 별색 판에 (중간 농도 점 있음)': any(v['중간농도점'] > 0 for k, v in R['해설']['판'].items() if k not in proc | {'Black'}),
        '해설: 먹 100 덮어찍기': R['해설']['연산']['덮어찍기켬'] > 0,
    }
    json.dump(R, open(os.path.join(W, '결과.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for tag in ('학생용', '교사용', '해설'):
        print(tag, '판 쓰임:', {k: v['쪽'] for k, v in R[tag]['판'].items()}, '| 연산:', R[tag]['연산'])
    print('교사용 먹 판 차이 픽셀:', diff)
    for k, v in R['판정'].items():
        print(('✔ ' if v else '✘ ') + k)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    main(*a)
