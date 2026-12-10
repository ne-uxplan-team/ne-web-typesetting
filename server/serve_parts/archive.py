"""serve.py 조각 — 보관 기록 보기 (12/10, dev-hr). 화면 = app/pages/archive.html (/archive). 보기만 — 되살리기는 없음.

보관 자리 두 곳 (그 회 = 권 설정 › 회 › BB_DB 의 회차)
- 원고 다시 넣기 · 기록 비우기: _work/BB_DB/<회차>/_옛/<MMDD_HHMMSS>[_덧말]/ (pipeline/bbdb.py 넣기 · 기록비우기)
  · 이력.jsonl = 원고 수정 이력 · 기록/ = [교정 기록 비우기] 를 했을 때만 — 협업_<권>_<회>.json · 교정툴_<회차>.json · 교정툴_코멘트_<회차>.json
- 교 확정: _work/교정툴/교/<회차>_<n>교.json (교정툴 메모 = _report.edits) + 교/comments/<회차>_<n>교.json (pipeline/proofing_link.py 교보관)
경로 조작 막기: 회차는 권 설정에서 찾음 (화면 값 안 믿음) · 보관 이름은 그 폴더 목록 안에 있을 때만 · realpath 로 한 번 더 · 읽는 파일은 정해진 이름만.
긴 글은 바뀐 곳만 잘라 보냄 (bbdb._다른곳 · text_check.plain) — 칸 전체 글은 '전체' 칸에 따로 (화면 [펼치기]). 경로는 옛 원고 자리라 지금 원고와 잇지 않음
"""
import os, re, json, datetime
import ne_paths

_옛이름 = re.compile(r"(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})(?:_(.+))?")
_교 = {1: "1교", 2: "2교", 3: "3교", 4: "최종"}
_도구 = {"viewer-body": "교정툴", "viewer-answer": "교정툴 (정답)", "viewer-vocab": "교정툴 (어휘)", "viewer": "교정툴"}
조각길이, 전체길이 = 300, 6000


def _회(q):
    """{권, 회} → (권, 회 번호, 회차). 권 · 회차는 권 설정 파일에서만"""
    권 = str(q.get("권") or "파이널")
    있는 = {p.stem[2:]: p for p in ne_paths.P("원고").glob("권_*.json")}
    if 권 not in 있는:
        raise ValueError("없는 교재예요")
    try:
        회 = int(str(q.get("회") or "1"))
    except ValueError:
        raise ValueError("회 번호가 맞지 않아요")
    K = json.loads(있는[권].read_text(encoding="utf-8"))
    r = next((x for x in K.get("회") or [] if x.get("회") == 회), None)
    회차 = (r or {}).get("BB_DB")
    if not 회차 or not re.fullmatch(r"[\w\-]+", 회차):
        raise ValueError(f"{회}회는 원고가 없어요 — 보관 기록도 없어요")
    return 권, 회, 회차


def _옛(회차):
    import bbdb
    return os.path.join(bbdb.폴더(회차), "_옛")


def _교폴더():
    return ne_paths.at("_work", "교정툴", "교")


def _안(root, 이름):
    """root 바로 아래 이름 — 목록에 있는지는 부르는 쪽이, 여기서는 realpath 로 밖으로 나가지 않는지 한 번 더"""
    r = os.path.realpath(root); p = os.path.realpath(os.path.join(root, 이름))
    if p == r or os.path.commonpath([p, r]) != r or os.path.dirname(p) != r:
        raise ValueError("없는 보관이에요")
    return p


def _json(p):
    try:
        return json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else None
    except Exception:
        return None


def _보관들(권, 회, 회차):
    """그 회 보관 목록 (최근 것 먼저) — [{이름, 종류, 손이름, 시각, _열쇠, _자리}]"""
    out = []
    d = _옛(회차)
    for x in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not os.path.isdir(os.path.join(d, x)):
            continue
        m = _옛이름.fullmatch(x); 덧 = (m.group(6) if m else x) or ""
        손 = "" if 덧 == "기록비움" or re.fullmatch(r"\d+", 덧) else 덧          # 뒤 _2 · _3 = 같은 초 · 그 밖 = 손으로 붙인 이름 (예: 16시18분원고)
        기록 = os.path.isdir(os.path.join(d, x, "기록"))
        종류 = "기록 비움" if 덧 == "기록비움" else "다시 넣기 · 교정 기록 비움" if 기록 else "다시 넣기"
        out.append({"이름": x, "종류": 종류, "손이름": 손, "시각": f"{m.group(1)}/{m.group(2)} {m.group(3)}:{m.group(4)}" if m else "",
                    "_열쇠": "".join(m.groups()[:5]) if m else "", "_자리": "옛"})
    gd = _교폴더()
    for f in sorted(os.listdir(gd)) if os.path.isdir(gd) else []:
        m = re.fullmatch(re.escape(회차) + r"_([1-4])교\.json", f)
        if not m:
            continue
        n = int(m.group(1)); g = (_json(os.path.join(gd, f)) or {}).get("_gyo") or {}
        t = re.match(r"\d{4}-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})", str(g.get("closed_at") or ""))
        out.append({"이름": f"{n}교", "종류": "교 확정", "손이름": "", "교": g.get("이름") or _교[n], "누가": g.get("by") or "",
                    "시각": f"{t.group(1)}/{t.group(2)} {t.group(3)}:{t.group(4)}" if t else "", "_열쇠": "".join(t.groups()) if t else "", "_자리": "교"})
    return sorted(out, key=lambda b: b["_열쇠"], reverse=True)


