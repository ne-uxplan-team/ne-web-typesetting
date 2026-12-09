"""serve.py 조각 — 교정 화면 [Claude로 맞추기] (12/9 박혜련 결정 · 같은 날 '저장 전 안' 으로 바꿈).

교정툴 원본 [Claude로 반영] (proofing/tool/app/refresh.py) 과 같은 길: **저장하지 않고 · 올리지 않음**.
교정툴 화면의 지금 문항 (저장 안 한 지문 고침 포함) 을 받아 **같은 PC 의 Claude Code** 를 뒤에서 실행 (`claude -p`, 각자 회사 계정 — API 키 · 과금 없음) →
Claude 는 읽기 도구만 쓰고 고칠 안 (JSON) 만 답함 → 여기서 칸 · 글 검사 → 화면 (교정툴) 이 그 안을 **저장 안 한 고침** 으로 넣음 (사람이 친 것과 같게 전→후 표시 · 되돌리기 · [저장] 때 함께 저장).
원고 · BB 이력 · 교정 목록은 이 실행이 건드리지 않음.

- 창구: POST /api/claude-run {권, 회, 문항, 일: "지문맞춤", 누가, 화면: {봉투, 지문고침: [{경로, 전, 후}]}} → {id} ·
  GET /api/claude-run?id=… → 상태 (도는 중 · 끝 · 실패 — 끝이면 제안 · 뺀것 · 메모) · GET ?check=1 → 이 서버에서 되나
- 켜는 조건 (하나라도 아니면 거절 + 안내): Render 아님 · 서버가 127.0.0.1 로 열림 (NE_HOST 비움) · 요청이 127.0.0.1 에서 옴 ·
  누가 = 그 회 편집권 가진 사람 (editlock 엄격) · PATH 에 claude 있음 · 같은 회에 도는 일이 없음 (한 번에 하나)
  로그인이 없어 (베타) '누가' 는 화면이 고른 이름 — 그래서 이 PC 에서 켠 서버 · 이 PC 의 화면에서만 (남의 PC 에서 내 Claude 계정을 돌리지 못하게)
- 실행: 빈 임시 폴더 (cwd) + 이번 실행만의 MCP 설정 (ne-typeset 하나 · --strict-mcp-config) · 기본 도구 끔 (--tools "") ·
  ne-typeset 의 read_item · list_guides · read_guide 만 허용 (읽기만 — submit_correction 없음) · 나머지는 묻지 않고 거절 (--permission-mode dontAsk)
- 지시 글 = 이번 지문 고침 (고치기 전 → 고친 뒤, 바뀐 문장만 — 저장한 것 (BB 이력, 지문바뀜()) + 저장 안 한 것 (화면)) + 지금 화면 문항 JSON (정본).
  둘 다 없으면 400 '지문을 고친 기록이 없어요'
- 다시 볼 칸 = 교정툴 [Claude로 반영] (refresh.py TASK) 과 같게: 해석 · 해설 · 유형 블록 · 오답 분석 (+ 선지 해석 노출 · 배경지식은 어긋난 곳만).
  구문 해설은 안 고침 (팀 결정 12/1) — 걸리면 메모로. 정답 · 번호 · 배점 안 고침
- 답 검사 (제안마다): 고칠 수 있는 칸 (허용칸) · 화면 문항에 있는 글 칸 · 글 검사 (pipeline/text_check.py, Claude 규칙 — 꾸밈 태그 등 막음이면 그 제안을 뺌)
- 시간 제한 5분 (NE_CLAUDE_RUN_TIMEOUT 초 — 시험용) — 넘으면 프로세스 (자식 포함, 윈도 taskkill /T) 끔. 끝나면 임시 폴더 · MCP 설정 지움
- 활동 기록: 원고 고침이 아니므로 일 'Claude' ('Claude 맞춤 안 — 18번 (박혜련 요청, 저장 전)'). 원고에 들어가는 것은 사람이 [저장] 할 때 (그때는 교정툴 고침으로 남음)
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, time, uuid

from serve_parts.common import ROOT
from serve_parts import activity, editlock

MCP = ROOT / "tools" / "mcp" / "server.py"
허용도구 = ["read_item", "list_guides", "read_guide"]                           # 읽기만 — 올리기 (submit_correction) 없음
일들 = {"지문맞춤"}
허용칸 = {"interpretation", "summary_interpretation", "explanation", "flow_table", "order_table", "insertion_guide",
         "distractor_rationale", "choice_translations_shown", "background"}      # 교정툴 [Claude로 반영] TASK 가 다시 쓰는 칸 (구문 해설 · 어휘 · 각주 · 본체 · 정답 빼고)
지시 = ("파이널 {회}회 {문항}번 지문이 고쳐졌다 (일부는 아직 저장 전). 바뀐 곳 (고치기 전 → 고친 뒤):\n{바뀜}\n\n"
       "아래 '지금 화면 문항' JSON 이 정본이다 (저장 안 한 고침 포함). read_item 은 저장된 원고라 지문이 옛 글일 수 있으니, 지문 · 해설 글은 이 JSON 을 따른다. "
       "해설 문체 · 형식이 궁금하면 list_guides · read_guide 를 본다. 원고는 고치지 않는다 (올리는 도구 없음) — 고칠 안만 답한다.\n"
       "다시 볼 칸: 해석 (interpretation · summary_interpretation — 고친 문장의 해석, 근거 하이라이트 <mark> 유지 · 조정) · "
       "해설 (explanation) · 유형 블록 (flow_table · order_table · insertion_guide — 단서는 지문 표현 그대로) · 오답 분석 (distractor_rationale) · "
       "선지 해석 노출 (choice_translations_shown) — 고친 문장이 근거 · 인용 · 단서로 쓰였으면 고쳐 쓴다. "
       "배경지식 (background) 은 고친 지문과 어긋나는 부분만, 새 사실은 더하지 않는다. 어휘 · 각주 · 지문 · 발문 · 선지는 고치지 않는다. "
       "바뀐 문장과 상관없는 칸 · 문장은 글자 하나도 바꾸지 마라. "
       "구문 해설 (syntax_notes) 은 고치지 말고, 고친 문장이 구문 해설에 들어 있으면 그 사실 (몇 번째 구문 해설인지) 을 메모에 적어라. "
       "정답 · 번호 · 배점은 고치지 말고, 정답이 바뀌어야 하면 그 사실을 메모에 적어라.\n"
       "답은 JSON 하나만 (```json 코드 블록), 다른 글 없이:\n"
       "{{\"고침\": [{{\"칸\": \"<점 경로 — 예: interpretation · explanation · distractor_rationale.2 · problems.0.explanation · flow_table.1.cell>\", "
       "\"후\": \"<그 칸의 고친 뒤 글 전체>\", \"이유\": \"<한국어로 짧게>\"}}], \"메모\": \"<사람이 확인할 것 — 구문 해설 · 정답 · 그 밖 (없으면 빈 글)>\"}}\n"
       "칸은 글 (문자열) 하나를 가리키는 경로만 — 표 · 목록은 그 안 글 칸까지. 고칠 것이 없으면 \"고침\": []. 꾸밈 태그는 <b> <i> <u> <mark> <br> 만.\n"
       "(read_item 인자: book=\"{권}\", round=\"{회}\", number={번호})\n\n"
       "지금 화면 문항 (JSON):\n```json\n{봉투}\n```")
지문칸 = {"passage", "passage_blocks", "summary_passage", "stem", "choices"}   # 본문 쪽 '지문' 칸 (교정툴 BODY_EDIT 에서 선지 해석 뺌 — 그건 해설 쪽)
_빼는칸 = {"chart_image", "graph_image", "render_code"}                       # 지시에 안 넣는 칸 (그림 data URI 등 — 길고 해설과 무관)


def _뿌리(p):
    """문항 안 경로 → 칸 뿌리 이름 (세트 하위 문항 problems.<i>.<칸> 은 그 칸)"""
    p = list(p or [])
    return p[2] if len(p) > 2 and p[0] == "problems" else (p[0] if p else "")


def _값(o, p):
    try:
        for k in p: o = o[k]
        return o
    except (KeyError, IndexError, TypeError):
        return None


def _이력칸(x):
    """BB 이력 한 줄 → [(문항 안 경로, 전 글, 후 글)]. 12/9 교정툴 줄 = 칸들 (칸마다 전 · 후 그대로, 2000 자까지) · 칸 하나 줄 = 경로 + 전체전 · 전체후 · 옛 교정툴 줄 = 문항 덩어리 비교"""
    import text_check as TC
    if x.get("칸들"):
        return [(tuple(c.get("경로") or []), c.get("전"), c.get("후")) for c in x["칸들"]]
    경로, a, b = x.get("경로") or [], x.get("전체전"), x.get("전체후")
    if len(경로) > 2:
        return [(tuple(경로[2:]), a, b)]
    if isinstance(a, dict) and isinstance(b, dict):
        return [(tuple(c["경로"]), _값(a, c["경로"]), _값(b, c["경로"])) for c in TC.changes(a, b)]
    return []


def 지문바뀜(권, 회, n):
    """12/9 이번에 맞출 지문 고침 — Claude 가 무엇이 바뀌었는지 알게 (read_item 은 지금 글만 줌).
    고르는 법: 그 문항의 BB 이력 (_work/BB_DB/<회차>/이력.jsonl) 에서 ① 해설 쪽 칸이 마지막으로 바뀐 뒤의 지문 칸 고침 (지문 · 발문 · 선지 · 요약문) 을 모두 →
    없으면 ② 지문 칸을 고친 가장 최근 반영 한 번 (묶음). 칸마다 전 = 고른 고침 중 첫 '전', 후 = 지금 원고 글 → 같으면 (되돌림 · 서식만) 뺌.
    돌려줌 [{칸, 경로, 전, 후}] — 없으면 []"""
    import bbdb, text_check as TC
    from serve_parts.book import _kwon_hoe
    회차 = (_kwon_hoe({"권": 권, "회": 회}) or {}).get("BB_DB")
    if not 회차:
        return []
    지금 = {(d["판"], d["차례"]): d["글"] for d in bbdb.문항원문(회차, n)}
    if not 지금:
        return []
    줄들 = []                                                                   # [(줄 차례, 묶음, 판, 차례, [(경로, 전, 후)])]
    for i, x in enumerate(bbdb.이력(회차)):
        경로 = x.get("경로") or []
        if len(경로) < 2 or (경로[0], 경로[1]) not in 지금:
            continue
        try:
            칸 = [(p, a, b) for p, a, b in _이력칸(x) if a != b and not (isinstance(a, str) and isinstance(b, str) and TC.plain(a) == TC.plain(b))]
        except Exception:
            continue
        if 칸:
            줄들.append((i, x.get("묶음") or f"n{x.get('번호')}", 경로[0], 경로[1], 칸))
    지문줄 = [(i, g, 판, 차례, [c for c in 칸 if _뿌리(c[0]) in 지문칸]) for i, g, 판, 차례, 칸 in 줄들 if 판 == "본문"]
    지문줄 = [z for z in 지문줄 if z[4]]
    if not 지문줄:
        return []
    해설끝 = max((i for i, _, 판, _, _ in 줄들 if 판 == "해설"), default=-1)
    고른 = [z for z in 지문줄 if z[0] > 해설끝]                                         # ①
    if not 고른:                                                                       # ②
        마지막 = 지문줄[-1][1]
        고른 = [z for z in 지문줄 if z[1] == 마지막]
    첫전 = {}
    for _, _, 판, 차례, 칸 in 고른:
        for p, a, _ in 칸:
            첫전.setdefault((판, 차례, p), a)
    out = []
    for (판, 차례, p), a in 첫전.items():
        b = _값(지금[(판, 차례)], list(p))
        if not isinstance(a, str) or not isinstance(b, str) or TC.plain(a) == TC.plain(b):
            continue
        out.append({"칸": TC.field_name(지금[(판, 차례)], list(p)), "경로": ".".join(map(str, p)), "전": a, "후": b})
    return out


def _문장들(s):
    import html, re
    s = html.unescape(re.sub(r"<[^>]*>", "", re.sub(r"<br\s*/?>", "\n", str(s or ""), flags=re.I)))
    return [t.strip() for t in re.split(r"\n+|(?<=[.!?])\s+(?=[A-Z0-9\"'“‘(①-⑳])", s) if t.strip()]


def 바뀜글(바뀜):
    """지시에 넣을 글 — 칸마다 바뀐 문장만 (지문) · 짧은 칸 (발문 · 선지) 은 통째로. 한 조각 600 자까지"""
    import difflib
    자름 = lambda t: t if len(t) <= 600 else t[:599] + "…"
    줄 = []
    for c in 바뀜:
        A, B = _문장들(c["전"]), _문장들(c["후"])
        if len(" ".join(A)) <= 300 and len(" ".join(B)) <= 300:
            쌍 = [(" ".join(A), " ".join(B))]
        else:
            쌍 = [(" ".join(A[i1:i2]), " ".join(B[j1:j2])) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes() if op != "equal"]
        for a, b in 쌍 or [(" ".join(A), " ".join(B))]:
            줄.append(f"[{c['칸']}]\n- 고치기 전: {자름(a) or '(없음)'}\n- 고친 뒤: {자름(b) or '(지움)'}")
    return "\n".join(줄)


def _경로(p):
    """'problems.0.explanation' · ['problems', 0, 'explanation'] → ['problems', 0, 'explanation'] (숫자 조각은 int). 못 읽으면 None"""
    if isinstance(p, str):
        p = [x for x in p.strip().split(".") if x != ""]
    if not isinstance(p, list) or not p:
        return None
    out = []
    for k in p:
        if isinstance(k, bool):
            return None
        if isinstance(k, int) or (isinstance(k, str) and k.isdigit()):
            out.append(int(k))
        elif isinstance(k, str) and re.fullmatch(r"[A-Za-z_][\w]*", k):
            out.append(k)
        else:
            return None
    return out


def _있는칸(o, p):
    """경로가 o 안에 있나 (값이 None 이어도 자리가 있으면 True)"""
    try:
        for k in p[:-1]:
            o = o[k]
        if isinstance(o, dict):
            return p[-1] in o
        return isinstance(o, list) and isinstance(p[-1], int) and 0 <= p[-1] < len(o)
    except (KeyError, IndexError, TypeError):
        return False


def _화면문항(화면, n):
    """교정툴이 보낸 지금 문항 (저장 전) — 그 번호 문항인지 확인. 돌려줌 (봉투, 화면 지문 고침 [(경로, 전, 후)])"""
    if not isinstance(화면, dict) or not isinstance(화면.get("봉투"), dict):
        raise ValueError("교정툴 화면의 문항을 받지 못했어요 — 교정툴을 새로 고친 뒤 다시 눌러 주세요")
    env = 화면["봉투"]
    번호들 = [env.get("q_number")] + [p.get("q_number") for p in env.get("problems") or [] if isinstance(p, dict)]
    gr = [x for x in env.get("group_range") or [] if isinstance(x, int)]
    if gr:
        번호들 += list(range(gr[0], gr[-1] + 1))
    if n not in {int(x) for x in 번호들 if isinstance(x, int) or (isinstance(x, str) and x.isdigit())}:
        raise ValueError(f"교정툴 화면의 문항이 {n}번이 아니에요 — 교정툴을 새로 고친 뒤 다시 눌러 주세요")
    고침 = []
    for c in 화면.get("지문고침") or []:
        p = _경로((c or {}).get("경로"))
        if p and _뿌리(p) in 지문칸 and isinstance(c.get("전"), str) and isinstance(c.get("후"), str):
            고침.append((p, c["전"], c["후"]))
    return env, 고침


def 합친바뀜(권, 회, n, env, 화면고침):
    """이번에 맞출 지문 고침 = 저장한 것 (BB 이력 — 지문바뀜()) + 저장 안 한 것 (화면). 칸마다 전 = 가장 앞 '전' · 후 = 지금 화면 글. 같으면 뺌"""
    import text_check as TC
    전 = {}
    for c in 지문바뀜(권, 회, n):
        p = _경로(c["경로"])
        if p:
            전.setdefault(tuple(p), c["전"])
    for p, a, _ in 화면고침:
        전.setdefault(tuple(p), a)
    out = []
    for p, a in 전.items():
        b = _값(env, list(p))
        if not isinstance(a, str) or not isinstance(b, str) or TC.plain(a) == TC.plain(b):
            continue
        out.append({"칸": TC.field_name(env, list(p)), "경로": ".".join(map(str, p)), "전": a, "후": b})
    return out


def _답읽기(t):
    """Claude 답 글 → {고침: [...], 메모} (```json 블록 · 맨 바깥 { } · 글 통째). 못 읽으면 None"""
    t = (t or "").strip()
    후보 = [m.group(1) for m in re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.S)]
    if "{" in t:
        후보.append(t[t.index("{"): t.rindex("}") + 1])
    후보.append(t)
    for s in 후보:
        try:
            j = json.loads(s)
        except Exception:
            continue
        if isinstance(j, dict) and isinstance(j.get("고침", []), list):
            return j
    return None


def 제안검사(env, 고침, 권):
    """Claude 고칠 안 → (넣을 제안 [{경로, 칸, 전, 후, 이유, 경고}], 뺀 것 [{칸, 이유}]). 전 = 지금 화면 글 (교정툴이 넣기 전에 다시 견줌)"""
    import text_check as TC
    좋음, 뺌, 본 = {}, [], set()
    for c in 고침:
        c = c if isinstance(c, dict) else {}
        p, 후, 이름 = _경로(c.get("칸")), c.get("후"), str(c.get("칸") or "?")[:80]
        if not p:
            뺌.append({"칸": 이름, "이유": "칸 경로를 읽지 못했어요"}); continue
        if _뿌리(p) not in 허용칸:
            뺌.append({"칸": TC.field_name(env, p), "이유": "Claude 가 고칠 수 없는 칸이에요 (구문 해설 · 어휘 · 지문 · 정답 등은 사람이)"}); continue
        if not _있는칸(env, p):
            뺌.append({"칸": 이름, "이유": "화면 문항에 없는 칸이에요"}); continue
        전 = _값(env, p)
        if not isinstance(전, str) or not isinstance(후, str):
            뺌.append({"칸": TC.field_name(env, p), "이유": "글 칸이 아니에요 (빈 오답 칸 · 표 통째는 넣지 않아요)"}); continue
        if 전 == 후:
            continue
        문제 = TC.path_issues(env, p, 전, 후, "해설", "claude", 권)
        막음 = [x for x in 문제 if x.get("막음")]
        if 막음:
            뺌.append({"칸": TC.field_name(env, p), "이유": "글 검사 — " + " / ".join(x["말"] for x in 막음[:3])}); continue
        좋음[tuple(p)] = {"경로": p, "칸": TC.field_name(env, p), "전": 전, "후": 후, "이유": str(c.get("이유") or "")[:300],
                         "경고": [x["말"] for x in 문제 if not x.get("막음")][:3]}
    return list(좋음.values()), 뺌

_일 = {}                      # id → 상태
_도는회 = {}                  # (권, 회 int) → id
_L = threading.Lock()


def _제한():
    try: return max(5, int(os.environ.get("NE_CLAUDE_RUN_TIMEOUT") or 300))
    except ValueError: return 300


def _claude():
    """PATH 의 claude. 윈도 npm 설치는 claude.cmd (cmd.exe 를 거침) — 옆의 claude.exe 를 찾으면 그것을 바로 (인자 · 끄기가 깔끔)"""
    p = shutil.which("claude")
    if not p:
        return None
    if os.name == "nt" and p.lower().endswith(".cmd"):
        exe = pathlib.Path(p).parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
        if exe.is_file():
            return str(exe)
    return p


def 환경확인(handler):
    """서버 · 요청 자리만 (편집권은 시작할 때). 안 되면 이유 글, 되면 None"""
    if os.environ.get("RENDER"):
        return "Render (목업) 서버에서는 [Claude로 맞추기] 를 쓰지 않아요 — 이 PC 에서 켠 서버 (start.bat) 에서만 돼요"
    host = (os.environ.get("NE_HOST") or "").strip()
    bound = handler.server.server_address[0]
    if (host and host not in ("127.0.0.1", "localhost")) or bound != "127.0.0.1":
        return "사내망으로 연 서버 (NE_HOST=0.0.0.0) 에서는 [Claude로 맞추기] 를 쓰지 않아요 — 각자 PC 의 Claude Code 탭에서 ne-typeset 으로 부탁해 주세요"
    if handler.client_address[0] not in ("127.0.0.1", "::1"):
        return "[Claude로 맞추기] 는 서버를 켠 이 PC 의 화면에서만 돼요 — 다른 PC 는 각자 Claude Code 탭에서 ne-typeset 으로 부탁해 주세요"
    if not _claude():
        return "이 PC 에 Claude Code (claude) 가 없어요 — 설치 · 회사 계정 로그인 뒤 서버를 다시 켜 주세요. 그 전에는 Claude Code 탭에서 ne-typeset 으로 부탁해 주세요"
    return None


def 시작(q, handler):
    import hyeobeop as H
    o = handler.headers.get("Origin")
    if o and o not in (f"http://{handler.headers.get('Host', '')}",):
        raise ValueError("다른 출처의 요청은 받지 않아요")
    안됨 = 환경확인(handler)
    if 안됨:
        raise ValueError(안됨)
    권, 회 = str(q.get("권") or "파이널"), f"{int(str(q.get('회') or '1').lstrip('0') or 0):02d}"
    일 = q.get("일") or "지문맞춤"
    if 일 not in 일들:
        raise ValueError(f"모르는 일이에요: {일}")
    번호 = str(q.get("문항") or "").strip()
    n = int("".join(c for c in 번호.split("~")[0] if c.isdigit()) or 0)
    if not n:
        raise ValueError("몇 번 문항인지 몰라요")
    누가 = activity.누구(q)
    if not 누가 or 누가 not in {u["이름"] for u in H.사용자들}:
        raise ValueError("누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩")
    고정 = os.environ.get("NE_USER", "").strip()
    if 고정 and 누가 != 고정:
        raise ValueError(f"이 PC 는 {고정} 님으로 켜져 있어요 — 다른 이름으로는 Claude 를 돌릴 수 없어요")
    if not editlock.누가편집중(권, 회):
        raise ValueError("먼저 교정 화면 위쪽 [편집하기] 로 그 회를 잡아 주세요 — 편집권을 가진 사람만 Claude 로 맞출 수 있어요")
    editlock.확인(권, 회, 누가, 엄격=True)                                    # 남이 잡고 있으면 '○○ 님이 편집 중'
    env, 화면고침 = _화면문항(q.get("화면"), n)                                # 지금 교정툴 화면 (저장 안 한 고침 포함) — 이것이 정본
    바뀜 = 합친바뀜(권, 회, n, env, 화면고침)                                   # 저장한 것 (BB 이력) + 저장 안 한 것 (화면)
    if not 바뀜:
        raise ValueError("이 문항은 지문을 고친 기록이 없어요 — 지문 · 발문 · 선지를 고친 뒤 눌러 주세요")
    k = (권, int(회))
    with _L:
        앞 = _도는회.get(k)
        if 앞 and _일.get(앞, {}).get("상태") == "도는 중":
            raise ValueError(f"{int(회)}회는 이미 Claude 가 맞추는 중이에요 ({_일[앞]['문항']}번 · {_일[앞]['누가']} 님 요청) — 끝난 뒤 다시 눌러 주세요")
        id_ = uuid.uuid4().hex[:12]
        _일[id_] = {"id": id_, "상태": "도는 중", "권": 권, "회": 회, "문항": 번호 or str(n), "누가": 누가, "일": 일, "시작": time.strftime("%H:%M:%S"), "_t": time.time(),
                    "지문바뀜": [{"칸": c["칸"], "경로": c["경로"]} for c in 바뀜], "_바뀜글": 바뀜글(바뀜), "_봉투": env}
        _도는회[k] = id_
    port = handler.server.server_address[1]
    threading.Thread(target=_돌림, args=(id_, 권, 회, n, 누가, port), daemon=True).start()
    return {"id": id_, "상태": "도는 중", "지문바뀜": _일[id_]["지문바뀜"]}


def _끄기(p):
    if p.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
    else:
        try: os.killpg(p.pid, 9)
        except Exception: p.kill()
    try: p.wait(10)
    except Exception: pass


def _돌림(id_, 권, 회, n, 누가, port):
    s = _일[id_]
    봉투 = s["_봉투"]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="ne_claude_run_"))
    work = tmp / "work"; work.mkdir()                                         # 빈 폴더 (cwd) — 저장소 파일 · CLAUDE.md 를 보지 않게
    env = {"NE_SERVER": f"http://127.0.0.1:{port}", "NE_USER": 누가, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    if os.environ.get("NE_GUIDE"): env["NE_GUIDE"] = os.environ["NE_GUIDE"]
    cfg = tmp / "mcp.json"
    cfg.write_text(json.dumps({"mcpServers": {"ne-typeset": {"command": sys.executable, "args": [str(MCP)], "env": env}}}, ensure_ascii=False), encoding="utf-8")
    cmd = [_claude(), "-p", "--output-format", "json", "--mcp-config", str(cfg), "--strict-mcp-config",
           "--tools", "", "--allowedTools", ",".join(f"mcp__ne-typeset__{t}" for t in 허용도구),
           "--permission-mode", "dontAsk", "--no-session-persistence"]
    s["_명령"] = cmd
    보낼봉투 = {k: v for k, v in 봉투.items() if not str(k).startswith("_") and k not in _빼는칸}   # _report · _answer_key · 그림은 빼고
    글 = 지시.format(회=int(회), 문항=s["문항"], 권=권, 번호=n, 바뀜=s["_바뀜글"], 봉투=json.dumps(보낼봉투, ensure_ascii=False, indent=1))
    s["_지시"] = 글
    p = None
    try:
        p = subprocess.Popen(cmd, cwd=str(work), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                             creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0), start_new_session=os.name != "nt")
        s["_pid"] = p.pid
        try:
            out, err = p.communicate(글.encode("utf-8"), timeout=_제한())
        except subprocess.TimeoutExpired:
            _끄기(p)
            try: p.communicate(timeout=10)
            except Exception: pass
            t = _제한()
            s.update(상태="실패", 오류=f"Claude 가 {f'{t // 60}분' if t % 60 == 0 else f'{t}초'} 안에 끝내지 못해 멈췄어요 — 원고 · 화면은 그대로예요")
            return
        out, err = out.decode("utf-8", "replace"), err.decode("utf-8", "replace")
        try:
            j = json.loads(out.strip().splitlines()[-1]) if out.strip() else {}
        except Exception:
            j = {}
        답 = (j.get("result") or "").strip() if isinstance(j, dict) else ""
        if p.returncode or (isinstance(j, dict) and j.get("is_error")) or not j:
            s.update(상태="실패", 오류="Claude 실행이 실패했어요: " + (답 or err.strip()[-400:] or out.strip()[-400:] or f"종료 코드 {p.returncode}"))
        else:
            안 = _답읽기(답)
            if 안 is None:
                s.update(상태="실패", 오류="Claude 답에서 고칠 안 (JSON) 을 읽지 못했어요 — 아래 답을 보고 직접 고쳐 주세요", 답=답[:4000])
            else:
                좋음, 뺌 = 제안검사(봉투, 안.get("고침") or [], 권)
                s.update(상태="끝", 제안=좋음, 뺀것=뺌, 메모=str(안.get("메모") or "").strip()[:1500])
    except Exception as e:  # noqa: BLE001
        s.update(상태="실패", 오류=f"Claude 를 실행하지 못했어요: {e}")
    finally:
        if p is not None:
            _끄기(p)
        s["끝"] = time.strftime("%H:%M:%S"); s["걸림"] = round(time.time() - s["_t"])
        for _ in range(5):                                                    # 임시 폴더 · MCP 설정 지움 (윈도는 막 끈 프로세스가 잠깐 잡고 있을 수 있어 몇 번)
            shutil.rmtree(tmp, ignore_errors=True)
            if not tmp.exists(): break
            time.sleep(1)
        s["_tmp"] = str(tmp)
        s.pop("_봉투", None)
        if s["상태"] == "끝":                                                 # 원고 고침이 아니므로 일 'Claude' (활동 기록 화면 'Claude 맞춤 안')
            activity.남기기("Claude", 누가, f"Claude 맞춤 안 — {s['문항']}번 ({누가} 요청, 저장 전) · 고칠 칸 {len(s.get('제안') or [])}", 권, 회, 문항=[str(n)])
        with _L:
            if _도는회.get((권, int(회))) == id_:
                _도는회.pop((권, int(회)), None)


def 상태(id_):
    s = _일.get(id_ or "")
    if not s:
        raise ValueError("그 일을 찾지 못했어요 (서버를 다시 켰으면 사라져요)")
    return {k: v for k, v in s.items() if not k.startswith("_")}


def GET(handler, qs):
    """GET /api/claude-run — ?check=1 = 되나 · ?id= = 상태"""
    if qs.get("check"):
        안됨 = 환경확인(handler)
        return {"되나": not 안됨, "이유": 안됨 or ""}
    안됨 = 환경확인(handler)
    if 안됨:
        raise ValueError(안됨)
    return 상태((qs.get("id") or [""])[0])
