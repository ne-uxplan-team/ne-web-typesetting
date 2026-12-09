#!/usr/bin/env python3
"""기본 세팅 → 엔진 견본 패널 — 포맷/기본_SYNC (스타일 · 색 · 서체 · 지면) 를 내신백신 엔진이 읽는 꼴로.

쓰는 법: python3 만들기/template_build.py
쓰는 것: 편집기/포맷/기본_SYNC/template.json · fonts.css · fonts.json · fonts/ (서체 파일 복사 — git 밖)
- 서체 열쇠 = '<서체역할> <굵기>' (예: '한글 고딕 보통'). 실제 파일은 서체.json 고른 줄(지금 임시 '무료후보').
- 합성 글꼴: 한글 서체 안 영어(라틴) · 영어 서체 안 원문자 · 한글은 글자 범위(unicode-range)로 다른 파일 (인디자인 합성 글꼴과 같은 생각, 내신백신 v2 방식).
- 색 이름 = '<판>:<색역할>' — 문제지 = 본문 1도 바꿈표, 해설 = 2도 (먹 + 별색).
"""
import os, sys, json, shutil
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
F = ne_paths.at('포맷/기본_SYNC')
OUT = ne_paths.at('편집기/포맷/기본_SYNC')
FONTDIRS = [ne_paths.at('_work/받은서체'), os.path.expanduser('~/Library/Fonts'), '/Library/Fonts',
            ne_paths.at('편집기/포맷/기본_SYNC/fonts')] + [ne_paths.at('편집기/포맷/기본_SYNC', d, 'fonts') for d in sorted(os.listdir(ne_paths.at('편집기/포맷/기본_SYNC'))) if d.startswith('권_')]   # 만든 파일에 남은 사본 (맥 서체 폴더에서 빠져도 다시 만들 수 있게, 2026-11-17)   # _work/받은서체 = 공식 배포처에서 받은 무료 서체 (git 밖)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import format_dir as FD                          # 디자인 포맷 찾기 (내신백신 v2 와 같은 이름 — E 2026-11-16)
L = lambda n: FD.load(n)                        # 고른 포맷 '파이널' = 기본_SYNC 를 물려받고 덮어쓴 값

LATIN = 'U+0020-024F, U+2010-205E, U+2190-21FF, U+2212, U+20AC'
CIRCLED = 'U+2460-24FF, U+2776-2793'
HANGUL = 'U+1100-11FF, U+3000-303F, U+3130-318F, U+AC00-D7AF, U+4E00-9FFF, U+FF00-FFEF'

ALIGN = {'왼쪽': 'LeftAlign', '가운데': 'CenterAlign', '오른쪽': 'RightAlign', '양끝(왼)': 'LeftJustified'}


def find(fn):
    for d in FONTDIRS:
        p = os.path.join(d, fn)
        if os.path.exists(p):
            return p
    raise SystemExit(f'서체 파일 없음: {fn}')


def em_top(path):
    """전각 상자 위 (em 비율) — BASE 표 ideo 위가 있으면 그것, 없으면 0.83 (내신백신 Times 실측값 — 짐작)"""
    if os.path.basename(path).startswith('Noto'):
        return 0.88, 'Noto CJK 표의 바탕선 −120/1000 → 0.88 (설계값)'
    f = TTFont(path, lazy=True)
    upm = f['head'].unitsPerEm
    try:
        b = f['BASE'].table.HorizAxis
        tags = [t.Tag for t in b.BaseTagList.BaselineTag]
        for rec in b.BaseScriptList.BaseScriptRecord:
            vals = rec.BaseScript.BaseValues
            if 'ideo' in tags and vals:
                lo = vals.BaseCoord[tags.index('ideo')].Coordinate
                return round((lo + upm) / upm, 3), 'BASE ideo'
    except Exception:
        pass
    return 0.83, '어림 (BASE 없음 — 내신백신 Times 0.83)'


def rgb_cmyk(c, m_, y, k):
    if (c, m_, y) == (0, 0, 0) and k == 100:
        return '#231f20'
    return '#' + ''.join(f'{round(255 * (1 - v / 100) * (1 - k / 100)):02x}' for v in (c, m_, y))


