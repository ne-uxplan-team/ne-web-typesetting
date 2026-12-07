"""디자인 포맷 자리 — 내신백신 v2 만들기/format_dir.py 와 같은 이름 · 같은 찾는 법 (E, 2026-11-16 · v2 는 읽기만, 생각을 옮겨 새로 씀)

  포맷 폴더 하나 = 포맷 하나 (포맷/<이름>/, 목록: 포맷/목록.json). 이 폴더는 물려받기가 있어
  권 포맷(파이널)이 시리즈 포맷(기본_SYNC)을 물려받고 다른 칸만 가짐 — 읽기는 만들기/format_load.py (부모 → 자식 합치기)를 그대로 씀.

    import format_dir as FD
    FD.load("지면.json")            → 고른 포맷의 합친 값 (파이널 = 기본_SYNC + 파이널)
    FD.load("지면.json", "기본_SYNC") → 시리즈 값만
    FD.path("지면.json")            → 고른 포맷 폴더 안 자리 (있으면 그 파일, 없으면 물려받는 곳 파일)
    FD.source("색.json", ["토큰", "해설-별색", "화면"]) → 그 칸을 정한 파일 (고칠 곳)

  고른 포맷: 서버 요청 안에서는 FD.use(이름) → 아니면 환경 NB_FORMAT=<이름> → 없으면 '파이널'. 없는 포맷 이름은 멈춤 (몰래 대신하지 않음).
"""
import json, os, re, pathlib, threading, contextlib
import format_load as FL

ROOT = pathlib.Path(__file__).resolve().parent.parent
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
HOME = ne_paths.P("포맷")
기본 = "파이널"
_L = threading.local()


def 목록():
    return json.loads((HOME / "목록.json").read_text(encoding="utf-8"))["포맷"]


def check(n):
    if not n or not re.fullmatch(r"[\w가-힣.\-]+", n) or n.startswith(".") or not (HOME / n).is_dir() or not (HOME / n / "포맷.json").exists():
        raise ValueError(f"디자인 포맷 없음: {n!r} — 포맷/<이름>/포맷.json")
    return n


def name():
    return getattr(_L, "n", None) or check(os.environ.get("NB_FORMAT") or 켜진())


def 켜진():
    """기본 포맷 = 목록에서 켜진 첫 권 포맷 (2026-11-17: 파이널_1차 — 이전 기준 '파이널' 은 꺼둠)"""
    return next((f["id"] for f in 목록() if f.get("켜짐") and f.get("갈래") == "권"), 기본)


@contextlib.contextmanager
def use(n):
    """이 스레드(서버 요청 하나)만 포맷 n 으로 — n 이 비면 그대로"""
    old = getattr(_L, "n", None); _L.n = check(n) if n else old
    try: yield
    finally: _L.n = old


def env():
    return dict(os.environ, NB_FORMAT=name())


def dir(n=None):
    return HOME / (n or name())


def parent(n=None):
    return json.loads((dir(n) / "포맷.json").read_text(encoding="utf-8")).get("물려받는곳")


def _book(n):
    """format_load 의 권 이름 — 시리즈(물려받는 곳 없음)면 None"""
    n = n or name()
    if not parent(n):
        return None
    FL.BOOK.setdefault(n, str(dir(n)))
    return n


덩어리이름 = ("본문", "해설")                                             # 디자인 시스템 두 덩어리 (2026-11-18 명진) — 포맷/<이름>/본문/ · 해설/ (컬러 · 서체 · 디자인 요소)
                                                                         # + 공통/ (두 덩어리가 똑같이 쓰는 값 — 먹 단계 · 종이 · 서체 파일 목록. 본문 · 해설 파일이 _물려받는곳 으로 물려받음)


def 덩어리들(n=None):
    """이 포맷이 덩어리로 나뉘었으면 ['본문', '해설'] — 아니면 [] (이전 기준 등)"""
    return [d for d in 덩어리이름 if (dir(n) / d).is_dir()]


def 덩어리칸(rel):
    return rel in ("색.json", "스타일.json") or rel.startswith("컴포넌트/")


def 실제(rel, n=None, 덩어리=None):
    """그 칸을 읽을 파일 (포맷 안 상대 경로) — 덩어리 칸이면 <덩어리>/<rel>, 공통에 있으면 공통/<rel>, 아니면 <rel>"""
    if 덩어리들(n) and 덩어리칸(rel) and 덩어리:
        return f"{덩어리}/{rel}"
    if (dir(n) / "공통" / rel).exists():
        return f"공통/{rel}"
    return rel


