"""정답 및 해설 교정 툴 — 로컬 서버.

usage:
  python server.py --data <봉투 JSON 파일 또는 폴더> [--port 8780] [--fake]

- 브라우저로 http://127.0.0.1:8780 을 열면 교정 뷰어가 뜬다(이 PC에서만 접속 가능).
- 저장은 디스크에 바로 쓴다(덮어쓰기 전 같은 폴더 .backup/ 에 시각 붙여 백업).
- "수정 요청"(오른쪽 창)·코멘트의 "Claude로 반영": 편집자가 봉투 하나에 대해 글로 요청하면 Sonnet 5.5(effort medium)가 제안을 낸다.
  해설 교정이면 해설 쪽만, 지문 교정 모드(또는 지문 글자를 골라 둔 요청)면 지문·발문·선지 수정안만(정답·어휘는 그대로).
  지문 수정안을 받아들이면 그 카드에 '연계 요소 점검'이 뜨고, "Claude로 반영"이 해설을 다시 맞추며 정답 성립을 다시 본다.
- "Claude로 반영": 지문을 고친 봉투를 Claude API로 보내 해석·해설·구문 해설을 다시 쓰게 하고, 바뀐 곳을 비교해서 적용한다.
- API 키: 화면의 "API 키" 버튼으로 넣는다(이 서버 메모리에만 둠). "이 PC에 기억"을 고르면
  사용자 폴더 ~/.ne_answer_key_tool/api_key 에 저장해 다음 실행 때 자동으로 읽는다.
  환경변수 ANTHROPIC_API_KEY가 있으면 그것을 먼저 쓴다. 키는 화면으로 되돌려 보내지 않는다(끝 4자리만 표시).
  ※ 웹조판 (12/9 GAP-05): /api/key · /api/revise · /api/refresh · /api/usage 는 늘 403 (AI_막은창구). 키 파일도 읽지 않음 — AI 교정은 Claude Code + ne-typeset MCP.
- --fake: API 없이 흐름만 시험(가짜 응답).
- 코멘트: 회차 파일마다 같은 폴더 comments/<파일 이름>.json 에 따로 저장(원고 봉투는 그대로 clean).
  여러 검토자가 같은 공유 폴더를 열어도 코멘트 단위로 합쳐 저장한다(같은 코멘트는 나중에 고친 쪽, 삭제는 표시만 남김).
- 내보내기(data/exports/): 조판용 JSON(_로 시작하는 내부 필드를 뺀 같은 봉투 구조)과
  PDF 파일(이 PC의 Microsoft Edge를 headless로 돌려 인쇄 창 없이 바로 만듦). --edge 로 Edge 경로 지정, --edge none 이면 끔.
"""
import argparse
import base64
import datetime
import re
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refresh as rf  # noqa: E402
import graph_svg  # noqa: E402 — 25번 도표 SVG(scripts/graph_svg.py, refresh가 scripts/를 경로에 넣음)


def check(env, stage="final"):
    """검증기 (refresh.check) — 조판 원고 잇기 (--typeset) 면 원고팀 새 형식의 정식 칸 points (배점 · 3점) 를 '옛 키' 로 잡지 않음 (12/7).
    교정툴 봉투 꼴은 3점을 _report.three_point 에 두고 points 를 뺀 칸으로 보지만, 원고팀 원고는 points 가 정식 칸이고 조판이 [3점] 을 이 값으로 찍음"""
    r = rf.check(env, stage)
    if PL:
        r = {**r, "errors": [x for x in r.get("errors") or [] if not re.search(r"옛 키/금지 키 points\b", str(x))]}
    return r

def _server_checks(envs, issues):
    """12/9 저장 응답 checks = 검증기 (check) ERR + 서버 글 검사 (pipeline/text_check.py) 의 막음 · 경고를 같은 꼴 [{q, errors, warnings}] 로.
    화면 (setChecks) 은 errors 만 문항 카드 빨간 상자 · 위 상태 줄에 보이므로 서버 검사 줄도 errors 에 '막음 · ' / '경고 · ' 를 붙여 넣음"""
    out = []
    for e in envs:
        q = e.get("q_number") or e.get("group_range")
        r = check(e)
        mine = PL.TC.check_lines([x for x in issues if x.get("q") == q or (isinstance(q, list) and x.get("q") == list(q))]) if PL else []
        out.append({"q": q, **r, "errors": list(r.get("errors") or []) + mine})
    return out


VIEWER = os.path.normpath(os.path.join(HERE, "..", "viewer", "answer_key_viewer.html"))
FONTS = os.path.normpath(os.path.join(HERE, "..", "viewer", "fonts"))   # 조판 디자인 글꼴(@font-face로 불러 씀)
DESIGN = os.path.normpath(os.path.join(HERE, "..", "viewer", "design"))  # 교재 디자인 CSS(정답·해설만 인쇄)
FONT_TYPES = {".ttf": "font/ttf", ".otf": "font/otf", ".woff2": "font/woff2", ".woff": "font/woff", ".css": "text/css; charset=utf-8"}
KEY_FILE = os.path.join(os.path.expanduser("~"), ".ne_answer_key_tool", "api_key")
ARGS = None
PL = None   # --typeset: 조판 원고 잇기 (웹조판 pipeline/proofing_link.py, 2026-12-07) — 있으면 회차 = _work/BB_DB/<회차>/ 본문 · 해설
COMMENT_LOCK = threading.Lock()


