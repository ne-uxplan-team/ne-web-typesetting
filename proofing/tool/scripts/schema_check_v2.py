"""passage-generation-answer-key ver2 — clean 봉투 검증기.

usage:
  python schema_check_v2.py <clean.json | 봉투 폴더> [--stage candidates|written|final] [--points3 24,30,...]
  (회차 파일에 points3 키가 있거나 --points3를 주면 확정 3점 목록과 각 봉투 _report.three_point를 대조)

  입력: 단일 봉투 / 봉투 배열 / {"items": [...]} 회차 컬렉션 / {q_number: 봉투} dict
  --stage
    candidates : 해설·해석 + 구문 후보까지(구문 해설 없음이 정상)
    written    : 구문 해설 작성 후(리뷰 전)
    final      : 리뷰 끝난 최종본(기본값) — _answer_key.done=true, syntax_stage=reviewed 필수

ERR가 0이어야 산출 가능. WARN은 사람 확인용.
정본: SKILL.md (필드 계약) · references/final_format_1102.md (형식)
"""
import glob
import json
import os
import re
import sys

ORD = "①②③④⑤"
KEEP_UNDERSCORE = {"_answer_key", "_trace", "_report"}
OLD_KEYS = {"wrong_choices", "correct_explanation", "answer_explanation", "distractor_explanation",
            "distractor_style", "format_version", "points",
            "keyword_strategy", "order_steps"}   # 파이널 포맷(1102)에서 빠진 블록
CARRY = ("genre", "band", "topic_phrase", "engine_type")
STAGES = ("candidates", "selected", "written", "reviewed")

MARK_TYPES = {"purpose", "mood_change", "claim", "implied_meaning", "gist", "topic", "title",
              "bio_match", "notice_mismatch", "grammar", "blank_word", "blank_phrase"}   # 해석 핵심 하이라이트 대상
RATIONALE_ALWAYS = {"implied_meaning", "notice_match", "grammar"}
RATIONALE_IF_3PT = {"blank_word", "blank_phrase"}
SHOWN_TYPES = {"mood_change", "topic", "title", "blank_word", "blank_phrase", "summary", "long_set_title"}
LETTER_ANSWER = {"long_set_vocab", "narrative_reference"}   # 정답을 (a)~(e)로 말하는 유형


class Report:
    def __init__(self):
        self.errs, self.warns = [], []

    def err(self, where, msg):
        self.errs.append(f"ERR  {where}: {msg}")

    def warn(self, where, msg):
        self.warns.append(f"WARN {where}: {msg}")


def flat(s):
    return re.sub(r"\s+", " ", s or "").strip()


def strip_tags(s):
    return re.sub(r"</?(?:b|i|u|mark|span[^>]*)>", "", s or "")


def passage_text(env):
    if env.get("passage"):
        return env["passage"]
    return " ".join(b.get("passage", "") for b in env.get("passage_blocks") or [])


def norm_src(s):
    s = strip_tags(s)
    s = re.sub(r"\(\s*[①-⑤]\s*\)", "", s)
    s = re.sub(r"[①-⑤]", "", s)
    s = re.sub(r"\([a-e]\)", "", s)
    s = s.replace("’", "'").replace("‘", "'")
    return flat(s)


# ---------------- 구문해설 ----------------

