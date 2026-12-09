"""지문을 고친 봉투를 Claude에게 보내 연계 요소(해석·해설·유형 블록·오답 분석·구문 해설)를 다시 쓰게 한다.

- 시스템 프롬프트 = 스킬 정본을 세 덩어리로 나눠 필요한 만큼만 보낸다(덩어리마다 1시간 캐시):
  core(SKILL.md·파이널 포맷) → style(+교재 실물) → full(+구문 프롬프트·구문 예시).
  지문 수정안=core, 해설 수정·Claude로 반영=style, 수정 요청에서 구문 해설을 말하면 full.
  Claude로 반영은 구문 해설을 고치지 않는다(팀 결정 2026-12-01 — 사람이 직접, 툴이 '확인 필요' 표시) → 늘 style. (2026-12-01 비용 절감 — 전에는 매번 full 약 13만 토큰)
- 쓰고 나서 쉬는 동안 55분마다 max_tokens=0 요청으로 캐시를 읽어 살려 둔다(마지막 실제 요청 뒤 WARM_HOURS시간까지).
- 응답은 봉투 JSON 하나. 서버가 schema_check_v2로 검사하고, ERR가 있으면 오류를 붙여 한 번 더 고치게 한다.
"""
import copy
import json
import os
import re
import sys
import threading
import time

try:
    import anthropic
except ImportError:   # 12/9 웹조판 — 검증기 (check) 만 쓰므로 anthropic 없이도 켜지게. AI 창구는 server.py 가 막음 (GAP-05)
    anthropic = None

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import schema_check_v2 as checker  # noqa: E402

# "Claude로 반영"(지문·정답을 고친 뒤 해설 쪽 다시 쓰기) — 수정 요청과 같은 Sonnet 5.5 · medium(2026-11-24 변경, 전에는 Opus 5.5 · high)
MODEL = os.environ.get("AK_MODEL", "claude-sonnet-5-5")
EFFORT = os.environ.get("AK_EFFORT", "medium")
# 교정 툴 오른쪽 "수정 요청" 창 — 가볍고 빠른 국소 수정용
REVISE_MODEL = os.environ.get("AK_REVISE_MODEL", "claude-sonnet-5-5")
REVISE_EFFORT = os.environ.get("AK_REVISE_EFFORT", "medium")
# 앞 덩어리가 뒤 덩어리의 앞부분(접두)이 되게 순서를 지킨다 — 그래야 캐시를 나눠 쓴다
REFERENCE_GROUPS = [
    ("core", ["SKILL.md", "references/final_format_1102.md"]),            # 약 3.3만 토큰
    ("style", ["references/textbook_round01.md"]),                         # +약 2.4만
    ("full", ["references/syntax_prompt_sync15.md", "references/syntax_examples_sync15.md"]),  # +약 7.4만
]
LEVELS = [g for g, _ in REFERENCE_GROUPS]
REFERENCE_FILES = [f for _, fs in REFERENCE_GROUPS for f in fs]

BODY_KEYS = ("passage", "passage_blocks", "summary_passage", "stem", "choices", "answer", "answer_index",
             "choice_translations", "footnote", "vocabulary", "source_data", "render_code", "chart_image", "graph_image")