def _편집권(req):
    """12/8 회 편집 잠금 — 저장 전에 웹조판 서버 (/api/edit-lock 확인) 에 '이 사람이 이 회 편집권을 가졌나' 를 물음.
    12/8 코드리뷰: 웹조판 주소 = 켜기 때 받은 NE_SITE 만 믿음 (render.py 가 넘김). 화면이 보낸 site 는 쓰지 않음 —
    전엔 site 가 127.0.0.1 · localhost 가 아니면 (사내 서버 IP 로 열면) 확인을 건너뛰고 저장시켰음. NE_SITE 를 모르면 거절 (조판 원고는 잠금 없이 못 고침).
    돌려줌: None = 통과 · 글 = 막힌 이유"""
    import urllib.request, urllib.error
    site = str(os.environ.get("NE_SITE") or "")
    if not re.match(r"^https?://[\w.\-]+(:\d+)?$", site):
        return "웹조판 서버 주소를 몰라 편집권을 확인할 수 없어요 — 웹조판 서버 (start.bat · server/render.py) 로 교정툴을 다시 켜 주세요"
    body = json.dumps({"일": "확인", "회차": re.sub(r"\.json$", "", str(req.get("file") or "")), "누가": req.get("by") or "", "엄격": True}, ensure_ascii=False).encode("utf-8")
    try:
        urllib.request.urlopen(urllib.request.Request(site + "/api/edit-lock", data=body, method="POST"), timeout=5).read()
        return None
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read().decode("utf-8")).get("오류") or "편집권을 확인하지 못했어요"
        except Exception: return "편집권을 확인하지 못했어요"
    except Exception:
        return "웹조판 서버에 편집권을 확인하지 못했어요 — 웹조판 서버가 켜져 있는지 확인해 주세요"
KEY = {"value": None, "source": None}   # source: env | file | ui


def load_key():
    if os.environ.get("ANTHROPIC_API_KEY"):
        KEY.update(value=os.environ["ANTHROPIC_API_KEY"], source="env")
    elif os.path.isfile(KEY_FILE):
        KEY.update(value=open(KEY_FILE, encoding="utf-8").read().strip() or None, source="file")


def remember_key(value):
    os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
    with open(KEY_FILE, "w", encoding="utf-8") as f:
        f.write(value)
    try:
        os.chmod(KEY_FILE, 0o600)   # Windows에서는 사용자 폴더 권한을 따른다
    except OSError:
        pass


# ---------- API 사용량(이 PC·이 툴에서 부른 것만) ----------
USAGE_FILE = os.path.join(os.path.dirname(KEY_FILE), "usage.jsonl")
USAGE_LOCK = threading.Lock()
USAGE_CTX = threading.local()   # 요청마다 어떤 기능에서 불렀는지(kind)
# 100만 토큰당 달러: (입력, 출력, 캐시 읽기). 캐시 쓰기 = 입력 × 2(1시간 보관) / × 1.25(5분 보관)
# 출처: Anthropic 공식 가격(2026-11 기준). 가격이 바뀌면 여기만 고치면 된다.
PRICES = {
    "claude-sonnet-5-5": (2.00, 10.00, 0.10),
    "claude-sonnet-5": (2.00, 10.00, 0.20),
    "claude-opus-5-5": (4.00, 20.00, 0.20),
    "claude-opus-5": (5.00, 25.00, 0.50),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
    "claude-fable-5-2": (8.00, 40.00, 0.20),
}


def usage_cost(d):
    m = str(d.get("model") or "")
    p = PRICES.get(m) or next((v for k, v in PRICES.items() if m.startswith(k + "-")), None)
    if not p:
        return None
    inp, out, rd = p
    w1h, w5m = d.get("cache_write_1h"), d.get("cache_write_5m")
    if w1h is None and w5m is None:   # 나눔 정보가 없으면 툴 설정(1시간 보관)으로 본다
        w1h, w5m = d.get("cache_write", 0), 0
    usd = (d.get("input", 0) * inp + d.get("output", 0) * out + d.get("cache_read", 0) * rd
           + (w1h or 0) * inp * 2 + (w5m or 0) * inp * 1.25) / 1_000_000
    return round(usd, 6)


