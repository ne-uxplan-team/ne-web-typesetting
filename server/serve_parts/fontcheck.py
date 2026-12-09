"""serve.py 조각 — 서체 파일 검사 (12/7, dev-hr). 책 화면 (조판 · 교정 · 교재 시스템) 위에 '서체 없음' 띠를 띄우려고.

그 책 디자인틀의 고른 서체 세트 (권 설정 › 포맷 → 만든 포맷 폴더 › 세트.json › 고른세트) 가 부르는 fonts.css 의 서체 파일이
실제로 있는지 봄. 없으면 브라우저가 다른 서체로 그려서 글 폭이 달라짐 → 넘침 · 줄바꿈이 틀어짐 (12/7: SS4fit 4 · Gothic A1 ExtraBold 가 없어 넘침).
서체 목록 화면용 fonts_목록.css (고를 수 있는 서체 전부 — 상용 서체는 원래 없음) 는 보지 않음.
"""
import json, re, os, urllib.parse
import ne_paths


def _포맷폴더(권):
    """권 → 만든 포맷 폴더 (편집기/포맷/<시리즈>/권_<포맷>/) — ui/book-bar.js 와 같은 규칙"""
    K = json.loads(ne_paths.P("원고", f"권_{권}.json").read_text(encoding="utf-8"))
    목록 = json.loads(ne_paths.P("포맷", "목록.json").read_text(encoding="utf-8")).get("포맷", [])
    시리즈 = K["포맷"]
    f = next((x for x in 목록 if x.get("id") == 시리즈), None)
    while f and f.get("물려받는곳"):
        시리즈 = f["물려받는곳"]; f = next((x for x in 목록 if x.get("id") == 시리즈), None)
    return ne_paths.P("편집기", "포맷", 시리즈, f"권_{K['포맷']}")


_글자캐시 = {}   # 서체 파일 경로 → (mtime, [[처음, 끝], …]) — 서체 파일은 잘 안 바뀜


def _가진글자(경로):
    """서체 파일이 그릴 수 있는 글자 (cmap) → 이어진 범위 목록 [[처음, 끝], …]. 못 읽으면 None"""
    try:
        t = os.path.getmtime(경로)
    except OSError:
        return None
    if 경로 in _글자캐시 and _글자캐시[경로][0] == t:
        return _글자캐시[경로][1]
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(경로, fontNumber=0, lazy=True)
        cs = sorted(f.getBestCmap() or {})
        f.close()
    except Exception:
        return None
    범위 = []
    for c in cs:
        if 범위 and c == 범위[-1][1] + 1: 범위[-1][1] = c
        else: 범위.append([c, c])
    _글자캐시[경로] = (t, 범위)
    return 범위


def _범위(u):
    """'U+2460-24FF, U+2776' → [(0x2460, 0x24FF), (0x2776, 0x2776)]"""
    out = []
    for m in re.finditer(r'U\+([0-9A-Fa-f]+)(?:-([0-9A-Fa-f]+))?', u or ""):
        out.append((int(m.group(1), 16), int(m.group(2) or m.group(1), 16)))
    return out


def 빠진글자(권, 세트=None, 쓴글자=None):
    """12/8 '서체에 없는 글자' 경고 (조판 지면 typeset.html → 교정 · 조판 화면 띠).
    쓴글자 = {서체 이름: 지면에 그 서체로 쓴 글자들 (한 글자씩, 겹침 없이)} → {세트, 빠짐: {서체 이름: 못 그리는 글자들}}
    한 서체 이름의 어느 @font-face (범위 안 · 그 파일에 글자 있음) 로도 못 그리면 브라우저가 컴퓨터 서체로 그림 → PDF 에 Type 3 (12/8 출고 검사 ★).
    세트에 없는 서체 이름 (서체 목록에서 따로 고른 서체 등) 은 보지 않음"""
    d = _포맷폴더(권)
    S = json.loads((d / "세트.json").read_text(encoding="utf-8"))
    세트 = 세트 or S.get("고른세트")
    css = d / f"세트_{세트}" / "fonts.css"
    쓴글자 = 쓴글자 or {}
    if not css.exists() or not 쓴글자:
        return {"세트": 세트, "빠짐": {}}
    면 = {}                                                                # 서체 이름 → [(파일 경로, 범위 또는 None)]
    for m in re.finditer(r'@font-face\s*\{([^}]*)\}', css.read_text(encoding="utf-8")):
        몸 = m.group(1)
        이름 = re.search(r'font-family:\s*"([^"]+)"', 몸); 주소 = re.search(r'src:\s*url\("([^"]+)"\)', 몸)
        if not 이름 or 이름.group(1) not in 쓴글자 or not 주소: continue
        범위 = re.search(r'unicode-range:\s*([^;]+)', 몸)
        면.setdefault(이름.group(1), []).append((os.path.normpath(os.path.join(css.parent, urllib.parse.unquote(주소.group(1)))),
                                               _범위(범위.group(1)) if 범위 else None))
    빠짐 = {}
    for 이름, 글 in 쓴글자.items():
        if 이름 not in 면: continue
        못 = []
        for ch in dict.fromkeys(str(글)):
            c = ord(ch)
            if c < 0x21 or 0x2000 <= c <= 0x200F or c in (0xA0, 0x3000, 0xFEFF): continue   # 빈칸 · 폭 없는 글자
            if not any((r is None or any(a <= c <= b for a, b in r)) and any(a <= c <= b for a, b in (_가진글자(p) or [])) for p, r in 면[이름]):
                못.append(ch)
        if 못: 빠짐[이름] = "".join(못)
    return {"세트": 세트, "빠짐": 빠짐}


def 검사(권, 세트=None):
    """→ {세트, 서체수, 없음: [파일 이름], 서체: {파일: [서체 이름]}}"""
    d = _포맷폴더(권)
    S = json.loads((d / "세트.json").read_text(encoding="utf-8"))
    세트 = 세트 or S.get("고른세트")
    css = (d / f"세트_{세트}" / "fonts.css")
    if not css.exists():
        return {"세트": 세트, "서체수": 0, "없음": [], "알림": f"세트_{세트}/fonts.css 가 없어요 — template_build 를 먼저"}
    글 = css.read_text(encoding="utf-8")
    파일 = {}
    for m in re.finditer(r'@font-face\s*\{[^}]*?font-family:\s*"([^"]+)"[^}]*?src:\s*url\("([^"]+)"\)', 글):
        파일.setdefault(urllib.parse.unquote(m.group(2)), set()).add(m.group(1))
    없음 = sorted(u for u in 파일 if not os.path.exists(os.path.normpath(os.path.join(css.parent, u))))
    return {"세트": 세트, "서체수": len(파일), "없음": [os.path.basename(u) for u in 없음],
            "서체": {os.path.basename(u): sorted(파일[u])[:3] for u in 없음}}