TASK = """너는 위 스킬(passage-generation-answer-key)을 실행하는 해설 조립자다.
사람이 교정 뷰어에서 봉투의 **문제 본체(지문 등)를 고쳤다**. 고친 본체는 정본이다 — 그대로 두고, 본체에 기대는 해설 요소를 고친 본체에 맞춰 다시 써라.

다시 볼 것(고친 문장과 관련된 곳만 바꾸고, 관련 없는 곳은 글자 하나도 바꾸지 마라):
- interpretation(·summary_interpretation): 고친 문장의 해석, 정답장치 태그와 핵심 근거 하이라이트 <mark>(대상 유형 1~2곳) 유지·조정.
- explanation·flow_table·order_table(단서는 지문 표현 그대로)·insertion_guide·distractor_rationale(칸마다 문자열 한 문단)·choice_translations_shown: 고친 문장이 근거·인용·단서로 쓰였으면 고쳐 쓴다. 파이널 포맷이므로 keyword_strategy·order_steps는 만들지 않는다.
- background(있으면): 고친 지문과 어긋나는 부분만 고친다. 새 사실을 더하지 마라(사실 확인을 다시 할 수 없으므로) — 고쳤으면 _report.issues에 kind "fact_check"로 남긴다.
- syntax_notes(구문 해설)는 **고치지 않는다** — 사람이 직접 고친다(툴이 '구문 해설 확인 필요'를 표시함). 그대로 둔다.
- vocabulary·footnote는 고치지 않는다(사전 없음). 대신 _report.vocab_changes = {"removed": [지문에서 사라진 표제어], "added_candidates": [새로 들어온 고등 수준 어휘·구동사]}.
- **정답(answer·answer_index)을 사람이 바꿨으면** 새 정답이 정본이다: explanation의 정답 번호·근거, distractor_rationale의 빈 칸(null) 위치와 각 칸 내용, choice_translations_shown, order_table 결론 문장, 해석 <mark> 근거를 새 정답 기준으로 다시 쓴다.
- 정답 성립 점검: 고친 지문에서 정답이 여전히 유일하게 성립하는지 독립적으로 풀어 보고 _report.answer_check = {"status": "OK|RISK", "note": "…"}. RISK면 해설을 억지로 맞추지 말고 그 이유를 note에 적는다.
- _report.refresh_log에 {"changed": [바꾼 필드 경로], "note": "…"} 한 건을 덧붙인다. _answer_key는 그대로(done·syntax_stage 유지).

출력: 고친 **봉투 JSON 하나만** ```json 코드 블록에 담아라. 다른 설명은 쓰지 마라."""


def system_blocks(level="full"):
    """level까지의 덩어리를 블록 하나씩 — 블록마다 캐시 지점(최대 3개)."""
    blocks = []
    for name, files in REFERENCE_GROUPS:
        parts = []
        for rel in files:
            with open(os.path.join(SKILL, rel), encoding="utf-8") as f:
                parts.append(f'<file path="{rel}">\n{f.read()}\n</file>')
        blocks.append({"type": "text", "text": "\n\n".join(parts), "cache_control": {"type": "ephemeral", "ttl": "1h"}})
        if name == level:
            break
    return blocks


SYNTAX_WORDS = re.compile(r"구문|syntax|0행|문장 구조|sent_idx", re.I)


def body_diff(before, after):
    """본체 필드에서 바뀐 곳만 짧게 요약해 프롬프트에 붙인다."""
    out = []
    def walk(a, b, path):
        if isinstance(a, dict) and isinstance(b, dict):
            for k in sorted(set(a) | set(b)):
                walk(a.get(k), b.get(k), path + [k])
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for i, (x, y) in enumerate(zip(a, b)):
                walk(x, y, path + [i])
        elif a != b:
            out.append({"path": ".".join(map(str, path)), "before": a, "after": b})
    holders = [(before, after, [])]
    if before.get("type") == "set":
        holders += [(p, q, ["problems", i]) for i, (p, q) in enumerate(zip(before.get("problems", []), after.get("problems", [])))]
    for b0, a0, base in holders:
        for k in BODY_KEYS:
            if k in b0 or k in a0:
                walk(b0.get(k), a0.get(k), base + [k])
    return out


def extract_json(text):
    """응답에서 봉투 JSON 하나를 읽는다. ```json 뒤 첫 { 부터 JSON 하나를 통째로 읽고 그 뒤 글은 버린다.
    (코드 블록 끝 ``` 를 찾지 않는다 — 25번 render_code 안의 "```python" 줄에서 잘리던 문제, 11/27)"""
    m = re.search(r"```json\s*", text)
    start = text.find("{", m.end()) if m else -1
    if start < 0:
        start = text.find("{")
    if start < 0:
        raise ValueError("응답에서 JSON을 찾지 못했습니다")
    obj, _end = json.JSONDecoder().raw_decode(text, start)
    return obj


