#!/usr/bin/env python3
"""웹조판 MCP (2026-12-01 목업 → 12/7 교정 과정에 맞춤, dev-hr) — 연구원 · PM 의 Claude Code 가 조판 원고를 읽고 고친 칸을 올림.

AI 는 각자 PC 의 Claude Code (회사 계정) 가 돌리고, 이 스크립트는 웹조판 서버 창구를 부르기만 함 (서버에 API 키 없음).
12/7 교정 과정: 올린 교정은 **바로 조판 원고에 반영** (사람이 고친 것과 같은 길 — 이력 · 교정 목록 '반영됨', 'Claude' 표시).
PM (관리자) 은 웹 화면 '내 작업' 에서 '반영 안 함' 으로 뺄 수 있음. 고칠 수 있는 칸 = 해설 · 해석 · 구문 해설 · 맞춤법 + 지문 · 발문 · 선지 (12/7).
정답 · 문항 번호 · 배점 같은 값은 못 고침 — 사람에게 알림.
12/9 올리기는 사람과 같은 규칙 — 그 회를 교정 화면에서 [편집하기] 로 잡고 화면을 열어 둔 사람만 (서버 collab.py 가 거절, 거절 글은 그대로 돌려줌).

환경 변수 (연구원 PC):
  NE_SERVER   웹조판 서버 주소 (기본 http://127.0.0.1:8810 — 사내망이면 서버 PC 주소, 12/9 http://172.16.94.122:8810.
              서버 PC 는 start.bat 의 NE_HOST=0.0.0.0 으로 켬)
  NE_USER     내 이름 — 화면 이름 칩 이름과 똑같이 (12/9 로그인 전 베타는 이것이 먼저)
  (메일)      NE_USER 가 없을 때만 — Claude Code 로그인 메일을 data/users.json '계정' 과 맞춰 찾음 (12/7)
  NE_GUIDE    교정 참고 자료 폴더 (사내 공유 폴더 — 포맷 정본 · 교재 예시 · 구문 예시. 출간 교재 글이라 git 밖, 12/7)

연결 (그 PC 에서 한 번 — 자세히: 연구원_Claude_연결_안내.md):
  claude mcp add ne-typeset -s user -e NE_SERVER=http://172.16.94.122:8810 -e NE_USER=<내 이름> -e NE_GUIDE=<공유 폴더> -- python <폴더>/tools/mcp/server.py
"""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request

from mcp.server.mcpserver import MCPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "pipeline"))
import text_check as TC                                               # noqa: E402 — 12/9 글 검사 규칙 한 곳 (서버 /api/collab 도 같은 모듈로 다시 검사)

SERVER = os.environ.get("NE_SERVER", "http://127.0.0.1:8810").rstrip("/")   # 12/7 8804 → 8810 (server/render.py)
내이름 = os.environ.get("NE_USER", "").strip()                         # 12/7 시연 기본 이름 (이OO) 없앰 — 실제 사용자 이름
참고폴더 = os.environ.get("NE_GUIDE", "").strip()                       # 12/7 사내 공유 폴더 (참고 자료)

# 고치면 안 되는 칸 — 정답 · 번호 · 배점 같은 값은 사람에게 알림 (docs/명세/01_정책서.md 1-3). 지문 · 발문 · 선지 · 해설 칸은 고칠 수 있음 (12/7)
막은칸 = TC.CLAUDE_LOCKED                                              # 12/9 pipeline/text_check.py 한 곳 (서버와 같은 목록)
더막은칸 = {k.strip() for k in os.environ.get("NE_LOCKED_EXTRA", "").split(",") if k.strip()}   # 12/9 교정 화면 [Claude로 맞추기] 실행만 — syntax_notes (구문 해설은 사람이, server/serve_parts/claude_run.py)
허용태그 = set(TC.ALLOWED_TAGS)                                         # 원고 꾸밈 <b> <i> <u> <mark> <br>