def check_syntax_note(rep, where, n, src, fill, modified_ok=True):
    sent, note = n.get("sentence", ""), n.get("note", "")
    if n.get("line") != "0행":
        rep.err(where, "line이 '0행'이 아님")
    for t in ("b", "i"):
        if sent.count(f"<{t}>") != sent.count(f"</{t}>"):
            rep.err(where, f"<{t}> 태그 짝 불일치")
    depth = sq_top = curly = 0
    for ch in sent:
        if ch == "[":
            sq_top += depth == 0
            depth += 1
            if depth > 1:
                rep.err(where, "[ ] 안에 [ ] 중첩 — 안쪽은 { }")
        elif ch == "]":
            depth -= 1
            if depth < 0:
                rep.err(where, "[ ] 짝 불일치")
                break
        elif ch == "{":
            curly += 1
            if depth < 1:
                rep.err(where, "{ }가 [ ] 밖에 있음")
    if depth > 0 or sent.count("{") != sent.count("}"):
        rep.err(where, "괄호 짝 불일치")
    for mark, cnt in (("[ ]", sq_top), ("{ }", curly)):
        ordinal = any(k in note for k in (f"첫 번째 {mark}", f"두 개의 {mark}", f"세 개의 {mark}",
                                          f"두 번째와 세 번째 {mark}"))
        if cnt >= 2 and not ordinal:
            rep.err(where, f"{mark} {cnt}개인데 '첫 번째/두 개의' 구분 없음")
        if cnt == 1 and f"첫 번째 {mark}" in note:
            rep.err(where, f"{mark} 1개인데 '첫 번째' 사용")
        if cnt >= 1 and mark not in note:
            rep.err(where, f"{mark}가 문장에 있는데 설명에 없음")
    if not note.strip():
        rep.err(where, "note 비어 있음")
    # 본문 대조: 복원 괄호 () 제거, 정답 반영(modified·빈칸) 되돌림
    plain = strip_tags(sent)
    # 복원한 생략어 괄호만 지운다 — (who(m)/that) 같은 중첩은 안쪽부터, 원문에 그대로 있는 괄호(예: (1762))는 남긴다
    src_flat = norm_src(src)
    kept = []
    def _drop(m):
        inner = m.group(0).strip()
        if norm_src(inner) in src_flat:
            kept.append(m.group(0))
            return f"\x00{len(kept) - 1}\x00"
        return ""
    while re.search(r"\([^()]*\)", plain):
        plain = re.sub(r"\([^()]*\)\s*", _drop, plain)
    plain = re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], plain)
    plain = norm_src(plain.replace("[", "").replace("]", "").replace("{", "").replace("}", ""))
    mod = n.get("modified")
    if mod:
        if not modified_ok:
            rep.warn(where, "modified가 있는데 정답 반영 유형이 아님")
        plain = plain.replace(mod.get("changed", ""), mod.get("original", ""), 1)
    if fill:
        plain = plain.replace(norm_src(fill), "______")
    # 빈칸 밑줄 길이(6자·18자 등)는 같은 것으로, 문장 끝 복원 "had (changed)." → "had ." 의 공백은 지운다
    tidy = lambda s: re.sub(r"\s+([.,;:?!])", r"\1", re.sub(r"_{3,}", "______", s))
    plain = tidy(plain)
    src_n = tidy(norm_src(src))
    if plain not in src_n:
        rep.err(where, f"본문과 불일치(고친 곳은 modified 필요): {plain[:70]}…")


def check_syntax_block(rep, where, holder, src, fill, stage, report):
    notes = holder.get("syntax_notes")
    if stage in ("written", "final"):
        if not notes:
            rep.err(where, "syntax_notes 비어 있음")
            return
        if len(notes) > 3:
            rep.warn(where, f"구문해설 {len(notes)}문장 — 사람 선택은 지문당 2~3개")
        idxs = [n.get("sent_idx") for n in notes]
        if all(isinstance(i, int) for i in idxs) and idxs != sorted(idxs):
            rep.err(where, f"syntax_notes 순서 {idxs} — 지문 순서(오름차순)로")
        for n in notes:
            check_syntax_note(rep, f"{where} 구문 S{n.get('sent_idx')}", n, src, fill)
    cands = (report or {}).get("syntax_candidates")
    if stage == "candidates" and not cands:
        rep.err(where, "_report.syntax_candidates 없음(① 후보 단계)")
    for c in cands or []:
        if not c.get("reason") or not c.get("tags"):
            rep.err(f"{where} 후보 S{c.get('sent_idx')}", "reason/tags 비어 있음")


