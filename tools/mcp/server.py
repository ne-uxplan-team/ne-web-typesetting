#!/usr/bin/env python3
"""웹조판 MCP 목업 (2026-12-01, dev-hr) — 연구원 Claude Code 가 서버 원고를 읽고 교정을 '승인 대기' 로 올림.

AI 는 연구원 PC 의 Claude Code 가 돌리고, 이 스크립트는 웹조판 서버 창구를 부르기만 함 (서버에 API 키 없음).
올린 교정은 웹 화면 '내 작업 › 승인 대기' 에 뜨고, PM (관리자) 이 승인해야 원고에 반영됨.

목업이라 빠진 것: 로그인 · 토큰 (이름을 그대로 보냄) · 이 PC 안에서만 (서버 주소 NE_SERVER, 기본 127.0.0.1:8804).

연결 (이 PC 에서 한 번):
  claude mcp add ne-typeset -- python tools/mcp/server.py
"""
import json, os, re, urllib.parse, urllib.request

from mcp.server.mcpserver import MCPServer

SERVER = os.environ.get("NE_SERVER", "http://127.0.0.1:8804").rstrip("/")
기본_누가 = os.environ.get("NE_USER", "이OO")                        # 시연 교정자 (편집기/users.json)
# 토큰 흉내 (12/1): NE_ACCOUNT = 로그인 시안 계정 아이디 (app/ui/mock/accounts.json — 주소 /web/mock/accounts.json). 있으면 그 계정 이름 · 책 역할로 올림.
# 진짜 판에서는 서버가 토큰으로 계정을 찾음 — 이 스크립트가 아니라 서버가 확인해야 함
계정_아이디 = os.environ.get("NE_ACCOUNT", "").strip().lower()

# 교정자가 바꾸면 안 되는 칸 — 정답 · 번호 같은 값은 PM 에게 메모로 (docs/명세/01_정책서.md 1-3)
막은칸 = {"type", "q_number", "q_type", "q_type_code", "answer", "answer_index", "points", "engine_type", "band", "genre"}
허용태그 = {"b", "i", "u", "mark", "br"}                                 # 원고 꾸밈 (만들기/suneung_ipgu.py)

mcp = MCPServer(
    name="ne-typeset",
    instructions=(
        "NE능률 웹조판 원고 교정 도구 (목업). read_item 으로 문항을 읽고, 고칠 칸만 submit_correction 으로 올린다. "
        "올린 교정은 바로 반영되지 않고 PM 승인 대기에 들어간다. 정답 · 문항 번호 · 선택지 순서 같은 값은 고치지 말고 사람에게 알린다. "
        "꾸밈 태그는 <b> <i> <u> <mark> <br> 만 쓴다."
    ),
)


