"""serve.py 조각 — /api/… 길 나누기 (편집 · 원고 · 검수 · 교정). tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""
import serve_parts.common  # noqa — sys.path (만들기) 를 먼저
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
from serve_parts.common import EDIT, JOBS, ROOT
from serve_parts.book import _book_keys, _book_spares, _build, _edit, _kwon_hoe, _orig_bb, _교체반영, 버전이름, 시연원고, 확정상태, 확정하기
from serve_parts.jobs import run_job
from serve_parts.collab import 협업
from serve_parts import activity                                 # 활동 기록 (12/7) — 관리 › 활동 기록


_이름필요 = {"/api/오탈자고치기", "/api/문항저장", "/api/문제저장", "/api/원고되돌리기"}   # 12/7 — 원고를 고치는 창구 = 누가 가 있어야 (이력에 남음)


def edit_api(path, q):
    if (path in _이름필요 or (path == "/api/받은원고로" and not q.get("미리"))) and not q.get("누가"):
        raise ValueError("누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩")
    if path == "/api/확정" and not q.get("이름"):
        raise ValueError("누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩")
    고정 = os.environ.get("NE_USER", "").strip()                      # 12/7 PC 마다 이름 고정 (start.bat) — 그 이름이 아닌 쓰기는 거절
    if 고정 and q.get("누가") and q["누가"] != 고정 or 고정 and path == "/api/확정" and q.get("이름") != 고정:
        raise ValueError(f"이 PC 는 {고정} 님으로 켜져 있어요 — 다른 이름으로는 고칠 수 없어요")
    if path == "/api/협업":
        return 협업(q)
    if path == "/api/활동":                                              # 관리 › 활동 기록 (12/7) — PM (관리자) 만
        import hyeobeop as H
        if next((u for u in H.사용자들 if u["이름"] == activity.누구(q)), {}).get("역할") != "관리자":
            raise ValueError("활동 기록은 PM/팀장 (관리자) 만 볼 수 있어요")
        return {"기록": activity.읽기()}
    if path == "/api/원고넣기" and q.get("새형식"):                     # 원고팀 새 형식 (본문 · 해설) → 그 회 BB DB 새로 · 권 설정 이음 (2026-11-24)
        import bbdb, suneung_sae as SS
        N = q["새형식"]; A, H = N.get("본문"), N.get("해설")
        if not (SS.is_new(A) and SS.is_new(H)):
            raise ValueError("원고팀 새 형식 (set · items) 본문 · 해설 두 파일이 아니에요")
        if A.get("set") != H.get("set"):
            raise ValueError(f"본문 ({A.get('set')}) 과 해설 ({H.get('set')}) 회차가 달라요")
        K = json.loads((ne_paths.P("원고") / f"권_{q.get('권', '파이널')}.json").read_text(encoding="utf-8"))
        r = next((x for x in K["회"] if x.get("회차") == A.get("set")), None)
        if not r:
            raise ValueError(f"권 설정에 {A.get('set')} 회가 없어요")
        up = ne_paths.P("_work") / "원고" / "올림" / time.strftime("%m%d_%H%M%S"); up.mkdir(parents=True, exist_ok=True)
        ps = []
        for k, d in (("본문", A), ("해설", H)):
            p = up / f"{A['set']}_{k}.json"; p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"); ps.append(str(p))
        회차, 엔진입력 = bbdb.넣기(*ps)
        dbr = f"_work/BB_DB/{회차}"
        r.update({"원고": {"본문": f"{dbr}/옮김_본문.json", "해설": f"{dbr}/옮김_해설.json"}, "약속": None, "엔진입력": 엔진입력, "BB_DB": 회차,
                  "상태": f"원고팀 새 형식 · BB DB ({time.strftime('%Y-%m-%d')})", "버전": int(r.get("버전") or 0) + 1, "받은날": time.strftime("%Y-%m-%d")})
        (ne_paths.P("원고") / f"권_{q.get('권', '파이널')}.json").write_text(json.dumps(K, ensure_ascii=False, indent=1), encoding="utf-8")
        B = json.loads((ne_paths.P(엔진입력)).read_text(encoding="utf-8"))
        f = EDIT / f"{q.get('권', '파이널')}_{r['회']:02d}.json"           # 새 원고 = 교체 풀림 (교체는 옛 원고 기준)
        if f.exists():
            E = json.loads(f.read_text(encoding="utf-8")); E.update(원고=엔진입력, 바꿈={}); f.write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding="utf-8")
        activity.남기기("원고", activity.누구(q), f"원고 넣기 — {회차} v{r['버전']} (문항 {len(B['items'])})", q.get("권", "파이널"), r["회"])
        return {"원고": 엔진입력, "문항": len(B["items"]), "회차": 회차, "버전": r["버전"], "회들": K["회"], "경고": (B.get("BB_DB") or {}).get("경고", [])}
    if path == "/api/원고넣기":                                          # 원고 JSON (BB 꼴) — 검사 후 _work/원고/올림/
        B = q["내용"]
        if not isinstance(B, dict) or not isinstance(B.get("items"), list) or not B["items"]:
            raise ValueError("원고 JSON 꼴이 아닙니다 (items 가 없음)")
        name = pathlib.Path(q.get("이름") or "원고.json").name
        dst = ne_paths.P("_work") / "원고" / "올림" / f"{time.strftime('%m%d_%H%M%S')}_{name}"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
        activity.남기기("원고", activity.누구(q), f"원고 넣기 — {name} (문항 {len(B['items'])})", q.get("권", ""), q.get("회", ""))
        return {"원고": ne_paths.rel(dst), "문항": len(B["items"]), "회": B.get("set")}
    if path in ("/api/오탈자찾기", "/api/오탈자고치기", "/api/오탈자이력", "/api/문제칸", "/api/문제저장", "/api/원고되돌리기", "/api/받은원고로", "/api/맞춤법검사", "/api/맞춤법무시", "/api/문항원문", "/api/문항저장"):   # 문제 수정 · 지면 오탈자 → BB DB (시제품 2026-11-24, 만들기/bbdb.py) — 권 설정 › 회 › BB_DB 가 있는 회만
        import bbdb
        회차 = _kwon_hoe(q).get("BB_DB")
        if not 회차:
            raise ValueError("이 회는 BB DB 와 이어져 있지 않아요 (권 설정 › 회 › BB_DB)")
        if path == "/api/오탈자찾기":
            return {"후보": bbdb.찾기(회차, q.get("문항"), q.get("글", ""), q.get("앞", ""), q.get("뒤", ""))}
        if path == "/api/오탈자고치기":
            rec, 엔진입력 = bbdb.고치기(회차, q["경로"], int(q["자리"]), q["글"], q.get("바꿀", ""), q.get("누가", ""))
            return {"기록": rec, "원고": 엔진입력}
        if path == "/api/문항원문":                                      # 원고 수정 창 = 문항 JSON 원문 (본문 · 해설 덩어리) + 받은 원고 (11/25)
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
        if path == "/api/문항저장":
            recs, 엔진입력 = bbdb.문항저장(회차, q.get("바뀜") or [], q.get("누가", ""))
            if _edit(q).get("바꿈"): 엔진입력 = _교체반영(q)["원고"]
            import hyeobeop as HB                                        # PM 직접 수정도 교정 목록에 '반영됨' 으로 (한 목록 — 11/25 명진)
            HD = HB.읽기(q.get("권", "파이널"), q.get("회", "01")); HB.직접수정기록(HD, recs, q.get("누가", "")); HB.쓰기(HD, q.get("권", "파이널"), q.get("회", "01"))
            return {"기록": [{k: v for k, v in r.items() if k not in ("전체전", "전체후")} for r in recs], "원고": 엔진입력}
        if path == "/api/문제칸":
            return {"칸": bbdb.칸목록(회차, q.get("문항"))}
        if path == "/api/문제저장":
            recs, 엔진입력 = bbdb.칸저장(회차, q.get("바뀜") or [], q.get("누가", ""))
            if _edit(q).get("바꿈"): 엔진입력 = _교체반영(q)["원고"]          # 교체된 문항이 있으면 고친 원고로 다시 짬 (교정 협업 11/25)
            return {"기록": recs, "원고": 엔진입력}
        if path == "/api/받은원고로":                                    # 이 문항만 원고팀에게 받은 그대로 (한 번의 반영 — 되돌리기로 다시 살림)
            if q.get("미리"):
                return {"칸": bbdb.받은원고로(회차, q.get("문항"), 미리=True)}
            recs, 엔진입력 = bbdb.받은원고로(회차, q.get("문항"), q.get("누가", ""))
            if _edit(q).get("바꿈"): 엔진입력 = _교체반영(q)["원고"]
            return {"기록": recs, "원고": 엔진입력}
        if path == "/api/맞춤법검사":                                    # 오타 · 맞춤법 · 띄어쓰기 — 지금은 내부 규칙 (이 컴퓨터 안). 외부 엔진 · 회사 AI 는 개발 · 운영 검토 (문서/맞춤법_검사.md)
            import matchum_geomsa as MG
            return {"결과": MG.검사(회차, MG.무시목록(회차)), "검사기": "내부 규칙 (이 컴퓨터 안 — 원고를 밖으로 보내지 않음)", "검토": "한국어 맞춤법 · 띄어쓰기 · 문맥 검사 엔진 (사내 설치형 · 회사 승인 API) 연결은 개발 · 운영 검토 필요"}
        if path == "/api/맞춤법무시":
            import matchum_geomsa as MG
            return {"무시": MG.무시더하기(회차, q["열쇠"])}
        if path == "/api/원고되돌리기":                                  # 마지막 [반영하기] 되돌리기
            recs, 엔진입력 = bbdb.되돌리기(회차, q.get("누가", ""))
            import hyeobeop as HB
            HD = HB.읽기(q.get("권", "파이널"), q.get("회", "01")); HB.묶음되돌림(HD, {r.get("되돌린묶음") for r in recs}, q.get("누가", "")); HB.쓰기(HD, q.get("권", "파이널"), q.get("회", "01"))
            if _edit(q).get("바꿈"): 엔진입력 = _교체반영(q)["원고"]
            return {"기록": recs, "원고": 엔진입력, "더": bool(bbdb.되돌릴묶음(회차))}
        return {"BB_DB": 회차, "이력": [{k: v for k, v in r.items() if k not in ("전체전", "전체후")} for r in bbdb.이력(회차)[::-1]], "되돌릴": bool(bbdb.되돌릴묶음(회차))}
    if path == "/api/편집읽기":                                          # 편집 상태 — 없으면 권 설정 그 회 엔진 입력으로 시작
        f = EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json"
        E = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        if not E.get("원고") or 시연원고(E.get("원고")) or not (ne_paths.P(E["원고"])).exists():   # 저장된 원고 파일이 없어졌으면 (지운 시험 버전 등) 권 설정 엔진 입력으로 (2026-11-24)
            E["원고"] = _orig_bb(q)
        if _kwon_hoe(q).get("BB_DB") and not E.get("바꿈"):              # BB DB 회 = 늘 DB 의 마지막 엔진 입력 (다른 창 · 되돌리기 뒤에도 같게) · 문제를 교체한 회는 교체한 원고 그대로
            E["원고"] = _orig_bb(q)
        return E
    if path == "/api/검수":                                              # 검수 화면 (2026-11-16 저녁) — 지금 있는 데이터만: 나에게 온 확인 전 메모 · 새 원고 (확정은 기능 자리만)
        나 = q.get("나") or ""
        권 = q.get("권", "파이널")
        메모 = []
        for f in sorted(EDIT.glob(f"{권}_*.json")):
            E = json.loads(f.read_text(encoding="utf-8"))
            회 = f.stem.split("_")[-1]
            try:
                B = json.loads((ne_paths.P(E.get("원고") if E.get("원고") and not 시연원고(E.get("원고")) else _orig_bb({"권": 권, "회": 회}))).read_text(encoding="utf-8"))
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
        확정 = []                                                          # 확정 기다림 = 원고가 있는 회 중 아직 검수 중 (새 버전으로 풀린 회 포함)
        열린 = {}
        for m in 메모: 열린[m["회"]] = 열린.get(m["회"], 0) + 1
        for r in K["회"]:
            if not r.get("원고"): continue
            c = 확정상태({"권": 권, "회": r["회"]})
            if c["상태"] != "확정":
                확정.append({"회": f"{r['회']:02d}", "회차": r.get("회차"), "버전": c["버전"], "풀림": c.get("풀림"), "열린메모": 열린.get(f"{r['회']:02d}", 0)})
        return {"메모": 메모, "확정": 확정, "원고": 원고}
    if path == "/api/확정상태":
        return 확정상태(q)
    if path == "/api/확정":                                              # 회 확정 · 풀기 — 관리자만 (권한 자리)
        r = 확정하기(q)
        activity.남기기("확정", q.get("이름") or activity.누구(q), "확정 풀기" if q.get("풀기") else f"회 확정 — v{r.get('버전')}", q.get("권", "파이널"), q.get("회", "01"))
        return r
    if path == "/api/버전이름":
        return {"이름": 버전이름(q)}
    if path == "/api/편집저장":                                          # 원고 · 단계 · 메모 · 출력 (손보기 없음 — 2026-11-16)
        if 시연원고(q.get("원고")):
            raise ValueError("시연 모드 원고는 저장하지 않아요 (캡처만)")
        f = EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        if old.get("저장") and q.get("_기준") != old["저장"]:              # 옛 창 (다른 브라우저 · 오래 열어 둔 화면) 의 저장은 덮어쓰지 않음 — 열 때 본 저장 시각과 지금 파일이 같을 때만 (11/24: 지운 메모 12개가 옛 창 자동 저장으로 되살아났음)
            return {"충돌": True, "저장": old["저장"]}
        rec = {**{k: v for k, v in old.items() if k != "손보기"}, **{k: v for k, v in q.items() if not k.startswith("_") and k != "손보기"}, "저장": time.strftime("%Y-%m-%d %H:%M:%S")}
        f.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        return {"파일": ne_paths.rel(f), "저장": rec["저장"]}
    if path == "/api/작업목록":                                          # 홈 '이어서 작업하기' — 저장된 편집 (_work/편집/<권>_<회>.json)
        out = []
        for f in sorted(EDIT.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            d = json.loads(f.read_text(encoding="utf-8"))
            out.append({"권": d.get("권"), "회": d.get("회"), "교재명": d.get("교재명"), "단계": d.get("단계"), "저장": d.get("저장")})
        return out
    if path == "/api/은행":                                              # 문제 변경 후보 — 실제: 그 번호 예비 문항 (원고팀 JSON) · 시연 모드: 시연 은행 (수능 DX) 같은 유형
        word = (q.get("찾기") or "").lower()
        if q.get("시연"):
            f = ne_paths.P("_work") / "문제은행_시연" / "시연.json"
            if not f.exists():
                return {"없음": "시연 은행이 없습니다 — python3 만들기/eunhaeng.py --시연", "목록": []}
            L = json.loads(f.read_text(encoding="utf-8"))["은행"].get(q.get("유형코드") or "", [])
            used = _book_keys(q)
        else:
            f = ne_paths.P("_work") / "문제은행" / "실제.json"
            if not f.exists():
                return {"없음": "문제은행이 아직 없어요 — 담당자에게 알려 주세요 (python3 만들기/eunhaeng.py)", "목록": []}
            L = json.loads(f.read_text(encoding="utf-8"))["예비"].get(str(q.get("문항")), [])
            used = _book_keys(q) | _book_spares(q)                       # 이 책 6회 어디든 쓰인 문항 · 한 번 쓴 예비는 뺌
            if not L:
                return {"없음": f"{q.get('문항')}번 예비 문항이 아직 없어요. 원고팀이 번호별 예비 문항을 보내 주면 여기에 떠요.", "목록": []}   # 넣는 법: python3 만들기/eunhaeng.py --예비 <본문> <해설>
        L = [{k: v for k, v in x.items() if k not in ("본문", "해설")} for x in L if not x.get("검사") and x["id"] not in used and x["지문키"] not in used]
        if word:
            L = [x for x in L if word in (x["첫줄"] + x["출처"]).lower()]
        return {"수": len(L), "목록": L[:int(q.get("최대") or 60)], "시연": bool(q.get("시연"))}
    if path == "/api/문제바꾸기":                                        # 문제 변경 (실제) — 원고팀 원고 JSON 그 번호 자리에 예비 문항을 끼우고 콘텐츠틀 입구부터 다시 (개발팀 JSON 과 같은 길)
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
    if path == "/api/시연바꾸기":                                        # 시연 모드 — 시연 은행 (수능 DX) 문항을 끼운 원고를 _work/시연/ 에만. 편집 파일 · 실제 원고 · 출고에 안 닿음
        swap = {str(k): v for k, v in (q.get("바꿈") or {}).items() if v}
        if not swap:
            return {"원고": _edit(q).get("원고") or _orig_bb(q), "바꿈": {}}
        D = json.loads((ne_paths.P("_work") / "문제은행_시연" / "시연.json").read_text(encoding="utf-8"))["은행"]
        bank = {x["id"]: x for L in D.values() for x in L}
        hoe = q.get("회", "01")
        out, warn, B = _build(q, swap, bank, "_work/시연", f"_work/시연/BB_시연_{hoe}.json", 시연=True)
        return {"원고": out, "바꿈": swap, "경고": warn}
    if path == "/api/일":
        return run_job(q["종류"], q)
    if path == "/api/일상태":
        return JOBS.get(q["번호"], {"상태": "없음"})
    if path == "/api/교정목록":                                          # 그 단계 교정 목록 (+ 다음 단계 반영 상태)
        f = ne_paths.P("_work") / "교정" / q["단계"] / "교정목록.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    if path == "/api/폴더열기":                                          # 만든 PDF 폴더를 Finder 로 (이 컴퓨터에서만 — 127.0.0.1)
        p = (ne_paths.P(q["경로"])).resolve()
        if ROOT.resolve() not in p.parents:
            raise ValueError("이 폴더 밖")
        if os.name == "nt":                                              # 윈도 = 탐색기 (2026-11-23)
            subprocess.run(["explorer", "/select,", str(p)] if p.is_file() else ["explorer", str(p)])
        else:
            subprocess.run(["open", "-R", str(p)] if p.is_file() else ["open", str(p)])
        return {"열림": ne_paths.rel(p)}
    if path == "/api/편집기록":                                          # 메모(M-) · 문제 변경(B-) → 그 단계 교정 목록 (13번과 같은 번호 체계). 옛 손보기 S- 줄은 지움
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
    if path == "/api/교정상태":                                          # 사람이 정함: 나누기(확정) · 상태(확인됨 등) · 메모
        f = ne_paths.P("_work") / "교정" / q["단계"] / "교정목록.json"
        rows = json.loads(f.read_text(encoding="utf-8"))
        for r in rows:
            if r["번호"] == q["번호"]:
                for k in ("나누기(확정)", "상태", "메모"):
                    if k in q: r[k] = q[k]
        f.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return rows
    return None