DEFAULT_3PT = {24, 30, 32, 34, 37, 39, 41}


def assume_stamps(env):
    """내부 기록이 없는 봉투(본문·해설 두 파일로 받은 회차 등): 검사용 사본에만 실행 도장과 3점 판정을 채운다.
    3점은 빈칸 31~34면 오답 분석이 있는지로, 그 밖은 기본 목록으로 본다(빈칸 밖은 3점이어도 형식이 같다)."""
    e = copy.deepcopy(env)
    is_set = e.get("type") == "set"
    leaves = (e.get("problems") or []) if is_set else [e]
    def three(l):
        q = l.get("q_number")
        return any(l.get("distractor_rationale") or []) if q in (31, 32, 33, 34) else q in DEFAULT_3PT
    st = {"done": True, "guide": "sync_final_1102", "at": "-"}
    e["_answer_key"] = {**st, "syntax_stage": "reviewed"}
    if is_set:
        for l in leaves:
            l.setdefault("_answer_key", dict(st))
    rp = e.setdefault("_report", {})
    rp.setdefault("three_point", {"value": [l.get("q_number") for l in leaves if three(l)] if is_set else three(e), "source": "default"})
    return e


def check(env, stage="final"):
    if not env.get("_answer_key"):   # 도장 없는 봉투는 도장·3점 기록이 아니라 내용만 본다
        env = assume_stamps(env)
    rep = checker.Report()
    three = set()
    tp = (env.get("_report") or {}).get("three_point") or {}
    if tp.get("value") is True:
        three.add(env.get("q_number"))
    elif isinstance(tp.get("value"), list):
        three.update(tp["value"])
    checker.check_envelope(rep, env, stage, three)
    return {"errors": rep.errs, "warnings": rep.warns}


def lock_body(proposed, after):
    """모델이 본체를 건드렸으면 사람이 고친 본체로 되돌린다(본체는 사람 소유)."""
    fixed = []
    holders = [(proposed, after)]
    if after.get("type") == "set":
        holders += list(zip(proposed.get("problems", []), after.get("problems", [])))
    for p, a in holders:
        for k in BODY_KEYS:
            if k in a and p.get(k) != a.get(k):
                p[k] = copy.deepcopy(a[k])
                fixed.append(k)
    return fixed


def call_claude(client, messages, model=MODEL, effort=EFFORT, level="full"):
    with client.beta.messages.stream(
        model=model,
        max_tokens=64000,
        system=system_blocks(level),
        messages=messages,
        thinking={"type": "adaptive"},
        betas=["server-side-fallback-2026-07-01"],
        extra_body={"output_config": {"effort": effort}, "fallbacks": "default"},
    ) as stream:
        msg = stream.get_final_message()
    u = report_usage(msg, level)   # 거절·잘림으로 실패해도 비용은 나갔으므로 먼저 기록(팀 1201)
    warm_touch(client, model, effort, level)
    if msg.stop_reason == "refusal":
        raise RuntimeError("모델이 요청을 거절했습니다(refusal)")
    if msg.stop_reason == "max_tokens":
        raise RuntimeError("응답이 max_tokens에서 잘렸습니다")
    text = "".join(b.text for b in msg.content if b.type == "text")
    return text, msg.content, u


# API 사용량 기록: server.py가 기록 함수(USAGE_HOOK)와 단가 함수(COST_HOOK)를 넣는다(없으면 기록 안 함) — 팀 1201
USAGE_HOOK = None
COST_HOOK = None