def _get(path):
    with urllib.request.urlopen(SERVER + urllib.parse.quote(path), timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def _api(창구, body):
    req = urllib.request.Request(SERVER + "/api/" + urllib.parse.quote(창구), data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        j = json.loads(r.read().decode("utf-8"))
    if isinstance(j, dict) and j.get("오류"):
        raise ValueError(j["오류"])
    return j


def _계정():
    """NE_ACCOUNT 가 있으면 가짜 계정 파일에서 그 사람 (없으면 None = 예전처럼 기본 이름)"""
    if not 계정_아이디:
        return None
    a = next((x for x in _get("/web/mock/accounts.json").get("계정", []) if x.get("아이디", "").lower() == 계정_아이디), None)
    if not a:
        raise ValueError(f"계정 {계정_아이디} 이(가) 없어요 — 토큰이 틀림")
    if not a.get("켬"):
        raise ValueError(f"{a['이름']} 계정은 꺼져 있어요 — 최고관리자에게 문의")
    return a


def _책역할(a, 권):
    if a.get("최고관리자"):
        return "최고관리자"
    return next((r["역할"] for r in a.get("책역할", []) if r.get("권") == 권), None)


@mcp.tool(description="지금 연결된 계정 (토큰 주인) — 이름 · 소속 · 책마다 역할. 교정을 올리기 전에 누구로 올라가는지 볼 때.")
def whoami() -> dict:
    a = _계정()
    if not a:
        return {"계정": None, "이름": 기본_누가, "안내": "토큰 없음 — 시연 기본 이름으로 올라가요 (NE_ACCOUNT 로 계정 지정)"}
    return {"아이디": a["아이디"], "이름": a["이름"], "소속": a.get("소속"), "직급": a.get("직급"),
            "최고관리자": a.get("최고관리자"), "책역할": a.get("책역할")}


def _원고(권, 회):
    """회 → 회차 (FINAL-01 등) → 본문 · 해설 JSON (서버가 내보내는 _work/BB_DB 파일)"""
    회차 = _api("협업", {"일": "읽기", "권": 권, "회": 회, "누가": 기본_누가})["회차"]
    return 회차, _get(f"/_work/BB_DB/{회차}/본문.json"), _get(f"/_work/BB_DB/{회차}/해설.json")


def _차례(A, 번호):
    for i, it in enumerate(A["items"]):
        if it.get("q_number") == 번호:
            return i
    raise ValueError(f"{번호}번 문항이 없어요 (있는 번호: {[it.get('q_number') for it in A['items']]})")


def _칸(it, 칸):
    """'passage' · 'choices.2' · 'syntax_notes.0.sentence' → (경로 조각, 지금 값)"""
    길 = [int(k) if k.isdigit() else k for k in 칸.split(".")]
    o = it
    for k in 길:
        o = o[k]
    return 길, o


def _꾸밈검사(글):
    태그 = re.findall(r"<(/?)([a-zA-Z]+)[^>]*>", 글)
    나쁜 = sorted({t for _, t in 태그 if t.lower() not in 허용태그})
    if 나쁜:
        return f"쓸 수 없는 태그: {나쁜} (허용: b · i · u · mark · br)"
    for t in ("b", "i", "u", "mark"):
        if sum(1 for s, x in 태그 if x.lower() == t and not s) != sum(1 for s, x in 태그 if x.lower() == t and s):
            return f"<{t}> 여는 태그와 닫는 태그 수가 달라요"
    return None


@mcp.tool(description="문항 하나의 원고를 읽음 — 본문 (지문 · 발문 · 선택지 · 어휘) 과 해설 (해석 · 해설 · 구문 해설 · 오답 분석). "
                      "book = 권 이름 ('파이널'), round = 회 두 자리 ('01'), number = 문항 번호 (18 ~ 45).")
def read_item(number: int, book: str = "파이널", round: str = "01") -> dict:   # 입력 이름은 영문만 (Claude API 규칙)
    번호, 권, 회 = number, book, round
    회차, A, H = _원고(권, 회)
    i = _차례(A, 번호)
    h = next((x for x in H["items"] if x.get("q_number") == 번호), {})
    return {"회차": 회차, "번호": 번호, "본문": A["items"][i], "해설": h,
            "칸_쓰는법": "submit_correction 의 field = 점으로 이은 경로. 예: 'passage' · 'stem' · 'choices.2' · 'interpretation' · 'syntax_notes.0.sentence'"}


@mcp.tool(description="교정을 PM 승인 대기로 올림 (원고는 승인 전까지 그대로). "
                      "changes = [{side: '본문'|'해설', field: 'passage' 같은 경로, after: 고친 뒤 칸 전체 글}]. 한 번에 여러 칸 가능. "
                      "칸 전체 글을 보내야 함 (고친 부분만 X). 정답 · 번호 같은 값은 못 고침. user = 올리는 사람 이름 (비우면 기본 교정자).")
def submit_correction(number: int, changes: list[dict], book: str = "파이널", round: str = "01", user: str = "") -> dict:
    번호, 권, 회 = number, book, round
    a = _계정()
    if a:                                                                # 토큰이 있으면 이름은 토큰 주인 (user 는 무시)
        역할 = _책역할(a, 권)
        if not 역할:
            return {"올림": 0, "거절": [f"{a['이름']} 은(는) '{권}' 을(를) 맡지 않았어요 — 맡은 책: {[r['권'] for r in a.get('책역할', [])]}"]}
        누가 = a["이름"]
    else:
        누가 = user or 기본_누가
    바뀜 = [{"판": b.get("side", b.get("판")), "칸": b.get("field", b.get("칸", "")), "후": b.get("after", b.get("후"))} for b in changes]
    회차, A, H = _원고(권, 회)
    i = _차례(A, 번호)
    j = next((k for k, x in enumerate(H["items"]) if x.get("q_number") == 번호), None)
    보낼, 문제 = [], []
    for b in 바뀜:
        판, 칸, 후 = b.get("판"), str(b.get("칸", "")), b.get("후")
        if 판 not in ("본문", "해설"):
            문제.append(f"{칸}: 판은 '본문' 또는 '해설'"); continue
        if 칸.split(".")[0] in 막은칸:
            문제.append(f"{칸}: 교정자가 고칠 수 없는 칸 — PM 에게 메모로"); continue
        it = A["items"][i] if 판 == "본문" else (H["items"][j] if j is not None else None)
        if it is None:
            문제.append(f"{번호}번 해설이 없어요"); continue
        try:
            길, 전 = _칸(it, 칸)
        except (KeyError, IndexError, TypeError):
            문제.append(f"{칸}: {판} 에 없는 칸"); continue
        if not isinstance(전, str) or not isinstance(후, str):
            문제.append(f"{칸}: 글 칸만 고칠 수 있어요 (목록 · 묶음 칸은 그 안의 글 칸을 골라 주세요)"); continue
        if 전 == 후:
            문제.append(f"{칸}: 바뀐 곳이 없어요"); continue
        나쁨 = _꾸밈검사(후)
        if 나쁨:
            문제.append(f"{칸}: {나쁨}"); continue
        보낼.append({"경로": [판, i if 판 == "본문" else j] + 길, "전": 전, "후": 후})
    if 문제:
        return {"올림": 0, "거절": 문제, "안내": "고쳐서 다시 올려 주세요 (하나라도 걸리면 아무것도 안 올림)"}
    r = _api("협업", {"일": "올리기", "권": 권, "회": 회, "누가": 누가, "종류": "글", "문항": 번호, "바뀜": 보낼})
    return {"올림": len(r.get("올림", [])), "누가": 누가,
            "교정": [{"id": c["id"], "칸": c.get("칸이름"), "전": c.get("전"), "후": c.get("후"), "상태": c.get("상태")} for c in r.get("올림", [])],
            "안내": "PM 승인 대기에 올렸어요 — 웹 화면 '내 작업' 에서 확인"}


@mcp.tool(description="이 회의 교정 목록 (승인 대기 · 반영 · 반영 안 함) — 내가 올린 것이 어떻게 됐는지 볼 때. "
                      "status = '대기' · '반영' · '반영안함', 비우면 전부.")
def list_corrections(book: str = "파이널", round: str = "01", status: str = "대기") -> dict:
    권, 회, 상태 = book, round, status
    r = _api("협업", {"일": "읽기", "권": 권, "회": 회, "누가": 기본_누가})
    목록 = [{"id": c["id"], "누가": c.get("누가"), "문항": c.get("문항"), "칸": c.get("칸이름"), "전": c.get("전"), "후": c.get("후"), "상태": c.get("상태")}
            for c in r.get("교정", []) if not 상태 or c.get("상태") == 상태]
    return {"회차": r.get("회차"), "지금단계": (r.get("요약") or {}).get("지금단계"), "수": len(목록), "교정": 목록}


if __name__ == "__main__":
    mcp.run("stdio")
