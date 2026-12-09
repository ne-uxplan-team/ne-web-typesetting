#!/usr/bin/env python3
"""PDF 출력 두 가지 (C, 2026-11-16) — 화면용(대화형) · 인쇄용. 인디자인 '대화형 PDF / 인쇄용 PDF 내보내기' 와 짝 (문서/출력_안내.md).

쓰는 법:
  python3 만들기/pdf_chulryeok.py 모두 [--원고 <엔진 입력 — 없으면 권 설정 1회 지금 원고>] [--시험6회] [--낱쪽]
    렌더    회마다 학생용 · 교사용 · 해설 크롬 PDF (편집기/serve.py --pdf) → _work/출력/조판/
    묶기    앞부속 7쪽(차례 자리) + 회마다 14쪽 (표지 = 짝수 쪽) + 끝 빈 쪽 → 본책 (6회 = 92쪽) · 해설은 별책 (쪽 번호 따로, 회마다 이어서)
    화면용  RGB · 재단선 밖 잘라냄 · 펼침면(기본) / 낱쪽 · 책갈피 회차 › 문항 · 링크 문항 번호 ↔ 정답 및 해설 · 차례 → 회 시작 · 용량 작게
    인쇄용  판 나누기(만들기/pdf_chulgo.py) + 재단선 · 맞춤표 (내신백신 v2 편집기/index.html 재단 표시와 같은 짜임) · TrimBox/BleedBox
            · PDF/X 표지 (Japan Color 2001 Coated) · 서체 포함 검사 → _work/출력/인쇄용_<때>/ (+ 최종_기록.txt · 엔진.json)
  --시험6회: 원고가 1회뿐이라 같은 원고를 6회로 복사해 책 꼴(92쪽 · 책갈피 168)을 시험 — 회 번호만 바뀜
바탕: 내신백신 v2 편집기/출고.py (출고 폴더 · 최종_기록 · 엔진.json · 펼침면 자르기) · index.html (재단선 · 도련선 · 맞춤표 짜임) — 읽기만, 생각을 옮겨 새로 씀.
내신백신 cmyk_변환.py 에는 PDF/X 표지(OutputIntent)가 없음 — 여기서 더함 (11/20 Acrobat 프리플라이트 PDF/X-1a:2001 오류 0).
"""
import os, sys, re, json, time, glob, shutil, argparse, subprocess
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
import fitz, pikepdf
from pikepdf import Name, Array, Dictionary

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('만들기'))
K = 72 / 25.4
TRIM, BLEED, SLUG = (225, 300), 3, 10                                   # 판형 (SYNC IDML) · 도련 3 mm (DocumentBleed 8.504 pt) · 재단선 여백 10 mm (내신백신과 같음)
KWON = json.load(open(ne_paths.at('원고/권_파이널.json'), encoding='utf-8'))      # 책조립: 권 설정 (앞부속 · 회 · 시작 쪽 — E, 2026-11-16)
FRONT = KWON['책_쪽']['앞부속_쪽수']                                     # 앞부속 1~4 (편집배열표 12/3 — 회 표지 홀수 쪽)
BACK = {b['이름']: b for b in KWON['책_쪽'].get('끝부속', [])}           # 끝부속 (OMR 답안지 · 메모 — 편집배열표 12/3)
H_COVER = (KWON.get('해설') or {}).get('속표지')                       # 해설 속표지 쪽 (편집배열표 12/3 — 1쪽, 해설은 2쪽부터)
TOC_PAGE = KWON['앞부속'][0].get('차례쪽', 3)
PANS = {'학생용': ('문제지', False), '교사용': ('문제지', True), '해설': ('해설', False)}
OUT = ne_paths.at('_work/출력')
ICC = ['/Library/Application Support/Adobe/Color/Profiles/Recommended/JapanColor2001Coated.icc',
       os.path.expanduser('~/Library/Application Support/Adobe/Color/Profiles/Recommended/JapanColor2001Coated.icc'),
       *[os.path.join(os.environ[v], 'Common Files', 'Adobe', 'Color', 'Profiles', 'Recommended', 'JapanColor2001Coated.icc') for v in ('PROGRAMFILES(X86)', 'PROGRAMFILES', 'COMMONPROGRAMFILES') if os.environ.get(v)],   # 윈도 어도비 자리 (2026-11-23)
       os.path.join(os.environ.get('SYSTEMROOT', 'C:\\Windows'), 'System32', 'spool', 'drivers', 'color', 'JapanColor2001Coated.icc')]