def log_usage(d):
    rec = {"at": datetime.datetime.now().isoformat(timespec="seconds"),
           "kind": getattr(USAGE_CTX, "kind", None) or "기타", **d, "usd": usage_cost(d)}
    with USAGE_LOCK:
        os.makedirs(os.path.dirname(USAGE_FILE), exist_ok=True)
        with open(USAGE_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def usage_summary():
    recs = []
    if os.path.isfile(USAGE_FILE):
        with USAGE_LOCK, open(USAGE_FILE, encoding="utf-8") as f:
            for line in f:
                try:
                    recs.append(json.loads(line))
                except ValueError:
                    pass
    today = datetime.date.today().isoformat()
    month = today[:7]

    def agg(rs):
        return {"calls": len(rs), "usd": round(sum(r.get("usd") or 0 for r in rs), 4),
                "unpriced": sum(1 for r in rs if r.get("usd") is None),
                "input": sum(r.get("input", 0) for r in rs), "output": sum(r.get("output", 0) for r in rs),
                "cache_read": sum(r.get("cache_read", 0) for r in rs), "cache_write": sum(r.get("cache_write", 0) for r in rs)}
    days = {}
    for r in recs:
        days.setdefault(r["at"][:10], []).append(r)
    kinds = {}
    for r in recs:
        if r["at"][:7] == month:
            kinds.setdefault(r.get("kind") or "기타", []).append(r)
    return {"since": recs[0]["at"] if recs else None, "file": USAGE_FILE,
            "today": agg(days.get(today, [])), "month": agg([r for r in recs if r["at"][:7] == month]), "total": agg(recs),
            "days": [{"day": k, **agg(v)} for k, v in sorted(days.items(), reverse=True)[:31]],
            "kinds": [{"kind": k, **agg(v)} for k, v in sorted(kinds.items())],
            "recent": recs[-20:][::-1]}


rf.USAGE_HOOK = log_usage
rf.COST_HOOK = usage_cost   # 제안 아래 요청 금액도 같은 단가로


# 12/9 GAP-05 (docs/spec/09_구현_차이.md) — 웹조판에서는 교정툴의 API 키 · Claude 호출 창구를 막음. AI 교정은 각자 Claude Code + ne-typeset MCP 로만.
# 창구 코드는 1208 판 그대로 두고 (다음 판을 받을 때 맞대기 쉽게) 여기서 먼저 거절. 키 파일 (~/.ne_answer_key_tool/api_key) 도 읽지 않음
AI_막은창구 = {"/api/key", "/api/revise", "/api/refresh", "/api/usage"}
AI_막은안내 = "웹조판 교정툴에서는 API 키 · Claude 호출을 쓰지 않아요 — AI 교정은 Claude Code (ne-typeset) 로 해 주세요"


def key_status():
    v = KEY["value"]
    return {"api": False, "key_set": bool(v), "key_source": KEY["source"],   # 12/9 GAP-05 — 화면이 AI 단추를 켜지 않게 늘 False
            "key_hint": ("…" + v[-4:]) if v else None, "remembered": os.path.isfile(KEY_FILE)}


def same_origin(handler):
    """다른 사이트 페이지가 이 로컬 서버로 요청을 보내지 못하게 막는다."""
    origin = handler.headers.get("Origin")
    host = handler.headers.get("Host", "")
    return origin is None or origin in (f"http://{host}", f"http://127.0.0.1:{ARGS.port}", f"http://localhost:{ARGS.port}")


def data_files():
    if PL:   # 조판 원고: 회차마다 이름 <회차>.json (실제 자리 = _work/교정툴/<회차>.json — 교정툴만 쓰는 칸 · 코멘트 · 교가 그 옆에)
        return [PL.옆파일(c) for c in PL.회차들()]
    d = ARGS.data
    if os.path.isfile(d):
        return [os.path.abspath(d)]
    return sorted(os.path.abspath(p) for p in glob.glob(os.path.join(d, "*.json")))


def resolve(name):
    """화면이 넘긴 파일 이름을 작업 대상 목록 안에서만 찾는다."""
    for p in data_files():
        if os.path.basename(p) == name:
            return p
    raise FileNotFoundError(name)


def load_doc(name):
    """회차 문서 — 조판 원고 잇기면 본문 + 해설 + 교정툴 칸, 아니면 파일 그대로"""
    if PL:
        return PL.load(name)[0]
    return json.load(open(resolve(name), encoding="utf-8"))


def data_dir():
    if PL:
        return PL.SIDE
    d = ARGS.data
    return os.path.dirname(os.path.abspath(d)) if os.path.isfile(d) else os.path.abspath(d)


def comment_path(name):
    """회차 파일 data/<x>.json → data/comments/<x>.json"""
    src = resolve(name)
    return os.path.join(os.path.dirname(src), "comments", os.path.basename(src))


def read_comments(name):
    path = comment_path(name)
    if not os.path.isfile(path):
        return []
    return json.load(open(path, encoding="utf-8")).get("comments", [])


def merge_comments(name, upserts):
    """코멘트 id별로 합친다 — 같은 id는 updated가 늦은 쪽을 남긴다(삭제도 deleted 표시로 같은 규칙)."""
    with COMMENT_LOCK:
        cur = {c["id"]: c for c in read_comments(name)}
        for c in upserts:
            if not isinstance(c, dict) or not re.fullmatch(r"[\w-]{6,64}", str(c.get("id", ""))):
                continue
            old = cur.get(c["id"])
            if old is None or str(c.get("updated", "")) >= str(old.get("updated", "")):
                cur[c["id"]] = c
        out = sorted(cur.values(), key=lambda c: str(c.get("at", "")))
        path = comment_path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"file": os.path.basename(path), "comments": out}, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
        return out


# ---------- 교(校) 마감 보관: data/교/<회차>_<n>교.json + data/교/comments/<회차>_<n>교.json ----------
def gyo_dir(name):
    return os.path.join(os.path.dirname(resolve(name)), "교")


def gyo_list(name):
    """마감된 교 목록(번호 순). 각 항목: n, file, closed_at, by"""
    stem = os.path.splitext(os.path.basename(resolve(name)))[0]
    out = []
    for p in glob.glob(os.path.join(gyo_dir(name), f"{glob.escape(stem)}_*교.json")):
        m = re.fullmatch(re.escape(stem) + r"_(\d{1,2})교\.json", os.path.basename(p))
        if not m:
            continue
        meta = {}
        try:
            meta = (json.load(open(p, encoding="utf-8")) or {}).get("_gyo", {}) or {}
        except Exception:  # noqa: BLE001 — 깨진 파일은 목록에만
            pass
        out.append({"n": int(m.group(1)), "file": os.path.basename(p), "closed_at": meta.get("closed_at", ""), "by": meta.get("by", "")})
    return sorted(out, key=lambda x: x["n"])


def gyo_path(name, n, comments=False):
    stem = os.path.splitext(os.path.basename(resolve(name)))[0]
    n = int(n)
    if not 1 <= n <= 99:
        raise ValueError("교 번호가 올바르지 않습니다")
    d = gyo_dir(name)
    return os.path.join(d, "comments", f"{stem}_{n}교.json") if comments else os.path.join(d, f"{stem}_{n}교.json")