def report_usage(msg, level=None, kind=None):
    u = msg.usage
    cc = getattr(u, "cache_creation", None)
    d = {"input": u.input_tokens, "output": u.output_tokens,
         "cache_read": getattr(u, "cache_read_input_tokens", 0) or 0,
         "cache_write": getattr(u, "cache_creation_input_tokens", 0) or 0,
         "cache_write_1h": (getattr(cc, "ephemeral_1h_input_tokens", 0) or 0) if cc else None,
         "cache_write_5m": (getattr(cc, "ephemeral_5m_input_tokens", 0) or 0) if cc else None,
         "model": msg.model, "stop": msg.stop_reason, "level": level}
    if kind:
        d["kind"] = kind
    if COST_HOOK:
        try:
            d["usd"] = COST_HOOK(d)
        except Exception:
            traceback_print()
    if USAGE_HOOK:
        try:
            USAGE_HOOK(d)
        except Exception:
            traceback_print()
    return d


def traceback_print():
    import traceback
    traceback.print_exc()


# ---- 쉬는 동안 캐시 살려 두기 ----
# 캐시는 읽힐 때마다 1시간이 다시 시작된다(1시간이 가장 긴 설정). 마지막으로 쓴 뒤 55분마다 max_tokens=0 요청
# (출력 0, 캐시 읽기만 — full이라도 약 1.3센트, 사용량에 '캐시 살려 두기'로 기록)을 보내, 다시 쓸 때 캐시 쓰기(full 약 52센트)를 피한다.
# 마지막 실제 요청 뒤 WARM_HOURS(기본 3시간)가 지나면 멈춘다. 툴(서버)을 끄면 같이 멈춘다.
WARM_EVERY = 55 * 60
WARM_HOURS = float(os.environ.get("AK_WARM_HOURS", "3"))
WARM = {"lock": threading.Lock(), "timer": None, "last_real": 0.0, "used": {}}


def warm_touch(client, model, effort, level):
    with WARM["lock"]:
        WARM["last_real"] = time.time()
        WARM["used"][(model, effort, level)] = (client, time.time())
        _warm_schedule()


def _warm_schedule():
    if WARM["timer"]:
        WARM["timer"].cancel()
    if WARM_HOURS <= 0:
        return
    t = threading.Timer(WARM_EVERY, _warm_fire)
    t.daemon = True
    WARM["timer"] = t
    t.start()


def _warm_fire():
    now = time.time()
    with WARM["lock"]:
        WARM["timer"] = None
        for k in [k for k, (_, at) in WARM["used"].items() if now - at > WARM_HOURS * 3600]:
            del WARM["used"][k]
        if now - WARM["last_real"] > WARM_HOURS * 3600:
            WARM["used"].clear()
        jobs = [(k, c) for k, (c, _) in WARM["used"].items()]
    for (model, effort, level), client in jobs:
        try:
            msg = client.messages.create(
                model=model, max_tokens=0, system=system_blocks(level),
                messages=[{"role": "user", "content": "warmup"}],
                thinking={"type": "adaptive"}, extra_body={"output_config": {"effort": effort}})
            report_usage(msg, level, "캐시 살려 두기")
        except Exception as e:  # noqa: BLE001 — 실패하면 다음 실제 요청이 캐시를 새로 쓰면 그만
            print("캐시 살려 두기 실패:", type(e).__name__, e, file=sys.stderr)
            with WARM["lock"]:
                WARM["used"].pop((model, effort, level), None)
    with WARM["lock"]:
        if WARM["used"] and not WARM["timer"]:
            _warm_schedule()


def keep_syntax(proposed, after):
    """Claude로 반영에서는 구문 해설을 사람이 고친 그대로 둔다."""
    if isinstance(proposed, dict) and proposed.get("syntax_notes") != after.get("syntax_notes"):
        if "syntax_notes" in after:
            proposed["syntax_notes"] = copy.deepcopy(after["syntax_notes"])
        else:
            proposed.pop("syntax_notes", None)
        return ["syntax_notes"]
    return []


def _leaves(env):
    if not isinstance(env, dict):
        return []
    return (env.get("problems") or []) if env.get("type") == "set" else [env]


def _has_rationale(leaf):
    dr = leaf.get("distractor_rationale") if isinstance(leaf, dict) else None
    return isinstance(dr, list) and any(c is not None for c in dr)


