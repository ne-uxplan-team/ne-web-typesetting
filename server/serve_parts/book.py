"""serve.py 조각 — 권 · 회 · 편집 상태 · 확정 · 원고 버전 · 문제 바꾸기. tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""
import serve_parts.common  # noqa — sys.path (만들기) 를 먼저
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
from serve_parts.common import EDIT, HWAK


def _edit(q):
    f = EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _kwon_hoe(q):
    K = json.loads((ne_paths.P("원고") / f"권_{q.get('권', '파이널')}.json").read_text(encoding="utf-8"))
    return next(r for r in K["회"] if r["회"] == int(q.get("회", "01")))


def 확정상태(q):
    """검수 중 → 확정. 확정 = 그때 원고 버전에 붙음 — 새 버전이 오면 저절로 풀려 검수 중 (권 설정 › 회 › 버전)"""
    r = _kwon_hoe(q)
    v = r.get("버전", 1)
    c = (json.loads(HWAK.read_text(encoding="utf-8")) if HWAK.exists() else {}).get(f"{q.get('권', '파이널')}_{int(q.get('회', '01')):02d}")
    if c and c.get("버전") == v:
        return {"상태": "확정", "버전": v, "이름": c.get("이름"), "시각": c.get("시각")}
    out = {"상태": "검수 중", "버전": v}
    if c:
        out["풀림"] = f"v{c.get('버전')} 확정 뒤 새 원고 v{v} 가 와서 다시 검수 중"
    return out


def 확정하기(q):
    import hyeobeop as H                                                  # 12/8 화면이 보낸 '역할' 값을 믿지 않고 users.json 으로 확인 (협업 확정 · 교정툴 교 마감과 같은 확인 — NE_USER 고정 PC 면 그 이름만)
    if not H.관리자인가(q.get("이름") or q.get("누가") or q.get("_누가") or ""):
        raise ValueError("확정은 PM/팀장 (관리자) 만 할 수 있어요")
    key = f"{q.get('권', '파이널')}_{int(q.get('회', '01')):02d}"
    D = json.loads(HWAK.read_text(encoding="utf-8")) if HWAK.exists() else {}
    if q.get("풀기"):
        D.pop(key, None)
    else:
        D[key] = {"버전": _kwon_hoe(q).get("버전", 1), "이름": q.get("이름") or "", "시각": time.strftime("%Y-%m-%d %H:%M")}
    HWAK.parent.mkdir(parents=True, exist_ok=True)
    HWAK.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")
    return 확정상태(q)


def _sample_paths(q):                                                   # 그 회 원고팀 원고 (본문 · 해설 JSON) — 권 설정에서
    r = _kwon_hoe(q)["원고"]
    return str(ne_paths.P(r["본문"])), str(ne_paths.P(r["해설"]))


def _orig_bb(q):                                                        # 권 설정이 가리키는 지금 원고 — BB DB 회는 DB 의 마지막 엔진 입력 (2026-11-24)
    import bbdb
    return bbdb.엔진입력(_kwon_hoe(q)) or f"_work/원고/BB_FINAL_{q.get('회', '01')}.json"


def 교정회차(q):                                                         # 교정 회차 — 화면 단추 없음 (2026-11-18). 넘긴 값 → 권 설정 › 회 › 교정회차 → '1교' (연구개발팀 · KPI 산출물 '1교 내지')
    if q.get("단계"):
        return q["단계"]
    try:                                                                 # 12/7 교 정보 기준 = 협업 단계 (pipeline/hyeobeop.py) — 있으면 그 지금 단계 (1교 · 2교 · 3교 · 최종)
        import hyeobeop as HB
        지금 = HB.지금교이름(q.get("권", "파이널"), q.get("회", "01"))
        if 지금:
            return 지금
    except Exception:
        pass
    try:                                                                 # 협업 파일이 없을 때만 예전 순서 (권 설정 › 회 › 교정회차 → '1교')
        return _kwon_hoe(q).get("교정회차") or "1교"
    except Exception:
        return "1교"


def 버전이름(q):                                                         # 화면 · 기록 · 교정지 슬러그 · 출고 기록 이름 = 교정 회차 + 원고 차례 (예: 1교 · FINAL-01 v2 (11/20))
    q = {**q, "단계": 교정회차(q)}
    try:
        r = _kwon_hoe(q)
    except Exception:
        return q.get("단계", "")
    날 = (r.get("받은날") or "")[5:].replace("-", "/")
    차례 = f"{r.get('회차', '')} v{r.get('버전', 1)}" + (f" ({날})" if 날 else "")
    return f"{q['단계']} · {차례}" if q.get("단계") else 차례


def _book_keys(q):                                                      # 이 책 6회 원고 (최신 버전) 에 쓰인 지문키
    f = ne_paths.P("_work") / "문제은행" / "실제.json"
    if not f.exists():
        return set()
    R = json.loads(f.read_text(encoding="utf-8"))
    return {r["지문키"] for L in R["회문항"].values() for r in L}


def _book_spares(q):                                                    # 이 책 어느 회든 한 번 쓴 예비 (편집 파일 바꿈) — 그 예비의 id · 지문키
    used = set()
    for f in EDIT.glob(f"{q.get('권', '파이널')}_*.json"):
        for b in (json.loads(f.read_text(encoding="utf-8")).get("바꿈") or {}).values():
            used.add(b); used.add(b.rsplit("-", 1)[-1])
    return used


def _build(q, swap, bank, wdir, out):
    """그 회 원고팀 원고(본문 · 해설 JSON) 에 swap {번호: id} 를 끼워 원고팀 꼴로 남기고 → 콘텐츠틀 입구 → BB"""
    import eunhaeng, suneung_ipgu as SI, json_bb
    본문p, 해설p = _sample_paths(q)
    A, H = (json.loads(pathlib.Path(x).read_text(encoding="utf-8")) for x in (본문p, 해설p))
    miss = [b for b in swap.values() if b not in bank]
    if miss:
        raise ValueError(f"은행에 없는 문항: {', '.join(miss)}")
    for n, bid in sorted(swap.items(), key=lambda t: int(t[0])):
        eunhaeng.put(A, H, n, bank[bid]["본문"], bank[bid]["해설"])
    hoe = q.get("회", "01")
    wd = ne_paths.P(wdir); wd.mkdir(parents=True, exist_ok=True)
    (wd / f"FINAL_{hoe}_본문.json").write_text(json.dumps(A, ensure_ascii=False, indent=1), encoding="utf-8")   # 바꾼 원고 = 원고팀 꼴 그대로 (돌려보낼 수 있게)
    (wd / f"FINAL_{hoe}_해설.json").write_text(json.dumps(H, ensure_ascii=False, indent=1), encoding="utf-8")
    P = SI.make(A, H, str(pathlib.Path(본문p).parent))
    warn = [w for w in P["경고"] if any(w.startswith(f"{n}번") for n in swap)]
    B = json_bb.to_bb(P)
    if _kwon_hoe(q).get("BB_DB"):                                       # BB DB 회: 데이터로 그린 도표 (DB 폴더) 를 엔진이 읽는 자리로
        import bbdb; bbdb.그림이음(B, _kwon_hoe(q)["BB_DB"])
    B["바꿈"] = {n: {"은행": bid, "출처": bank[bid]["출처"], "번호": bank[bid]["번호"], "종류": bank[bid]["종류"]} for n, bid in swap.items()}
    (ne_paths.P(out)).write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
    return out, warn, B


def _교체반영(q, 문항=None, id=None):
    """문제 교체를 원고에 (문제 교체 창과 같은 길 — 원고팀 원고에 끼우고 입구부터). 문항=None 이면 지금 바꿈 그대로 다시 짬 (교정 반영 뒤)"""
    f = EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json"
    E = _edit(q)
    swap = dict(E.get("바꿈") or {})
    if 문항 is not None:
        if id: swap[str(문항)] = id
        else: swap.pop(str(문항), None)
    bank = {}
    for g in (ne_paths.P("_work") / "문제은행_시연" / "시연.json", ne_paths.P("_work") / "문제은행" / "실제.json"):   # 시연: 교정자가 고른 후보는 수능 DX 시연 은행 (예비가 아직 없어서)
        if g.exists():
            G = json.loads(g.read_text(encoding="utf-8"))
            for L in (G.get("은행") or G.get("예비") or {}).values():
                for x in L: bank[x["id"]] = x
    out = _orig_bb(q)
    if swap:
        out, _, _ = _build(q, swap, bank, "_work/원고/편집", f"_work/원고/BB_FINAL_{q.get('회', '01')}_편집.json")
    E.update(원본원고=_orig_bb(q), 원고=out, 바꿈=swap, 저장=time.strftime("%Y-%m-%d %H:%M:%S"))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding="utf-8")
    return E