def _찾기(권, 회, 회차, 이름):
    """보관 이름 → 목록 안 한 줄 (없으면 거절)"""
    b = next((b for b in _보관들(권, 회, 회차) if b["이름"] == str(이름 or "")), None)
    if not b:
        raise ValueError("없는 보관이에요")
    return b


def _파일들(권, 회, 회차, b):
    """보관 하나 → (협업, 교정툴 옆 파일, 교 문서, 코멘트 목록, 이력 줄들). 정해진 이름만 읽음"""
    if b["_자리"] == "교":
        gd = _교폴더(); n = b["이름"][0]
        doc = _json(_안(gd, f"{회차}_{n}교.json"))
        cm = _json(os.path.join(_안(gd, "comments"), f"{회차}_{n}교.json")) if os.path.isdir(os.path.join(gd, "comments")) else None
        return None, None, doc, (cm or {}).get("comments") or [], []
    p = _안(_옛(회차), b["이름"]); k = os.path.join(p, "기록")
    협업 = _json(os.path.join(k, f"협업_{권}_{회:02d}.json"))
    옆 = _json(os.path.join(k, f"교정툴_{회차}.json"))
    cm = _json(os.path.join(k, f"교정툴_코멘트_{회차}.json"))
    이력 = []
    if os.path.isfile(os.path.join(p, "이력.jsonl")):
        for l in open(os.path.join(p, "이력.jsonl"), encoding="utf-8"):
            try:
                if l.strip(): 이력.append(json.loads(l))
            except Exception:
                pass
    return 협업, 옆, None, (cm or {}).get("comments") or [], 이력


def _글(v):
    return v if isinstance(v, str) else "" if v is None else json.dumps(v, ensure_ascii=False)


def _자름(s, n=조각길이):
    s = _글(s)
    return s if len(s) <= n else s[:n] + f"… (+{len(s) - n}자)"


def _조각(a, b):
    """칸 전체 글 둘 → (전 조각, 후 조각, 앞 글, 서식만)"""
    import bbdb, text_check as TC
    a, b = _글(a), _글(b)
    pa, pb = TC.plain(a), TC.plain(b)
    if pa == pb and a != b:
        return "(서식)", "(서식 바뀜)", "", True
    x, y, 앞 = bbdb._다른곳(pa, pb)
    return _자름(x) or "(없음)", _자름(y) or "(지움)", 앞[-20:], False


def _시각(at):
    """교정툴 UTC ISO → 이 PC 한국 시각 'YYYY-MM-DD HH:MM'"""
    try:
        t = datetime.datetime.strptime(str(at)[:19], "%Y-%m-%dT%H:%M:%S") + datetime.timedelta(hours=9)
        return t.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(at or "")[:16]


def _교이름(g):
    try:
        return _교.get(int(g), "")
    except (TypeError, ValueError):
        return str(g or "")


def _문항(k):
    return str(k).replace("-", "~") if k not in (None, "") else "머리"