def rationale_hint(after):
    """지금 오답 분석이 채워진 문항 = 3점 대상(봉투에 3점 표시가 없을 수 있음) — 비우지 말라고 요청문에 덧붙인다."""
    qs = [l.get("q_number") for l in _leaves(after) if _has_rationale(l)]
    if not qs:
        return ""
    nums = ", ".join(f"{q}번" for q in qs)
    return (f"\n\n## 오답 분석 유지\n지금 오답 분석(distractor_rationale)이 채워진 문항({nums})은 3점 대상이니 비우지 말고 "
            "정답 칸만 null, 나머지 4칸은 고친 본체에 맞춰 고쳐 쓴다.")


def keep_rationale(proposed, after):
    """오답 분석이 있던 문항을 Claude가 통째로 비워 오면 원래 오답 분석으로 되돌린다. 되돌린 문항 번호 목록.
    사람이 ✕로 뺀 문항은 after에서 이미 전부 null이라 대상이 아니다."""
    kept = []
    for p, a in zip(_leaves(proposed), _leaves(after)):
        if not isinstance(p, dict) or not _has_rationale(a) or _has_rationale(p):
            continue
        dr = copy.deepcopy(a["distractor_rationale"])
        idx = p.get("answer_index")
        if isinstance(idx, int) and 1 <= idx <= len(dr):
            dr[idx - 1] = None   # 정답 칸은 늘 null
        p["distractor_rationale"] = dr
        kept.append(a.get("q_number"))
    return kept


def syntax_to_warn(report):
    """구문 해설이 고친 지문과 안 맞는 ERR는 사람이 직접 고칠 몫 — 경고로 내려서 다시 보내기(비용 두 배)를 막는다."""
    syn = [e for e in report.get("errors", []) if "구문" in e and "본문과 불일치" in e]
    if syn:
        report = {**report, "errors": [e for e in report["errors"] if e not in syn],
                  "warnings": list(report.get("warnings", [])) + ["구문 해설 확인 필요(직접 고치기): " + e for e in syn]}
    return report


def verify_key(api_key):
    """키가 유효한지 비용 없는 호출(모델 조회)로 확인한다."""
    client = anthropic.Anthropic(api_key=api_key, max_retries=0, timeout=20)
    client.models.retrieve(MODEL)


def refresh(before, after, note="", client=None, fake=None):
    """before = 불러올 때 봉투, after = 사람이 본체를 고친 봉투. 반환: 제안 봉투 + 검사 결과."""
    diff = body_diff(before, after)
    level = "style"   # 구문 해설은 사람이 직접 고친다 — 구문 문서를 보내지 않는다
    user = (f"{TASK}\n\n## 사람이 고친 본체(전→후)\n```json\n{json.dumps(diff, ensure_ascii=False, indent=1)}\n```\n"
            + (f"\n## 교정자 메모\n{note}\n" if note else "")
            + rationale_hint(after)
            + f"\n## 고친 봉투(현재 상태)\n```json\n{json.dumps(after, ensure_ascii=False)}\n```")
    messages = [{"role": "user", "content": user}]
    usage_all = []
    if fake is not None:
        text, content, usage = fake(after, diff), None, {"fake": True}
    else:
        client = client or anthropic.Anthropic()
        text, content, usage = call_claude(client, messages, level=level)
    usage_all.append(usage)
    proposed = extract_json(text)
    locked = lock_body(proposed, after) + keep_syntax(proposed, after)
    kept = keep_rationale(proposed, after)
    report = syntax_to_warn(check(proposed))
    if report["errors"] and fake is None:
        # 응답 블록(thinking 포함)을 그대로 돌려줘야 다음 턴이 이어진다
        messages += [{"role": "assistant", "content": content},
                     {"role": "user", "content": "검증기 ERR를 고쳐 봉투 JSON 하나만 다시 내라:\n" + "\n".join(report["errors"])}]
        text, content, usage = call_claude(client, messages, level=level)
        usage_all.append(usage)
        proposed = extract_json(text)
        locked += lock_body(proposed, after) + keep_syntax(proposed, after)
        kept = keep_rationale(proposed, after)
        report = syntax_to_warn(check(proposed))
    return {"proposed": proposed, "check": report, "body_diff": diff, "body_locked": sorted(set(locked)),
            "rationale_kept": kept, "usage": usage_all}


