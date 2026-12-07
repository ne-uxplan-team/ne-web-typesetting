"""serve.py 조각 — 교정 협업 (시연용). tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""
import serve_parts.common  # noqa — sys.path (만들기) 를 먼저
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
from serve_parts.common import EDIT, HWAK
from serve_parts.book import _edit, _orig_bb, _교체반영, 확정하기
from serve_parts import activity                                 # 활동 기록 (12/7)


def 협업(q):
    """교정 협업 (시연 2026-11-25, 만들기/hyeobeop.py) — 일: 읽기 · 초기화 · 올리기 · 제출 · 본쪽 · 반영 · 반영안함 · 되돌리기 · 메모확인 · 단계확정 · 최종확정 · 함께"""
    import hyeobeop as H
    권, 회 = q.get("권", "파이널"), q.get("회", "01")
    qq = {"권": 권, "회": 회}
    일, 누가 = q.get("일", "읽기"), q.get("누가") or ""
    관리자 = next((u for u in H.사용자들 if u["이름"] == 누가), {}).get("역할") == "관리자"
    if 일 not in ("읽기", "함께", "원문") and not 누가:                  # 12/7 — 이름 없는 쓰기는 받지 않음 (화면에서 이름을 안 고른 채)
        raise ValueError("누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩")
    if 일 == "함께":                                                     # 같은 교재를 보는 사람 (구글 시트처럼) — 3초마다 화면이 알림 · 30초 지나면 빠짐
        if 누가: H.함께[누가] = (권, time.time())
        D = H.읽기(권, 회)
        지금들 = [n for n, (k, t) in H.함께.items() if k == 권 and time.time() - t < 30 and n != 누가]
        시연들 = [n for n in ("이OO", "김OO", "박OO") if n != 누가 and n not in 지금들]   # 시연: 처음 데이터 팀원도 보는 중으로
        사람 = {u["이름"]: u for u in H.사용자들 + H.다른사람}
        return {"함께": [사람.get(n, {"이름": n}) for n in 지금들 + 시연들], "사용자들": H.사용자들}
    if 일 == "초기화":
        if not 관리자: raise ValueError("시연 초기화는 관리자만")
        D = H.초기화(권, 회)
        E = _edit(qq)
        E.update(권=권, 회=회, 원고=_orig_bb(qq), 원본원고=_orig_bb(qq), 바꿈={}, 메모=H.처음메모(권, 회), 교재명=E.get("교재명") or "수능 파이널 독해", 저장=time.strftime("%Y-%m-%d %H:%M:%S"))
        (EDIT / f"{권}_{회}.json").write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding="utf-8")
        C = json.loads(HWAK.read_text(encoding="utf-8")) if HWAK.exists() else {}
        C.pop(f"{권}_{int(회):02d}", None); HWAK.write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8")   # 3교 진행 중 = 아직 최종 확정 전
        return {"초기화": True, "심은": D.get("심은 교정 거리"), **_협업보기(H, D, qq, 누가)}
    D = H.읽기(권, 회)
    if 일 == "올리기":
        if 관리자: raise ValueError("PM 은 바로 반영해요")
        if q.get("종류") == "교체":
            bank = json.loads((ne_paths.P("_work") / "문제은행_시연" / "시연.json").read_text(encoding="utf-8"))["은행"]
            x = next((x for L in bank.values() for x in L if x["id"] == q["은행"]), {})
            q["출처"] = f"{re.sub(r' 학력평가.*| 시험지', '', x.get('출처', ''))} · {x.get('번호', '')}번" if x else q["은행"]
        새 = H.교정올리기(D, 누가, q)                                     # 12/7 바로 반영이 기본 — 올리자마자 반영 (PM 은 내 작업에서 '반영 안 함' 만 고름)
        for c in 새: c["제출"] = True
        한, 막힘 = H.반영(D, {c["id"] for c in 새}, 누가, lambda n, b: _교체반영(qq, n, b))
        D["교정"] = [c for c in D["교정"] if not (c in 새 and c["상태"] == "대기")]   # 반영 못 한 줄은 남기지 않음 (승인 대기로 떠돌지 않게)
        if not 한:
            raise ValueError(" · ".join(막힘) or "반영하지 못했어요")
        if _edit(qq).get("바꿈") and any(c["종류"] == "글" for c in 새 if c["id"] in 한):
            _교체반영(qq)                                                # 교체된 문항이 있으면 고친 원고로 다시 짬
        H.쓰기(D, 권, 회)
        E = _edit(qq)
        return {"올림": [c for c in 새 if c["id"] in 한], "막힘": 막힘, "원고": E.get("원고") if E.get("바꿈") else _orig_bb(qq), "저장": E.get("저장"), **_협업보기(H, D, qq, 누가)}
    if 일 == "제출":
        n = H.제출(D, 누가); H.쓰기(D, 권, 회)
        return {"제출": n, **_협업보기(H, D, qq, 누가)}
    if 일 == "원문":                                                     # 교정 한 줄의 원고 JSON 원문 (내 작업 딱지 → 팝업, 11/25 명진) — 수정은 바뀐 곳 표시, 교체는 바꿔 넣는 문항 JSON
        c = next((c for c in D["교정"] if c["id"] == q.get("id")), None)
        if not c: raise ValueError("그 교정을 찾지 못했어요")
        J = lambda o: json.dumps(o, ensure_ascii=False, indent=1)
        if c["종류"] == "교체":
            bank = {}
            for g in (ne_paths.P("_work") / "문제은행_시연" / "시연.json", ne_paths.P("_work") / "문제은행" / "실제.json"):
                if g.exists():
                    G = json.loads(g.read_text(encoding="utf-8"))
                    for L in (G.get("은행") or G.get("예비") or {}).values():
                        for x in L: bank[x["id"]] = x
            x = bank.get(c.get("은행"))
            if not x: raise ValueError("은행에서 그 문항을 찾지 못했어요")
            return {"제목": f"{c['문항']}번 문항 교체 — {c['후']}.json", "출처": "수능 DX 시연 은행" if str(c.get("은행", "")).startswith("DX-") else "예비 문항 (원고팀)",
                    "덩": [{"판": "본문", "글": J(x.get("본문"))}, {"판": "해설", "글": J(x.get("해설"))}]}
        import bbdb, copy
        판, 차례 = c["경로"][0], c["경로"][1]
        A, Hh = bbdb.읽기(D["회차"]); now = (A if 판 == "본문" else Hh)["items"][차례]
        if c["종류"] == "문항":
            return {"제목": f"{c['문항']}번 원고 JSON 수정 ({판} · 문항 통째)", "덩": [{"판": 판, "글": J(c["전체후"])}]}
        전, 후 = copy.deepcopy(now), copy.deepcopy(now)
        def 놓기(o, 길, v):
            for k in 길[:-1]: o = o[k]
            o[길[-1]] = v
        놓기(전, c["경로"][2:], c["전체전"]); 놓기(후, c["경로"][2:], c["전체후"])
        a, b = J(전), J(후)
        i = 0
        while i < min(len(a), len(b)) and a[i] == b[i]: i += 1
        j = 0
        while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]: j += 1
        return {"제목": f"{c['문항']}번 원고 JSON 수정 ({판} › {'.'.join(f'[{k}]' if isinstance(k, int) else k for k in c['경로'][2:]).replace('.[', '[')})", "덩": [{"판": 판, "글": b, "시작": i, "끝": len(b) - j, "지운": a[i:len(a) - j]}], "고친": {"자리": f"{판} › " + ".".join(f"[{k}]" if isinstance(k, int) else k for k in c["경로"][2:]).replace(".[", "["), "전": c.get("전"), "후": c.get("후")}}
    if 일 == "본쪽":
        H.본쪽(D, 누가, q.get("쪽들") or []); H.쓰기(D, 권, 회)
        return {"ok": True}
    if 일 in ("반영", "반영안함", "되돌리기", "메모확인", "단계확정", "최종확정") and not 관리자:
        raise ValueError("승인 · 확정은 PM (관리자) 만")
    if 일 == "반영":
        한, 막힘 = H.반영(D, set(q.get("ids") or []), 누가, lambda n, b: _교체반영(qq, n, b))
        H.쓰기(D, 권, 회)
        if 한 and (_edit(qq).get("바꿈")) and any(c["종류"] == "글" for c in D["교정"] if c["id"] in 한):
            _교체반영(qq)                                                # 교체된 문항이 있으면 고친 원고로 다시 짬
        return {"반영": 한, "막힘": 막힘, **_협업보기(H, D, qq, 누가)}
    if 일 == "반영안함":                                                 # 12/7 — 반영된 교정도 뺌 (원고를 고치기 전 글로)
        ids = set(q.get("ids") or [])
        한, 막힘 = H.반영안함(D, ids, 누가, q.get("사유") or "", lambda n, b: _교체반영(qq, n, b)); H.쓰기(D, 권, 회)
        if 한 and _edit(qq).get("바꿈") and any(c["종류"] == "글" for c in D["교정"] if c["id"] in 한):
            _교체반영(qq)
        return {"반영안함": 한, "막힘": 막힘, **_협업보기(H, D, qq, 누가)}
    if 일 == "되돌리기" and next((c for c in D["교정"] if c["id"] == q.get("id")), {}).get("상태") == "반영 안 함":   # 12/7 — 뺀 교정을 다시 반영
        c = next(c for c in D["교정"] if c["id"] == q["id"])
        if H.교(D, c) != H.지금단계(D): raise ValueError(f"{H.교(D, c)} 를 확정해서 다시 반영할 수 없어요")
        옛 = {k: c.get(k) for k in ("처리", "처리시각", "사유")}
        c["상태"] = "대기"
        한, 막힘 = H.반영(D, {c["id"]}, 누가, lambda n, b: _교체반영(qq, n, b))
        if not 한:
            c.update(상태="반영 안 함", **옛); raise ValueError(" · ".join(막힘) or "다시 반영하지 못했어요 — 그 뒤에 같은 칸이 고쳐졌어요")
        H.쓰기(D, 권, 회)
        if c["종류"] == "글" and _edit(qq).get("바꿈"): _교체반영(qq)
        return {"되돌림": c["id"], **_협업보기(H, D, qq, 누가)}
    if 일 == "되돌리기":
        c = H.되돌리기(D, q["id"], 누가, lambda n, b: _교체반영(qq, n, b)); H.쓰기(D, 권, 회)
        if c["종류"] == "글" and _edit(qq).get("바꿈"): _교체반영(qq)
        return {"되돌림": c["id"], **_협업보기(H, D, qq, 누가)}
    if 일 == "메모확인":
        f = EDIT / f"{권}_{회}.json"; E = _edit(qq)
        m = (E.get("메모") or {}).get(q["메모"])
        if m: m["상태"] = "열림" if q.get("다시") else "확인"; E["저장"] = time.strftime("%Y-%m-%d %H:%M:%S"); f.write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding="utf-8")
        return _협업보기(H, D, qq, 누가)
    if 일 == "단계확정":
        if H.지금단계(D) == "최종": raise ValueError("최종 확정은 [최종 확정] 으로")   # 12/7 교정 · 메모로 막지 않음 (열린 메모는 화면이 한 번 물음)
        한 = H.단계확정(D, 누가); H.쓰기(D, 권, 회)
        activity.남기기("확정", 누가, f"{한} 확정", 권, 회)                 # 활동 기록 (12/7)
        return {"확정": 한, **_협업보기(H, D, qq, 누가)}
    if 일 == "최종확정":
        if H.지금단계(D) != "최종": raise ValueError("3교 확정 뒤에 최종 확정해요")
        H.단계확정(D, 누가); H.쓰기(D, 권, 회)
        확정하기({**qq, "역할": "관리자", "이름": 누가})                   # 인쇄용 출고 게이트 (기존 확정) 도 같이
        activity.남기기("확정", 누가, "최종 확정 — 인쇄용 출고 열림", 권, 회)
        return {"확정": "최종", **_협업보기(H, D, qq, 누가)}
    return _협업보기(H, D, qq, 누가)


def _협업보기(H, D, q, 누가):
    E = _edit(q)
    메모들 = [{"id": k, **m} for k, m in (E.get("메모") or {}).items() if not m.get("지움")]
    교정 = [c for c in D["교정"] if c.get("제출") or c["누가"] == 누가]
    for c in 교정: c = {k: v for k, v in c.items() if k not in ("전체전", "전체후")}
    출고 = {}
    f = ne_paths.P("_work") / "출력" / "마지막_출력.json"                       # 최종 단계 점검 — 마지막 출고 기록 (넘치는 쪽 · 판 검사 · 서체)
    if f.exists():
        try: R = json.loads(f.read_text(encoding="utf-8")); 출고 = {"검사": R.get("검사"), "시각": time.strftime("%m/%d %H:%M", time.localtime(f.stat().st_mtime))}
        except Exception: pass
    기록 = []                                                            # 원고 수정 기록 (BB DB 이력) — PM 이 직접 고친 것 · 승인한 교정 · 되돌림 (11/25 명진: 내 작업에서 보이게)
    if D.get("회차"):
        import bbdb
        def 자리(p): return f"{p[0]} › " + ".".join(f"[{k}]" if isinstance(k, int) else k for k in p[2:]).replace(".[", "[")
        def 잎(a, b, p, out):                                            # 두 값의 바뀐 잎 [(자리, 전, 후)]
            if isinstance(a, dict) and isinstance(b, dict):
                for k in list(a) + [k for k in b if k not in a]: 잎(a.get(k), b.get(k), p + [k], out)
            elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
                for i, (x, y) in enumerate(zip(a, b)): 잎(x, y, p + [i], out)
            elif a != b:
                if isinstance(a, str) and isinstance(b, str):
                    전, 후, 앞 = bbdb._다른곳(a, b)
                    if not 전.strip() or not 후.strip():
                        k = 앞[-12:].split(" ", 1)[-1] if " " in 앞[-12:] else 앞[-12:]; 전, 후 = k + 전, k + 후
                else:
                    전, 후 = ("(없음)" if a is None else json.dumps(a, ensure_ascii=False)[:80]), ("(지움)" if b is None else json.dumps(b, ensure_ascii=False)[:80])
                out.append({"자리": 자리(p), "전": 전 or "(없음)", "후": 후 or "(지움)"})
        묶음 = {}
        for r in bbdb.이력(D["회차"]):
            if r.get("전체전") is None: continue
            k = r.get("묶음") or f"n{r.get('번호')}"
            g = 묶음.setdefault(k, {"묶음": k, "시각": r.get("시각"), "누가": r.get("누가", ""), "종류": r.get("종류") or "원고 수정", "문항": str(r.get("이름", "")).split("번")[0], "교": H.그때교(D, r.get("시각")), "변화": []})
            잎(r["전체전"], r["전체후"], list(r["경로"]), g["변화"])
        기록 = sorted(묶음.values(), key=lambda g: g["시각"] or "", reverse=True)[:40]
    def 문맥(c):                                                          # 글 교정 — 원문에서 바뀐 곳 + 앞뒤 40자 (내 작업 상세: 무엇이 어떻게 반영되나, 11/25)
        a, b = c.get("전체전"), c.get("전체후")
        if c.get("종류") != "글" or not isinstance(a, str) or not isinstance(b, str): return None
        i = 0
        while i < min(len(a), len(b)) and a[i] == b[i]: i += 1
        j = 0
        while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]: j += 1
        return {"앞": a[max(0, i - 40):i], "전": a[i:len(a) - j], "후": b[i:len(b) - j], "뒤": a[len(a) - j:len(a) - j + 40], "처음": i <= 40, "끝": j <= 40}
    return {"단계": D["단계"], "교정": [{**{k: v for k, v in c.items() if k not in ("전체전", "전체후")}, "문맥": 문맥(c)} for c in 교정], "메모": 메모들, "기록": 기록,
            "요약": H.요약(D, 메모들), "회차": D.get("회차"), "사용자들": H.사용자들 + H.다른사람, "출고점검": 출고, "회": D.get("회")}