# ---------------- 해설 블록 ----------------

def answer_mark(leaf):
    idx = leaf.get("answer_index")
    return ORD[idx - 1] if isinstance(idx, int) and 1 <= idx <= 5 else None


def check_marks(rep, where, text, want):
    """해석 핵심 하이라이트 <mark>: 대상 유형 1~2곳, 비대상 0, 짝 맞음, <u>와 겹치지 않음."""
    text = text or ""
    n_open, n_close = text.count("<mark>"), text.count("</mark>")
    if n_open != n_close:
        rep.err(where, "<mark> 태그 짝 불일치")
    if want and not 1 <= n_open <= 2:
        rep.err(where, f"해석 핵심 하이라이트 {n_open}곳(1~2곳)")
    if not want and n_open:
        rep.err(where, "이 유형은 해석 하이라이트 없음")
    for seg in re.findall(r"<mark>(.*?)</mark>", text, re.S):
        if "<u>" in seg or "</u>" in seg:
            rep.err(where, "하이라이트 안에 정답 밑줄 <u>가 겹침")


def check_background(rep, where, bg, report):
    if bg is None:
        return
    if not isinstance(bg, dict) or not (bg.get("title") or "").strip() or not (bg.get("text") or "").strip():
        rep.err(where, "background는 {title, text, sources, checked}")
        return
    checked = bg.get("checked")
    if checked == "web":
        srcs = bg.get("sources") or []
        if not srcs or not all((s.get("url") or "").startswith("http") for s in srcs):
            rep.err(where, "배경지식 checked=web인데 출처 URL 없음")
    elif checked == "unverified":
        if not any(i.get("kind") == "fact_check" for i in (report.get("issues") or [])):
            rep.err(where, "배경지식 unverified인데 _report.issues에 fact_check 없음")
    else:
        rep.err(where, "배경지식 checked는 web|unverified")


def check_flow(rep, where, ft, leaf):
    if not isinstance(ft, list) or not ft:
        rep.err(where, "flow_table 없음")
        return
    aw = [r for r in ft if r.get("awkward")]
    if len(aw) != 1:
        rep.err(where, f"awkward 칸이 {len(aw)}개(1개여야 함)")
    for r in ft:
        if not r.get("label") or not r.get("cell"):
            rep.err(where, "label/cell 비어 있음")
        if "문맥상 어색" in (r.get("cell") or ""):
            rep.err(where, "칸 문자열에 '(→ 문맥상 어색)' — 렌더러가 칸 끝에 붙임")
        if re.search(r"[①-⑤]|\([a-e]\)", r.get("cell") or "") and "<u>" not in (r.get("cell") or ""):
            rep.warn(where, f"'{r.get('label')}' 칸 한글 낱말에 밑줄 <u> 없음(파이널 포맷)")
    if aw and leaf.get("q_type_code") == "vocabulary":
        mark = answer_mark(leaf)
        if mark and mark not in aw[0]["cell"]:
            rep.err(where, f"awkward 칸에 정답 {mark}가 없음")


def check_rationale(rep, where, dr, leaf, need):
    idx = leaf.get("answer_index")
    if not isinstance(dr, list) or len(dr) != 5:
        rep.err(where, "distractor_rationale는 5칸")
        return
    if isinstance(idx, int) and 1 <= idx <= 5 and dr[idx - 1] is not None:
        rep.err(where, "정답 칸이 null이 아님")
    filled = [c for c in dr if c is not None]
    if not need and filled:
        rep.err(where, "이 유형은 오답 분석 없음 — 5칸 전부 null")
    if need and not filled:
        rep.err(where, "오답 분석이 필요한 유형인데 전부 null")
    for i, c in enumerate(dr):
        if c is None:
            continue
        # 파이널 포맷: 칸마다 한 문단 문자열(함정+근거를 합침). 번호·선지·→는 렌더러가 붙인다
        if not isinstance(c, str):
            rep.err(where, f"{ORD[i]} 칸은 문자열 한 문단(파이널 포맷 — reason/trap 객체 아님)")
            continue
        if not c.strip() or c.strip()[0] in ORD or c.strip().startswith("→") or re.match(r"^\(?\d[.)]", c.strip()):
            rep.err(where, f"{ORD[i]} 칸이 비어 있거나 번호·→로 시작")