def sh(*a):
    r = subprocess.run(a, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'})                     # 윈도: 하위 파이썬도 UTF-8 로 찍고 읽기 (cp949 ⚠ 오류 — 2026-11-23)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return r.stdout


_FK = []
def font_k():
    """앞부속 자리 · 쪽 글 서체 = 고른 세트의 '한글 고딕 보통' 파일 (조판 사본) — 서체 원칙: 책에 박히는 서체는 디자인틀 서체만 (전엔 PyMuPDF 기본 CJK = Droid Sans Fallback)"""
    if not _FK:
        import format_dir as FD
        sid = FD.load('서체.json').get('고른세트', 'B')
        sd = ne_paths.at('포맷/기본_SYNC/서체세트')
        fn = next((f for f in os.listdir(sd) if f.startswith(sid + '_')), None)
        f = fn and json.load(open(os.path.join(sd, fn), encoding='utf-8'))['서체역할'].get('한글 고딕', {}).get('보통')
        p = f and ne_paths.at('편집기/포맷/기본_SYNC', '권_' + FD.name(), 'fonts', f)
        _FK.append(fitz.Font(fontfile=p) if p and os.path.exists(p) else fitz.Font('cjk'))
    return _FK[0]


MUK = (0x23 / 255, 0x1f / 255, 0x20 / 255); MUK60 = (0x66 / 255,) * 3             # 색 토큰 먹-100 · 먹-60 화면색 (토큰 밖 색을 만들지 않게)
def put(pg, xy, text, size, color=MUK):
    tw = fitz.TextWriter(pg.rect, color=color); tw.append(xy, text, font=font_k(), fontsize=size); tw.write_text(pg)


# ---------------------------------------------------------------- 렌더 · 묶기
def render(wongo, 시험6회, 짤판=tuple(PANS), 빠른정답=False):
    os.makedirs(os.path.join(OUT, '조판'), exist_ok=True)
    B = json.load(open(ne_paths.at(wongo), encoding='utf-8'))
    회들 = []
    for n in (range(1, 7) if 시험6회 else [B.get('set', 1)]):
        p = wongo
        if 시험6회:                                                    # 같은 원고, 회 번호만 n
            C = dict(B); C['set'] = n; C['_시험'] = '샘플 1회를 회 번호만 바꿔 복사 (책 꼴 시험)'
            p = ne_paths.rel(os.path.join(OUT, '조판', f'원고_{n:02d}회.json')).replace(os.sep, '/')
            json.dump(C, open(ne_paths.at(p), 'w', encoding='utf-8'), ensure_ascii=False)
        회들.append((n, p))
    res = {}
    def one(n, p, pan, 해설시작=None):
        kind, tea = PANS[pan]
        out = os.path.join(OUT, '조판', f'{n:02d}회_{pan}.pdf')
        extra = ['--해설시작', str(해설시작)] if 해설시작 else []
        if pan == '해설' and (n, '학생용') in res and res[(n, '학생용')].get('쪽'):   # 해설 회 머리 「본문 p.N」 = 그 회 학생용 첫 쪽 (2026-11-20)
            extra += ['--본문쪽', str(res[(n, '학생용')]['쪽'][0])]
        if pan == '해설' and (n == max(r['회'] for r in KWON['회']) or (빠른정답 and n == 회들[-1][0])):   # --빠른정답 = 책 끝 회가 아니어도 (교정용 — 1회만 찍을 때)       # 빠른 정답 = 책 마지막 회 해설 끝 (편집배열표 72쪽 — 해설 끝 쪽). 조판 화면은 ?round= 로 알지만 책 묶기는 원고로 짜서 따로 알려 줌
            extra += ['--빠른정답']
        r = json.loads(sh(sys.executable, ne_paths.at('편집기/serve.py'), '--pdf', kind, out, '--원고', p, *(['--교사'] if tea else []), *extra) or '{}')
        if r.get('멈춤') or not r.get('pdf'):
            raise RuntimeError(f'{n}회 {pan} 렌더 실패: {r.get("멈춤") or r.get("pdf오류")}')
        res[(n, pan)] = {'pdf': out, '쪽': r['쪽'], '문항쪽': {int(k): v for k, v in (r.get('문항쪽') or {}).items()}, '경고': r.get('경고', []), '별색판': r.get('별색판'), '체크': r.get('체크'), '대체글자': r.get('대체글자') or [], '크롬': r.get('크롬')}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex:                                   # 학생용 · 교사용은 셋씩 함께 (책 쪽은 원고 회 번호로 정해짐)
        for f in [ex.submit(one, n, p, pan) for n, p in 회들 for pan in ('학생용', '교사용') if pan in 짤판]:
            f.result()
    해설시작 = (KWON.get('해설') or {}).get('시작쪽', 1)                 # 속표지 뒤 (편집배열표 12/3 — 2쪽)
    for n, p in (회들 if '해설' in 짤판 else []):                        # 해설은 차례로 — 다음 회 첫 쪽 = 앞 회 끝 + 1 (별책, 회마다 이어서)
        one(n, p, '해설', 해설시작)
        해설시작 = res[(n, '해설')]['쪽'][-1] + 1
    return [n for n, _ in 회들], res


def OMR_ON():                                                            # 디자인틀에 OMR 부품이 있으면 본책 뒤에 붙임
    import format_dir
    return os.path.exists(os.path.join(format_dir.dir(), '본문', '컴포넌트', 'OMR.json'))


def omr_jang(회들):                                                       # OMR 장수 = 권 설정 › 끝부속 › OMR 답안지 › 장수 (편집배열표 — 한 장) · 없으면 회 수
    return (BACK.get('OMR 답안지') or {}).get('장수') or len(회들)


def assemble(회들, res, pan):
    """본책 = 앞부속 + 회마다 14쪽 + 끝부속 (OMR · 메모) · 해설 = 속표지 + 회마다 이어서 (별책). 돌려줌: (doc, 책갈피, 문항 → 쪽, 회 → 첫 쪽)"""
    D = fitz.open()
    first = fitz.open(res[(회들[0], pan)]['pdf'])
    W, H = first[0].rect.width, first[0].rect.height
    toc, qpage, start = [], {}, {}
    if pan != '해설':
        for i in range(FRONT):                                          # 앞부속 자리 — 3쪽 = 차례 (임시 자리)
            pg = D.new_page(width=W, height=H)
            put(pg, (BLEED * K + 20 * K, BLEED * K + 20 * K), f'앞부속 {i + 1}쪽 (자리)', 9, MUK60)
        toc.append([1, '차례', TOC_PAGE])
    elif H_COVER:                                                       # 해설 속표지 자리 (디자인 받기 전 임시)
        pg = D.new_page(width=W, height=H)
        put(pg, (BLEED * K + 20 * K, BLEED * K + 20 * K), '정답 및 해설 속표지 (자리)', 9, MUK60)
        toc.append([1, '속표지', 1])
    for n in 회들:
        r = res[(n, pan)]
        start[n] = r['쪽'][0]
        if len(D) + 1 != r['쪽'][0]:
            raise RuntimeError(f'{n}회 시작 쪽 {r["쪽"][0]} ≠ 책 쪽 {len(D) + 1}')
        D.insert_pdf(fitz.open(r['pdf']))
        if len(D) != r['쪽'][-1]:                                       # 책 · 해설 모두 pdf 쪽 = 쪽 번호 (해설은 1쪽부터 회마다 이어서)
            raise RuntimeError(f'{n}회 {pan} 끝 쪽 {r["쪽"][-1]} ≠ pdf {len(D)}')
        toc.append([1, f'제{n}회' + (' 정답 및 해설' if pan == '해설' else ''), r['쪽'][0]])
        for q in sorted(r['문항쪽']):
            toc.append([2, f'{q}번', r['문항쪽'][q]]); qpage[(n, q)] = r['문항쪽'][q]
    if pan != '해설' and OMR_ON():                                       # OMR 답안지 = 본문 (모든 회) 다 끝난 뒤 모아 붙임 — 앞면 늘 홀수 (오른쪽) 쪽 · 회 수만큼 (디자인틀 › 본문 › 컴포넌트 › OMR, 명진 12/2)
        o = os.path.join(OUT, '조판', 'OMR.pdf')
        r = json.loads(sh(sys.executable, ne_paths.at('편집기/serve.py'), '--pdf', 'OMR', o, '--시작쪽', str(len(D) + 1), '--장수', str(omr_jang(회들))) or '{}')
        if r.get('멈춤') or not r.get('pdf'): raise RuntimeError(f'OMR 렌더 실패: {r.get("멈춤")}')
        omr_first = r['쪽'][1] if len(r['쪽']) > 1 and r['쪽'][0] % 2 == 0 else r['쪽'][0]
        D.insert_pdf(fitz.open(o)); toc.append([1, 'OMR 답안지', omr_first])
    if pan != '해설' and '메모' in BACK:                                 # 메모 쪽 (편집배열표 91~92 — 디자인 받기 전 임시 자리)
        toc.append([1, '메모', len(D) + 1])
        for i in range(BACK['메모'].get('쪽수', 0)):
            pg = D.new_page(width=W, height=H)
            put(pg, (BLEED * K + 20 * K, BLEED * K + 20 * K), 'MEMO (자리)', 9, MUK60)
    if pan != '해설' and KWON['책_쪽'].get('끝_빈쪽') == '짝수로 맞춤' and len(D) % 2:   # 책 전체 쪽 수 짝수 — 끝 빈 쪽 (권 설정 › 책_쪽, 2026-11-17)
        D.new_page(width=D[-1].rect.width, height=D[-1].rect.height)
    if pan != '해설':                                                   # 차례 쪽 글 (임시 꼴 — 컴포넌트 '차례' 받을 자리)
        pg = D[TOC_PAGE - 1]; y = 60
        put(pg, (BLEED * K + 25 * K, 45 * K), '차례', 20)
        for n in 회들:
            put(pg, (BLEED * K + 25 * K, y * K), f'제{n}회', 12); put(pg, (BLEED * K + 150 * K, y * K), str(start[n]), 12); y += 12
        put(pg, (BLEED * K + 25 * K, (y + 8) * K), '정답 및 해설 (별책)', 12)
    return D, toc, qpage, start


def head_spans(page, 문항들):
    """문항 번호 글 → [(번호, 칸)]. 그 쪽에 머리가 있어야 할 문항 (엔진 문항쪽) 만, 번호마다 가장 큰 글 ('18' · '18.' — 디자인틀마다 크기 · 꼴이 달라도, 11/20.
    전엔 19 pt · 17 pt 로 박아 두어 디자인틀 1차 (14 pt '18.') 에서 문제지 → 해설 링크가 0)"""
    best = {}
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                m = re.fullmatch(r'(\d{2})\.?', s['text'].strip())
                if m and int(m[1]) in 문항들 and s['size'] > best.get(int(m[1]), (0,))[0]:
                    best[int(m[1])] = (s['size'], fitz.Rect(s['bbox']))
    return [(q, r) for q, (_, r) in best.items()]


# ---------------------------------------------------------------- 화면용
def screen(books, 회들, 낱쪽, outdir, 고름=tuple(PANS), 앞빼기=False):
    """books[pan] = (doc, toc, qpage, start) → 화면용 PDF 셋. 링크: 문제지 번호 → 해설 그 문항 · 해설 번호 → 학생용 그 문항 · 차례 → 회 첫 쪽
    앞빼기 = 앞부속 · 해설 속표지 · 메모 (자리 쪽) 를 뺌 (교정용 — 연구원 12/3). 펼침 짝은 책 쪽 번호 그대로 (뺀 쪽 자리는 빈 칸)"""
    os.makedirs(outdir, exist_ok=True)
    tw, th, b = TRIM[0] * K, TRIM[1] * K, BLEED * K
    names = {pan: f'수능파이널_{pan}_화면용{"_앞부속뺌" if 앞빼기 else ""}{"_낱쪽" if 낱쪽 else ""}.pdf' for pan in PANS}
    skip = {pan: skip_pages(books[pan][0], books[pan][1], pan) if 앞빼기 else set() for pan in books}
    keep = {pan: [p for p in range(1, len(books[pan][0]) + 1) if p not in skip[pan]] for pan in books}
    def where(pno, pan='학생용'):                                        # 책 쪽(1부터) → (화면 쪽 번호 0부터, 가로 밀기) — 그 책의 뺀 쪽을 건너뜀
        k0 = keep[pan] or [1]
        if 낱쪽: return k0.index(pno) if pno in k0 else 0, 0
        return pno // 2 - k0[0] // 2, (0 if pno % 2 == 0 else tw)       # 1쪽 = 첫 펼침면 오른쪽
    made, stats = {}, {}
    for pan, (src, toc, qpage, start) in books.items():
        if pan not in 고름: continue                                   # 고른 책만 (11/20 — PDF 출고 창)
        D = fitz.open()
        npg = len(src); kp = keep[pan]
        nscreen = len(kp) if 낱쪽 else where(kp[-1], pan)[0] + 1
        for i in range(nscreen):
            D.new_page(width=tw if 낱쪽 else 2 * tw, height=th)
        for i in kp:
            k, dx = where(i, pan)
            D[k].show_pdf_page(fitz.Rect(dx, 0, dx + tw, th), src, i - 1, clip=fitz.Rect(b, b, b + tw, b + th))
        D.set_toc([[lv, t, where(p, pan)[0] + 1] for lv, t, p in toc if p not in skip[pan]])
        made[pan] = (D, src)
        stats[pan] = {'쪽': len(kp), '뺀 쪽': sorted(skip[pan]), '화면 쪽': nscreen, '책갈피': len(toc), '문항 책갈피': sum(1 for x in toc if x[0] == 2)}
    links = {pan: 0 for pan in PANS}
    for pan in [x for x in ('학생용', '교사용') if x in made]:          # 문항 번호 → 해설 (해설을 안 짰으면 링크 없음)
        D, src = made[pan]; qpage = books[pan][2]
        회_of = sorted(books[pan][3].items(), key=lambda x: x[1])
        for i in range(len(src)):
            if i + 1 in skip[pan]: continue
            n = next((nn for nn, s in reversed(회_of) if s <= i + 1), None)
            for q, r in head_spans(src[i], {q for (nn, q), pg in qpage.items() if nn == n and pg == i + 1}):
                if '해설' not in books or (n, q) not in books['해설'][2]: continue
                k, dx = where(i + 1, pan); t = books['해설'][2][(n, q)]
                D[k].insert_link({'kind': fitz.LINK_GOTOR, 'from': fitz.Rect(r.x0 - b + dx, r.y0 - b, r.x1 - b + dx, r.y1 - b), 'file': names['해설'], 'page': where(t, '해설')[0], 'to': fitz.Point(0, 0)})
                links[pan] += 1
        for n, s in (books[pan][3].items() if TOC_PAGE not in skip[pan] else []):   # 차례 → 회 첫 쪽 (차례를 뺐으면 없음)
            k, dx = where(TOC_PAGE, pan); y = 60 + 12 * (sorted(books[pan][3]).index(n))
            D[k].insert_link({'kind': fitz.LINK_GOTO, 'from': fitz.Rect(dx + 20 * K, (y - 6) * K, dx + 160 * K, (y + 2) * K), 'page': where(s, pan)[0], 'to': fitz.Point(0, 0)})
            links[pan] += 1
    D, src = made.get('해설') or (None, [])                              # 해설 번호 → 학생용 그 문항
    starts = sorted(books['해설'][3].items(), key=lambda x: x[1]) if D and '학생용' in made else []   # 학생용을 안 고르면 해설 → 학생용 링크 없음 (없는 파일을 가리키지 않게)
    for i in range(len(src)):
        if i + 1 in skip.get('해설', ()): continue
        n = next((nn for nn, s in reversed(starts) if s <= i + 1), None)
        for q, r in head_spans(src[i], {q for (nn, q), pg in books['해설'][2].items() if nn == n and pg == i + 1}):
            if (n, q) not in books['학생용'][2]: continue
            k, dx = where(i + 1, '해설'); t = books['학생용'][2][(n, q)]
            D[k].insert_link({'kind': fitz.LINK_GOTOR, 'from': fitz.Rect(r.x0 - b + dx, r.y0 - b, r.x1 - b + dx, r.y1 - b), 'file': names['학생용'], 'page': where(t, '학생용')[0], 'to': fitz.Point(0, 0)})
            links['해설'] += 1
    for pan, (D, src) in made.items():
        p = os.path.join(outdir, names[pan])
        D.save(p, garbage=4, deflate=True, deflate_images=True, deflate_fonts=True)
        stats[pan].update(링크=links[pan], 파일=ne_paths.rel(p).replace(os.sep, '/'), 용량_MB=round(os.path.getsize(p) / 1e6, 2))
    return stats


def skip_pages(src, toc, pan):
    """화면용 --앞부속빼기 때 뺄 책 쪽: 본문 = 앞부속 1~FRONT · 메모 (자리) · 끝 빈 쪽 / 해설 = 속표지 (자리)"""
    s = set()
    if pan == '해설':
        if H_COVER: s.add(H_COVER)
        return s
    s |= set(range(1, FRONT + 1))
    m = next((p for lv, t, p in toc if lv == 1 and t == '메모'), None)
    if m: s |= set(range(m, len(src) + 1))                            # 메모부터 끝 (끝 빈 쪽 포함)
    return s


# ---------------------------------------------------------------- 인쇄용
def marks_ops(W, H):
    """재단선 · 도련선 표시 · 가운데 십자 + 원 (mm, 위 → 아래 좌표) — 내신백신 index.html 과 같은 짜임"""
    S, Bd, Wt, Ht = SLUG, BLEED, TRIM[0], TRIM[1]
    xl, xr, yt, yb = S + Bd, S + Bd + Wt, S + Bd, S + Bd + Ht
    bl, br, bt, bb = S, S + 2 * Bd + Wt, S, S + 2 * Bd + Ht
    cx, cy = W / 2, H / 2
    L = [((0, yt), (S, yt)), ((W - S, yt), (W, yt)), ((0, yb), (S, yb)), ((W - S, yb), (W, yb)),          # 모서리 재단선 (도련선에서 끝)
         ((xl, 0), (xl, S)), ((xr, 0), (xr, S)), ((xl, H - S), (xl, H)), ((xr, H - S), (xr, H)),
         ((3, bt), (S + 3 - 3, bt)), ((W - S, bt), (W - 3, bt)), ((3, bb), (S, bb)), ((W - S, bb), (W - 3, bb)),   # 도련선 표시
         ((bl, 3), (bl, S)), ((br, 3), (br, S)), ((bl, H - S), (bl, H - 3)), ((br, H - S), (br, H - 3)),
         ((cx - 10, 5), (cx + 10, 5)), ((cx, 0), (cx, S)), ((cx - 10, H - 5), (cx + 10, H - 5)), ((cx, H - S), (cx, H)),   # 가운데 십자
         ((5, cy - 10), (5, cy + 10)), ((0, cy), (S, cy)), ((W - 5, cy - 10), (W - 5, cy + 10)), ((W - S, cy), (W, cy))]
    P = lambda x, y: f'{x * K:.3f} {(H - y) * K:.3f}'
    path = ' '.join(f'{P(*a)} m {P(*b)} l' for a, b in L)
    circ = []
    for x, y in ((cx, 5), (cx, H - 5), (5, cy), (W - 5, cy)):           # 원 반지름 2.5 (베지어 넷)
        r, c = 2.5, 2.5 * 0.5523
        circ.append(f'{P(x + r, y)} m {P(x + r, y - c)} {P(x + c, y - r)} {P(x, y - r)} c {P(x - c, y - r)} {P(x - r, y - c)} {P(x - r, y)} c '
                    f'{P(x - r, y + c)} {P(x - c, y + r)} {P(x, y + r)} c {P(x + c, y + r)} {P(x + r, y + c)} {P(x + r, y)} c')
    shape = path + ' ' + ' '.join(circ)
    return (f'q /GSko gs 0 0 0 0 K {0.5 * K:.3f} w {shape} S Q '                       # 흰 밑선 0.5 mm (덮어찍기 끔)
            f'q /GSop gs /CSall CS 1 SCN {0.1 * K:.3f} w {shape} S Q')               # 맞춤표 색 (All 별색 — 모든 판) 0.1 mm


def print_pdf(plates, dst, title):
    S, B = SLUG * K, BLEED * K
    tw, th = TRIM[0] * K, TRIM[1] * K
    W, H = tw + 2 * B + 2 * S, th + 2 * B + 2 * S
    src = pikepdf.open(plates); D = pikepdf.new()
    fn = Dictionary(FunctionType=2, Domain=[0, 1], C0=[0, 0, 0, 0], C1=[1, 1, 1, 1], N=1)
    cs_all = D.make_indirect(Array([Name.Separation, Name('/All'), Name.DeviceCMYK, D.make_indirect(fn)]))
    gs_op = D.make_indirect(Dictionary(Type=Name.ExtGState, OP=True, op=True, OPM=1))
    gs_ko = D.make_indirect(Dictionary(Type=Name.ExtGState, OP=False, op=False))
    ops = marks_ops(W / K, H / K)
    for sp in src.pages:
        mb = [float(v) for v in sp.MediaBox]
        fx = D.copy_foreign(sp.as_form_xobject())
        pg = D.add_blank_page(page_size=(W, H))
        pg.obj.Resources = Dictionary(XObject=Dictionary(P=fx), ColorSpace=Dictionary(CSall=cs_all), ExtGState=Dictionary(GSop=gs_op, GSko=gs_ko))
        dx, dy = S + ((tw + 2 * B) - (mb[2] - mb[0])) / 2 - mb[0], S + ((th + 2 * B) - (mb[3] - mb[1])) / 2 - mb[1]
        pg.obj.Contents = D.make_stream(f'q 1 0 0 1 {dx:.3f} {dy:.3f} cm /P Do Q {ops}'.encode())
        pg.obj.TrimBox = Array([S + B, S + B, S + B + tw, S + B + th])
        pg.obj.BleedBox = Array([S, S, S + 2 * B + tw, S + 2 * B + th])
    icc = next((p for p in ICC if os.path.exists(p)), None)
    if icc:                                                             # PDF/X 표지 — 출력 조건 Japan Color 2001 Coated (11/20 Acrobat 프리플라이트 X-1a 오류 0)
        st = D.make_stream(open(icc, 'rb').read()); st.N = 4
        D.Root.OutputIntents = Array([Dictionary(Type=Name.OutputIntent, S=Name.GTS_PDFX, OutputConditionIdentifier='JC200103',
                                                 OutputCondition='Japan Color 2001 Coated', RegistryName='http://www.color.org', Info='Japan Color 2001 Coated', DestOutputProfile=st)])
    # PDF/X-1a:2001 표지 (11/20 Acrobat 프리플라이트 'PDF/X-1a로 변환(Japan Color 2001 Coated)' 확인만 — 전엔 X-1a:2003 이라 적어
    # '준수 레벨이 PDF/X-1a:2001 이 아님' · 작성 · 수정 날짜 없음 4건. 파일이 PDF 1.3 이라 2001 이 맞음 · 국내 인쇄소도 2001 이 흔함)
    import uuid
    now = time.strftime('%Y%m%d%H%M%S'); tz = time.strftime('%z'); pdfdate = f"D:{now}{tz[:3]}'{tz[3:]}'"
    iso = time.strftime('%Y-%m-%dT%H:%M:%S') + f'{tz[:3]}:{tz[3:]}'
    D.docinfo[Name.Title] = title
    D.docinfo[Name.Creator] = '수능 파이널 웹 조판 (만들기/pdf_chulryeok.py)'
    D.docinfo[Name.CreationDate] = pdfdate
    D.docinfo[Name.ModDate] = pdfdate
    D.docinfo[Name('/GTS_PDFXVersion')] = 'PDF/X-1:2001'
    D.docinfo[Name('/GTS_PDFXConformance')] = 'PDF/X-1a:2001'
    D.docinfo[Name.Trapped] = Name('/False')
    with D.open_metadata(set_pikepdf_as_editor=False, update_docinfo=False) as m:   # XMP 도 문서 정보와 같게 (InDesign 이 적는 칸)
        m.register_xml_namespace('http://www.npes.org/pdfx/ns/id/', 'pdfxid')
        m['dc:title'] = title
        m['xmp:CreateDate'] = m['xmp:ModifyDate'] = m['xmp:MetadataDate'] = iso
        m['xmp:CreatorTool'] = '수능 파이널 웹 조판'
        m['xmpMM:DocumentID'] = f'uuid:{uuid.uuid4()}'; m['xmpMM:InstanceID'] = f'uuid:{uuid.uuid4()}'
        m['xmpMM:VersionID'] = '1'; m['xmpMM:RenditionClass'] = 'proof:pdf'
        m['pdf:Trapped'] = 'False'
        m['pdfxid:GTS_PDFXVersion'] = 'PDF/X-1:2001'
    D.save(dst)
    return icc


def bleed_parts(rgb):
    """도련까지 나가는 그림 — 재단선 밖 3 mm 안에 걸친 칠 · 선 (쪽마다 수)"""
    d = fitz.open(rgb); b = BLEED * K; out = {}
    for i, pg in enumerate(d):
        W, H = pg.rect.width, pg.rect.height
        n = sum(1 for x in pg.get_drawings() if (x['rect'].x0 < b - .5 or x['rect'].y0 < b - .5 or x['rect'].x1 > W - b + .5 or x['rect'].y1 > H - b + .5)
                and not (x.get('fill') == (1.0, 1.0, 1.0) and x['rect'].width > W - 2 and x['rect'].height > H - 2))   # 쪽 바탕(흰 종이)은 빼고
        if n: out[i + 1] = n
    return out


def font_rule(res, out):
    """서체 원칙 (2026-11-17) — 인쇄용 PDF (대상 판) 에 박힌 서체 = IDML 서체만 · 대체 글자 = 대체 목록 안 (만들기/seoche_heoyong.py)"""
    import seoche_heoyong as SH
    H, _ = SH.rule()
    if not H:
        return '해당 없음 (허용 목록 없는 포맷)'
    f = SH.pdf_fonts([os.path.join(out, f'수능파이널_{p}_인쇄용.pdf') for p in H.get('대상', []) if os.path.exists(os.path.join(out, f'수능파이널_{p}_인쇄용.pdf'))])   # 고른 책만 (11/20)
    d = SH.daeche([x for (n, p), v in res.items() if p in H.get('대상', []) for x in v.get('대체글자', [])])
    return f['판정'] is True and d['판정'] is True or {'PDF 서체': f, '대체': d}


def check_print(p):
    """TrimBox · BleedBox · 재단선이 도련 바깥 · 서체 포함 · 투명 · OutputIntent"""
    q = pikepdf.open(p); d = fitz.open(p)
    pg = q.pages[0]; box = lambda k: [float(v) / K for v in pg.obj[k]]
    tb, bb, mb = box('/TrimBox'), box('/BleedBox'), box('/MediaBox')
    out = {'TrimBox 225×300': abs(tb[2] - tb[0] - 225) < .05 and abs(tb[3] - tb[1] - 300) < .05,
           'BleedBox 사방 3 mm': all(abs(x - 3) < .05 for x in (tb[0] - bb[0], tb[1] - bb[1], bb[2] - tb[2], bb[3] - tb[3])),
           '모든 쪽 같은 상자': all([float(v) for v in x.obj.TrimBox] == [float(v) for v in pg.obj.TrimBox] for x in q.pages)}
    dr = d[0].get_drawings()                                            # 재단선 = 바깥 여백 안 선 — 도련 상자와 겹치지 않음
    BBr = fitz.Rect(bb[0] * K, (mb[3] - bb[3]) * K, bb[2] * K, (mb[3] - bb[1]) * K)
    inner = BBr + (1, 1, -1, -1)
    segs = [fitz.Rect(it[1], it[-1]).normalize() for x in dr if x.get('width') and abs(x['width'] - 0.1 * K) < .01 for it in x['items'] if it[0] in ('l', 'c')]   # 맞춤표 (0.1 mm) 선 조각마다
    inside = [r for r in segs if not (r & inner).is_empty and r.width + r.height > 0]
    out['재단선이 도련 바깥'] = len(segs) > 0 and not inside
    out['재단선 조각'] = len(segs)
    fonts = {f[3]: f[1] for x in d for f in x.get_fonts(full=True)}
    out['서체 미포함 0'] = not [n for n, ext in fonts.items() if ext == 'n/a' and not n.startswith('Unnamed-T3') and 'Type3' not in n and n]
    out['서체'] = len(fonts)
    out['Type 3 0'] = not [f for x in d for f in x.get_fonts(full=True) if f[2] == 'Type3']   # 한글 서체가 그림 글꼴로 들어가면 실패 (2026-11-17)
    tr = 0
    for o in q.objects:
        if isinstance(o, Dictionary) and (o.get('/SMask') not in (None, Name('/None')) or (o.get('/S') == Name('/Transparency'))):
            tr += 1
    out['투명 0 (PDF/X-1a)'] = tr == 0
    out['투명 개체'] = tr
    out['OutputIntent'] = '/OutputIntents' in q.Root
    out['쪽'] = len(q.pages)
    return out


# ---------------------------------------------------------------- 모두
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('일', choices=['모두', '화면용', '인쇄용'])
    ap.add_argument('--원고', default='', help='없으면 권 설정 › 1회 지금 원고 (BB DB 회 = DB 마지막 엔진 입력)')
    ap.add_argument('--시험6회', action='store_true')
    ap.add_argument('--낱쪽', action='store_true')
    ap.add_argument('--앞부속빼기', action='store_true', help='화면용: 앞부속 · 해설 속표지 · 메모 (자리 쪽) 를 빼고 (교정용)')
    ap.add_argument('--빠른정답', action='store_true', help='마지막으로 짜는 회 해설 끝에 빠른 정답 (책 끝 회가 아니어도 — 교정용)')
    ap.add_argument('--세트', default='', help='없으면 고른 포맷의 서체.json › 고른세트')
    ap.add_argument('--판', default=','.join(PANS), help='만들 책 (쉼표) — 학생용 · 교사용 · 해설. 학생용은 책 쪽 · 검사 바탕이라 늘 짬 (PDF 는 고른 것만)')
    ap.add_argument('--렌더재사용', action='store_true', help='_work/출력/조판/렌더.json 이 있으면 렌더를 건너뜀 (시험용)')
    a = ap.parse_args()
    if not a.원고:                                                       # 권 설정 › 1회 지금 원고 (BB DB 회 = DB 마지막 엔진 입력, 2026-11-24)
        import bbdb; a.원고 = bbdb.지금원고()
    if not a.세트:
        import format_dir as FD
        a.세트 = FD.load('서체.json').get('고른세트', 'B')   # 포맷마다 (파이널_1차 = D)
    고름 = [x for x in a.판.split(',') if x in PANS] or list(PANS)
    짤판 = {'학생용', *고름}
    t0 = time.time()
    keep = os.path.join(OUT, '조판', '렌더.json')
    if a.렌더재사용 and os.path.exists(keep):                           # 묶기 · 출력만 다시 (렌더 18번은 오래 걸림)
        k = json.load(open(keep, encoding='utf-8')); 회들 = k['회들']
        res = {(int(n), p): {**v, '문항쪽': {int(q): s for q, s in v['문항쪽'].items()}} for key, v in k['res'].items() for n, p in [key.split('|')]}
    else:
        회들, res = render(a.원고, a.시험6회, 짤판, a.빠른정답)
        json.dump({'회들': 회들, 'res': {f'{n}|{p}': v for (n, p), v in res.items()}}, open(keep, 'w', encoding='utf-8'), ensure_ascii=False)
    books = {pan: assemble(회들, res, pan) for pan in PANS if pan in 짤판 and (회들[0], pan) in res}
    report = {'회': 회들, '원고': a.원고, '시험6회': a.시험6회, '판': 고름, '렌더 경고': {f'{n}회 {p}': r['경고'] for (n, p), r in res.items() if r['경고']}}
    stamp = time.strftime('%Y%m%d-%H%M%S')
    if a.일 in ('모두', '화면용'):
        report['화면용'] = screen(books, 회들, a.낱쪽, os.path.join(OUT, '화면용'), 고름, a.앞부속빼기)
        if a.일 == '모두' and not a.낱쪽:
            report['화면용_낱쪽'] = screen(books, 회들, True, os.path.join(OUT, '화면용'), 고름)
    if a.일 in ('모두', '인쇄용'):
        import pdf_chulgo, gyojeong
        out = os.path.join(OUT, f'인쇄용_{stamp}'); os.makedirs(out, exist_ok=True)
        report['인쇄용'] = {}
        for pan, (D, toc, qpage, start) in books.items():
            if pan not in 고름: continue
            rgb = os.path.join(OUT, '조판', f'책_{pan}_rgb.pdf'); D.save(rgb)
            plates = os.path.join(OUT, '조판', f'책_{pan}_판.pdf')
            st = pdf_chulgo.run(pan, rgb, plates, a.세트)
            dst = os.path.join(out, f'수능파이널_{pan}_인쇄용.pdf')
            icc = print_pdf(plates, dst, f'수능 파이널 독해 — {pan} 인쇄용')
            c = check_print(dst)
            c['도련까지 나가는 그림 (쪽: 수)'] = bleed_parts(rgb)
            c['판 토큰'] = st['토큰']; c['별색'] = st['별색']; c['토큰 밖'] = st['토큰밖']
            c['책갈피(문항)'] = sum(1 for x in toc if x[0] == 2)
            report['인쇄용'][pan] = c
        report['본책 총쪽수'] = len(books['학생용'][0])
        본 = FRONT + 14 * len(회들); omr = (본 % 2 + 2 * omr_jang(회들)) if OMR_ON() else 0   # OMR = (앞면 홀수 맞춤 빈 쪽 — 본이 홀수면 다음 쪽이 짝수라 1) + 앞 · 뒤 × 장수
        memo = (BACK.get('메모') or {}).get('쪽수', 0)
        report['검사'] = {
            f'본책 총쪽수 = 앞부속 {FRONT} + 14 × 회 + OMR + 메모 (+ 끝 빈 쪽 → 짝수)': report['본책 총쪽수'] == 본 + omr + memo + (본 + omr + memo) % 2,
            '본책 총쪽수 짝수': report['본책 총쪽수'] % 2 == 0,
            '회 표지 = 홀수 (오른쪽) 쪽 (편집배열표)': all(s % 2 == 1 for s in books['학생용'][3].values()),
            '차례 숫자 = 회 표지 쪽': {n: s for n, s in books['학생용'][3].items()},
            '6회면 92쪽 (편집배열표: 앞부속 4 + 84 + OMR 2 + 메모 2)': report['본책 총쪽수'] == 92 if len(회들) == 6 else '해당 없음 (회 수 %d)' % len(회들),
            '책갈피 = 회차 × 28': all(report['인쇄용'][p]['책갈피(문항)'] == 28 * len(회들) for p in 고름),
            'TrimBox · BleedBox · 재단선': all(report['인쇄용'][p][k] for p in 고름 for k in ('TrimBox 225×300', 'BleedBox 사방 3 mm', '재단선이 도련 바깥')),
            '서체 미포함 0': all(report['인쇄용'][p]['서체 미포함 0'] for p in 고름),
            '넘침 0': not [w for v in res.values() for w in v.get('경고', []) if '넘침' in w or '넘친 글상자' in w],   # 그린 뒤 넘친 글상자도 (2026-11-17)
            'Type 3 0': all(report['인쇄용'][p]['Type 3 0'] for p in 고름),
            '교사용 별색판에는 정답 체크만': all(__import__('gyojeong').teacher_plate_only(v) for (n, pan), v in res.items() if pan == '교사용'),
            '쓰인 서체 = IDML 서체 + 대체 목록': font_rule(res, out)}
        st = gyojeong.stamps(ne_paths.at(a.원고))
        이름 = {}                                                       # 출고 기록 이름 = 교정 회차 + 원고 차례 ('1교 · FINAL-01 v1 (11/13)' — KPI 산출물 '1교 내지', 2026-11-18)
        for n in 회들:
            r = next((x for x in KWON['회'] if x['회'] == n), {})
            날 = (r.get('받은날') or '')[5:].replace('-', '/')
            try:                                                         # 12/7 교정회차 = 협업 단계 (pipeline/hyeobeop.py) — 없을 때만 권 설정
                import hyeobeop
                교 = hyeobeop.지금교이름('파이널', n)
            except Exception:
                교 = None
            이름[n] = f"{교 or r.get('교정회차') or '1교'} · {r.get('회차', '')} v{r.get('버전', 1)}" + (f" ({날})" if 날 else '')
        크롬 = sorted({v.get('크롬') or '?' for v in res.values()})   # 찍은 크롬 버전 — 재쇄 때 같은 버전으로 (11/20, 크롬 업데이트로 줄바꿈이 바뀔 수 있음)
        eng = {'버전': st['엔진']['판'], '파일': st['엔진']['파일'], '시각': time.strftime('%Y-%m-%dT%H:%M:%S'), '원고': st['원고'], '포맷': st['포맷']['판'], '판이름': 이름, '크롬': 크롬}
        json.dump(eng, open(os.path.join(out, '엔진.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log = [time.strftime('%Y-%m-%d %H:%M:%S') + ' 수능 파이널 인쇄용 출고', f"원고 {a.원고} (판 {st['원고']['판']}) · 포맷 {st['포맷']['판']} · 엔진 {st['엔진']['판']} · 세트 {a.세트} · 크롬 {' · '.join(크롬)}",
               f'회 {회들}' + (' — 시험: 샘플 1회를 회 번호만 바꿔 6회' if a.시험6회 else ''), f'PDF/X 출력 조건: {os.path.basename(icc) if icc else "없음 (ICC 못 찾음)"}',
               json.dumps(report['인쇄용'], ensure_ascii=False, indent=1), '검사: ' + json.dumps(report['검사'], ensure_ascii=False)]
        open(os.path.join(out, '최종_기록.txt'), 'w', encoding='utf-8').write('\n'.join(log) + '\n')
        report['출고 묶음'] = ne_paths.rel(out).replace(os.sep, '/')
    report['걸린 초'] = round(time.time() - t0)
    json.dump(report, open(os.path.join(OUT, '마지막_출력.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(report, ensure_ascii=False, indent=1, default=str))


if __name__ == '__main__':
    main()
