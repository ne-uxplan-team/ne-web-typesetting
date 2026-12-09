#!/usr/bin/env python3
"""출고 — 크롬 PDF(RGB) → 인쇄용 판 (학생용 먹 1도 · 교사용 먹 + 교사용 별색 · 해설 먹 + 해설 별색).

쓰는 법: python3 만들기/pdf_chulgo.py <판: 학생용|교사용|해설> <크롬.pdf> <결과.pdf> [--세트 B]
- 색 짝: 화면색(RGB) → 색.json 토큰 (편집기/포맷/기본_SYNC/세트_<세트>/template.json '색' — 토큰마다 화면색이 서로 다름)
    먹 토큰      → DeviceCMYK 0 0 0 K  (K100 은 덮어찍기)
    별색 토큰    → Separation /<별색이름> (대체 CMYK) + 농도, 덮어찍기 — 교사용 표시 · 해설 별색 농도가 별색 판에
    종이(흰색)   → 0 0 0 0, 덮어찍기 끔 (띠 위 흰 글자가 빠지게)
    그 밖의 색   → '토큰 밖' 으로 기록 (회색은 K, 아니면 단순 셈) — 시스템시트 · 검사가 경고
- 그림: 학생용 · 교사용(1도 판) = 흑백(DeviceGray), 해설 = 흑백
- 재단 상자: TrimBox = 도련 3 mm 안, BleedBox = 쪽 전체
바탕: 내신백신 v2 편집기/cmyk_변환.py (← Grammar Inside 2 ← NE Times KINDER) 의 'RGB 연산을 k/K 로 바꾸는' 길을 읽고 같은 방식으로 새로 씀 (2026-11-12).
그쪽에는 별색(Separation) 길이 없어 이 파일에서 더함. 결과 보고: <결과>.json
"""
import os, sys, json, io, re, argparse
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
import pikepdf
from pikepdf import Name, Operator, Array, Dictionary
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MM = 72 / 25.4
PAN_INKS = {'학생용': {'먹'}, '교사용': {'먹', '교사용'}, '해설': {'먹'}}   # 해설은 해설 별색 이름이 더해짐 (색.json)