def set_files():
    D = os.path.join(F, '서체세트')
    return sorted(f for f in os.listdir(D) if f.endswith('.json') and not f.startswith('_'))


def find_in(fn, dirs):
    for d in dirs:
        d = ne_paths.at(d) if not d.startswith('~') else os.path.expanduser(d.split(' (')[0])
        p = os.path.join(d.split(' (')[0], fn)
        if os.path.exists(p):
            return p
    return find(fn)


def em_of(path):
    b = os.path.basename(path)
    if b.startswith('Noto'):
        return 0.88, 'Noto CJK 표의 바탕선 −120/1000 → 0.88 (설계값)'
    try:
        ps = TTFont(path, lazy=True)['name'].getDebugName(6) or ''
    except Exception:
        ps = ''
    if ps.startswith(('YDVY', 'Yoon', 'RixM')):
        return 0.8, '윤서체 OS/2 typo (내신백신 fonts.json 과 같은 값)'
    return em_top(path)


_CMAP = {}
def cmap_of(path):
    if path not in _CMAP:
        try:
            _CMAP[path] = set(TTFont(path, lazy=True).getBestCmap() or {})
        except Exception:
            _CMAP[path] = set()
    return _CMAP[path]


def cps_of(rng):
    """'U+0020-024F, U+2010' → 글자 번호 목록"""
    out = []
    for part in rng.replace(' ', '').split(','):
        a, _, b = part[2:].partition('-')
        out += range(int(a, 16), int(b or a, 16) + 1)
    return out


def rng_of(cps):
    """글자 번호 목록 → unicode-range ('U+41-5A, U+2219')"""
    out, cps = [], sorted(cps)
    i = 0
    while i < len(cps):
        j = i
        while j + 1 < len(cps) and cps[j + 1] == cps[j] + 1:
            j += 1
        out.append(f'U+{cps[i]:X}' + (f'-{cps[j]:X}' if j > i else ''))
        i = j + 1
    return ', '.join(out)


_CAP = {}
def cap_of(path):
    if path not in _CAP:
        try:
            f = TTFont(path, lazy=True); _CAP[path] = round(f['OS/2'].sCapHeight / f['head'].unitsPerEm, 3) if getattr(f['OS/2'], 'sCapHeight', 0) else None
        except Exception:
            _CAP[path] = None
    return _CAP[path]


def figma_name(path):
    try:
        n = TTFont(path, lazy=True)['name']
        return {'family': n.getDebugName(16) or n.getDebugName(1), 'style': n.getDebugName(17) or n.getDebugName(2)}
    except Exception:
        return None


def font_key(name, frole):
    """서체 목록에서 고른 서체의 자리 이름 — '<서체명> (<원래 서체역할>)'"""
    return f'{name} ({frole})'