def check_leaf(rep, where, leaf, src, three_pt, set_ks=None):
    code = leaf.get("q_type_code")
    q = leaf.get("q_number")
    mark = answer_mark(leaf)
    choices = leaf.get("choices") or []
    idx = leaf.get("answer_index")
    if not isinstance(idx, int):
        rep.err(where, "answer_index 정수 아님")
    elif choices and leaf.get("answer") != choices[idx - 1]:
        rep.err(where, "answer ≠ choices[answer_index-1]")
    ct = leaf.get("choice_translations")
    if choices and ct is not None and len(ct) != 5:
        rep.err(where, "choice_translations는 5개")

    # 필수 블록
    for k in ("keyword_strategy", "order_steps"):
        if k in leaf:
            rep.err(where, f"{k} — 파이널 포맷에서 빠진 블록")
    if code in ("vocabulary", "long_set_vocab"):
        check_flow(rep, where + " flow", leaf.get("flow_table"), leaf)
    elif leaf.get("flow_table"):
        rep.err(where, "흐름표는 30·42에서만 씀(파이널 포맷)")
    need_r = code in RATIONALE_ALWAYS or (code in RATIONALE_IF_3PT and three_pt)
    check_rationale(rep, where + " 오답", leaf.get("distractor_rationale"), leaf, need_r)

    # explanation
    exp = leaf.get("explanation")
    if code == "order":
        rows = leaf.get("order_table") or []
        if [r.get("label") for r in rows] != ["(A)", "(B)", "(C)"]:
            rep.err(where, f"order_table 행은 (A)(B)(C) 순서 — 지금 {[r.get('label') for r in rows]}")
        low = norm_src(src).lower()
        for r in rows:
            if not (r.get("content") or "").strip() or not (r.get("clues") or "").strip():
                rep.err(where, f"order_table {r.get('label')} content/clues 비어 있음")
                continue
            for clue in [c.strip() for c in re.split(r",\s*", r["clues"]) if c.strip()]:
                if norm_src(clue).lower() not in low:
                    rep.err(where, f"order_table {r.get('label')} 단서 '{clue}'가 지문에 없음")
        exp_all = flat(exp) if isinstance(exp, str) else ""
        if not exp_all:
            rep.err(where, "순서 유형 explanation(단서 문단) 비어 있음")
        if not re.search(r"[①-⑤] \([ABC]\)－\([ABC]\)－\([ABC]\)이다\.?$", exp_all):
            rep.err(where, "순서 결론이 '따라서 글의 순서로 가장 적절한 것은 ⑤ (C)－(B)－(A)이다.'(전각 하이픈) 형식 아님")
        if mark and exp_all.count(mark) != 1:
            rep.err(where, f"explanation 정답 {mark} {exp_all.count(mark)}회(1회)")
    else:
        if not isinstance(exp, str) or not exp.strip():
            rep.err(where, "explanation 비어 있음")
            exp = ""
        exp_all = flat(exp)
        if code == "insertion":
            g = leaf.get("insertion_guide") or {}
            if set(g) != {"given_sentence", "before", "after"}:
                rep.err(where, f"insertion_guide 키 {sorted(g)} — given_sentence·before·after만")
            n = exp_all.count(mark) if mark else 0
            if not 1 <= n <= 2:
                rep.err(where, f"삽입 explanation 정답 {mark} {n}회(1~2회)")
            if "가장 적절하다" not in exp_all:
                rep.warn(where, "삽입 결론 '…이 가장 적절하다' 아님")
        elif code not in LETTER_ANSWER and mark and exp_all.count(mark) != 1:
            rep.err(where, f"explanation 정답 {mark} {exp_all.count(mark)}회(1회)")
    if "따라서," in exp_all:
        rep.err(where, "'따라서,' — 교재는 쉼표 없음")
    if code == "grammar" and "[" in exp_all:
        rep.err(where, "29번 explanation에 [ ] 금지")
    if code == "narrative_order" and "→" in exp_all:
        rep.err(where, "43번 explanation에 화살표 금지")
    for f in ("explanation", "interpretation", "summary_interpretation"):
        if "<i>" in (leaf.get(f) or ""):
            rep.err(where, f"{f}에 <i> — 한국어 필드 작품명은 「 」")
    for i, s in enumerate(ct or []):
        if s and "<i>" in s:
            rep.err(where, f"choice_translations[{i}]에 <i> — 「 」로")

    # 선지 해석 노출
    sh = leaf.get("choice_translations_shown")
    if choices and ct is None:
        if sh is not None and any(sh):
            rep.err(where, "선지 해석이 없는데 노출 표시")
    elif choices:
        if not isinstance(sh, list) or len(sh) != 5:
            rep.err(where, "choice_translations_shown은 5칸 bool")
        else:
            if isinstance(idx, int) and sh[idx - 1]:
                rep.err(where, "정답 자리 선지 해석 노출")
            want = code in SHOWN_TYPES and not (three_pt and code in ("blank_word", "blank_phrase"))
            if not want and any(sh):
                rep.err(where, "이 유형·배점은 선지 해석 비노출")
            if want and not any(sh):
                rep.err(where, "오답 선지 해석 노출이 필요한 유형")