def hex3(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
def table(set_id):
    import format_dir as FD                                           # 권 포맷마다 따로 만든 견본 (편집기/포맷/기본_SYNC/권_<포맷>/, 2026-11-17)
    T = json.load(open(ne_paths.at(f'편집기/포맷/기본_SYNC/권_{FD.name()}/세트_{set_id}/template.json'), encoding='utf-8'))
    out = []
    seen = set()
    for name, e in T['색'].items():
        if not e.get('rgb') or e['rgb'] in seen:
            continue
        seen.add(e['rgb'])
        out.append((hex3(e['rgb']), e))
    return out


def match(rgb, tab):
    best = min(tab, key=lambda t: sum((a - b) ** 2 for a, b in zip(rgb, t[0])))
    return best[1] if sum((a - b) ** 2 for a, b in zip(rgb, best[0])) < (2.5 / 255) ** 2 * 3 else None


def run(pan, src, dst, set_id='B'):
    tab = table(set_id)
    pdf = pikepdf.open(src)
    stats = {'판': pan, '세트': set_id, '토큰': {}, '토큰밖': {}, '별색': {}, '그림': 0, '쪽': len(pdf.pages)}
    gs_cache = {}
    sep_cache = {}

    def sep_cs(page_res, e):
        nm = e['별색']
        if nm not in sep_cache:
            alt = [v / 100 for v in e['대체cmyk']]
            fn = Dictionary(FunctionType=2, Domain=[0, 1], C0=[0, 0, 0, 0], C1=alt, N=1)
            sep_cache[nm] = pdf.make_indirect(Array([Name.Separation, Name('/' + nm), Name.DeviceCMYK, fn]))
        key = 'CSsep%d' % (list(sep_cache).index(nm))
        if '/ColorSpace' not in page_res: page_res.ColorSpace = Dictionary()   # pikepdf 사전에는 setdefault 가 없음
        page_res.ColorSpace[Name('/' + key)] = sep_cache[nm]
        return Name('/' + key)

    def ext(page_res, which, on):
        k = f'GS{"F" if which == "f" else "S"}{"1" if on else "0"}'
        if k not in gs_cache:
            d = Dictionary(OPM=1) if on else Dictionary()
            d[Name('/op' if which == 'f' else '/OP')] = on
            gs_cache[k] = pdf.make_indirect(d)
        if '/ExtGState' not in page_res: page_res.ExtGState = Dictionary()
        page_res.ExtGState[Name('/' + k)] = gs_cache[k]
        return Name('/' + k)

    def convert_stream(obj, res):
        ops = pikepdf.parse_content_stream(obj)
        out = []
        space = {'f': 'rgb', 's': 'rgb'}
        PAINT = {'f', 'F', 'f*', 'B', 'B*', 'b', 'b*', 'S', 's', 'Tj', 'TJ', "'", '"', 'sh'}
        def paints_after(i):                                          # 이 색으로 실제 칠하나 (크롬은 그림 Do 앞에서 색을 검정으로 되돌림 — 칠 아님)
            for _, op2 in ops[i + 1:]:
                o2 = str(op2)
                if o2 in PAINT: return True
                if o2 in ('rg', 'RG', 'k', 'K', 'sc', 'scn', 'SC', 'SCN', 'Q'): return False
            return False
        for i, (operands, op) in enumerate(ops):
            o = str(op)
            if o in ('cs', 'CS'):
                w = 'f' if o == 'cs' else 's'
                nm = str(operands[0])
                cs = res.get('/ColorSpace', {}).get(nm) if nm not in ('/DeviceRGB', '/DeviceGray', '/DeviceCMYK') else None
                space[w] = 'rgb' if nm == '/DeviceRGB' or (cs is not None and isinstance(cs, Array) and str(cs[0]) == '/ICCBased' and int(cs[1].get('/N', 3)) == 3) else 'other'
                if space[w] == 'rgb':
                    continue                                          # 색을 정할 때 다시 씀
                out.append((operands, op)); continue
            if (o in ('rg', 'RG') and len(operands) == 3) or (o in ('sc', 'scn', 'SC', 'SCN') and len(operands) == 3 and space['f' if o in ('sc', 'scn') else 's'] == 'rgb'):
                w = 'f' if o in ('rg', 'sc', 'scn') else 's'
                rgb = tuple(float(x) for x in operands)
                e = match(rgb, tab)
                if e is None:
                    key = '#%02x%02x%02x' % tuple(round(v * 255) for v in rgb)
                    if paints_after(i):
                        stats['토큰밖'][key] = stats['토큰밖'].get(key, 0) + 1
                    k = 1 - max(rgb)
                    c, m_, y = [(1 - v - k) / (1 - k) if k < 1 else 0 for v in rgb]
                    if max(rgb) - min(rgb) < 0.01:
                        c = m_ = y = 0
                    out.append(([c, m_, y, k], Operator('k' if w == 'f' else 'K')))
                    out.append(([ext(res, w, False)], Operator('gs')))
                    continue
                stats['토큰'][e['토큰']] = stats['토큰'].get(e['토큰'], 0) + 1
                if e.get('별색'):
                    stats['별색'][e['별색']] = stats['별색'].get(e['별색'], 0) + 1
                    out.append(([sep_cs(res, e)], Operator('cs' if w == 'f' else 'CS')))
                    out.append(([e.get('농도', 100) / 100], Operator('scn' if w == 'f' else 'SCN')))
                    out.append(([ext(res, w, True)], Operator('gs')))
                else:
                    c, m_, y, k = [v / 100 for v in e['cmyk']]
                    out.append(([c, m_, y, k], Operator('k' if w == 'f' else 'K')))
                    out.append(([ext(res, w, k >= 0.999 and c + m_ + y < 0.001)], Operator('gs')))   # K100 만 덮어찍기 · 흰색은 빠지게
                continue
            out.append((operands, op))
        return pikepdf.unparse_content_stream(out)

    # 빠른 길 (2026-11-19 — 해설 1회 55 초 중 48 초가 명령 수만 개를 다 풀고 다시 묶는 데 듦): 바이트에서 색 명령 (cs · rg · sc …) 만 찾아 바꿈. 바꾸는 규칙은 convert_stream 과 같음.
    NUM = rb'[-+]?(?:\d+\.?\d*|\.\d+)'
    TOK = re.compile(rb'(?<![\w.\-+/])(?:(/[^\s/\[\]<>(){}%]+)\s+(cs|CS)|(' + NUM + rb')\s+(' + NUM + rb')\s+(' + NUM + rb')\s+(rg|RG|scn|sc|SCN|SC))(?=[\s\[\]<>(/%]|$)')
    NEXT = re.compile(rb'(?<![\w.\-+/<])(f\*?|F|B\*?|b\*?|S|s|Tj|TJ|\'|"|sh|rg|RG|k|K|scn|sc|SCN|SC|Q)(?=[\s\[\]<>(/%]|$)')
    f4 = lambda v: (b'%.4f' % v).rstrip(b'0').rstrip(b'.') or b'0'

    def convert_bytes(data, res):
        space = {'f': 'rgb', 's': 'rgb'}
        def rep(m):
            if m.group(2):                                                # cs / CS
                w = 'f' if m.group(2) == b'cs' else 's'
                nm = m.group(1).decode('latin-1')
                cs = res.get('/ColorSpace', {}).get(nm) if nm not in ('/DeviceRGB', '/DeviceGray', '/DeviceCMYK') else None
                space[w] = 'rgb' if nm == '/DeviceRGB' or (cs is not None and isinstance(cs, Array) and str(cs[0]) == '/ICCBased' and int(cs[1].get('/N', 3)) == 3) else 'other'
                return b'' if space[w] == 'rgb' else m.group(0)
            o = m.group(6).decode()
            w = 'f' if o in ('rg', 'sc', 'scn') else 's'
            if o not in ('rg', 'RG') and space[w] != 'rgb': return m.group(0)
            rgb = tuple(float(m.group(k)) for k in (3, 4, 5))
            e = match(rgb, tab)
            if e is None:
                key = '#%02x%02x%02x' % tuple(round(v * 255) for v in rgb)
                n2 = NEXT.search(data, m.end())
                if n2 and n2.group(1).decode() in ('f', 'F', 'f*', 'B', 'B*', 'b', 'b*', 'S', 's', 'Tj', 'TJ', "'", '"', 'sh'):
                    stats['토큰밖'][key] = stats['토큰밖'].get(key, 0) + 1
                k = 1 - max(rgb)
                c, m_, y = [(1 - v - k) / (1 - k) if k < 1 else 0 for v in rgb]
                if max(rgb) - min(rgb) < 0.01: c = m_ = y = 0
                g = ext(res, w, False)
                return b' '.join(map(f4, (c, m_, y, k))) + (b' k ' if w == 'f' else b' K ') + str(g).encode() + b' gs'
            stats['토큰'][e['토큰']] = stats['토큰'].get(e['토큰'], 0) + 1
            if e.get('별색'):
                stats['별색'][e['별색']] = stats['별색'].get(e['별색'], 0) + 1
                cs = sep_cs(res, e); g = ext(res, w, True)
                return str(cs).encode() + (b' cs ' if w == 'f' else b' CS ') + f4(e.get('농도', 100) / 100) + (b' scn ' if w == 'f' else b' SCN ') + str(g).encode() + b' gs'
            c, m_, y, k = [v / 100 for v in e['cmyk']]
            g = ext(res, w, k >= 0.999 and c + m_ + y < 0.001)
            return b' '.join(map(f4, (c, m_, y, k))) + (b' k ' if w == 'f' else b' K ') + str(g).encode() + b' gs'
        return TOK.sub(rep, data)

    def 바꾸기(obj, res, 바이트):                                       # 글 속 그림 (BI … EI) 이 있으면 예전 길 (바이트 안 그림 자료를 건드리지 않게)
        if re.search(rb'(?<![\w/])BI(?=\s)', 바이트): return convert_stream(obj, res)
        return convert_bytes(바이트, res)

    def gray_images(res):
        for nm, xo in list((res.get('/XObject') or {}).items()):
            if xo.get('/Subtype') == '/Image' and str(xo.get('/ColorSpace')) != '/DeviceGray':
                try:
                    im = pikepdf.PdfImage(xo).as_pil_image().convert('L')
                except Exception:
                    continue
                buf = io.BytesIO(); im.save(buf, format='JPEG', quality=92)
                xo.write(buf.getvalue(), filter=Name.DCTDecode)
                xo.ColorSpace = Name.DeviceGray; xo.BitsPerComponent = 8
                for k in ('/DecodeParms', '/Decode'):
                    if k in xo: del xo[k]
                stats['그림'] += 1
            elif xo.get('/Subtype') == '/Form':
                r2 = xo.get('/Resources') or res
                xo.write(바꾸기(xo, r2, xo.read_bytes()))
                gray_images(r2)

    def k_shading(sh):
        """그라데이션 (크롬 = 회색 RGB 축 그라데이션) → 먹 (DeviceCMYK 0 0 0 K) 한 판 — 회색이 아니면 토큰 밖으로 셈 (2026-11-17 편지 제목줄)"""
        if str(sh.get('/ColorSpace')) != '/DeviceRGB':
            return
        def fix(fn):
            if int(fn.get('/FunctionType', 0)) == 3:
                for f in fn.Functions: fix(f)
            elif int(fn.get('/FunctionType', 0)) == 2:
                for key in ('/C0', '/C1'):
                    v = [float(x) for x in fn.get(key, [0, 0, 0] if key == '/C0' else [1, 1, 1])]
                    if max(v) - min(v) > 0.01:
                        stats['토큰밖']['그라데이션 색'] = stats['토큰밖'].get('그라데이션 색', 0) + 1
                    fn[key] = Array([0, 0, 0, 1 - sum(v) / 3])
        fix(sh.Function); sh.ColorSpace = Name.DeviceCMYK
        stats['그라데이션'] = stats.get('그라데이션', 0) + 1

    def shadings(res):
        for nm, pat in list((res.get('/Pattern') or {}).items()):
            if pat.get('/Shading') is not None: k_shading(pat.Shading)
        for nm, sh in list((res.get('/Shading') or {}).items()): k_shading(sh)
        for nm, xo in list((res.get('/XObject') or {}).items()):
            if xo.get('/Subtype') == '/Form' and xo.get('/Resources') is not None: shadings(xo.Resources)

    for page in pdf.pages:
        res = page.Resources
        cs_ = page.obj.get('/Contents')
        바이트 = b'\n'.join(x.read_bytes() for x in (cs_ if isinstance(cs_, Array) else [cs_])) if cs_ is not None else b''
        page.Contents = pdf.make_stream(바꾸기(page, res, 바이트))
        shadings(res)
        gray_images(res)
        mb = [float(v) for v in page.MediaBox]
        b = 3 * MM
        page.TrimBox = [mb[0] + b, mb[1] + b, mb[2] - b, mb[3] - b]
        page.BleedBox = mb
    pdf.save(dst)
    json.dump(stats, open(dst + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in stats.items()}, ensure_ascii=False))
    return stats


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('판'); ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('--세트', default='B')
    a = ap.parse_args()
    run(a.판, a.src, a.dst, a.세트)