mcp = MCPServer(
    name="ne-typeset",
    instructions=(
        "NE능률 웹조판 원고 교정 도구. read_item 으로 문항을 읽고, 고칠 칸만 submit_correction 으로 올린다. "
        "올리기 전에 사람이 웹조판 교정 화면에서 그 회를 [편집하기] 로 잡고 화면을 열어 둔 채여야 한다 (안 잡았으면 서버가 거절 — 거절 글을 사람에게 그대로 전한다). "
        "올린 교정은 바로 조판 원고에 반영된다 (PM 이 나중에 '반영 안 함' 으로 뺄 수 있음). 그러니 확실한 것만 올리고, 애매하면 사람에게 먼저 묻는다. "
        "고칠 수 있는 칸: 해설 · 해석 · 구문 해설 · 어휘 뜻 · 맞춤법, 그리고 지문 · 발문 · 선지. "
        "지문 · 선지를 고치면 해석 · 해설 · 정답 성립이 맞는지도 다시 보고 함께 고친다. "
        "정답 · 문항 번호 · 배점 · 선택지 순서는 고치지 말고 사람에게 알린다. 꾸밈 태그는 <b> <i> <u> <mark> <br> 만 쓴다. "
        "해설 문체 · 형식은 list_guides · read_guide 의 참고 자료 (포맷 정본 · 교재 예시) 를 따른다."
    ),
)