REVISE_TASK = """너는 위 스킬(passage-generation-answer-key)의 해설 교정자다.
사람(교재 편집자)이 교정 툴에서 봉투 하나를 보며 **수정 요청**을 보냈다. 요청한 것만 고쳐라.

규칙:
- 요청과 관련된 필드만 바꾸고, 관련 없는 곳은 글자 하나도 바꾸지 마라.
- **문제 본체(지문·발문·선지·정답·어휘·각주·도표 자료)는 바꾸지 않는다.** 요청이 지문·선지 수정이면 고치지 말고 답장에 "위쪽 '지문 교정'을 켜고(또는 지문 글자를 드래그해 두고) 다시 요청하면 지문 수정안을 낸다"고 안내한다.
- 형식은 스킬 규칙(파이널 1102)을 지킨다: 서식 태그(<b><i><u><mark>), 해설 끝 문형, 오답 분석 칸=문자열 한 문단, 하이라이트 <mark>는 대상 유형 해석에 1~2곳, 구문 해설 sent_idx 오름차순 등.
- 사실(배경지식)을 새로 더하라는 요청이면 확인 가능한 사실만 쓰고 `_report.issues`에 kind "fact_check"로 남겨 사람이 확인하게 한다.
- `_report.edits`나 `_answer_key`는 건드리지 않는다. `_report.revise_log`에 {"request": "요청 요약", "changed": [바꾼 필드 경로]} 한 건을 덧붙인다.

출력: 먼저 한국어로 2~3문장 답장(무엇을 어떻게 바꿨는지, 못 한 것은 왜인지), 그다음 고친 **봉투 JSON 하나**를 ```json 코드 블록에 담아라."""


# 지문 교정 모드의 수정 요청 — 본체(지문·발문·선지) 수정안만 낸다. 해설은 사람이 수정안을 받아들인 뒤
# 'Claude로 반영'(refresh)이 다시 맞추고 정답 성립도 그때 다시 점검한다.
BODY_EDIT_KEYS = ("passage", "passage_blocks", "summary_passage", "stem", "choices", "choice_translations")

REVISE_BODY_TASK = """너는 위 스킬(passage-generation-answer-key)이 다루는 수능 문항의 **지문 교정자**다.
사람(교재 편집자)이 교정 툴의 '지문 교정' 모드에서 봉투 하나를 보며 **지문 수정 요청**을 보냈다. 요청한 것만 고친 **수정안**을 내라 — 사람이 보고 받아들일지 정한다.

규칙:
- 고칠 수 있는 필드: passage · passage_blocks · summary_passage · stem · choices · choice_translations(세트는 problems[]의 stem·choices·choice_translations). 그 밖의 필드(해설·해석·구문 해설·배경지식·어휘·각주·_report 등)는 **그대로 둔다** — 받아들이면 'Claude로 반영'이 해설 쪽을 다시 맞춘다.
- **정답(answer·answer_index)은 바꾸지 않는다.** 고친 뒤에도 정답이 그대로, 하나로만 성립해야 한다. 정답 근거 문장·빈칸·밑줄·삽입 단서·순서 단서·연결어를 건드릴 때는 특히 조심하고, 위험하면 덜 고치고 답장에 이유를 쓴다.
- 문항 장치는 그대로 지킨다: 밑줄 <u>…</u>, 빈칸 자리, ①~⑤·(a)~(e) 마커와 그 위치, (A)(B)(C) 단락 구분, 문장 수(삽입·무관 문장 유형).
- 선지를 고치면 choice_translations의 같은 칸도 맞춘다.
- 요청과 관련 없는 문장은 글자 하나도 바꾸지 마라. 난이도 조정이면 밴드(band)에 맞는 어휘·구문으로 바꾸고, 사실은 바꾸지 않는다.
- `_report.revise_log`에 {"request": "요청 요약", "changed": [바꾼 필드 경로], "mode": "body"} 한 건만 덧붙인다.

출력: 먼저 한국어로 2~4문장 답장(무엇을 어떻게 바꿨는지, 정답 성립에 영향이 없는지 한 줄, 못 한 것은 왜인지), 그다음 고친 **봉투 JSON 하나**를 ```json 코드 블록에 담아라."""