def check_envelope(rep, env, stage, three_pts):
    is_set = env.get("type") == "set"
    q = env.get("q_number") or "-".join(map(str, env.get("group_range") or []))
    where = f"Q{q}"
    for k in env:
        if k.startswith("_") and k not in KEEP_UNDERSCORE:
            rep.err(where, f"내부 필드 {k} 잔존")
        if k in OLD_KEYS:
            rep.err(where, f"옛 키/금지 키 {k}")
    for k in CARRY:
        if k not in env:
            rep.warn(where, f"carry-through {k} 없음")
    ak = env.get("_answer_key") or {}
    if not ak:
        rep.err(where, "_answer_key 도장 없음")
    else:
        st = ak.get("syntax_stage")
        if st not in STAGES:
            rep.err(where, f"syntax_stage {st!r}")
        if stage == "final" and (ak.get("done") is not True or st != "reviewed"):
            rep.err(where, "final인데 done=true·syntax_stage=reviewed 아님")
        if ak.get("done") is True and st != "reviewed":
            rep.err(where, "done=true는 reviewed 이후만")
    if is_set:
        # 다운스트림 게이트(to_service_fields 등)는 leaf 문항마다 도장을 확인한다
        for p in env.get("problems") or []:
            pak = p.get("_answer_key") or {}
            if not pak:
                rep.err(f"{where}/Q{p.get('q_number')}", "하위 문항 _answer_key 도장 없음")
            elif pak.get("done") != ak.get("done"):
                rep.err(f"{where}/Q{p.get('q_number')}", "하위 문항 도장 done이 세트 최상위와 다름")
    report = env.get("_report") or {}
    tp = report.get("three_point")
    if not tp or tp.get("source") not in ("input", "points", "default"):
        rep.err(where, "_report.three_point {value, source: input|points|default} 없음")
    if not (env.get("interpretation") or "").strip():
        rep.err(where, "interpretation 비어 있음")

    src = passage_text(env)
    leaves = env.get("problems") if is_set else [env]
    fill = None
    if not is_set and env.get("q_type_code") in ("blank_word", "blank_phrase"):
        fill = env.get("answer")
    lead_code = (leaves or [{}])[0].get("q_type_code")
    check_marks(rep, where + " 해석", env.get("interpretation"), (not is_set) and lead_code in MARK_TYPES)
    if "<mark>" in (env.get("summary_interpretation") or ""):
        rep.err(where, "요약문 해석에는 하이라이트 없음")
    check_background(rep, where + " 배경지식", env.get("background"), report)
    if lead_code == "graph":   # 도표는 PNG(chart_image — 문항 생성 스킬이 냄, data/assets/). SVG(graph_image)는 선택 — 있으면 규칙만 본다
        if not env.get("chart_image"):
            rep.warn(where, "chart_image(도표 PNG 파일 이름) 없음 — 문항 생성 스킬의 PNG를 data/assets/에 두고 이름을 채움")
        gi = env.get("graph_image")
        if gi:
            try:
                from graph_svg import validate as _svg_validate
            except ImportError:
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                from graph_svg import validate as _svg_validate
            for msg in _svg_validate(gi):
                rep.err(where, "graph_image: " + msg)
    for leaf in leaves or []:
        lq = leaf.get("q_number")
        check_leaf(rep, f"Q{lq}", leaf, src, lq in three_pts)
    check_syntax_block(rep, where, env, src, fill, stage, report)