def _get(path):
    with urllib.request.urlopen(SERVER + urllib.parse.quote(path), timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def _api(창구, body):
    req = urllib.request.Request(SERVER + "/api/" + urllib.parse.quote(창구), data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            j = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:                                # 12/9 서버 거절 (400 {오류}) — 'HTTP Error 400' 대신 서버 글 그대로 (편집권 없음 등)
        try: j = json.loads(e.read().decode("utf-8"))
        except Exception: raise ValueError(f"서버 오류 {e.code}") from None
        if not (isinstance(j, dict) and (j.get("오류") or j.get("error"))): raise ValueError(f"서버 오류 {e.code}") from None
        raise ValueError(j.get("오류") or j.get("error")) from None
    if isinstance(j, dict) and j.get("오류"):
        raise ValueError(j["오류"])
    return j


def _로그인계정():
    """이 PC 의 Claude Code 에 로그인한 회사 메일 (~/.claude.json oauthAccount.emailAddress). 12/7 — Claude Code 가 MCP 에 계정을 넘겨주지 않아서
    내부 파일을 읽음 (공식 창구 아님 — 칸 이름이 바뀌면 못 읽고 NE_USER 로 넘어감)"""
    try:
        with open(os.path.join(os.path.expanduser("~"), ".claude.json"), encoding="utf-8") as f:
            return ((json.load(f).get("oauthAccount") or {}).get("emailAddress") or "").strip().lower()
    except Exception:
        return ""


def _나():
    """나 = 웹조판 사용자 목록 (data/users.json, 주소 /editor/users.json) 의 그 사람.
    12/9 — 로그인 전 (베타) 은 연결할 때 적은 이름 (NE_USER) 이 먼저 = 화면 이름 칩에서 고르는 것과 같은 수준.
    NE_USER 가 없을 때만 Claude Code 로그인 메일을 users.json '계정' 과 맞춰 봄 (12/7). 실제 로그인이 생기면 연결 코드 · 원격 MCP 로 바꿈"""
    사람들 = _get("/editor/users.json").get("사용자들", [])
    if 내이름:
        사람 = next((u for u in 사람들 if u.get("이름") == 내이름), None)
        if not 사람:
            raise ValueError(f"'{내이름}' 은(는) 웹조판 사용자 목록에 없어요 — 연결할 때 적은 NE_USER 를 화면 이름 칩의 이름과 똑같이 적어 주세요 "
                             f"(목록: {' · '.join(u.get('이름', '') for u in 사람들)})")
        return 사람
    메일 = _로그인계정()
    사람 = next((u for u in 사람들 if 메일 and (u.get("계정") or "").strip().lower() == 메일), None)
    if not 사람:
        raise ValueError(f"누구인지 모르겠어요 ({메일 or '로그인 메일 못 읽음'}) — ne-typeset 을 연결할 때 -e NE_USER=<내 이름> 을 넣어 주세요 "
                         f"(이름은 화면 이름 칩과 똑같이 · 연구원_Claude_연결_안내.md)")
    return 사람


@mcp.tool(description="지금 연결된 사람 — 이름 · 소속 · 역할. 교정을 올리기 전에 누구로 올라가는지 볼 때.")
def whoami() -> dict:
    u = _나()
    return {"이름": u["이름"], "소속": u.get("소속"), "역할": u.get("역할"), "서버": SERVER,
            "참고자료": 참고폴더 or "(없음 — NE_GUIDE 로 사내 공유 폴더 지정)"}


@mcp.tool(description="교정 참고 자료 목록 (사내 공유 폴더 — 해설 포맷 정본 · 교재 예시 · 구문 예시). 해설을 쓰거나 고치기 전에 형식을 볼 때.")
def list_guides() -> dict:
    if not 참고폴더 or not os.path.isdir(참고폴더):
        return {"자료": [], "안내": "참고 자료 폴더가 없어요 — NE_GUIDE 로 사내 공유 폴더를 지정해 주세요"}
    return {"폴더": 참고폴더, "자료": sorted(f for f in os.listdir(참고폴더) if f.lower().endswith((".md", ".txt")))}


@mcp.tool(description="참고 자료 하나 읽기 — name = list_guides 의 파일 이름. 길면 part (1부터) 로 나눠 읽음 (한 번 6만 자).")
def read_guide(name: str, part: int = 1) -> dict:
    if not 참고폴더 or os.path.basename(name) != name or not name.lower().endswith((".md", ".txt")):
        raise ValueError("파일 이름이 올바르지 않아요 — list_guides 의 이름 그대로")
    p = os.path.join(참고폴더, name)
    글 = open(p, encoding="utf-8").read()
    크기 = 60000; 끝 = max(1, -(-len(글) // 크기)); part = min(max(1, part), 끝)
    return {"이름": name, "part": part, "전체part": 끝, "글": 글[(part - 1) * 크기: part * 크기]}


def _문항(권, 회, 번호):
    """그 문항의 원고 덩어리 — {'본문': (차례, 문항 dict), '해설': (차례, 문항 dict)}. 12/7: 서버 창구 /api/item-source (조판 화면 원고 수정 창과 같은 길).
    전엔 _work/BB_DB/<회차>/본문.json 을 바로 읽었는데, 사내망 서버 (server/render.py) 는 원고 파일을 밖으로 내보내지 않음"""
    원문 = _api("item-source", {"권": 권, "회": 회, "문항": 번호, "누가": _나()["이름"]}).get("원문") or []
    if not 원문:
        raise ValueError(f"{번호}번 문항이 없어요 ({권} {회}회)")
    return {d["판"]: (d["차례"], d["글"]) for d in 원문}


def _칸(it, 칸):
    """'passage' · 'choices.2' · 'syntax_notes.0.sentence' → (경로 조각, 지금 값)"""
    길 = [int(k) if k.isdigit() else k for k in 칸.split(".")]
    o = it
    for k in 길:
        o = o[k]
    return 길, o


def _꾸밈검사(it, 길, 전, 후, 판):
    """12/9 서버와 같은 글 검사 (pipeline/text_check.py, Claude 길) — 이번 고침이 새로 만든 막음만. 막음 글 (없으면 None)"""
    막음 = [x["말"] for x in TC.path_issues(it, 길, 전, 후, 판, "claude") if x["막음"]]
    return " · ".join(dict.fromkeys(막음)) or None


@mcp.tool(description="문항 하나의 원고를 읽음 — 본문 (지문 · 발문 · 선택지 · 어휘) 과 해설 (해석 · 해설 · 구문 해설 · 오답 분석). "
                      "book = 권 이름 ('파이널'), round = 회 두 자리 ('01'), number = 문항 번호 (18 ~ 45).")
def read_item(number: int, book: str = "파이널", round: str = "01") -> dict:   # 입력 이름은 영문만 (Claude API 규칙)
    번호, 권, 회 = number, book, round
    덩 = _문항(권, 회, 번호)
    return {"권": 권, "회": 회, "번호": 번호, "본문": (덩.get("본문") or (None, {}))[1], "해설": (덩.get("해설") or (None, {}))[1],
            "칸_쓰는법": "submit_correction 의 field = 점으로 이은 경로. 예: 'passage' · 'stem' · 'choices.2' · 'interpretation' · 'syntax_notes.0.sentence'"}


@mcp.tool(description="고친 칸을 올림 — **바로 조판 원고에 반영** (이력 · 교정 목록에 'Claude' 표시, PM 이 '반영 안 함' 으로 뺄 수 있음). "
                      "changes = [{side: '본문'|'해설', field: 'passage' 같은 경로, after: 고친 뒤 칸 전체 글}]. 한 번에 여러 칸 가능. "
                      "칸 전체 글을 보내야 함 (고친 부분만 X). 지문 · 발문 · 선지 · 해설 · 해석 칸을 고칠 수 있고, 정답 · 번호 · 배점은 못 고침. "
                      "올리는 사람 = Claude Code 로그인 계정의 사람 (whoami). "
                      "그 회를 교정 화면에서 [편집하기] 로 잡은 뒤 올림 (안 잡았거나 교정 화면을 닫았으면 거절 — 거절 글을 사람에게 그대로 전할 것).")
def submit_correction(number: int, changes: list[dict], book: str = "파이널", round: str = "01") -> dict:
    번호, 권, 회 = number, book, round
    누가 = _나()["이름"]                                                  # 12/7 실제 사용자 목록에 있는 이름만
    바뀜 = [{"판": b.get("side", b.get("판")), "칸": b.get("field", b.get("칸", "")), "후": b.get("after", b.get("후"))} for b in changes]
    덩 = _문항(권, 회, 번호)
    보낼, 문제 = [], []
    for b in 바뀜:
        판, 칸, 후 = b.get("판"), str(b.get("칸", "")), b.get("후")
        if 판 not in ("본문", "해설"):
            문제.append(f"{칸}: 판은 '본문' 또는 '해설'"); continue
        if 칸.split(".")[0] in 막은칸:
            문제.append(f"{칸}: 고칠 수 없는 칸 (정답 · 번호 · 배점 · 도표 값) — 사람에게 알려 주세요"); continue
        if 더막은칸 & set(칸.split(".")):
            문제.append(f"{칸}: 이번 실행에서는 고치지 않는 칸 (구문 해설은 사람이 직접) — 답에 그 사실만 적어 주세요"); continue
        if 판 not in 덩:
            문제.append(f"{번호}번 {판} 이 없어요"); continue
        차례, it = 덩[판]
        try:
            길, 전 = _칸(it, 칸)
        except (KeyError, IndexError, TypeError):
            문제.append(f"{칸}: {판} 에 없는 칸"); continue
        if not isinstance(전, str) or not isinstance(후, str):
            문제.append(f"{칸}: 글 칸만 고칠 수 있어요 (목록 · 묶음 칸은 그 안의 글 칸을 골라 주세요)"); continue
        if 전 == 후:
            문제.append(f"{칸}: 바뀐 곳이 없어요"); continue
        나쁨 = _꾸밈검사(it, 길, 전, 후, 판)
        if 나쁨:
            문제.append(f"{칸}: {나쁨}"); continue
        보낼.append({"경로": [판, 차례] + 길, "전": 전, "후": 후})
    if 문제:
        return {"올림": 0, "거절": 문제, "안내": "고쳐서 다시 올려 주세요 (하나라도 걸리면 아무것도 안 올림)"}
    r = _api("collab", {"일": "올리기", "권": 권, "회": 회, "누가": 누가, "종류": "글", "문항": 번호, "바뀜": 보낼, "도구": "Claude"})
    return {"올림": len(r.get("올림", [])), "누가": 누가,
            "교정": [{"id": c["id"], "칸": c.get("칸이름"), "전": c.get("전"), "후": c.get("후"), "상태": c.get("상태")} for c in r.get("올림", [])],
            "안내": "조판 원고에 바로 반영했어요 — 웹 화면 '내 작업' 교정 목록에 'Claude' 로 보이고, PM 이 '반영 안 함' 으로 뺄 수 있어요"}


@mcp.tool(description="이 회의 교정 목록 — 내가 올린 것이 어떻게 됐는지 볼 때. "
                      "status = '반영됨' · '반영 안 함' (PM 이 뺀 것), 비우면 전부. mine = true 면 내 것만.")
def list_corrections(book: str = "파이널", round: str = "01", status: str = "", mine: bool = False) -> dict:
    권, 회, 상태 = book, round, status
    나 = _나()["이름"]
    r = _api("collab", {"일": "읽기", "권": 권, "회": 회, "누가": 나})
    목록 = [{"id": c["id"], "누가": c.get("누가"), "Claude": c.get("도구") == "Claude", "문항": c.get("문항"), "칸": c.get("칸이름"),
             "전": c.get("전"), "후": c.get("후"), "상태": c.get("상태")}
            for c in r.get("교정", []) if (not 상태 or c.get("상태") == 상태) and (not mine or c.get("누가") == 나)]
    return {"회차": r.get("회차"), "지금단계": (r.get("요약") or {}).get("지금단계"), "수": len(목록), "교정": 목록}


if __name__ == "__main__":
    mcp.run("stdio")