def build_set(fn, S, C, J):
    SET = json.load(open(os.path.join(F, '서체세트', fn), encoding='utf-8'))
    RNG = json.load(open(os.path.join(F, '서체세트', '_범위.json'), encoding='utf-8'))
    sid = fn.split('_')[0]
    out = os.path.join(BO, '세트_' + sid)
    os.makedirs(os.path.join(out, '부품'), exist_ok=True)
    fontdir = os.path.join(BO, 'fonts')
    os.makedirs(fontdir, exist_ok=True)
    css, fonts, ems, used, miss, fig = [f'/* 만들기/template_build.py 가 서체세트/{fn} 에서 만듦 — 손으로 고치지 않는다. 합성: 뒤에 적은 범위 글꼴이 먼저 */'], {}, {}, {}, [], {}
    roles = SET['서체역할']
    def file_for(role, w):
        R = roles.get(role, {})
        return R.get(w) or R.get('보통')
    # 서체 목록 (서체세트/_서체목록.json) 의 서체마다 '<서체명> (<서체역할>)' 자리 — 시스템 설정 › 서체에서 항목마다 서체명을 고르면 이 자리를 씀.
    # 합성 (한글 서체 안 라틴 · 원문자 …) 은 원래 서체역할 것 그대로 — 단 고른 서체 (서체명) · 세트 '합성방식: 빈 글자만' 이면 그 서체에 없는 글자만 넘김
    # (2026-11-17 서체 원칙: 기준 = 디자이너 IDML 서체, 대체는 그 서체에 글자가 없을 때 그 글자에만)
    CAT = json.load(open(os.path.join(F, '서체세트', '_서체목록.json'), encoding='utf-8'))['서체']
    base_roles = list(roles)
    picked = {v['서체명'] for v in follow(S).values() if v.get('서체명')}
    cat_css, cat_keys = ['/* 서체 목록 서체 자리 — 시스템 설정 › 서체 미리 보기 (typeset.html ?미리) 만 읽음. 고른 서체는 fonts.css 에 */'], set()
    for name, c in CAT.items():
        if c.get('_없음'):
            continue
        for r0 in base_roles:
            roles[font_key(name, r0)] = dict(c['파일'])
            SET.setdefault('합성', {})[font_key(name, r0)] = SET.get('합성', {}).get(r0, [])
    SET['찾는곳'] = SET.get('찾는곳', []) + [f'자료/디자인틀_1차/서체/{d}' for d in ('Nanum_네이버', 'Nanum_받음', 'Tinos', 'Noto_Serif_KR/static', 'Noto_Sans_KR/static', 'Gothic_A1', 'STIX_Two_Text/static', 'Inter/static', 'EliceDXNeolli', 'D-DIN', '평창체')] + ['_work/받은서체', '자료/SYNC_원본/독해15회/내지/Document fonts', '~/Desktop/내신백신_웹조판_v2/편집기/포맷/내신백신/fonts', '~/Library/Fonts', '/Library/Fonts']   # 내신백신 = 읽기만 (파일 복사)
    for role, R in roles.items():
        for w in ('보통', '가늘게', '굵게', '기울임', '굵은기울임'):
            base = file_for(role, w)
            if not base:
                continue
            if w not in R and role in base_roles:
                miss.append(f'{role} {w} → 보통')
            key = f'{role} {w}'
            if role not in base_roles and role.rsplit(' (', 1)[0] not in picked:
                cat_keys.add(key)                                       # 고르지 않은 목록 서체 → fonts_목록.css (미리 보기만)
            C_ = cat_css if key in cat_keys else css
            C_.append(f'@font-face{{font-family:"{key}";src:url("../fonts/{base}");}}')
            used[base] = 1
            parts = []
            빈만 = role not in base_roles or SET.get('합성방식') == '빈 글자만'
            try:
                have = cmap_of(find_in(base, SET.get('찾는곳', []))) if 빈만 else None
            except SystemExit:                                          # 서체 목록에만 있는 서체 파일이 없음 — 아래에서 목록에서 뺌
                have = set()
            for rng, other, *덧 in SET.get('합성', {}).get(role, []):    # 덧 '모두' = 고른 서체에 글자가 있어도 이 범위는 넘김 (1차 피드백 T3-09: 화살표만 1안 Tinos)
                of = file_for(other, w)
                if of:
                    ur = RNG[rng]
                    if 빈만 and '모두' not in 덧:
                        lack = [c for c in cps_of(ur) if c not in have]
                        if not lack:
                            continue                                     # 고른 서체가 이 범위를 다 그림 — 넘기지 않음
                        ur = rng_of(lack)
                    C_.append(f'@font-face{{font-family:"{key}";src:url("../fonts/{of}");unicode-range:{ur};}}')
                    used[of] = 1
                    parts.append({'범위': rng, '역할': other, '파일': of, **({'빈글자만': True, 'u': ur} if 빈만 else {})})
            fonts[key] = {'family': role, 'style': w, '파일': base, '합성': parts}
    paths = {}
    세트파일 = {d['파일'] for k, d in fonts.items() if k not in cat_keys} | {x['파일'] for k, d in fonts.items() if k not in cat_keys for x in d['합성']}
    없는목록 = set()
    for f2 in list(used):
        try:
            p = find_in(f2, SET.get('찾는곳', []))
        except SystemExit:
            if f2 in 세트파일:
                raise                                                   # 이 세트가 쓰는 서체 — 없으면 멈춤
            없는목록.add(f2); del used[f2]; continue                    # 서체 목록 (미리 보기) 에만 쓰는 서체 — 없으면 목록에서 뺌 (2026-11-23 개발자 새 폴더: 상용 서체 없음)
        paths[f2] = p
        dst = os.path.join(fontdir, f2)
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    if 없는목록:
        빠질 = [k for k in cat_keys if fonts[k]['파일'] in 없는목록]
        for k in 빠질:
            fonts.pop(k); cat_keys.discard(k)
        cat_css[:] = [c for c in cat_css if not any(f'/fonts/{f}"' in c for f in 없는목록) and not any(f'family:"{k}"' in c for k in 빠질)]
        for d in fonts.values():
            d['합성'] = [x for x in d['합성'] if x['파일'] not in 없는목록]
        print(f"  서체 목록에서 뺌 (파일 없음 {len(없는목록)}): {' · '.join(sorted(없는목록)[:6])}{' …' if len(없는목록) > 6 else ''}")
    for key, d in fonts.items():
        e, how = em_of(paths[d['파일']])
        ems[key] = {'엠위': e, '캡높이': cap_of(paths[d['파일']]), '_': f"{d['파일']} {how}"}   # 캡높이 = 대문자 윗선 (OS/2 sCapHeight ÷ unitsPerEm) — 간격 규칙 (글자 기준, 디자인틀 1차)
        빈 = [{'파일': x['파일'], 'u': x['u']} for x in d['합성'] if x.get('빈글자만')]
        if 빈: ems[key]['대체'] = 빈                                  # 이 서체에 없어 다른 서체가 그리는 글자 범위 — 조판 화면이 실제 쓰인 글자를 셈 (대체 목록 검사)
        fig[key] = figma_name(paths[d['파일']])
    cat = {k: ems.pop(k) for k in sorted(cat_keys)}
    for k in cat_keys:
        fonts.pop(k); fig.pop(k)
    json.dump(cat, open(os.path.join(out, 'fonts_목록.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    open(os.path.join(out, 'fonts_목록.css'), 'w', encoding='utf-8').write('\n'.join(cat_css) + '\n')
    return SET, sid, out, css, fonts, ems, list(used), miss, fig


BO = OUT                                                                # 이번에 만드는 권 포맷의 자리 — 편집기/포맷/기본_SYNC/권_<포맷>/ (세트 · 서체 · 합친 값)


def main():
    """권 포맷마다 (포맷/목록.json 갈래 '권' — 2026-11-17: 파이널 = 이전 기준 SYNC · 파이널_1차 = 디자인틀 1차) 따로 만듦 — 서로 덮어쓰지 않게"""
    global BO
    권들 = [f['id'] for f in FD.목록() if f.get('갈래') == '권']
    for n in (sys.argv[1:] or 권들):
        with FD.use(n):
            BO = os.path.join(OUT, '권_' + n)
            os.makedirs(BO, exist_ok=True)
            print(f'== 포맷 {n}')
            try:
                build_one()
            except SystemExit as e:                                     # 비교용 옛 포맷 (SYNC 서체) 의 서체가 없어도 다음 포맷은 만듦
                print(f'⚠ 포맷 {n} 건너뜀: {e}')
    import jeongbon                                                     # 디자인 정본 (2026-11-23) — 피그마 반영 뒤 엔진 값 파일을 직접 고쳤으면 알림
    for k, o, nw in jeongbon.검사()[:10]:
        print(f'⚠ 피그마 정본 칸을 직접 고침: {k}: {o!r} → {nw!r} — {jeongbon.안내}')


def build_one():
    S, C, J = L('스타일.json'), L('색.json'), L('지면.json')
    FT = L('서체.json')
    listing = {'_': '만들기/template_build.py 가 만듦', '고른세트': FT.get('고른세트', 'B'), '세트': []}
    for fn in set_files():
        try:
            SET, sid, out, css, fonts, ems, used, miss, fig = build_set(fn, S, C, J)
        except SystemExit as e:                                         # 서체 파일이 없는 세트 (비교용 옛 세트 · 상용 서체) 는 건너뜀 — 지금 책 세트는 계속 (2026-11-23 개발자 새 폴더: 무료 서체 39개만 있을 때)
            print(f"⚠ 세트 건너뜀 ({os.path.basename(fn)}): {e}")
            continue
        T = make_template(S, C, J, SET, fonts)
        json.dump(T, open(os.path.join(out, 'template.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)   # 책 전체 (출고 분판 등 — 덩어리 합친 값)
        for 덩 in FD.덩어리들():                                           # 덩어리마다 (2026-11-18): 본문 판 = template_본문 · 해설 판 = template_해설 — 조판은 제 덩어리만 읽음
            Td = make_template(FD.load('스타일.json', 덩어리=덩), FD.load('색.json', 덩어리=덩), J, SET, fonts)
            json.dump(Td, open(os.path.join(out, f'template_{덩}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(os.path.join(out, 'fonts.css'), 'w', encoding='utf-8').write('\n'.join(css) + '\n')
        json.dump(ems, open(os.path.join(out, 'fonts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump({}, open(os.path.join(out, '색표.json'), 'w', encoding='utf-8'))
        json.dump({'_': '비어 있음 — 서체는 서체세트 파일이 정함'}, open(os.path.join(out, '서체바꿈.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        json.dump({'_': '부품 없음 — 컴포넌트는 엔진 시험용 임시 (포맷/기본_SYNC/컴포넌트/)'}, open(os.path.join(out, '부품/부품.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        listing['세트'].append({'id': sid, '이름': SET['이름'], '상태': SET.get('상태'), '라이선스': SET.get('라이선스'), '공유': SET.get('공유'),
                              '파일': fn, '서체': {k: v['파일'] for k, v in fonts.items()}, '피그마': fig, '빠진굵기': miss})
        print(f"세트 {sid}: 서체 {len(fonts)} · 파일 {len(used)} · 빠진 굵기 {len(miss)}")
    json.dump(listing, open(os.path.join(BO, '세트.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # 합친 값 (권 파이널) — 조판 화면 · 시스템 시트가 읽음. 출처.json = 칸마다 정의한 파일 (고칠 때 어디에 쓰나)
    M = BO; os.makedirs(os.path.join(M, '컴포넌트'), exist_ok=True)
    src = {}
    chain, n = [], FD.name()
    while n: chain.append(n); n = FD.parent(n)                          # 권 포맷 → 물려받는 곳 … — 어느 층에만 있는 부품도 (디자인틀 1차 줄이기.json, 2026-11-17)
    cdirs = [ne_paths.at('포맷', x, '컴포넌트') for x in chain + ['기본_SYNC']] + [str(FD.dir() / d / '컴포넌트') for d in FD.덩어리들()]
    comp = sorted({f for c in cdirs if os.path.isdir(c) for f in os.listdir(c) if f.endswith('.json')})
    names = ['지면.json', '색.json', '스타일.json', '서체.json'] + ['컴포넌트/' + f for f in comp]
    for n in names:
        json.dump(FD.load(n), open(os.path.join(M, n), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if FD.덩어리들() and FD.덩어리칸(n):                                  # 덩어리로 나뉜 칸 = 본문 → 해설 차례로 합친 출처 (합친 값과 같은 차례)
            ds = [d for d in FD.덩어리들() if (FD.dir() / d / n).exists()]
            src[n] = {'파일들': list(dict.fromkeys(ne_paths.rel(p).replace(os.sep, '/') for d in ds for p in FD.chain(n, 덩어리=d))),
                      '칸': {k: v for d in ds for k, v in FD.source_map(n, 덩어리=d).items()}}
        else:
            src[n] = {'파일들': [ne_paths.rel(p).replace(os.sep, '/') for p in FD.chain(n)], '칸': FD.source_map(n)}
    json.dump(src, open(os.path.join(M, '출처.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for 덩 in FD.덩어리들():                                               # 덩어리마다 합친 값 — <권>/<덩어리>/ (색 · 스타일 · 컴포넌트 · 출처). 조판 · 교재 시스템 화면이 판 · 탭마다 읽음
        D = os.path.join(M, 덩); shutil.rmtree(D, ignore_errors=True); os.makedirs(os.path.join(D, '컴포넌트'))
        dsrc = {}
        for f in ['색.json', '스타일.json'] + ['컴포넌트/' + x for x in sorted(os.listdir(FD.dir() / 덩 / '컴포넌트')) if x.endswith('.json')]:
            json.dump(FD.load(f, 덩어리=덩), open(os.path.join(D, f), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            dsrc[f] = {'파일들': [ne_paths.rel(p).replace(os.sep, '/') for p in FD.chain(f, 덩어리=덩)], '칸': FD.source_map(f, 덩어리=덩)}   # 공통 → 덩어리 물려받는 차례
        for f in ('지면.json', '서체.json'):
            shutil.copy2(os.path.join(M, f), os.path.join(D, f))
        json.dump(dsrc, open(os.path.join(D, '출처.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def follow(S):
    """기준 스타일 따라가기 — 역할마다 실제로 쓸 덮어쓰기. 부모(기준)를 고친 칸은 자식도 따라감,
    단 자식이 따로 고친 칸 · 원래부터 부모와 다른 칸은 자식 것 (인디자인 Based On 과 같음). design-system.html 따라감() 과 같은 규칙"""
    R, O, out = S['역할'], {k: v for k, v in S.get('덮어쓰기', {}).items() if not k.startswith('_')}, {}
    def eff(r, seen=()):
        if r in out: return out[r]
        own = {k: v for k, v in O.get(r, {}).items() if not k.startswith('_')}
        p = R.get(r, {}).get('기준')
        if p in R and p not in seen:
            for k, v in eff(p, seen + (r,)).items():
                if k not in own and R[r].get(k) == R[p].get(k): own[k] = v
        out[r] = own
        return own
    for r in R: eff(r)
    return out


def make_template(S, C, J, SET, fonts):
    # ---- 색 (색.json 토큰 — 판별 바꿈). 이름 '<판>:<색역할>' 과 토큰 이름 둘 다
    colors = {'Black': {'cmyk': [0, 0, 0, 100], 'rgb': '#231f20', '토큰': '먹-100'}, 'Paper': {'cmyk': [0, 0, 0, 0], 'rgb': '#ffffff', '토큰': '종이'}}
    TOK = C['토큰']
    def entry(t):
        d = TOK[t]
        e = {'rgb': d['화면'], '토큰': t}
        if d['종류'] == '별색':
            e.update({'별색': d['별색이름'], '농도': d.get('농도', 100), '대체cmyk': d.get('대체CMYK') or TOK[next(k for k, v in TOK.items() if v.get('별색이름') == d['별색이름'] and v.get('대체CMYK'))]['대체CMYK']})
        else:
            e['cmyk'] = d['CMYK']
        return e
    for t in TOK:
        colors[t] = entry(t)
    for pan, M in C['바꿈'].items():
        if pan.startswith('_') or pan == '근거':
            continue
        for role, t in M.items():
            colors[f'{pan}:{role}'] = entry(t)
    # ---- 단락 · 문자 스타일
    para, char = {'[No paragraph style]': {'서체': '한글 고딕', '굵기': '보통', '크기': 10, '행간': 'Auto', '짜기': {}}}, {}
    DD = follow(S)
    for role, v in S['역할'].items():
        pan = '해설' if v.get('묶음') == '해설' else '문제지'
        size = v.get('크기')
        ov = SET.get('글역할_덮어쓰기', {}).get(role, {})
        frole = ov.get('서체역할') or v.get('서체역할') or '영문 본문'
        st = {'서체': frole, '굵기': ov.get('굵기') or v.get('굵기') or '보통', '크기': size if isinstance(size, (int, float)) else 14,
              '행간': v.get('행간', 'Auto'), '장평': v.get('장평') or 100, '자간': v.get('자간') or 0,
              '첫줄': v.get('첫줄들여쓰기') or 0, '왼쪽': v.get('왼쪽들여쓰기') or 0, '오른쪽': 0,
              '앞': v.get('앞간격') or 0, '뒤': v.get('뒤간격') or 0,
              '정렬': ALIGN.get(v.get('정렬'), 'LeftJustified'), '색': f"{pan}:{v.get('색역할') or '먹'}",
              '기준선': v.get('기준선이동') or 0, '탭': [{'자리': t, '정렬': 'LeftAlign'} for t in (v.get('탭') or [])], '짜기': {},
              '_역할': role}
        if not isinstance(size, (int, float)):
            st['_크기'] = '정해지지 않음 — 임시 14pt'
        B = SET.get('보정', {}).get(frole, {})                         # 세트 보정 (서체 역할마다): 크기배율 · 자간더하기 · 장평
        if B.get('크기배율'): st['크기'] = round(st['크기'] * B['크기배율'], 2)
        if B.get('자간더하기'): st['자간'] = st['자간'] + B['자간더하기']
        if B.get('장평'): st['장평'] = B['장평']
        if ov: st['_세트덮어쓰기'] = ov
        D = DD.get(role, {})                                         # 스타일.json › 덮어쓰기 (피그마 · 시스템시트에서 고친 값 + 기준 스타일에서 따라온 값) — 기본값(SYNC)보다 먼저
        for k in ('크기', '행간', '자간', '장평'):
            if isinstance(D.get(k), (int, float)): st[k] = D[k]
        if D.get('서체역할'): st['서체'] = D['서체역할']                  # 시스템 설정 › 단락 · 문자 스타일에서 바꾼 서체 · 굵기 · 앞뒤 간격 (2026-11-17)
        if D.get('굵기'): st['굵기'] = D['굵기']
        if D.get('서체명'): st['서체'] = font_key(D['서체명'], st['서체'])      # 서체 목록에서 고른 서체 (시스템 설정 › 서체 › 항목)
        for k, t in (('앞간격', '앞'), ('뒤간격', '뒤')):
            if isinstance(D.get(k), (int, float)): st[t] = D[k]
        if D: st['_덮어쓰기'] = {k: v for k, v in D.items() if not k.startswith('_')}
        if v.get('밑줄'):
            st.update({'밑줄': True, '밑줄굵기': v.get('밑줄굵기', 0.5), '밑줄위치': v.get('밑줄위치', 1.6)})
            if v.get('밑줄색역할'): st['밑줄색'] = f"{pan}:{v['밑줄색역할']}"
        해설1차 = str(v.get('_판', '')).startswith('해설 1차')               # 해설 디자인틀 1차 (2026-11-20) — 하이픈 · 문자 스타일 빈 칸 이어받기
        if (해설1차 or v.get('어절만')) and v.get('하이픈') is False: st['어절만'] = True        # 하이픈 넣기 끔 = 한글도 어절 사이에서만 줄바꿈 (readme 4-7) · 본문 스타일은 '어절만': true 로 켬 (확인 사항, 12/2)
        st = {k: x for k, x in st.items() if x is not None}
        if v.get('종류') == '문자' and 해설1차:                             # 문자 스타일 = 그 스타일에 넣은 값만 (빈 칸은 단락 값 — readme 4-1)
            cs = {'서체': st['서체'], '굵기': st['굵기']}
            for k, src in (('크기', '크기'), ('행간', '행간'), ('자간', '자간'), ('장평', '장평'), ('기준선', '기준선이동')):
                if v.get(src) is not None: cs[k] = st[k] if k in st else v[src]
            if v.get('색역할'): cs['색'] = st['색']
            for k in ('밑줄', '밑줄굵기', '밑줄위치', '밑줄색'):
                if k in st: cs[k] = st[k]
            char[role] = cs
        elif v.get('종류') == '문자':
            cs = {k: st[k] for k in ('서체', '굵기', '크기', '색', '밑줄', '밑줄굵기', '밑줄위치', '자간', '장평', '기준선') if k in st}
            if role in ('밑줄',):
                cs = {'밑줄': True, '밑줄굵기': 0.5, '밑줄위치': 1.6}
            if role in ('영어 기울임', '영어 굵게'):
                cs = {'서체': '영문 본문', '굵기': st['굵기']}
            char[role] = cs
        para[role] = st                                   # 문자 역할도 단락으로 쓸 수 있게 (해설 칸 글 등)
    G = J['문제지']
    T = {
        '_': '만들기/template_build.py 가 포맷/기본_SYNC 에서 만듦 — 손으로 고치지 않는다', '교재': '수능 파이널 독해 (기본_SYNC)',
        '판면': {'판형': {'가로': 225.0, '세로': 300.0}, '도련': 3.0, '펼침면': True,
                 '여백': {'위': G['여백']['위'], '아래': G['여백']['아래'], '안쪽': G['여백']['안쪽'], '바깥': G['여백']['바깥']}},
        '짜기값': {k: v for k, v in S.get('짜기', {}).items() if not k.startswith('_')},
        '마스터': {}, '색': colors, '서체': fonts, '단락스타일': para, '문자스타일': char, '개체스타일': {},
    }
    hl, hr = G['쪽번호_자리']['하시라']['왼쪽쪽'], G['쪽번호_자리']['하시라']['오른쪽쪽']
    def master(right_text):
        return [
            {'쪽': '왼쪽', '개체': [{'종류': 'TextFrame', 'x': hl['x'][0], 'y': hl['y'][0], 'w': hl['x'][1] - hl['x'][0], 'h': 5, '단락스타일': '하시라 글', '정렬': 'LeftAlign',
                                  '글조각': [{'글': '{쪽번호}', '서체': '번호', '굵기': '굵게', '크기': 9}, {'글': '  ·  수능 파이널 독해 모의고사', '서체': '제목', '굵기': '가늘게', '크기': 7}]}]},
            {'쪽': '오른쪽', '개체': [{'종류': 'TextFrame', 'x': hr['x'][0], 'y': hr['y'][0], 'w': hr['x'][1] - hr['x'][0], 'h': 5, '단락스타일': '하시라 글', '정렬': 'RightAlign',
                                   '글조각': [{'글': right_text, '서체': '제목', '굵기': '가늘게', '크기': 7}, {'글': '{쪽번호}', '서체': '번호', '굵기': '굵게', '크기': 9}]}]},
        ]
    T['서체세트'] = SET['이름']
    T['마스터']['문제지'] = master('01회 실전 모의고사  •  ')
    gv = G['쪽번호_자리'].get('가운데')                                  # 쪽 아래 가운데 쪽 번호 (디자인틀 1차 '- 1 -', 2026-11-17) — 있으면 문제지 마스터는 이것만
    if gv:
        st = para.get(gv.get('역할', '쪽 번호'), {})
        fr = lambda x0: {'종류': 'TextFrame', 'x': x0, 'y': gv['y'][0], 'w': gv['폭'], 'h': gv['y'][1] - gv['y'][0], '단락스타일': gv.get('역할', '쪽 번호'), '정렬': 'CenterAlign',
                         '글조각': [{'글': gv['글'], '서체': st.get('서체'), '굵기': st.get('굵기'), '크기': st.get('크기')}]}
        T['마스터']['문제지'] = [{'쪽': '왼쪽', '개체': [fr(gv['x']['왼쪽쪽'])]}, {'쪽': '오른쪽', '개체': [fr(gv['x']['오른쪽쪽'])]}]
    T['마스터']['해설'] = master('정답 및 해설  •  ')
    HS = (J.get('해설') or {}).get('하시라')                             # 해설 디자인틀 1차 하시라 (지면 › 해설 › 하시라, 2026-11-20) — 글조각 역할 = 문자 스타일 값
    if HS:
        def hfr(z):
            parts = []
            for g in z['글조각']:
                cs = {**char.get(g.get('역할'), {}), **{k: v for k, v in g.items() if k in ('크기',)}}
                parts.append({'글': g['글'].replace('{책이름}', HS.get('책이름', '')), **{k: cs[k] for k in ('서체', '굵기', '크기', '자간', '장평', '기준선', '색') if k in cs}})
            return {'종류': 'TextFrame', 'x': z['x'], 'y': z['y'], 'w': z['w'], 'h': z['h'], '단락스타일': '[No paragraph style]', '정렬': ALIGN.get(z.get('정렬'), 'LeftAlign'), '글조각': parts}
        T['마스터']['해설'] = [{'쪽': '왼쪽', '개체': [hfr(HS['왼쪽쪽'])]}, {'쪽': '오른쪽', '개체': [hfr(HS['오른쪽쪽'])]}]
    T['마스터']['빈'] = [{'쪽': '왼쪽', '개체': []}, {'쪽': '오른쪽', '개체': []}]   # 쪽 번호 · 머리 없는 쪽 (회 표지 — 지면 › 문제지 › 회표지 › 쪽번호 false)
    return T


if __name__ == '__main__':
    main()