def _흰섞기(hx, f):
    h = hx.lstrip('#')
    return '#' + ''.join(f"{round(255 - (255 - int(h[i:i + 2], 16)) * f):02x}" for i in (0, 2, 4))


def _농도화면(cmyk, f):
    """농도 토큰 화면색 = 대체 CMYK × 농도 를 디자이너 인쇄 PDF 와 같은 CMYK → RGB 바꿈으로 (PyMuPDF — 디자이너 PDF 에서 메인 15 % = #dccfdf, 2026-11-23).
    전엔 화면색을 흰색과 섞어 화면이 연하고 분홍빛이었음. PyMuPDF 가 없으면 None (흰색 섞기로)"""
    if not cmyk or len(cmyk) != 4:
        return None
    try:
        import fitz
    except Exception:
        return None
    pm = fitz.Pixmap(fitz.csCMYK, fitz.IRect(0, 0, 1, 1), False)
    pm.set_pixel(0, 0, tuple(round(v * f * 2.55) for v in cmyk))
    return '#%02x%02x%02x' % tuple(fitz.Pixmap(fitz.csRGB, pm).pixel(0, 0)[:3])


def 색풀기(C):
    """색.json — 별색 농도 토큰은 '바탕' (별색 토큰 이름) 만 적고 별색 이름 · 대체값 · 화면색은 바탕에서 (2026-11-20 명진: 해설 별색 칩은 토큰 한 곳에만 —
    거기만 바꾸면 해설 전체가 따라감). 판 › 잉크 에 토큰 이름을 적으면 그 별색 이름으로. 화면색이 없으면 바탕 화면색을 농도만큼 흰색과 섞음 (토큰마다 달라야 함 — 출고가 화면색으로 토큰을 찾음)"""
    if not isinstance(C, dict) or not isinstance(C.get('토큰'), dict):
        return C
    T = C['토큰']
    for t, d in T.items():
        b = T.get(d.get('바탕')) if isinstance(d, dict) and d.get('바탕') else None
        if not b:
            continue
        for k in ('종류', '별색이름', '대체CMYK', 'Lab', '_상태'):
            if k in b and k not in d:
                d[k] = b[k]
        if not d.get('화면') and b.get('화면'):
            f = (d.get('농도') or 100) / 100
            d['화면'] = _농도화면(b.get('대체CMYK') or b.get('CMYK'), f) or _흰섞기(b['화면'], f)
    for 판 in (C.get('판') or {}).values():
        if isinstance(판, dict) and isinstance(판.get('잉크'), list):
            판['잉크'] = [T[x]['별색이름'] if x in T and isinstance(T[x], dict) and T[x].get('별색이름') else x for x in 판['잉크']]
    return C


def load(rel, n=None, 덩어리=None):
    out = _load(rel, n, 덩어리)
    return 색풀기(out) if rel.endswith('색.json') else out


def _load(rel, n=None, 덩어리=None):
    """덩어리를 주면 그 덩어리 파일만 (포맷/<n>/<덩어리>/<rel>, 물려받기 없음 — 한쪽을 고쳐도 다른 쪽이 안 바뀜).
    덩어리 없이 부르면 (출고 분판 · 서체 검사 등 책 전체를 보는 도구) 본문 + 해설 합친 값 · 덩어리로 안 나뉜 칸 (지면 · 서체) 은 포맷 그대로"""
    ds = 덩어리들(n)
    if ds and 덩어리칸(rel):
        if 덩어리:
            return FL.load(f"{덩어리}/{rel}", _book(n))
        parts = [x for x in (FL.load(f"{d}/{rel}", _book(n)) for d in ds) if x is not None]
        if not parts:
            return None
        out = parts[0]
        for x in parts[1:]:
            if rel.endswith("_목록.json"):
                out = {**out, "목록": out.get("목록", []) + [e for e in x.get("목록", []) if e not in out.get("목록", [])]}
            else:
                out = FL.merge(out, x)
        return out
    return FL.load(실제(rel, n), _book(n))


def path(rel, n=None):
    p = dir(n) / 실제(rel, n)
    if p.exists() or not parent(n):
        return p
    return path(rel, parent(n))


def source(rel, keypath, n=None):
    return FL.source(rel, keypath, _book(n))


def source_map(rel, n=None, 덩어리=None):
    return FL.source_map(실제(rel, n, 덩어리), _book(n))


def rel(p, n=None):
    return ne_paths.rel(path(p, n))


def chain(rel, n=None, 덩어리=None):
    """[부모 파일, …, 자식 파일] — 물려받는 차례 (덩어리 · 공통 자리로)"""
    return FL.chain(실제(rel, n, 덩어리), _book(n))
