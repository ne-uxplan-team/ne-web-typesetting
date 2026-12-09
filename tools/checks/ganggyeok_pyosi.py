#!/usr/bin/env python3
"""간격 표시 — 엔진 조판 PDF 위에 간격 규칙 (G1 ~ G14) 을 디자이너 메모처럼 그림으로 (2026-11-19 명진: 동료에게 공유).

쓰는 법: python3 도구/ganggyeok_pyosi.py [<조판.pdf>] [--쪽 2-14] [--결과 _work/간격표시]
         → 쪽마다 간격_<책쪽>.png + 모은 간격규칙_1회.pdf (첫 장 = 규칙표)
같은 단에서 블록이 바뀌는 곳마다 간격을 잰다 — 잣대 = 디자인틀 1차 간격 규칙 (IDML readme 6-1):
  위가 글 = 마지막 줄 기준선 · 아래가 글 = 첫 줄 대문자 윗선 (서체 캡높이) · 상자 = 선.
규칙 값 = 포맷/파이널_1차/본문/컴포넌트/간격.json (엔진이 읽는 값 그대로). 잰 값이 규칙 ± 0.5 mm 안이면 초록 (디자이너 실측 범위 — 예: G4 6.2 ~ 6.7), 아니면 주황.
G14 (문항 사이) = 고정 값 없음 — 남는 높이를 고르게 (최소 · 최대) 라 보라.
"""
import sys, os, re, json
import fitz
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
sys.path.insert(0, HERE)
from pdf_yoso import rows_of, role, boxes_of, cap, MM   # 줄 · 역할 · 상자 · 캡높이 — 요소 재기 도구와 같은 판단

DPI = 150; PX = DPI / 25.4
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
간격 = json.load(open(ne_paths.at('포맷/파이널_1차/본문/컴포넌트/간격.json'), encoding='utf-8'))['엔진값']
규 = 간격.get('규칙', {}); 문사 = 간격.get('문항사이', {})
FONT = next((p for p in [ne_paths.at('편집기/포맷/기본_SYNC/권_파이널_1차/fonts/NotoSansKR-Medium.ttf'),
                         ne_paths.at('편집기/포맷/기본_SYNC/권_파이널_1차/fonts/NotoSansKR-Regular.ttf')] if os.path.exists(p)), None)

# (위 역할, 아래 역할) → (규칙 번호, 이름, 간격.json 규칙 열쇠)
RULES = [
    (('번호발문', '지문'), 'G2', '발문 → 지문', '발문>지문'), (('발문', '지문'), 'G2', '발문 → 지문', '발문>지문'),
    (('번호발문', '선지'), 'G3', '발문 → 선지', '발문>선지'), (('발문', '선지'), 'G3', '발문 → 선지', '발문>선지'),
    (('지문', '선지'), 'G4', '지문 → 선지', '지문>선지'), (('주석', '선지'), 'G4', '각주 → 선지', '지문>선지'),
    (('상자', '선지'), 'G5', '상자 → 선지', '상자>선지'), (('상자', '지문'), 'G5', '상자 → 지문', '상자>지문'), (('상자', '주석'), '각주', '상자 → 각주 (규칙 없음)', None),
    (('번호발문', '상자'), 'G6', '발문 → 상자', '발문>상자'), (('발문', '상자'), 'G6', '발문 → 상자', '발문>상자'), (('묶음', '상자'), 'G6', '묶음 발문 → 상자', '묶음>상자'),
    (('묶음', '번호발문'), 'G7', '묶음 발문 → 번호', '묶음>발문'), (('묶음', '번호만'), 'G7', '묶음 발문 → 번호', '묶음>번호만'),
    (('번호만', '상자'), 'G8', '번호만 → 상자', '번호만>상자'), (('번호만', '지문'), 'G8', '번호만 → 지문', '번호만>지문'),
    (('묶음', '표기'), 'G9', '묶음 발문 → (A)', '묶음>표기상자'),
    (('표기', '상자'), 'G10', '(A)~(D) → 상자', '표기>상자'),
    (('상자', '표기'), 'G11', '상자 → 다음 표기', '표기상자>표기상자'),
    (('상자', '번호발문'), 'G12', '상자 → 다음 발문', '상자>발문'),
    (('지문', '주석'), '각주', '지문 → 각주 (단락 앞 2 mm)', None),
    (('선지', '번호발문'), 'G14', '문항 사이 (남는 높이)', None), (('선지', '번호만'), 'G14', '문항 사이 (남는 높이)', None),
    (('주석', '번호발문'), 'G14', '문항 사이 (남는 높이)', None), (('지문', '번호발문'), 'G14', '문항 사이 (남는 높이)', None),
    (('선지', '묶음'), 'G14', '문항 사이 (남는 높이)', None), (('상자', '묶음'), 'G14', '문항 사이 (남는 높이)', None),
]
COL = {'맞음': (46, 160, 67), '다름': (230, 120, 20), '남는': (130, 70, 210), '기타': (90, 90, 90)}