def _메모(ex, 문항, out):
    """교정툴 지난 교정 메모 (_report.edits) → 줄. 세트 하위 문항 (problems) 도"""
    import text_check as TC
    if not isinstance(ex, dict):
        return
    for e in ((ex.get("_report") or {}).get("edits") or []) if isinstance(ex.get("_report"), dict) else []:
        path = [int(x) if x.isdigit() else x for x in str(e.get("path") or "").split(".") if x]
        전, 후, 앞, 서식 = _조각(e.get("before"), e.get("after"))
        out.append({"문항": _문항(문항), "갈래": "수정", "칸": TC.field_name({}, path) if path else "문항", "전": 전, "후": 후, "앞": 앞, "서식": 서식,
                    "누가": e.get("who") or "", "시각": _시각(e.get("at")), "교": _교이름(e.get("gyo")), "도구": _도구.get(e.get("by"), e.get("by") or ""),
                    "전체": {"전": _자름(e.get("before"), 전체길이), "후": _자름(e.get("after"), 전체길이)},
                    "_경로": path, "_후": TC.plain(_글(e.get("after")))})   # _ 칸 = 교정 줄과 겹치는지 볼 때만 (화면엔 안 보냄)
    pr = ex.get("problems")                                               # 옆 파일 = {번호: 덩어리} · 교 문서 = [하위 문항]
    if isinstance(pr, dict):
        for k, v in pr.items(): _메모(v, k, out)
    elif isinstance(pr, list):
        for p in pr:
            if isinstance(p, dict): _메모(p, p.get("q_number"), out)


def _교정(c):
    """협업 교정 한 줄 → 화면 줄 (전 · 후 는 이미 바뀐 곳 조각 — 칸 전체는 '전체' · 문항 통째 고침은 '칸들')"""
    import text_check as TC
    a, b = c.get("전체전"), c.get("전체후")
    줄 = {"문항": _문항(c.get("문항")), "갈래": "수정", "칸": c.get("칸이름") or "", "전": _자름(c.get("전")), "후": _자름(c.get("후")), "앞": "", "서식": False,
          "누가": c.get("누가") or "", "시각": str(c.get("시각") or "")[:16], "교": c.get("교") or "", "상태": c.get("상태") or "", "사유": c.get("사유") or "",
          "처리": c.get("처리") or "", "처리시각": str(c.get("처리시각") or "")[:16], "도구": "Claude" if c.get("도구") == "Claude" else "", "종류": c.get("종류") or ""}
    if isinstance(a, dict) or isinstance(b, dict):
        줄["칸들"] = [{"칸": x["칸"], **dict(zip(("전", "후", "앞", "서식"), _조각(x["전"], x["후"])))} for x in TC.changes(a or {}, b or {})[:30]]
    elif isinstance(a, str) or isinstance(b, str):
        줄["전체"] = {"전": _자름(a, 전체길이), "후": _자름(b, 전체길이)}
    return 줄


def _겹침(m, 교정들):
    """12/10 메모 줄 m (교정툴 지난 교정 메모) 이 협업 교정 (원본) 과 같은 고침인지 — 같은 문항 + 고친 뒤 칸 글이 같음.
    문항 JSON 통째 고침 (전체후 = 문항 덩어리) 이면 그 칸 값으로 비교. 교정툴 저장 한 번이 메모 · 교정 목록 · 이력에 다 남아 같은 것을 두세 번 보여 줬음"""
    import text_check as TC
    q = m["문항"].split("~")[0]
    for c in 교정들:
        if str(c.get("문항")) != q:
            continue
        v = c.get("전체후")
        if isinstance(v, (dict, list)):
            try:
                for k in m["_경로"]:
                    v = v[k]
            except (KeyError, IndexError, TypeError):
                continue
        if TC.plain(_글(v)) == m["_후"]:
            return True
    return False


def _수정들(협업, 메모):
    """교정 목록 줄 + 교정 목록에 없는 메모 줄 (한 고침 = 한 줄)"""
    교정들 = (협업 or {}).get("교정") or []
    return [_교정(c) for c in 교정들] + [m for m in 메모 if not _겹침(m, 교정들)]


def _요약(b, 협업, 옆, doc, 코멘트, 이력):
    메모 = []
    if 옆:
        _메모(옆.get("top"), None, 메모)
        for k, v in (옆.get("items") or {}).items(): _메모(v, k, 메모)
    if doc:
        for env in doc.get("items") or []:
            _메모(env, env.get("q_number") if env.get("q_number") is not None else "-".join(map(str, env.get("group_range") or [])), 메모)
    단계 = b.get("교") or next((s["이름"] for s in (협업 or {}).get("단계") or [] if s.get("상태") == "진행 중"), "")
    교정있음 = bool((협업 or {}).get("교정"))
    건수 = {"수정": len(_수정들(협업, 메모)), "코멘트": len(코멘트), "팀원": len((협업 or {}).get("팀원") or {}),
            "이력": 0 if 교정있음 else len(이력),                                   # 교정 목록이 있으면 이력은 같은 고침이라 따로 안 셈 (이력만 남은 보관은 셈)
            "교정": len((협업 or {}).get("교정") or []), "메모": len(메모)}            # 원본 건수 (검사 · 참고 — 화면은 수정 · 코멘트 · 팀원 · 이력)
    return {**{k: v for k, v in b.items() if not k.startswith("_")}, "단계": 단계, "건수": 건수, "기록": bool(협업 or 옆 or doc or 코멘트), "이력있음": bool(이력)}, 메모