def original_path(name):
    """최초본(교정 전 원고) — data/교/<회차>_최초본.json, 없으면 data/이전/<회차>_최초본.json. 없으면 None.
    교 대조에서 '최초본'으로 고를 수 있게만 쓰고, 교 번호(마감 목록)에는 넣지 않는다."""
    stem = os.path.splitext(os.path.basename(resolve(name)))[0]
    base = os.path.dirname(resolve(name))
    for d in (gyo_dir(name), os.path.join(base, "이전")):
        p = os.path.join(d, f"{stem}_최초본.json")
        if os.path.isfile(p):
            return p
    return None


def gyo_close(name, by=""):
    """지금 저장된 회차 파일과 코멘트를 '<n>교'로 보관하고 다음 교 번호를 돌려준다."""
    lst = gyo_list(name)
    n = (lst[-1]["n"] if lst else 0) + 1
    doc = load_doc(name)
    if isinstance(doc, dict):
        doc["_gyo"] = {"n": n, "closed_at": datetime.datetime.now().isoformat(timespec="seconds"), "by": str(by)[:40]}
    path = gyo_path(name, n)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_atomic(path, json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8"))
    cp = comment_path(name)
    if os.path.isfile(cp):
        cpath = gyo_path(name, n, comments=True)
        os.makedirs(os.path.dirname(cpath), exist_ok=True)
        shutil.copy2(cp, cpath)
    return {"closed": n, "current": n + 1, "list": gyo_list(name)}


def asset_path(name):
    """assets/ 아래 파일 이름만 허용(경로 이동 차단)."""
    if not re.fullmatch(r"[\w.\-+가-힣]+\.(png|jpg|jpeg)", name, flags=re.I):   # +: 원고 이름(본문+해설)에 쓰임
        raise ValueError("이미지 파일 이름이 올바르지 않습니다")
    p = os.path.join(data_dir(), "assets", name)
    if PL and not os.path.isfile(p):   # 조판 원고 그림 (BB DB 폴더 · 자료/샘플_1회) 도 찾아봄
        import bbdb
        for d in [os.path.join(bbdb.DBROOT, c) for c in PL.회차들()] + [bbdb.그림폴더]:
            if os.path.isfile(os.path.join(d, name)):
                return os.path.join(d, name)
    return p


# ---------- 내보내기: 조판용 JSON · PDF ----------
PDF_MODES = {"together": "함께", "split": "따로", "q": "문제만", "a": "정답해설만"}   # 화면 모드 → 파일 이름 꼬리
PDF_LOCK = threading.Lock()


def export_dir():
    return os.path.join(data_dir(), "exports")


def export_path(name):
    """exports/ 아래 파일 이름만 허용(경로 이동 차단)."""
    if name != os.path.basename(name) or not re.fullmatch(r"[\w.\-+가-힣 ]+\.(json|pdf)", name, flags=re.I) or name.startswith("."):
        raise ValueError("내보낸 파일 이름이 올바르지 않습니다")
    return os.path.join(export_dir(), name)


def strip_internal(o):
    """조판용: _로 시작하는 키(_report·_trace·_answer_key …)를 모든 깊이에서 뺀다.
    구문 해설의 modified(본문 수정 기록 — 검증기 대조용)도 뺀다. 배경지식 출처(background.sources·checked)는 남긴다.
    도표 SVG(graph_image)도 뺀다 — 조판은 PNG(chart_image)와 CSV(source_data)로 그린다."""
    if isinstance(o, dict):
        out = {k: strip_internal(v) for k, v in o.items() if not str(k).startswith("_") and k != "graph_image"}
        if isinstance(out.get("syntax_notes"), list):
            out["syntax_notes"] = [{k: v for k, v in n.items() if k != "modified"} if isinstance(n, dict) else n
                                   for n in out["syntax_notes"]]
        return out
    if isinstance(o, list):
        return [strip_internal(x) for x in o]
    return o


def write_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    try:
        os.replace(tmp, path)
    except PermissionError:
        os.remove(tmp)
        raise PermissionError(f"{os.path.basename(path)} 이(가) 다른 프로그램에서 열려 있어 덮어쓸 수 없습니다 — 닫고 다시 해 주세요")


def find_edge():
    """Microsoft Edge 실행 파일 — --edge 경로 > PATH > Program Files (x86) > Program Files > 사용자 설치."""
    if ARGS.edge and ARGS.edge.lower() == "none":
        return None
    if ARGS.edge and ARGS.edge != "auto":
        return ARGS.edge if os.path.isfile(ARGS.edge) else None
    cands = [shutil.which("msedge")]
    for env in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            cands.append(os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"))
    cands += [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
    return next((c for c in cands if c and os.path.isfile(c)), None)


def make_pdf(name, mode, per_card, design=True):
    """저장된 회차 파일을 고른 모드로 그려 data/exports/<회차>_<모드>.pdf 로 만든다."""
    if mode not in PDF_MODES:
        raise ValueError("PDF 모드가 올바르지 않습니다")
    resolve(name)   # 작업 대상 목록 안의 파일만
    edge = find_edge()
    if not edge:
        return {"error": "이 PC에서 Microsoft Edge를 찾지 못했습니다", "no_edge": True}
    stem = os.path.splitext(name)[0]
    out = export_path(f"{stem}_{PDF_MODES[mode]}.pdf")
    url = (f"http://127.0.0.1:{ARGS.port}/render?file={quote(name)}&print={mode}" + ("&ppc=1" if per_card else "") + ("" if design else "&design=0"))
    with PDF_LOCK:
        work = tempfile.mkdtemp(prefix="ak_pdf_")
        try:
            tmp_pdf = os.path.join(work, "out.pdf")
            # 인자는 전부 서버가 정한다(화면에서 넘어온 값은 whitelist 모드·목록 안 파일 이름뿐)
            cmd = [edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run",
                   "--no-default-browser-check", "--disable-extensions", f"--user-data-dir={os.path.join(work, 'profile')}",
                   "--virtual-time-budget=15000", f"--print-to-pdf={tmp_pdf}", url]
            r = subprocess.run(cmd, capture_output=True, timeout=180,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if not os.path.isfile(tmp_pdf) or os.path.getsize(tmp_pdf) < 1000:
                tail = (r.stderr or b"").decode("utf-8", "replace").strip().splitlines()[-3:]
                raise RuntimeError("Edge가 PDF를 만들지 못했습니다" + (": " + " / ".join(tail) if tail else ""))
            write_atomic(out, open(tmp_pdf, "rb").read())
        finally:
            shutil.rmtree(work, ignore_errors=True)
    return {"saved": out, "name": os.path.basename(out), "size": os.path.getsize(out), "mode": mode}


def render_page(name):
    """Edge가 그릴 페이지: 뷰어에 저장된 회차 파일을 내장(embedded-data)해서 돌려준다."""
    doc = load_doc(name)
    data = json.dumps(doc, ensure_ascii=False).replace("</", "<\\/")
    html = open(VIEWER, encoding="utf-8").read()
    tag = '<script type="application/json" id="embedded-data"></script>'
    assert tag in html, "뷰어에서 embedded-data 자리를 찾지 못했습니다"
    attr = name.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
    return html.replace(tag, f'<script type="application/json" id="embedded-data" data-name="{attr}">{data}</script>', 1).encode("utf-8")


def fake_revise(env, instruction, body=False):
    env = json.loads(json.dumps(env))
    if body:   # 지문 수정안 시험: 첫 문장 끝에 표시
        env.setdefault("_report", {}).setdefault("revise_log", []).append({"request": instruction[:80], "changed": ["passage"], "mode": "body"})
        if isinstance(env.get("passage"), str):
            env["passage"] = re.sub(r"([.?!])", r" [가짜 수정]\1", env["passage"], count=1)
        elif env.get("passage_blocks"):
            env["passage_blocks"][0]["passage"] += " [가짜 수정]"
        return "[가짜 응답] 첫 문장에 표시만 붙였습니다. 정답 성립에는 영향이 없습니다.\n```json\n" + json.dumps(env, ensure_ascii=False) + "\n```"
    env.setdefault("_report", {}).setdefault("revise_log", []).append({"request": instruction[:80], "changed": ["explanation"]})
    for leaf in (env.get("problems") if env.get("type") == "set" else [env]):
        if leaf.get("explanation"):
            leaf["explanation"] = leaf["explanation"] + " [가짜 응답: 요청 반영 자리]"
            break
    return "[가짜 응답] 요청을 받아 문제 해설 끝에 표시만 붙였습니다.\n```json\n" + json.dumps(env, ensure_ascii=False) + "\n```"


def fake_reply(after, diff):
    env = json.loads(json.dumps(after))
    rp = env.setdefault("_report", {})
    rp.setdefault("refresh_log", []).append({"changed": ["interpretation"], "note": "[가짜 응답] 지문 수정 반영 시험"})
    rp["answer_check"] = {"status": "OK", "note": "[가짜 응답]"}
    env["interpretation"] = (env.get("interpretation") or "") + "\n[가짜 응답: 고친 지문 반영 자리]"
    return "```json\n" + json.dumps(env, ensure_ascii=False) + "\n```"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *a):
        sys.stderr.write("[server] " + fmt % a + "\n")

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n).decode("utf-8")) if n else {}

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in AI_막은창구:                                          # 12/9 GAP-05
            self.send_json({"error": AI_막은안내}, 403)
            return
        try:
            if u.path in ("/", "/index.html"):
                body = open(VIEWER, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif u.path == "/api/usage":
                self.send_json(usage_summary())
            elif u.path == "/api/status":
                self.send_json({"server": True, "fake": ARGS.fake, "model": rf.MODEL, "effort": rf.EFFORT,
                                "revise_model": rf.REVISE_MODEL, "revise_effort": rf.REVISE_EFFORT,
                                "files": [os.path.basename(p) for p in data_files()], "edge": bool(find_edge()),
                                "typeset": bool(PL),
                                **key_status()})
            elif u.path == "/render":
                # PDF 만들 때 Edge가 여는 페이지(저장된 회차 파일을 내장한 뷰어)
                body = render_page(parse_qs(u.query).get("file", [""])[0])
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif u.path == "/api/export":
                # 내보낸 파일 열기/받기 — data/exports/ 안의 이름만
                q = parse_qs(u.query)
                name = q.get("name", [""])[0]
                path = export_path(name)
                body = open(path, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf" if name.lower().endswith(".pdf") else "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Content-Disposition", ("attachment" if q.get("download") else "inline") + "; filename*=UTF-8''" + quote(name))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(body)
            elif u.path.startswith(("/fonts/", "/design/")):
                # 조판 디자인 글꼴·CSS — viewer/fonts/, viewer/design/ 안의 파일 이름만(하위 폴더·경로 이동 차단)
                top, _, name = u.path[1:].partition("/")
                name = unquote(name)
                ext = os.path.splitext(name)[1].lower()
                path = os.path.join(FONTS if top == "fonts" else DESIGN, name)
                if name != os.path.basename(name) or ext not in FONT_TYPES or not os.path.isfile(path):
                    self.send_json({"error": "글꼴 파일 없음"}, 404)
                    return
                body = open(path, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", FONT_TYPES[ext])
                self.send_header("Content-Length", str(len(body)))
                # 글꼴 파일만 하루 캐시(크고 안 바뀜). CSS는 고치면 바로 반영되게 no-cache
                self.send_header("Cache-Control", "max-age=86400" if top == "fonts" and ext != ".css" else "no-cache")
                self.end_headers()
                self.wfile.write(body)
            elif u.path.startswith("/assets/"):
                path = asset_path(unquote(os.path.basename(u.path)))   # 화면은 한글 이름을 %XX로 보낸다
                svg = PL.도표그림(unquote(os.path.basename(u.path))) if PL and not os.path.isfile(path) else None
                if svg:   # 12/7 원고 그림 파일이 없으면 조판이 도표 수치로 그린 SVG (조판 지면과 같은 도표)
                    body = open(svg, "rb").read()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/svg+xml")
                    self.send_header("Content-Length", str(len(body)))
                    self.send_header("Cache-Control", "no-cache")
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if not os.path.isfile(path):   # 없는 그림은 바로 404(화면이 안내 글로 바꿈 — PDF 만들 때 멈추지 않게)
                    self.send_json({"error": "그림 파일 없음"}, 404)
                    return
                body = open(path, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "image/png" if path.lower().endswith(".png") else "image/jpeg")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(body)
            elif u.path == "/api/comments":
                name = parse_qs(u.query).get("file", [""])[0]
                self.send_json({"comments": read_comments(name)})
            elif u.path == "/api/load":
                name = parse_qs(u.query).get("file", [""])[0]
                if PL:   # 조판 원고 — base (연 때 원고 표시: 저장할 때 고친 칸만 골라냄) · pair (본문 · 해설 파일) · typeset (조판 지면 보기)
                    doc, info = PL.load(name)
                    self.send_json({"file": name, "doc": doc, **info})
                else:
                    self.send_json({"file": name, "doc": json.load(open(resolve(name), encoding="utf-8"))})
            elif u.path == "/api/proof-records":
                # 12/8 지난 교정 메모에 '왜 지금 원고에 없나' (반영 안 함 · 누가 · 사유 / 다음 고침으로 바뀜 / 되돌림) 를 붙이려고 — 웹조판 협업 교정 목록 (읽기만)
                name = parse_qs(u.query).get("file", [""])[0]
                self.send_json({"교정": PL.교정기록(name) if PL else []})
            elif u.path == "/api/gyo":
                # 교 목록 + 지금 교 번호. &n=<번호> 이면 그 교의 원고(대조용, 보기 전용)
                q = parse_qs(u.query); name = q.get("file", [""])[0]
                if q.get("n") and q["n"][0] == "0":   # 0 = 최초본
                    p = original_path(name)
                    doc = json.load(open(p, encoding="utf-8")) if p else (PL.최초본(name) if PL else None)   # 12/9 조판 원고 잇기 — 파일이 없으면 받은 원고 (받은_본문 + 받은_해설)
                    if doc is None:
                        self.send_json({"error": "최초본이 없습니다"}, 404)
                        return
                    self.send_json({"n": 0, "doc": doc})
                elif q.get("n"):
                    p = gyo_path(name, q["n"][0])
                    if not os.path.isfile(p):
                        self.send_json({"error": "그 교가 없습니다"}, 404)
                        return
                    self.send_json({"n": int(q["n"][0]), "doc": json.load(open(p, encoding="utf-8"))})
                else:
                    lst = gyo_list(name)
                    op = original_path(name)                             # 12/9 1208 판 — 최초본 (교 대조 n=0) 이름, 없으면 ""
                    orig = os.path.basename(op) if op else ("받은 원고" if PL and PL.최초본(name) is not None else "")
                    g = PL.지금교(os.path.splitext(name)[0]) if PL else None
                    if g:   # 12/7 조판 원고 잇기 — 지금 교 = ① 웹조판 협업 단계 (pipeline/hyeobeop.py). pm = 이 이름이 [교 마감] (= 단계 확정) 을 할 수 있나
                        import hyeobeop as HB
                        who = q.get("who", [""])[0]
                        cmts = sum(1 for c in read_comments(name) if not c.get("deleted") and c.get("status", "open") == "open")
                        self.send_json({"list": lst, "current": g["n"], "이름": g["이름"], "끝": g["끝"], "pm": HB.관리자인가(who),
                                        "열린메모": g["열린메모"], "열린코멘트": cmts, "협업": True, "original": orig})
                    else:
                        self.send_json({"list": lst, "current": (lst[-1]["n"] if lst else 0) + 1, "original": orig})
            else:
                self.send_json({"error": "not found"}, 404)
        except Exception as e:  # noqa: BLE001 — 화면에 원인 표시
            self.send_json({"error": str(e)}, 500)

    def do_POST(self):
        u = urlparse(self.path)
        if not same_origin(self):
            self.send_json({"error": "다른 출처의 요청은 받지 않습니다"}, 403)
            return
        if u.path in AI_막은창구:                                          # 12/9 GAP-05 — 본문을 읽지 않고 거절
            self.send_json({"error": AI_막은안내}, 403)
            return
        try:
            req = self.read_json()
            if u.path == "/api/key":
                if req.get("clear"):
                    KEY.update(value=None, source=None)
                    if os.path.isfile(KEY_FILE):
                        os.remove(KEY_FILE)
                    self.send_json(key_status())
                    return
                value = (req.get("key") or "").strip()
                if not value.startswith("sk-ant-"):
                    self.send_json({"error": "Anthropic API 키 형식이 아닙니다(sk-ant- 로 시작)"}, 400)
                    return
                try:
                    rf.verify_key(value)
                except rf.anthropic.AuthenticationError:
                    self.send_json({"error": "키가 거부되었습니다(인증 실패)"}, 400)
                    return
                except rf.anthropic.APIConnectionError:
                    self.send_json({"error": "Anthropic API에 연결하지 못했습니다(네트워크 확인)"}, 502)
                    return
                except rf.anthropic.APIStatusError as e:
                    self.send_json({"error": f"키 확인 실패({e.status_code})"}, 400)
                    return
                KEY.update(value=value, source="ui")
                if req.get("remember"):
                    remember_key(value)
                    KEY["source"] = "file"
                self.send_json(key_status())
            elif u.path == "/api/asset":
                # 도표 이미지: data/assets/<JSON 이름>_q<번호>.png 로 저장, 봉투에는 상대 경로만 둔다
                m = re.match(r"data:image/(png|jpe?g);base64,(.*)$", req.get("data", ""), re.S)
                if not m:
                    self.send_json({"error": "PNG/JPG 이미지가 아닙니다"}, 400)
                    return
                raw = base64.b64decode(m.group(2))
                if len(raw) > 8 * 1024 * 1024:
                    self.send_json({"error": "이미지가 너무 큽니다(8MB 이하)"}, 400)
                    return
                stem = os.path.splitext(os.path.basename(resolve(req["file"])))[0]
                ext = "png" if m.group(1) == "png" else "jpg"
                name = f"{stem}_q{int(req['q'])}.{ext}"
                path = asset_path(name)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as f:
                    f.write(raw)
                self.send_json({"chart_image": f"assets/{name}"})
            elif u.path == "/api/preview" and PL:
                # 저장 없이 미리 보기 (12/7 웹조판 교정 화면) — 고친 원고로 엔진 입력만 _work/미리보기/ 에. 원고 · 이력 · 교정 목록은 그대로
                self.send_json(PL.미리(req["file"], req["doc"], req.get("base"), req.get("by") or ""))
            elif u.path == "/api/save" and PL:
                # 조판 원고에 고친 칸만 (이력 · 교정 목록 · 엔진 입력 — pipeline/proofing_link.py). 백업 대신 조판 화면 [되돌리기]
                막힘 = _편집권(req)                                       # 12/8 회 편집 잠금 — 그 회 편집권 ([편집하기]) 이 없으면 저장 거절
                if 막힘:
                    self.send_json({"error": 막힘, "잠금": True}, 409)
                    return
                envs = req["doc"]["items"] if isinstance(req["doc"], dict) and "items" in req["doc"] else (
                    req["doc"] if isinstance(req["doc"], list) else [req["doc"]])
                try:
                    out = PL.save(req["file"], req["doc"], req.get("base"), req.get("by") or "")
                except PL.TC.Blocked as b:                               # 12/9 글 검사 막음 (pipeline/text_check.py) — 아무것도 안 씀. 화면은 error 를 알림창으로
                    self.send_json({"error": str(b), "막힘": b.issues, "checks": _server_checks(envs, b.issues)}, 400)
                    return
                self.send_json({"saved": out["원고"], "backup": "", "checks": _server_checks(envs, out.get("검사") or []), **out})
            elif u.path == "/api/save":
                path = resolve(req["file"])
                bdir = os.path.join(os.path.dirname(path), ".backup")
                os.makedirs(bdir, exist_ok=True)
                stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
                shutil.copy2(path, os.path.join(bdir, f"{stamp}_{os.path.basename(path)}"))
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(req["doc"], f, ensure_ascii=False, indent=2)
                envs = req["doc"]["items"] if isinstance(req["doc"], dict) and "items" in req["doc"] else (
                    req["doc"] if isinstance(req["doc"], list) else [req["doc"]])
                checks = [{"q": e.get("q_number") or e.get("group_range"), **check(e)} for e in envs]
                self.send_json({"saved": path, "backup": stamp, "checks": checks})
            elif u.path == "/api/export":
                # 조판용 JSON: 저장된 회차 파일에서 _ 내부 필드를 뺀 같은 구조 → data/exports/<회차>_조판용.json
                name = os.path.basename(resolve(req["file"]))
                doc = strip_internal(load_doc(name))
                out = export_path(os.path.splitext(name)[0] + "_조판용.json")
                write_atomic(out, json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8"))
                envs = doc["items"] if isinstance(doc, dict) and "items" in doc else (doc if isinstance(doc, list) else [doc])
                self.send_json({"saved": out, "name": os.path.basename(out), "size": os.path.getsize(out), "envelopes": len(envs)})
            elif u.path == "/api/gyo_close" and PL:
                # 12/7 조판 원고 잇기 — [교 마감] = ① 웹조판 협업 단계 확정 (PM 만). 그 교 원고 + 코멘트 보관은 내 작업 확정과 같은 함수 (PL.교보관)
                import hyeobeop as HB
                name = os.path.basename(resolve(req["file"])); 회차 = os.path.splitext(name)[0]; by = str(req.get("by") or "")
                if not HB.관리자인가(by):
                    self.send_json({"error": "교 마감 (단계 확정) 은 PM 만 해요" + ("" if by else " — 검토자 이름이 없어요")}, 403); return
                g = PL.지금교(회차)
                if not g:
                    self.send_json({"error": "이 회차는 웹조판 권 설정에 없어요"}, 404); return
                if g["이름"] == "최종":
                    self.send_json({"error": "최종 확정은 웹조판 내 작업에서 해요 (인쇄용 출고가 열려요)"}, 400); return
                PL.교보관(회차, g["n"], g["이름"], by)
                D = HB.읽기(g["권"], g["회"]); 한 = HB.단계확정(D, by); HB.쓰기(D, g["권"], g["회"])
                try:                                                     # 웹조판 활동 기록 (server/serve_parts/activity.py) — 내 작업 확정과 같은 줄
                    sys.path.insert(0, os.path.join(os.path.abspath(ARGS.typeset), "server"))
                    from serve_parts import activity
                    activity.남기기("확정", by, f"{한} 확정 (교정툴 교 마감)", g["권"], g["회"])
                except Exception:  # noqa: BLE001
                    pass
                g2 = PL.지금교(회차)
                self.send_json({"closed": g["n"], "이름닫음": 한, "current": g2["n"], "이름": g2["이름"], "list": gyo_list(name)})
            elif u.path == "/api/gyo_close":
                self.send_json(gyo_close(os.path.basename(resolve(req["file"])), req.get("by", "")))
            elif u.path == "/api/pdf":
                out = make_pdf(os.path.basename(resolve(req["file"])), str(req.get("mode", "")), bool(req.get("per_card")), req.get("design", True) is not False)
                self.send_json(out, 200 if not out.get("error") else 503)
            elif u.path == "/api/comments":
                self.send_json({"comments": merge_comments(req["file"], req.get("upserts") or [])})
            elif u.path == "/api/graph_svg":
                # 25번 도표: 봉투 source_data → 흑백 SVG(결정적 생성기, API 키 불필요)
                svg, why = graph_svg.make_svg(req["envelope"])
                self.send_json({"graph_image": svg} if svg else {"error": why}, 200 if svg else 400)
            elif u.path == "/api/check":
                self.send_json(check(req["envelope"], req.get("stage", "final")))
            elif u.path == "/api/refresh":
                if not ARGS.fake and not KEY["value"]:
                    self.send_json({"error": "API 키가 없습니다 — 화면 위쪽 'API 키'에서 넣어 주세요"}, 400)
                    return
                client = None if ARGS.fake else rf.anthropic.Anthropic(api_key=KEY["value"])
                USAGE_CTX.kind = "Claude로 반영"
                out = rf.refresh(req["before"], req["after"], req.get("note", ""), client=client,
                                 fake=fake_reply if ARGS.fake else None)
                self.send_json(out)
            elif u.path == "/api/revise":
                if not ARGS.fake and not KEY["value"]:
                    self.send_json({"error": "API 키가 없습니다 — 화면 위쪽 'API 키'에서 넣어 주세요"}, 400)
                    return
                if not (req.get("instruction") or "").strip():
                    self.send_json({"error": "요청 내용이 비어 있습니다"}, 400)
                    return
                client = None if ARGS.fake else rf.anthropic.Anthropic(api_key=KEY["value"])
                USAGE_CTX.kind = ("코멘트 → Claude" if req.get("source") == "comment" else "채팅 수정 요청") + (" (지문)" if req.get("mode") == "body" else "")
                out = rf.revise(req["envelope"], req["instruction"].strip(), req.get("history"), req.get("selection"),
                                client=client, fake=fake_revise if ARGS.fake else None,
                                mode="body" if req.get("mode") == "body" else "exp")
                self.send_json(out)
            else:
                self.send_json({"error": "not found"}, 404)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self.send_json({"error": f"{type(e).__name__}: {e}"}, 500)


def main():
    global ARGS, PL
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="봉투 JSON 파일 또는 폴더")
    ap.add_argument("--typeset", help="웹조판 저장소 뿌리 — 사본 대신 조판 원고 (_work/BB_DB/<회차>/ 본문 · 해설) 를 바로 읽고 씀 (2026-12-07)")
    ap.add_argument("--port", type=int, default=8780)
    ap.add_argument("--host", default="127.0.0.1", help="받는 주소 (기본 = 이 PC 만). 0.0.0.0 = 사내망에서도 (웹조판 /proofing 공유용, 2026-12-02) — 로그인 없음, 원고를 바로 덮어씀")
    ap.add_argument("--fake", action="store_true", help="API 없이 가짜 응답으로 시험")
    ap.add_argument("--open", action="store_true", help="서버가 뜨면 브라우저로 화면 열기")
    ap.add_argument("--edge", default="auto", help="PDF 파일 만들 때 쓸 msedge.exe 경로(기본 auto=찾기, none=끄고 인쇄 창만)")
    ARGS = ap.parse_args()
    if ARGS.typeset:
        sys.path.insert(0, os.path.join(os.path.abspath(ARGS.typeset), "pipeline"))
        import proofing_link
        PL = proofing_link
        print(f"조판 원고 잇기: {proofing_link.bbdb.DBROOT} (교정툴 칸 · 코멘트 = {PL.SIDE})")
    elif not ARGS.data:
        sys.exit("--data 또는 --typeset 이 필요합니다")
    if not data_files():
        sys.exit(f"JSON 파일이 없습니다: {ARGS.data}")
    # load_key() — 12/9 GAP-05: 키를 읽지 않음 (AI 창구는 AI_막은창구 로 막음)
    srv = ThreadingHTTPServer((ARGS.host, ARGS.port), Handler)
    state = "API · Claude 호출 막음 (AI 교정은 Claude Code)"
    url = f"http://127.0.0.1:{ARGS.port}"
    print(f"정답 및 해설 교정 툴: {url}  (파일 {len(data_files())}개, {state})")
    edge = find_edge()
    print(f"PDF 파일 만들기: {'Edge ' + edge if edge else 'Edge 없음 — 인쇄 창으로 PDF 저장'}")
    print("끝낼 때는 이 창에서 Ctrl+C 또는 창 닫기")
    if ARGS.open:
        import threading
        import webbrowser
        threading.Timer(1.0, webbrowser.open, [url]).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