def 규칙값(key, rid):
    if rid == 'G14': return None
    v = 규.get(key) if key else None
    return v if isinstance(v, (int, float)) else None


def pages(pdf, rng, out):
    d = fitz.open(pdf); W, H = d[0].rect.width * MM, d[0].rect.height * MM; ox, oy = (W - 225) / 2, (H - 300) / 2
    a, b = rng or (2, len(d)); made = []
    font = ImageFont.truetype(FONT, 22) if FONT else ImageFont.load_default(); small = ImageFont.truetype(FONT, 17) if FONT else font
    for i in range(a - 1, min(b, len(d))):
        pg = d[i]; R0, Wt = rows_of(pg, ox, oy); B = [bx for bx in boxes_of(pg, ox, oy) if bx['x0'] >= 15 and bx['x1'] <= 212 and bx['y0'] >= 25]   # 쪽 안 상자만 (도표 그림 속 빗금 · 자르기 사각형 빼고)
        R = []                                                                # 기준선이 0.8 mm 안이면 한 줄 (① 기호 · 번호와 글은 기준선이 조금 다름)
        for r in R0:
            if R and R[-1]['c'] == r['c'] and abs(R[-1]['y'] - r['y']) < 0.8: R[-1]['s'] += r['s']; R[-1]['s'].sort(key=lambda x: x['x']); R[-1]['y'] = max(R[-1]['y'], r['y'])
            else: R.append(r)
        prev = None
        for k, r in enumerate(R):
            r['r'] = role(r, prev if (k and R[k - 1]['c'] == r['c']) else None)
            t = ''.join(x['t'] for x in r['s']).strip()
            if re.fullmatch(r'\([A-D]\)', t): r['r'] = '표기'
            if r['r'] == '번호발문' and re.fullmatch(r'\d{2}\.', t): r['r'] = '번호만'
            if r['r'] == '선지' and not re.match(r'^[①-⑤]', r['s'][0]['t'].strip()): r['r'] = '지문' if any('Tinos' in x['f'] or 'STIX' in x['f'] for x in r['s']) else r['r']   # 지문 속 ① ② (밑줄 번호 — 29번 어법) 은 선지가 아님
            if r['r'] == '지문' and any(re.match(r'^[①-⑤]', x['t'].strip()) for x in r['s']) and len([x for x in r['s'] if re.match(r'^[①-⑤]', x['t'].strip())]) >= 2: r['r'] = '선지'   # 한 줄에 다섯 (① (a) ② (b) …)
            if r['r'] == '지문' and prev == '선지' and not re.match(r'^[①-⑤]', r['s'][0]['t'].strip()) and k and R[k - 1]['c'] == r['c'] and r['y'] - R[k - 1]['y'] < 6.5 and r['s'][0]['x'] > R[k - 1]['s'][0]['x'] + 2: r['r'] = '선지'   # 두 줄 선지 둘째 줄 (번호 뒤에 맞춤)
            prev = r['r']
        inbox = lambda r: next((bx for bx in B if bx['x0'] - 1 <= r['s'][0]['x'] <= bx['x1'] + 1 and bx['y0'] < r['y'] < bx['y1']), None)
        marks = []
        for k in range(1, len(R)):
            p, r = R[k - 1], R[k]
            if p['c'] != r['c'] or p['r'] in ('머리', '쪽번호', '쪽숫자') or r['r'] in ('머리', '쪽번호', '쪽숫자'): continue
            bp, bn = inbox(p), inbox(r)
            if not bp and not bn:                                            # 두 줄 사이에 상자가 통째로 있으면 (25번 도표 — 글이 선으로 그려져 줄로 안 잡힘) 위 = 그 상자
                사이상자 = [bx for bx in B if bx['x0'] - 1 <= r['s'][0]['x'] <= bx['x1'] + 1 and p['y'] < bx['y0'] and bx['y1'] < r['y']]
                if 사이상자:
                    bx = max(사이상자, key=lambda b_: b_['y1']); f0_ = next((x for x in r['s'] if re.search(r'[A-Za-z가-힣]', x['t'])), r['s'][0])
                    marks.append({'x0': 0, 'y0': bx['y1'], 'y1': r['y'] - cap(f0_['f']) * f0_['z'] * MM, 'c': r['c'], 'rid': 'G5', 'nm': '상자 → ' + r['r'], 'v': 규칙값('상자>지문', 'G5'), '잰': r['y'] - cap(f0_['f']) * f0_['z'] * MM - bx['y1'], 'kind': None})
                    marks[-1]['kind'] = '맞음' if abs(marks[-1]['잰'] - marks[-1]['v']) <= 0.5 else '다름'
                    f1 = p['s'][0]; marks.append({'x0': 0, 'y0': p['y'], 'y1': bx['y0'], 'c': r['c'], 'rid': 'G6', 'nm': '발문 → 상자', 'v': 규칙값('발문>상자', 'G6'), '잰': bx['y0'] - p['y'], 'kind': None})
                    marks[-1]['kind'] = '맞음' if abs(marks[-1]['잰'] - marks[-1]['v']) <= 0.5 else '다름'
                    continue
            if bp is bn and bp is not None: continue                                # 같은 상자 안
            if bp is bn and p['r'] == r['r'] and r['y'] - p['y'] < 9: continue        # 같은 블록 줄
            if bp is bn and p['r'] in ('발문',) and r['r'] == '발문': continue
            if p['r'] == '번호발문' and r['r'] == '발문': continue
            f0 = r['s'][0] if r['r'] in ('번호발문', '번호만') else next((x for x in r['s'] if re.search(r'[A-Za-z가-힣]', x['t'])), r['s'][0])   # 줄 주 서체 — 문항 머리는 번호 (G7 · 엔진과 같게), 선지는 ① 말고 글
            위 = bp['y1'] if bp else p['y']; 아래 = bn['y0'] if bn else r['y'] - cap(f0['f']) * f0['z'] * MM
            위역 = '상자' if bp else p['r']; 아래역 = '상자' if bn else r['r']
            if 아래 - 위 < 0.3: continue
            if not bp and not bn and {p['r'], r['r']} <= {'지문', '선지', '주석'} and 아래 - 위 < 3.8: continue   # 행간 (블록 안 줄 사이) — 블록 사이 아님
            hit = next(((rid, nm, key) for (pair, rid, nm, key) in RULES if pair == (위역, 아래역)), None)
            if not hit:
                if 위역 == 아래역: continue
                hit = ('?', f'{위역} → {아래역}', None)
            rid, nm, key = hit; v = 규칙값(key, rid); 잰 = 아래 - 위
            kind = '남는' if rid == 'G14' else ('기타' if v is None else ('맞음' if abs(잰 - v) <= 0.5 else '다름'))
            x0 = 20 if r['c'] == 0 else 118.5
            if (i + 1) % 2 == 0 and 'L' and False: pass
            marks.append({'x0': (r['s'][0]['x'] if r['c'] else min(r['s'][0]['x'], 22)) - 1.5, 'y0': 위, 'y1': 아래, 'c': r['c'], 'rid': rid, 'nm': nm, 'v': v, '잰': 잰, 'kind': kind})
        # G1 — 머리선 → 그 단 첫 줄 (규칙 = 선 → 첫 글상자 위 5 mm, 글자 기준 아님 — 잰 값은 첫 줄 대문자 윗선까지)
        선들 = [dd['rect'] for dd in pg.get_drawings() if dd['rect'].width * MM > 150 and dd['rect'].height * MM < 1.5 and dd['rect'].y0 * MM - oy < 50]
        if 선들:
            hy = max(r_.y1 for r_ in 선들) * MM - oy
            for c in (0, 1):
                first = next((r for r in R if r['c'] == c and r['y'] > hy + 1 and r['r'] not in ('머리', '쪽번호', '쪽숫자')), None)
                if not first: continue
                f0 = next((x for x in first['s'] if re.search(r'[A-Za-z가-힣]', x['t'])), first['s'][0]); bx = inbox(first)
                아래 = bx['y0'] if bx else first['y'] - cap(f0['f']) * f0['z'] * MM
                if 아래 - hy < 0.5: continue
                marks = [m for m in marks if not (m['c'] == c and m['y0'] < hy + 1)]
                marks.append({'x0': 0, 'y0': hy, 'y1': 아래, 'c': c, 'rid': 'G1', 'nm': '머리선 → 첫 줄', 'v': None, '잰': 아래 - hy, 'kind': '기타', '덧말': '규칙 5 (선 → 첫 글상자 위)'})
        # 그림
        clip = fitz.Rect(ox / MM, oy / MM, (ox + 225) / MM, (oy + 300) / MM)
        pix = pg.get_pixmap(dpi=DPI, clip=clip, alpha=False)
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples).convert('RGBA'); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
        mid = Wt / 2; 붙은 = []; 표 = []                                 # 간격 상자를 먼저 다 그리고 이름표는 맨 위에 (겹치면 옆으로)
        for m in sorted(marks, key=lambda m: (m['c'], m['y0'])):
            cx0 = (18 if (i + 1) % 2 == 0 else 20) * PX if m['c'] == 0 else (mid + 4) * PX; cx1 = ((mid - 5) if m['c'] == 0 else (225 - 16)) * PX
            y0, y1 = m['y0'] * PX, m['y1'] * PX; col = COL[m['kind']]
            dr.rectangle([cx0, y0, cx1, y1], fill=col + (70,), outline=col + (230,), width=2)
            if m['rid'] == 'G14': lab = f"G14 문항 사이 = 남는 높이 {m['잰']:.1f} mm"
            elif m['rid'] == 'G1': lab = f"G1 머리선 → 첫 글상자 5 mm (첫 줄까지 {m['잰']:.1f})"
            elif m['v'] is not None: lab = f"{m['rid']} {m['v']:g} mm" + ('' if m['kind'] == '맞음' else f"  (잰 {m['잰']:.1f})")
            else: lab = f"{m['rid'] if m['rid'] != '?' else ''} {m['nm']} {m['잰']:.1f} mm".strip()
            표.append((cx0, cx1, y0, y1, lab, col))
        for cx0, cx1, y0, y1, lab, col in 표:
            tw = dr.textlength(lab, font=small); ly = (y0 + y1) / 2 - 11 if y1 - y0 > 24 else y1 + 2; lx = cx0 + 6
            for _ in range(20):
                if not any(abs(ly - by) < 26 and lx < bx1 and bx0 < lx + tw + 8 for (bx0, by, bx1) in 붙은): break
                if lx + tw + 60 < cx1: lx += 50
                else: lx = cx0 + 6; ly += 26
            붙은.append((lx, ly, lx + tw + 8))
            dr.rounded_rectangle([lx, ly - 2, lx + tw + 8, ly + 22], radius=6, fill=col + (240,))
            dr.text((lx + 4, ly), lab, font=small, fill=(255, 255, 255, 255))
        im = Image.alpha_composite(im, ov).convert('RGB')
        hd = ImageDraw.Draw(im); 책쪽 = i + 8
        hd.text((14, 10), f'간격 규칙 표시 — 1회 {책쪽}쪽 (엔진 조판 · 디자인틀 파이널_1차)   초록 = 규칙대로 · 주황 = 규칙과 다름 · 보라 = 문항 사이 (남는 높이)', font=small, fill=(120, 40, 160))
        fn = os.path.join(out, f'간격_{책쪽:02d}.png'); im.save(fn); made.append((fn, marks))
    return made