def keep_body_edits(proposed, env):
    """지문 수정안: 고칠 수 있는 본체 필드와 revise_log만 받아들이고 나머지는 원래 봉투로 둔다."""
    out = copy.deepcopy(env)
    holders = [(out, proposed)]
    if env.get("type") == "set":
        holders += list(zip(out.get("problems", []), proposed.get("problems", []) or []))
    changed = []
    for o, p in holders:
        if not isinstance(p, dict):
            continue
        for k in BODY_EDIT_KEYS:
            if k in o and k in p and p[k] != o[k]:
                o[k] = copy.deepcopy(p[k])
                changed.append(k)
    log = ((proposed.get("_report") or {}).get("revise_log") or [])[-1:]
    if log:
        out.setdefault("_report", {}).setdefault("revise_log", []).append(log[0])
    return out, changed


def revise(env, instruction, history=None, selection=None, client=None, fake=None, mode="exp"):
    """mode="body"(지문 교정)면 지문·발문·선지 수정안만 받는다.
    교정 툴 수정 요청 — 봉투 하나 + 요청 문장 → 답장 + 제안 봉투 + 검사 결과."""
    hist = "".join(f"- 사람: {h.get('user', '')}\n  너: {h.get('reply', '')}\n" for h in (history or [])[-6:])
    body = mode == "body"
    asks_syntax = bool(SYNTAX_WORDS.search(instruction or "")) or "syntax_notes" in str((selection or {}).get("path") or "")
    level = "core" if body else ("full" if asks_syntax else "style")
    user = (f"{REVISE_BODY_TASK if body else REVISE_TASK}\n\n"
            + (f"## 이 봉투에서 앞서 주고받은 요청\n{hist}\n" if hist else "")
            + (f"## 사람이 화면에서 선택한 부분 ({selection.get('path')})\n{selection.get('text')}\n\n" if selection else "")
            + f"## 수정 요청\n{instruction}\n\n## 봉투(현재 상태)\n```json\n{json.dumps(env, ensure_ascii=False)}\n```")
    messages = [{"role": "user", "content": user}]
    usage_all = []
    if fake is not None:
        text, content, usage = fake(env, instruction, body), None, {"fake": True}
    else:
        client = client or anthropic.Anthropic()
        text, content, usage = call_claude(client, messages, REVISE_MODEL, REVISE_EFFORT, level)
    usage_all.append(usage)
    if body:
        proposed, changed = keep_body_edits(extract_json(text), env)
        return {"reply": text.split("```", 1)[0].strip(), "proposed": proposed, "check": check(proposed),
                "body_locked": [], "body_mode": True, "body_changed": sorted(set(changed)),
                "usage": usage_all, "model": REVISE_MODEL, "effort": REVISE_EFFORT}
    proposed = extract_json(text)
    locked = lock_body(proposed, env)
    report = check(proposed)
    if report["errors"] and fake is None:
        messages += [{"role": "assistant", "content": content},
                     {"role": "user", "content": "검증기 ERR를 고쳐 답장과 봉투 JSON을 다시 내라:\n" + "\n".join(report["errors"])}]
        text, content, usage = call_claude(client, messages, REVISE_MODEL, REVISE_EFFORT, level)
        usage_all.append(usage)
        proposed = extract_json(text)
        locked += lock_body(proposed, env)
        report = check(proposed)
    reply = text.split("```", 1)[0].strip()
    return {"reply": reply, "proposed": proposed, "check": report, "body_locked": sorted(set(locked)),
            "usage": usage_all, "model": REVISE_MODEL, "effort": REVISE_EFFORT}
