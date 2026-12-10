"""serve.py 조각 — /api/… 길 나누기 (편집 · 원고 · 검수 · 교정). tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""
import serve_parts.common  # noqa — sys.path (만들기) 를 먼저
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
from serve_parts.common import EDIT, JOBS, ROOT
from serve_parts.book import _book_keys, _book_spares, _build, _edit, _kwon_hoe, _orig_bb, _교체반영, 버전이름, 확정상태, 확정하기
from serve_parts.jobs import run_job
from serve_parts.collab import 협업
from serve_parts import activity                                 # 활동 기록 (12/7) — 관리 › 활동 기록
from serve_parts import editlock                                 # 회 편집 잠금 (12/8)


_이름필요 = {"/api/typo-fix", "/api/item-save", "/api/q-save", "/api/ms-revert"}   # 12/7 — 원고를 고치는 창구 = 누가 가 있어야 (이력에 남음)


# 12/8 사용자 추가 — data/users.json '사용자들' 끝에 한 사람. 파일은 새로 읽어 그 꼴 그대로 씀 ('_' 설명 · 다른사람 · 키 순서 · 줄 끝 · 들여쓰기 1칸).
# 메모리 목록 (H.사용자들) 은 역할이름 · 최고관리자 를 손본 것이라 파일에 쓰지 않고, 같은 꼴로 손본 사람만 붙임 → 다시 켜지 않아도 권한 확인 · 함께 보기에 바로 들어감
_사용자_잠금 = threading.Lock()
_편집저장잠금 = threading.Lock()                                 # 12/8 /api/edit-save 확인 · 쓰기를 한 번에
_새역할 = {"관리자": "PM/팀장", "교정자": "편집자", "디자이너": "디자이너"}
_자동색 = ["#2563EB", "#9333EA", "#059669", "#D97706", "#0891B2", "#65A30D", "#C026D3", "#DC2626", "#475569", "#EA580C"]
def 사용자추가(q):
    import hyeobeop as H
    u = q.get("사람") or {}
    이름 = str(u.get("이름") or "").strip()
    if not 이름: raise ValueError("이름을 넣어 주세요")
    if len(이름) > 20 or re.search(r"[<>\"'&\\/`]", 이름): raise ValueError("이름에 쓸 수 없는 글자가 있어요 (< > \" ' & / ` · 20자까지)")
    역할 = u.get("역할")
    if 역할 not in _새역할: raise ValueError("역할은 PM/팀장 · 편집자 · 디자이너 중에서 골라 주세요")
    색 = str(u.get("색") or "").strip()
    if 색 and not re.fullmatch(r"#[0-9a-fA-F]{6}", 색): raise ValueError("색은 #RRGGBB 꼴로 넣거나 비워 두세요")
    # 12/8 코드리뷰 — 소속 · 다른 칸 (계정 등) 도 검사: 화면 (이름 칩 등) 에 그대로 그려져 스크립트가 실행될 수 있었음 · 계정 = 회사 메일 꼴만 (MCP 가 이걸로 사람을 찾음)
    def 글검사(이름칸, v, 길이):
        v = str(v or "").strip()
        if len(v) > 길이 or re.search(r"[<>\"'&\\`]", v): raise ValueError(f"{이름칸}에 쓸 수 없는 글자가 있어요 (< > \" ' & \\ ` · {길이}자까지)")
        return v
    u = {**u, "소속": 글검사("소속", u.get("소속"), 30)}
    for k in [k for k in u if k not in ("이름", "소속", "역할", "색")]:
        u[k] = 글검사(k, u.get(k), 80)
    if u.get("계정") and not re.fullmatch(r"[\w.+\-]+@[\w\-]+(\.[\w\-]+)+", u["계정"]): raise ValueError("계정은 회사 메일 꼴로 넣어 주세요 (예: id@neungyule.com)")
    f = pathlib.Path(ne_paths.at("편집기/users.json"))
    with _사용자_잠금:
        raw = f.read_bytes().decode("utf-8"); crlf = "\r\n" in raw; 끝줄 = raw.endswith("\n")
        D = json.loads(raw)
        if any(x.get("이름") == 이름 for x in D.get("사용자들", []) + D.get("다른사람", [])): raise ValueError(f"'{이름}' 은(는) 이미 있는 이름이에요")
        if not 색:
            쓴 = {str(x.get("색", "")).upper() for x in D["사용자들"]}
            색 = next((c for c in _자동색 if c.upper() not in 쓴), "#475569")
        덧칸 = [k for x in D["사용자들"] for k in x if k not in ("이름", "소속", "역할", "색")]   # 지금 사람 칸에 있는 다른 칸 (예: 계정) — 화면도 같은 칸을 입력칸으로
        덧칸 = list(dict.fromkeys(덧칸))
        새 = {"이름": 이름, **{k: str(u.get(k)).strip() for k in 덧칸 if str(u.get(k) or "").strip()}, "소속": str(u.get("소속") or "").strip(), "역할": 역할, "색": 색}
        D["사용자들"].append(새)
        글 = json.dumps(D, ensure_ascii=False, indent=1) + ("\n" if 끝줄 else "")
        f.write_bytes((글.replace("\n", "\r\n") if crlf else 글).encode("utf-8"))
        H.사용자들.append({**새, "역할이름": _새역할[역할]})                 # 메모리 (hyeobeop import 때 손본 꼴과 같게)
    activity.남기기("권한", activity.누구(q), f"사용자 추가 — {이름} ({_새역할[역할]})")
    return {"됨": True, "사람": 새}


def _글검사(회차, q, 통째=False, 오탈자=False):
    """12/9 원고 글 검사 (pipeline/text_check.py — 교정툴 저장 · Claude 교정과 같은 기준). 사람 길이라 정답 바뀜은 경고.
    막음 = TC.Blocked (ValueError → 400 {오류}) · 돌려줌 = 경고 목록. 오탈자 = /api/typo-fix (바꿀 글은 이름 글자로 들어가 태그가 안 생김 — 글 잎만 미리 봄)"""
    import text_check as TC
    권 = q.get("권", "파이널")
    if 오탈자:
        if not q.get("바꿀"): return []                                   # 지우기만 — 새 글자 없음
        import bbdb, html as _h
        try:
            A, H = bbdb.읽기(회차); 경로 = q["경로"]
            it = (A if 경로[0] == "본문" else H)["items"][경로[1]]
            x = it
            for k in 경로[2:]: x = x[k]
            return [{**w, "판": 경로[0]} for w in TC.path_issues(it, 경로[2:], x, x + " " + _h.escape(q.get("바꿀", ""), quote=False), 경로[0], "human", 권) if not w["막음"]]
        except Exception:  # noqa: BLE001 — 오탈자 길 경고는 덤 (저장은 bbdb.고치기 가 판단)
            return []
    return TC.check_db_changes(회차, q.get("바뀜") or [], "human", 권, 통째=통째)


_ID칸 = ("type", "q_number", "group_range")


def _합본나누기(D):
    """12/10 본문+해설 합본 하나 (교정툴 「조판용 JSON 받기」 · 회차 파일) → (본문, 해설) 원고팀 두 파일 꼴.
    해설 = 번호 칸 + 해설 칸 (pipeline/proofing_link.py 해설칸 — 지금 BB DB 해설.json 과 같은 칸), 본문 = 나머지. 머리 guide 는 해설에.
    같은 덩어리를 양쪽에 그대로 두면 교정툴 저장이 본문 쪽에만 써서 두 파일 값이 갈라짐 (merge_split '값이 두 파일에서 다름') → 나눠서 넣음.
    교정툴만 쓰는 칸 (_report · _answer_key · graph_image · id …) 은 넣지 않음 — 3점 (_report.three_point) 만 points 로 옮김"""
    import proofing_link as PL, suneung_sae as SS
    def 칸(o, 세트=None, 해설=False):
        out = {}
        for k, v in o.items():
            if k in _ID칸: out[k] = v
            elif k == "problems" and isinstance(v, list): out[k] = [칸(p, o, 해설) for p in v]
            elif str(k).startswith("_") or k in PL.교정툴칸: continue
            elif (k in PL.해설칸) == 해설: out[k] = v
        if not 해설 and "points" not in out and "배점" not in out and o.get("q_number") is not None and SS._pts(o, 세트) in (3, "3"):
            out["points"] = 3
        return out
    items = D.get("items") or []
    if not any(k in PL.해설칸 for o in items for x in [o] + list(o.get("problems") or []) for k in x):
        raise ValueError("해설이 없어요 — 본문 · 해설 두 파일이나 교정툴 조판용 JSON 하나를 골라 주세요")
    머리 = {k: v for k, v in D.items() if k != "items" and not str(k).startswith("_")}
    A = {**{k: v for k, v in 머리.items() if k != "guide"}, "items": [칸(o) for o in items]}
    H = {**머리, "items": [칸(o, 해설=True) for o in items]}
    return A, H


def _문항들(A):
    """본문 문항 (세트 하위 문항 포함) [(문항, 세트 | None)]"""
    out = []
    for o in A.get("items") or []:
        if o.get("type") == "set": out += [(p, o) for p in o.get("problems") or []]
        else: out.append((o, None))
    return out


def _3점이어받기(A, 지금회차):
    """12/10 넣을 본문 (A — 이 사본만 고침) 에 3점 정보 (points · 배점 · _report.three_point) 가 하나도 없으면 지금 원고 (BB_DB/<회차>/본문.json) 의 3점을 문항 번호대로 옮김.
    → (경고 [], 이어받은 번호 [])"""
    import bbdb, suneung_sae as SS
    if any(SS._pts(o, s) for o, s in _문항들(A)):
        return [], []
    지금 = None
    if 지금회차:
        try: 지금 = bbdb.읽기(지금회차)[0]
        except Exception: 지금 = None
    if not 지금:
        return ["3점 정보 없음 — [3점] 표시가 빠져요"], []
    점 = {o.get("q_number"): SS._pts(o, s) for o, s in _문항들(지금) if SS._pts(o, s)}
    if not 점:
        return ["3점 정보 없음 — [3점] 표시가 빠져요 (지금 원고에도 3점이 없어요)"], []
    새 = {o.get("q_number"): o for o, _ in _문항들(A)}
    받음 = sorted(n for n in 점 if n in 새)
    for n in 받음: 새[n]["points"] = 점[n]
    경고 = [f"3점 정보 없음 — 지금 원고에서 이어받음 ({' · '.join(map(str, 받음))})"]
    빠짐 = sorted(n for n in 점 if n not in 새)
    if 빠짐: 경고.append(f"3점 이어받기 — 새 원고에 없는 번호는 건너뜀 ({' · '.join(map(str, 빠짐))})")
    return 경고, 받음


def _도표경고(A, 회차):
    """12/10 도표 그림 파일 (chart_image) 이 그림 폴더에 없고 도표 데이터 (source_data) 가 있는 문항 — bbdb.짓기 가 CSV 로 SVG 를 그림"""
    import bbdb
    out = []
    for o, _ in _문항들(A):
        if o.get("chart_image") and o.get("source_data") and not os.path.exists(os.path.join(bbdb.그림폴더, o["chart_image"])):
            n = o.get("q_number")
            그림 = os.path.exists(os.path.join(bbdb.폴더(회차), f"도표_{n}.svg"))
            out.append(f"{n}번 도표 그림 없음 — CSV 로 그림" if 그림 else f"{n}번 도표 그림 없음 — CSV 로도 그리지 못했어요")
    return out


def edit_api(path, q):
    if (path in _이름필요 or (path == "/api/ms-reset" and not q.get("미리"))) and not q.get("누가"):
        raise ValueError("누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩")
    if path == "/api/confirm" and not q.get("이름"):
        raise ValueError("누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩")
    고정 = os.environ.get("NE_USER", "").strip()                      # 12/7 PC 마다 이름 고정 (start.bat) — 그 이름이 아닌 쓰기는 거절
    if 고정 and q.get("누가") and q["누가"] != 고정 or 고정 and path == "/api/confirm" and q.get("이름") != 고정:
        raise ValueError(f"이 PC 는 {고정} 님으로 켜져 있어요 — 다른 이름으로는 고칠 수 없어요")
    if path == "/api/collab":
        return 협업(q)
    if path == "/api/font-check":                                          # 12/7 그 책 고른 서체 세트의 서체 파일이 다 있나 (책 화면 '서체 없음' 띠 — header-addon.js). 읽기만 · 누구나
        from serve_parts import fontcheck
        if q.get("글자"):                                                   # 12/8 {서체: 쓴 글자} → 서체에 없는 글자 (조판 지면 typeset.html → 교정 · 조판 화면 띠)
            return fontcheck.빠진글자(q.get("권", "파이널"), q.get("세트"), q.get("글자"))
        return fontcheck.검사(q.get("권", "파이널"), q.get("세트"))
    if path == "/api/edit-lock":                                             # 12/8 회 편집 잠금 — 잡기 · 살아있음 · 놓기 · 넘겨받기 (PM) · 보기 · 확인 (serve_parts/editlock.py)
        return editlock.처리(q)
    if path == "/api/user-add":                                              # 12/8 관리 › 사용자 [사용자 추가] — PM (관리자 · 최고관리자) 만
        import hyeobeop as H
        if next((u for u in H.사용자들 if u["이름"] == activity.누구(q)), {}).get("역할") != "관리자":
            raise ValueError("사용자 추가는 PM/팀장 (관리자) 만 할 수 있어요")
        return 사용자추가(q)
    if path == "/api/activity":                                              # 관리 › 활동 기록 (12/7) — PM (관리자) 만
        import hyeobeop as H
        if next((u for u in H.사용자들 if u["이름"] == activity.누구(q)), {}).get("역할") != "관리자":
            raise ValueError("활동 기록은 PM/팀장 (관리자) 만 볼 수 있어요")
        return {"기록": activity.읽기()}
    if path in ("/api/archive-list", "/api/archive-read"):                 # 12/10 보관 기록 보기 (보기만) — PM · 최고관리자만 (serve_parts/archive.py)
        import hyeobeop as H
        if not H.관리자인가(activity.누구(q)):                               # 최고관리자도 참 (hyeobeop 이 역할을 '관리자' 로 읽음)
            raise ValueError("보관 기록은 PM/팀장 · 최고관리자만 볼 수 있어요")
        from serve_parts import archive
        return archive.목록(q) if path == "/api/archive-list" else archive.읽기(q)
    if path == "/api/ms-import" and q.get("새형식"):                     # 원고팀 새 형식 (본문 · 해설) → 그 회 BB DB 새로 · 권 설정 이음 (2026-11-24)
        import bbdb, suneung_sae as SS
        N = q["새형식"]; A, H = N.get("본문"), N.get("해설")
        합본 = bool(N.get("합본"))                                       # 12/10 교정툴 「조판용 JSON 받기」 · 회차 파일 하나 (화면이 같은 내용을 본문 · 해설 양쪽에 실음)
        if 합본 and SS.is_new(A):
            A, H = _합본나누기(A)
        if not (SS.is_new(A) and SS.is_new(H)):
            raise ValueError("원고팀 새 형식 (set · items) 본문 · 해설 두 파일이 아니에요")
        if A.get("set") != H.get("set"):
            raise ValueError(f"본문 ({A.get('set')}) 과 해설 ({H.get('set')}) 회차가 달라요")
        K = json.loads((ne_paths.P("원고") / f"권_{q.get('권', '파이널')}.json").read_text(encoding="utf-8"))
        r = next((x for x in K["회"] if x.get("회차") == A.get("set")), None)
        if not r:
            raise ValueError(f"권 설정에 {A.get('set')} 회가 없어요")
        editlock.확인(q.get("권", "파이널"), r["회"], activity.누구(q), 엄격=True)   # 12/8 회 편집 잠금 — 그 회 편집권 ([편집하기]) 을 가진 사람만 원고 넣기
        # 12/7 다시 넣기 (이미 원고가 있는 회를 새 원고로 바꿈) = PM (관리자) 만 + 확인. 그 회에서 고친 것은 원고에서 빠지고 기록 (보관) 만 남아서
        import hyeobeop as HB
        다시 = bool(r.get("BB_DB") and os.path.isdir(bbdb.폴더(r["BB_DB"])))
        if q.get("미리"):                                                # 화면이 넣기 전에 물어봄 (header-addon.js) — 아무것도 바꾸지 않음
            고침 = bbdb.이력(r["BB_DB"]) if 다시 else []
            문항 = sorted({str(x.get("이름", "")).split("번")[0] for x in 고침 if x.get("이름")}, key=lambda s: int(s) if s.isdigit() else 999)
            try:
                반영 = sum(1 for c in HB.읽기(q.get("권", "파이널"), r["회"]).get("교정", []) if c.get("상태") == "반영됨") if 다시 else 0
            except Exception:
                반영 = 0
            기록 = {"교정": 0, "팀원": 0, "메모": 0, "코멘트": 0}              # 12/10 [교정 기록 비우기] 체크 상자 옆 건수 (다시 넣기 · PM 일 때 화면이 보여 줌)
            if 다시:
                try:
                    import proofing_link as PL
                    h = HB.기록수(q.get("권", "파이널"), r["회"]); t = PL.기록수(r["BB_DB"])
                    기록 = {"교정": h["교정"] + h["반영기록"], "팀원": h["팀원"], "메모": t["메모"], "코멘트": t["코멘트"]}
                except Exception:
                    pass
            return {"미리": True, "회": r["회"], "회차": r.get("회차"), "다시": 다시, "버전": r.get("버전"), "고친수": len(고침), "고친문항": 문항,
                    "반영교정": 반영, "관리자": HB.관리자인가(activity.누구(q)), "기록있음": 기록, "합본": 합본}
        if q.get("기록비우기"):                                          # 12/10 교정 기록 비우기 = 다시 넣기 · PM 만 (화면도 PM 에게만 체크 상자를 보임)
            if not HB.관리자인가(activity.누구(q)):
                raise ValueError("교정 기록 비우기는 PM 만 할 수 있어요")
            if not 다시:
                raise ValueError("교정 기록 비우기는 원고 다시 넣기에서만 할 수 있어요")
        if 다시 and not HB.관리자인가(activity.누구(q)):
            raise ValueError(f"{r['회']}회는 이미 원고가 있어요 — 원고 다시 넣기는 PM (관리자) 만 할 수 있어요")
        if 다시 and not q.get("확인"):
            raise ValueError(f"{r['회']}회 원고를 새 원고로 바꾸려면 확인이 필요해요 — 다시 시도해 주세요")
        경고, 이어받은 = _3점이어받기(A, r.get("BB_DB") if 다시 else None)   # 12/10 3점 정보가 하나도 없으면 지금 원고에서 (넣는 원고 사본에만)
        up = ne_paths.P("_work") / "원고" / "올림" / time.strftime("%m%d_%H%M%S"); up.mkdir(parents=True, exist_ok=True)
        ps = []
        for k, d in (("본문", A), ("해설", H)):
            p = up / f"{A['set']}_{k}.json"; p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"); ps.append(str(p))
        try:
            회차, 엔진입력, 보관 = bbdb.넣기(*ps)                              # 12/10 보관 먼저 (GAP-28) — 못 하면 아무것도 안 씀
        except bbdb.보관실패 as e:
            raise ValueError(f"이전 원고를 보관하지 못해 넣지 않았어요 — {e}")
        dbr = f"_work/BB_DB/{회차}"
        r.update({"원고": {"본문": f"{dbr}/옮김_본문.json", "해설": f"{dbr}/옮김_해설.json"}, "약속": None, "엔진입력": 엔진입력, "BB_DB": 회차,
                  "상태": f"원고팀 새 형식 · BB DB ({time.strftime('%Y-%m-%d')})", "버전": int(r.get("버전") or 0) + 1, "받은날": time.strftime("%Y-%m-%d")})
        (ne_paths.P("원고") / f"권_{q.get('권', '파이널')}.json").write_text(json.dumps(K, ensure_ascii=False, indent=1), encoding="utf-8")
        B = json.loads((ne_paths.P(엔진입력)).read_text(encoding="utf-8"))
        f = EDIT / f"{q.get('권', '파이널')}_{r['회']:02d}.json"           # 새 원고 = 교체 풀림 (교체는 옛 원고 기준)
        if f.exists():
            E = json.loads(f.read_text(encoding="utf-8")); E.update(원고=엔진입력, 바꿈={}); f.write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding="utf-8")
        경고 += _도표경고(A, 회차)                                          # 12/10 도표 그림 파일이 없어 CSV 로 그린 문항
        비움 = None
        if q.get("기록비우기"):                                            # 12/10 원고 보관 폴더 안 기록/ 에 옛 기록을 복사한 뒤 비움 (단계는 그대로)
            if not 보관: 보관 = bbdb.새보관폴더(회차)
            기록폴더 = os.path.join(보관, "기록")
            try:
                import proofing_link as PL
                h = HB.기록비우기(q.get("권", "파이널"), r["회"], 기록폴더); t = PL.기록비우기(회차, 기록폴더)
                비움 = {"교정": h["교정"] + h["반영기록"], "팀원": h["팀원"], "메모": t["메모"], "코멘트": t["코멘트"]}
                경고.append(f"교정 기록 비움 — 보관: {ne_paths.rel(기록폴더)}/")
            except Exception as e:  # noqa: BLE001 — 원고는 이미 들어감. 기록만 그대로 (복사 실패면 비우지 않음)
                경고.append(f"교정 기록을 비우지 못했어요 — {e} (원고는 넣었어요 · 교정 기록은 그대로)")
        note = (B.get("BB_DB") or {}).get("경고", [])
        if any(x.startswith("3점 정보 없음") for x in 경고):                  # 같은 말 두 번 안 하게 (suneung_sae 의 '배점(3점) 칸 없음')
            note = [x for x in note if not x.startswith("배점(3점) 칸 없음")]
        경고 += note
        덧 = (" · 합본 1개 파일" if 합본 else " · 본문 · 해설 두 파일") + (f" · 3점 이어받음 ({len(이어받은)}문항)" if 이어받은 else "") \
            + (f" · 교정 기록 비움 (교정 {비움['교정']} · 팀원 {비움['팀원']} · 메모 {비움['메모']} · 코멘트 {비움['코멘트']})" if 비움 else "") \
            + (f" · 보관: {ne_paths.rel(보관)}/" if 보관 else "")
        activity.남기기("원고", activity.누구(q), f"원고 넣기 — {회차} v{r['버전']} (문항 {len(B['items'])}){덧}", q.get("권", "파이널"), r["회"],
                       보관=os.path.basename(보관) if 보관 else "")   # 12/10 보관 이름 칸 — 활동 기록 줄 → 보관 기록 화면
        return {"원고": 엔진입력, "문항": len(B["items"]), "회차": 회차, "버전": r["버전"], "회들": K["회"], "경고": 경고,
                "보관": ne_paths.rel(보관) if 보관 else None, "합본": 합본, "기록비움": 비움}
    if path == "/api/ms-import":                                          # 원고 JSON (BB 꼴) — 검사 후 _work/원고/올림/
        B = q["내용"]
        if not isinstance(B, dict) or not isinstance(B.get("items"), list) or not B["items"]:
            raise ValueError("원고 JSON 꼴이 아닙니다 (items 가 없음)")
        name = pathlib.Path(q.get("이름") or "원고.json").name
        dst = ne_paths.P("_work") / "원고" / "올림" / f"{time.strftime('%m%d_%H%M%S')}_{name}"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
        activity.남기기("원고", activity.누구(q), f"원고 넣기 — {name} (문항 {len(B['items'])})", q.get("권", ""), q.get("회", ""))
        return {"원고": ne_paths.rel(dst), "문항": len(B["items"]), "회": B.get("set")}
    if path in ("/api/typo-find", "/api/typo-fix", "/api/typo-log", "/api/q-field", "/api/q-save", "/api/ms-revert", "/api/ms-reset", "/api/spell-check", "/api/spell-ignore", "/api/item-source", "/api/item-save"):   # 문제 수정 · 지면 오탈자 → BB DB (시제품 2026-11-24, 만들기/bbdb.py) — 권 설정 › 회 › BB_DB 가 있는 회만
        import bbdb
        회차 = _kwon_hoe(q).get("BB_DB")
        if not 회차:
            raise ValueError("이 회는 BB DB 와 이어져 있지 않아요 (권 설정 › 회 › BB_DB)")
        if path in ("/api/typo-fix", "/api/q-save", "/api/ms-revert", "/api/item-save") or (path == "/api/ms-reset" and not q.get("미리")):
            editlock.확인(q.get("권", "파이널"), q.get("회", "01"), activity.누구(q))   # 12/8 회 편집 잠금 — 남이 편집 중이면 원고 칸 저장 거절
        if path == "/api/typo-find":
            return {"후보": bbdb.찾기(회차, q.get("문항"), q.get("글", ""), q.get("앞", ""), q.get("뒤", ""))}
        if path == "/api/typo-fix":
            검사 = _글검사(회차, q, 오탈자=True)                              # 12/9 바꿀 글은 이름 글자로 들어가 태그는 못 넣음 — 경고만
            rec, 엔진입력 = bbdb.고치기(회차, q["경로"], int(q["자리"]), q["글"], q.get("바꿀", ""), q.get("누가", ""))
            return {"기록": rec, "원고": 엔진입력, "검사": 검사}
        if path == "/api/item-source":                                      # 원고 수정 창 = 문항 JSON 원문 (본문 · 해설 덩어리) + 받은 원고 (11/25)
            원문 = bbdb.문항원문(회차, q.get("문항"))
            자리 = {(d["판"], d["차례"]) for d in 원문}
            버전, 본 = [{"버전": 1, "누가": "원고팀", "시각": _kwon_hoe(q).get("받은날") or "", "종류": "받은 원고"}], set()   # 이 문항 버전 — v1 = 받은 원고, 그 뒤 반영 한 번 = 한 버전 (BB DB 이력)
            for r in bbdb.이력(회차):
                k = r.get("묶음") or f"n{r.get('번호')}"
                if k in 본 or r.get("전체전") is None or (r["경로"][0], r["경로"][1]) not in 자리: continue
                본.add(k); 버전.append({"버전": len(버전) + 1, "누가": r.get("누가") or "—", "시각": r.get("시각", ""), "종류": r.get("종류") or "원고 수정"})
            try:
                import hyeobeop as HB; HD = HB.읽기(q.get("권", "파이널"), q.get("회", "01"))
                for v in 버전[1:]: v["교"] = HB.그때교(HD, v["시각"])         # 그 수정이 몇 교 때였나
            except Exception: pass
            return {"원문": 원문, "받은": bbdb.문항원문(회차, q.get("문항"), 받은=True), "버전": 버전}
        if path == "/api/item-save":
            검사 = _글검사(회차, q, 통째=True)                                # 12/9 글 검사 — 막음이면 여기서 거절 (TC.Blocked = 400)
            recs, 엔진입력 = bbdb.문항저장(회차, q.get("바뀜") or [], q.get("누가", ""))
            if _edit(q).get("바꿈"): 엔진입력 = _교체반영(q)["원고"]
            import hyeobeop as HB                                        # PM 직접 수정도 교정 목록에 '반영됨' 으로 (한 목록 — 11/25 명진)
            HD = HB.읽기(q.get("권", "파이널"), q.get("회", "01")); HB.직접수정기록(HD, recs, q.get("누가", "")); HB.쓰기(HD, q.get("권", "파이널"), q.get("회", "01"))
            return {"기록": [{k: v for k, v in r.items() if k not in ("전체전", "전체후")} for r in recs], "원고": 엔진입력, "검사": 검사}
        if path == "/api/q-field":
            return {"칸": bbdb.칸목록(회차, q.get("문항"))}
        if path == "/api/q-save":
            검사 = _글검사(회차, q)                                          # 12/9 글 검사 — 막음이면 여기서 거절 (TC.Blocked = 400)
            import text_check as TC
            서식 = all(TC.plain(c.get("전")) == TC.plain(c.get("후")) for c in q.get("바뀜") or [] if c.get("전") != c.get("후"))
            recs, 엔진입력 = bbdb.칸저장(회차, q.get("바뀜") or [], q.get("누가", ""), "서식" if 서식 else "")   # 12/9 서식만 바뀜 = 이력 종류 '서식'
            if _edit(q).get("바꿈"): 엔진입력 = _교체반영(q)["원고"]          # 교체된 문항이 있으면 고친 원고로 다시 짬 (교정 협업 11/25)
            return {"기록": recs, "원고": 엔진입력, "검사": 검사}
        if path == "/api/ms-reset":                                    # 이 문항만 원고팀에게 받은 그대로 (한 번의 반영 — 되돌리기로 다시 살림)
            if q.get("미리"):
                return {"칸": bbdb.받은원고로(회차, q.get("문항"), 미리=True)}
            recs, 엔진입력 = bbdb.받은원고로(회차, q.get("문항"), q.get("누가", ""))
            if _edit(q).get("바꿈"): 엔진입력 = _교체반영(q)["원고"]
            return {"기록": recs, "원고": 엔진입력}
        if path == "/api/spell-check":                                    # 오타 · 맞춤법 · 띄어쓰기 — 지금은 내부 규칙 (이 컴퓨터 안). 외부 엔진 · 회사 AI 는 개발 · 운영 검토 (문서/맞춤법_검사.md)
            import matchum_geomsa as MG
            return {"결과": MG.검사(회차, MG.무시목록(회차)), "검사기": "내부 규칙 (이 컴퓨터 안 — 원고를 밖으로 보내지 않음)", "검토": "한국어 맞춤법 · 띄어쓰기 · 문맥 검사 엔진 (사내 설치형 · 회사 승인 API) 연결은 개발 · 운영 검토 필요"}
        if path == "/api/spell-ignore":
            import matchum_geomsa as MG
            return {"무시": MG.무시더하기(회차, q["열쇠"])}
        if path == "/api/ms-revert":                                  # 마지막 [반영하기] 되돌리기
            recs, 엔진입력 = bbdb.되돌리기(회차, q.get("누가", ""))
            import hyeobeop as HB
            HD = HB.읽기(q.get("권", "파이널"), q.get("회", "01")); HB.묶음되돌림(HD, {r.get("되돌린묶음") for r in recs}, q.get("누가", "")); HB.쓰기(HD, q.get("권", "파이널"), q.get("회", "01"))
            if _edit(q).get("바꿈"): 엔진입력 = _교체반영(q)["원고"]
            return {"기록": recs, "원고": 엔진입력, "더": bool(bbdb.되돌릴묶음(회차))}
        return {"BB_DB": 회차, "이력": [{k: v for k, v in r.items() if k not in ("전체전", "전체후")} for r in bbdb.이력(회차)[::-1]], "되돌릴": bool(bbdb.되돌릴묶음(회차))}
    if path == "/api/edit-read":                                          # 편집 상태 — 없으면 권 설정 그 회 엔진 입력으로 시작
        f = EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json"
        E = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        if not E.get("원고") or not (ne_paths.P(E["원고"])).exists():   # 저장된 원고 파일이 없어졌으면 (지운 시험 버전 등) 권 설정 엔진 입력으로 (2026-11-24)
            E["원고"] = _orig_bb(q)
        if _kwon_hoe(q).get("BB_DB") and not E.get("바꿈"):              # BB DB 회 = 늘 DB 의 마지막 엔진 입력 (다른 창 · 되돌리기 뒤에도 같게) · 문제를 교체한 회는 교체한 원고 그대로
            E["원고"] = _orig_bb(q)
        return E
    if path == "/api/inspect":                                              # 검수 화면 (2026-11-16 저녁) — 지금 있는 데이터만: 나에게 온 확인 전 메모 · 새 원고 (확정은 기능 자리만)
        나 = q.get("나") or ""
        권 = q.get("권", "파이널")
        메모 = []
        for f in sorted(EDIT.glob(f"{권}_*.json")):
            E = json.loads(f.read_text(encoding="utf-8"))
            회 = f.stem.split("_")[-1]
            try:
                B = json.loads((ne_paths.P(E.get("원고") if E.get("원고") else _orig_bb({"권": 권, "회": 회}))).read_text(encoding="utf-8"))
                유형 = {o["q_number"]: o.get("type_tag", "") for o in B["items"]}
            except Exception:
                유형 = {}
            for m in (E.get("메모") or {}).values():
                if m.get("지움") or m.get("상태") == "확인" or (나 and m.get("작성자") == 나):
                    continue
                메모.append({"회": 회, "문항": m.get("문항"), "유형": 유형.get(m.get("문항"), ""), "번호": m.get("번호"), "내용": m.get("내용", ""),
                           "작성자": m.get("작성자", ""), "시각": m.get("시각"), "답글": len(m.get("답글") or [])})
        메모.sort(key=lambda m: -(m.get("시각") or 0))
        원고 = []
        rf = ne_paths.P("_work") / "문제은행" / "실제.json"
        if rf.exists():
            R = json.loads(rf.read_text(encoding="utf-8"))
            for 회차, info in R.get("회원고", {}).items():
                v = info["버전들"][-1]
                비교 = next((c for c in reversed(R.get("비교", [])) if c.get("회차") == 회차 and c.get("후") == f"v{v['버전']}"), {})   # 원고 두 버전 문항 단위 비교 (만들기/eunhaeng.py diff — 지문 · 선지 · 정답 · 해설)
                원고.append({"회": f"{int(re.sub(r'[^0-9]', '', 회차) or 1):02d}", "회차": 회차, "버전": v["버전"], "받은날": v["받은날"], "문항": v.get("문항"), "바뀐 번호": v.get("바뀐 번호") or [],
                           "바뀐 문항": 비교.get("목록") or [{"번호": n, "바뀜": []} for n in v.get("바뀐 번호") or []]})
        K = json.loads((ne_paths.P("원고") / f"권_{권}.json").read_text(encoding="utf-8"))
        for r in K["회"]:                                                # BB DB 회 = 권 설정 (원고팀 새 형식 — 문제은행 회원고 기록 밖, 2026-11-24)
            if not r.get("BB_DB"): continue
            try: n = len(json.loads((ne_paths.P(_orig_bb({"권": 권, "회": r["회"]}))).read_text(encoding="utf-8"))["items"])
            except Exception: n = None
            원고 = [x for x in 원고 if x["회차"] != r.get("회차")] + [{"회": f"{r['회']:02d}", "회차": r.get("회차"), "버전": r.get("버전"), "받은날": r.get("받은날") or "", "문항": n, "바뀐 번호": [], "바뀐 문항": []}]
        원고.sort(key=lambda x: x["받은날"], reverse=True)
        from serve_parts import notice
        원고 = notice.거르기(원고, 나, 권)                                  # 12/7 이 사람이 이미 읽은 버전은 '새 원고' 에서 뺌 (알림 읽음)
        확정 = []                                                          # 확정 기다림 = 원고가 있는 회 중 아직 검수 중 (새 버전으로 풀린 회 포함)
        열린 = {}
        for m in 메모: 열린[m["회"]] = 열린.get(m["회"], 0) + 1
        for r in K["회"]:
            if not r.get("원고"): continue
            c = 확정상태({"권": 권, "회": r["회"]})
            if c["상태"] != "확정":
                확정.append({"회": f"{r['회']:02d}", "회차": r.get("회차"), "버전": c["버전"], "풀림": c.get("풀림"), "열린메모": 열린.get(f"{r['회']:02d}", 0)})
        return {"메모": 메모, "확정": 확정, "원고": 원고}
    if path == "/api/notice-read":                                          # 12/7 알림 '새 원고 도착' 읽음 — 그 회 지금 버전을 이 사람이 읽은 것으로
        from serve_parts import notice
        return notice.읽음(q.get("나") or q.get("누가") or "", q.get("권", "파이널"), q.get("회", "01"))
    if path == "/api/confirm-status":
        return 확정상태(q)
    if path == "/api/confirm":                                              # 회 확정 · 풀기 — 관리자만 (권한 자리)
        r = 확정하기(q)
        activity.남기기("확정", q.get("이름") or activity.누구(q), "확정 풀기" if q.get("풀기") else f"회 확정 — v{r.get('버전')}", q.get("권", "파이널"), q.get("회", "01"))
        return r
    if path == "/api/version-name":
        return {"이름": 버전이름(q)}
    if path == "/api/edit-save":                                          # 원고 · 단계 · 메모 · 출력 (손보기 없음 — 2026-11-16)
        f = EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        with _편집저장잠금:                                               # 12/8 코드리뷰 — 확인 (_기준) 과 쓰기를 한 번에: 둘이 거의 같이 저장하면 둘 다 확인을 통과해 앞 사람 메모가 말없이 사라졌음
            old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            if old.get("저장") and q.get("_기준") != old["저장"]:          # 옛 창 (다른 브라우저 · 오래 열어 둔 화면) 의 저장은 덮어쓰지 않음 — 열 때 본 저장 시각과 지금 파일이 같을 때만 (11/24: 지운 메모 12개가 옛 창 자동 저장으로 되살아났음)
                return {"충돌": True, "저장": old["저장"]}
            새 = {k: v for k, v in q.items() if not k.startswith("_") and k != "손보기"}
            편집중 = editlock.누가편집중(q.get("권", "파이널"), q.get("회", "01"))
            if 편집중 and 편집중["누가"] != activity.누구(q):                # 12/8 회 편집 잠금 — 남이 편집 중이면 원고 경로 · 문제 교체는 그대로 (메모 · 출력 · 교재명은 저장)
                for k in ("원고", "바꿈", "원본원고"):
                    if k in old: 새[k] = old[k]
                    else: 새.pop(k, None)
            rec = {**{k: v for k, v in old.items() if k != "손보기"}, **새, "저장": time.strftime("%Y-%m-%d %H:%M:%S")}
            f.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        return {"파일": ne_paths.rel(f), "저장": rec["저장"]}
    if path == "/api/job-list":                                          # 홈 '이어서 작업하기' — 저장된 편집 (_work/편집/<권>_<회>.json)
        out = []
        for f in sorted(EDIT.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            d = json.loads(f.read_text(encoding="utf-8"))
            out.append({"권": d.get("권"), "회": d.get("회"), "교재명": d.get("교재명"), "단계": d.get("단계"), "저장": d.get("저장")})
        return out
    if path == "/api/bank":                                              # 문제 변경 후보 — 그 번호 예비 문항 (원고팀 JSON). 12/7 시연 모드 (수능 DX 시연 은행) 지움
        word = (q.get("찾기") or "").lower()
        f = ne_paths.P("_work") / "문제은행" / "실제.json"
        if not f.exists():
            return {"없음": "문제은행이 아직 없어요 — 담당자에게 알려 주세요 (python3 만들기/eunhaeng.py)", "목록": []}
        L = json.loads(f.read_text(encoding="utf-8"))["예비"].get(str(q.get("문항")), [])
        used = _book_keys(q) | _book_spares(q)                           # 이 책 6회 어디든 쓰인 문항 · 한 번 쓴 예비는 뺌
        if not L:
            return {"없음": f"{q.get('문항')}번 예비 문항이 아직 없어요. 원고팀이 번호별 예비 문항을 보내 주면 여기에 떠요.", "목록": []}   # 넣는 법: python3 만들기/eunhaeng.py --예비 <본문> <해설>
        L = [{k: v for k, v in x.items() if k not in ("본문", "해설")} for x in L if not x.get("검사") and x["id"] not in used and x["지문키"] not in used]
        if word:
            L = [x for x in L if word in (x["첫줄"] + x["출처"]).lower()]
        return {"수": len(L), "목록": L[:int(q.get("최대") or 60)]}
    if path == "/api/q-swap":                                        # 문제 변경 (실제) — 원고팀 원고 JSON 그 번호 자리에 예비 문항을 끼우고 콘텐츠틀 입구부터 다시 (개발팀 JSON 과 같은 길)
        editlock.확인(q.get("권", "파이널"), q.get("회", "01"), activity.누구(q))   # 12/8 회 편집 잠금
        f = EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json"
        E = _edit(q)
        swap = {n: b for n, b in (E.get("바꿈") or {}).items() if not b.startswith("DX-")}   # 옛 시연 교체가 남아 있으면 버림 (실제 원고에 DX 안 닿게)
        if q.get("id"):
            swap[str(q["문항"])] = q["id"]
        else:
            swap.pop(str(q["문항"]), None)
        R = json.loads((ne_paths.P("_work") / "문제은행" / "실제.json").read_text(encoding="utf-8")) if swap else {"예비": {}}
        bank = {x["id"]: x for L in R["예비"].values() for x in L}
        out, warn = _orig_bb(q), []
        if swap:
            out, warn, B = _build(q, swap, bank, f"_work/원고/편집", f"_work/원고/BB_FINAL_{q.get('회', '01')}_편집.json")
        E.update(원본원고=_orig_bb(q), 원고=out, 바꿈=swap, 저장=time.strftime("%Y-%m-%d %H:%M:%S"))
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding="utf-8")
        return {"원고": out, "바꿈": swap, "경고": warn, "저장": E["저장"]}
    if path == "/api/job":
        return run_job(q["종류"], q)
    if path == "/api/job-status":
        return JOBS.get(q["번호"], {"상태": "없음"})
    if path == "/api/proof-list":                                          # 그 단계 교정 목록 (+ 다음 단계 반영 상태)
        f = ne_paths.P("_work") / "교정" / q["단계"] / "교정목록.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    if path == "/api/open-folder":                                          # 만든 PDF 폴더를 Finder 로 (이 컴퓨터에서만 — 127.0.0.1)
        p = (ne_paths.P(q["경로"])).resolve()
        if not any(d.resolve() in p.parents or d.resolve() == p for d in (ROOT, ne_paths.WORK)):   # 12/7 _work 를 저장소 밖 (NE_WORK_DIR — 공용 폴더) 에 둬도 열리게
            raise ValueError("이 폴더 밖")
        if os.name == "nt":                                              # 윈도 = 탐색기 (2026-11-23)
            subprocess.run(["explorer", "/select,", str(p)] if p.is_file() else ["explorer", str(p)])
        else:
            subprocess.run(["open", "-R", str(p)] if p.is_file() else ["open", str(p)])
        return {"열림": ne_paths.rel(p)}
    if path == "/api/edit-log":                                          # 메모(M-) · 문제 변경(B-) → 그 단계 교정 목록 (13번과 같은 번호 체계). 옛 손보기 S- 줄은 지움
        d = ne_paths.P("_work") / "교정" / pathlib.Path(q["단계"]).name
        d.mkdir(parents=True, exist_ok=True)
        f = d / "교정목록.json"
        E = json.loads((EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json").read_text(encoding="utf-8"))
        판이름 = 버전이름(q)                                                 # '1교 · FINAL-01 v1 (11/13)' — 교정 회차 + 원고 차례
        rows = [r for r in (json.loads(f.read_text(encoding="utf-8")) if f.exists() else []) if not str(r.get("번호", ""))[:2] in ("S-", "M-", "B-")]
        for m in sorted((E.get("메모") or {}).values(), key=lambda m: m.get("번호", "")):
            if m.get("지움"): continue
            rows.append({"번호": m["번호"], "판": m.get("판", ""), "쪽": m.get("쪽", ""), "회차": 판이름, "문항": m.get("문항"), "칸": m.get("칸") or "문항", "원래 글": m.get("글", ""),
                         "주석 종류": "편집기 메모", "주석 내용": m.get("내용", "") + "".join(f" / ↳ {x.get('작성자')}: {x.get('내용')}" for x in m.get("답글", [])),
                         "작성자": m.get("작성자", ""), "나누기(짐작)": "질문", "나누기(확정)": m.get("나누기", ""), "상태": "확인" if m.get("상태") == "확인" else "확인 전", "메모": ""})
        for i, (n, bid) in enumerate(sorted((E.get("바꿈") or {}).items(), key=lambda x: int(x[0])), 1):
            rows.append({"번호": f"B-{i:03d}", "판": "학생용 · 교사용 · 해설", "쪽": "", "회차": 판이름, "문항": int(n), "칸": "문항 전체", "원래 글": "",
                         "주석 종류": "문제 변경 (예비)", "주석 내용": f"{n}번 → 예비 문항 {bid} (원고팀 JSON)", "작성자": "편집기",
                         "나누기(짐작)": "콘텐츠", "나누기(확정)": "콘텐츠", "상태": "반영됨", "메모": "되돌리기: 교정 탭 '되돌리기'"})
        f.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return rows
    if path == "/api/proof-status":                                          # 사람이 정함: 나누기(확정) · 상태(확인됨 등) · 메모
        f = ne_paths.P("_work") / "교정" / q["단계"] / "교정목록.json"
        rows = json.loads(f.read_text(encoding="utf-8"))
        for r in rows:
            if r["번호"] == q["번호"]:
                for k in ("나누기(확정)", "상태", "메모"):
                    if k in q: r[k] = q[k]
        f.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return rows
    return None