def legend(out, size):
    im = Image.new('RGB', size, 'white'); dr = ImageDraw.Draw(im)
    big = ImageFont.truetype(FONT, 40) if FONT else None; f = ImageFont.truetype(FONT, 24) if FONT else None; s = ImageFont.truetype(FONT, 20) if FONT else None
    dr.text((70, 60), '간격 규칙 — 파이널 디자인틀 1차 (엔진이 쓰는 값)', font=big, fill=(30, 30, 30))
    dr.text((70, 125), '잣대: 위가 글 = 마지막 줄 기준선 · 아래가 글 = 첫 줄 대문자 윗선 · 상자 = 선  (IDML readme 6-1, 디자이너 확정 2026-11-17)', font=s, fill=(90, 90, 90))
    rows = [('G1', '머리선 → 그 단 첫 줄', '5 mm (선 → 첫 글상자 위, 글자 기준 예외)'), ('G2', '발문 → 지문', 규.get('발문>지문')), ('G3', '발문 → 선지 (지문 없음)', 규.get('발문>선지')),
            ('G4', '지문 → 선지', 규.get('지문>선지')), ('G5', '상자 (편지 · 도표 · 상자 지문) → 선지 · 지문', 규.get('상자>선지')), ('G6', '발문 · 묶음 발문 → 상자', 규.get('발문>상자')),
            ('G7', '묶음 발문 → 첫 문항 번호', 규.get('묶음>번호만')), ('G8', '번호만 있는 줄 → 지문 · 상자', 규.get('번호만>상자')), ('G9', '묶음 발문 → (A) 표기', 규.get('묶음>표기상자')),
            ('G10', '(A)~(D) 표기 → 상자 지문', 규.get('표기>상자')), ('G11', '상자 지문 → 다음 표기', 규.get('표기상자>표기상자')), ('G12', '상자 지문 → 다음 문항 발문', 규.get('상자>발문')),
            ('G13', '상자 → 화살표 칸 → 상자 (40번)', '8 mm (선 → 선)'), ('G14', '문항 사이 (같은 단)', f"남는 높이를 문항 사이에 고르게 · 최소 {문사.get('최소')} · 최대 {문사.get('최대')} mm (단을 넘어 흐르는 쪽도 같음)")]
    y = 190
    for rid, nm, v in rows:
        dr.rounded_rectangle([70, y, 160, y + 44], radius=8, fill=(130, 70, 210) if rid == 'G14' else (46, 160, 67)); dr.text((84, y + 8), rid, font=f, fill='white')
        dr.text((185, y + 8), nm, font=f, fill=(30, 30, 30)); dr.text((760, y + 8), f'{v:g} mm' if isinstance(v, (int, float)) else str(v), font=f, fill=(30, 30, 30)); y += 62
    dr.text((70, y + 30), '값 출처: 포맷/파이널_1차/본문/컴포넌트/간격.json — 디자인 시스템 판 · 엔진이 같은 값을 씀. 넘치면 원고 분량을 조정 (간격은 규칙대로).', font=s, fill=(90, 90, 90))
    fn = os.path.join(out, '간격_00_규칙표.png'); im.save(fn); return fn