def load(path):
    """봉투 목록과 회차 확정 3점 목록(points3, 없으면 None)을 돌려준다. 폴더면 안의 *.json 봉투를 모두 읽는다."""
    if os.path.isdir(path):
        envs = []
        for f in sorted(glob.glob(os.path.join(path, "*.json"))):
            envs += load(f)[0]
        return envs, None
    d = json.load(open(path, encoding="utf-8"))
    if isinstance(d, dict) and "items" in d:
        return d["items"], d.get("points3")
    if isinstance(d, dict) and ("q_number" in d or "group_range" in d):
        return [d], None
    if isinstance(d, dict):
        return list(d.values()), None
    return d, None


def leaf_numbers(e):
    return [e.get("q_number")] if e.get("type") != "set" else [p.get("q_number") for p in e.get("problems", [])]


def check_points3(rep, envs, points3):
    """회차 확정 3점 목록과 각 봉투 _report.three_point 대조(batch-review Stage 6 이후)."""
    want = set(points3)
    for e in envs:
        qs = leaf_numbers(e)
        where = "Q" + "-".join(str(q) for q in (qs if len(qs) == 1 else [qs[0], qs[-1]]))
        tp = (e.get("_report") or {}).get("three_point") or {}
        v = tp.get("value")
        cur = set(qs) if v is True else set(v) if isinstance(v, list) else set()
        if cur != set(qs) & want:
            rep.err(where, f"3점 {sorted(cur)} ≠ 확정 목록 {sorted(set(qs) & want)}")
        if tp.get("source") != "input":
            rep.err(where, f"확정 뒤인데 three_point.source={tp.get('source')!r} (input이어야 함)")


def main(argv):
    path = argv[1]
    stage = "final"
    if "--stage" in argv:
        stage = argv[argv.index("--stage") + 1]
    envs, points3 = load(path)
    if "--points3" in argv:
        points3 = [int(x) for x in argv[argv.index("--points3") + 1].split(",") if x]
    three = set()
    for e in envs:
        tp = (e.get("_report") or {}).get("three_point") or {}
        qs = leaf_numbers(e)
        if tp.get("value") is True:
            three.update(qs)
        elif isinstance(tp.get("value"), list):
            three.update(tp["value"])
    rep = Report()
    for e in envs:
        check_envelope(rep, e, stage, three)
    if points3 is not None:
        check_points3(rep, envs, points3)
    for line in rep.errs + rep.warns:
        print(line)
    print(f"--- 봉투 {len(envs)}개 · ERR {len(rep.errs)} · WARN {len(rep.warns)} (stage={stage})")
    return 1 if rep.errs else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