def 회들():
    """관리 › 보관 기록 첫 화면 — 원고 (BB_DB) 가 있는 책 · 회마다 보관 수 [{권, 교재명, 회, 회차, 보관수}]. 권 설정 파일에서만"""
    out = []
    for p in sorted(ne_paths.P("원고").glob("권_*.json")):
        try:
            K = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for r in K.get("회") or []:
            회차 = r.get("BB_DB")
            if not 회차 or not re.fullmatch(r"[\w\-]+", 회차) or not isinstance(r.get("회"), int):
                continue
            out.append({"권": p.stem[2:], "교재명": K.get("교재명") or p.stem[2:], "회": f"{r['회']:02d}", "회차": 회차, "보관수": len(_보관들(p.stem[2:], r["회"], 회차))})
    return out


def 목록(q):
    """/api/archive-list {권, 회} → 그 회 보관 목록 (최근 것 먼저) + 건수 · {전체: true} → 책 · 회마다 보관 수 (첫 화면)"""
    if q.get("전체"):
        return {"회들": 회들()}
    권, 회, 회차 = _회(q)
    out = []
    for b in _보관들(권, 회, 회차):
        out.append(_요약(b, *_파일들(권, 회, 회차, b))[0])
    return {"권": 권, "회": f"{회:02d}", "회차": 회차, "보관": out}


def 읽기(q):
    """/api/archive-read {권, 회, 보관} → 요약 + 문항별 묶음 (수정 · 코멘트) + 팀원 + 이력 (교정 목록이 없는 보관만)"""
    import text_check as TC
    from serve_parts import activity
    권, 회, 회차 = _회(q)
    b = _찾기(권, 회, 회차, q.get("보관"))
    협업, 옆, doc, 코멘트, 이력 = _파일들(권, 회, 회차, b)
    요약, 메모 = _요약(b, 협업, 옆, doc, 코멘트, 이력)
    줄들 = [{k: v for k, v in x.items() if not k.startswith("_")} for x in _수정들(협업, 메모)]
    for c in 코멘트:
        path = c.get("path") if isinstance(c.get("path"), list) else []
        줄들.append({"문항": _문항(c.get("card")), "갈래": "코멘트", "칸": TC.field_name({}, path) if path else "", "인용": _자름(c.get("quote")), "글": _자름(c.get("text"), 2000),
                    "누가": c.get("author") or "", "시각": _시각(c.get("at")), "교": _교이름(c.get("gyo")), "상태": {"open": "열림", "resolved": "해결"}.get(c.get("status"), c.get("status") or ""),
                    "답글": [{"누가": r.get("author") or "", "글": _자름(r.get("text"), 2000), "시각": _시각(r.get("at"))} for r in c.get("replies") or [] if isinstance(r, dict)]})
    묶음 = {}
    for x in sorted(줄들, key=lambda x: x["시각"]):
        g = 묶음.setdefault(x["문항"], {"문항": x["문항"], "수정": [], "코멘트": []})
        g[x["갈래"]].append(x)
    번호 = lambda k: (int(re.match(r"\d+", k).group()) if re.match(r"\d+", k) else 999, k)
    팀원 = [{"이름": n, "상태": t.get("상태") or "", "본쪽": len(t.get("본쪽") or []), "제출": str(t.get("제출") or "")[:16], "마지막": str(t.get("마지막") or "")[:16]}
          for n, t in ((협업 or {}).get("팀원") or {}).items() if isinstance(t, dict)]
    고침 = []
    for x in ([] if (협업 or {}).get("교정") else 이력):                       # 12/10 교정 목록이 있으면 이력은 같은 고침 — 안 보냄 (이력만 남은 옛 보관만 이력으로)
        try:
            칸 = activity._칸바뀜(x) or []
        except Exception:
            칸 = []
        고침.append({"번호": x.get("번호"), "시각": str(x.get("시각") or "")[:16], "누가": x.get("누가") or "", "종류": x.get("종류") or ("되돌리기" if x.get("되돌린묶음") else "원고 수정"),
                   "이름": x.get("이름") or "", "칸": [{"칸": k, "전": _자름(a), "후": _자름(b2)} for k, a, b2 in 칸[:8]] or [{"칸": "", "전": _자름(x.get("전")), "후": _자름(x.get("후"))}]})
    return {"권": 권, "회": f"{회:02d}", "회차": 회차, "보관": 요약, "문항들": [묶음[k] for k in sorted(묶음, key=번호)], "팀원": 팀원, "이력": 고침[::-1]}