if __name__ == '__main__':
    args = sys.argv[1:]; rng = None; out = ne_paths.at('_work/간격표시')
    if '--쪽' in args: i = args.index('--쪽'); a, b = args[i + 1].split('-'); rng = (int(a), int(b)); del args[i:i + 2]
    if '--결과' in args: i = args.index('--결과'); out = args[i + 1]; del args[i:i + 2]
    pdf = args[0] if args else ne_paths.at('_work/조판/문제지_01.pdf')
    os.makedirs(out, exist_ok=True)
    made = pages(pdf, rng, out)
    lg = legend(out, Image.open(made[0][0]).size)
    imgs = [Image.open(lg).convert('RGB')] + [Image.open(f).convert('RGB') for f, _ in made]
    imgs[0].save(os.path.join(out, '간격규칙_1회.pdf'), save_all=True, append_images=imgs[1:], resolution=DPI)
    tot = {}
    for _, ms in made:
        for m in ms: tot[m['kind']] = tot.get(m['kind'], 0) + 1
    print(json.dumps({'쪽': len(made), '표시': tot, '다름': [(os.path.basename(f), m['rid'], m['nm'], m['v'], round(m['잰'], 2)) for f, ms in made for m in ms if m['kind'] in ('다름', '기타')]}, ensure_ascii=False, indent=1))
