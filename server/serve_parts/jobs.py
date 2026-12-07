"""serve.py 조각 — 오래 걸리는 일 (교정지 · PDF 출력 · 출고) — 스레드로. tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""
import serve_parts.common  # noqa — sys.path (만들기) 를 먼저
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
from serve_parts.common import JOBS, ROOT, UTF8
from serve_parts.book import 교정회차, 버전이름, 시연원고, 확정상태


def run_job(kind, q):
    """오래 걸리는 일 (조판 + PDF, 1~3분) — 따로 돌리고 번호를 돌려줌, 편집기는 /api/일상태 로 물음"""
    jid = f"{kind}-{int(time.time() * 1000)}"
    JOBS[jid] = {"번호": jid, "종류": kind, "상태": "도는 중", "시작": time.strftime("%H:%M:%S")}
    py = lambda *a: subprocess.run([sys.executable, *[str(x) for x in a]], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())

    def work():
        try:
            회 = q.get("회", "01")
            단계 = 교정회차(q)                                             # 화면 단추는 없음 · 이름엔 교정 회차 (KPI 산출물 '1교 내지' — 2026-11-18)
            if 시연원고(q.get("원고")):                                   # 시연 모드 원고 (수능 DX) — 저장 · 출고 안 됨, 캡처만 (2026-11-16 원칙: DX 는 실제 출간에 닿지 않게)
                raise RuntimeError("시연 모드 원고라 PDF 를 만들 수 없어요 — 시연 모드는 화면 캡처만. 시연 모드를 끄면 실제 원고로 돌아가요")
            if kind == "교정지":
                d = 단계
                memo = ["--메모", q["편집"]] if q.get("편집") else []        # 메모 → 교정지에 아크로뱃 메모로
                r = py(ne_paths.P("만들기") / "gyojeong.py", "묶음", "--회", 회, "--단계", d, "--원고", q["원고"], "--이름", 버전이름({**q, "단계": d}), *memo)
                rec = json.loads((ne_paths.P("_work") / "교정" / d / "기록.json").read_text(encoding="utf-8"))
                pans = q.get("출력") or ["학생용", "교사용", "해설"]
                JOBS[jid].update(상태="끝" if r.returncode == 0 else "멈춤", 파일=[f"_work/교정/{d}/{d}_교정지_{p}.pdf" for p in pans], 점검표=rec.get("점검표"), 지문={k: v["판"] for k, v in rec["지문"].items()}, 오류=r.stderr[-800:] if r.returncode else "")
            elif kind == "교정용":                                         # 교정 협업 (11/25): 최종 확정 전 PDF — 인쇄용 · 화면용을 그대로 짠 뒤 사본 쪽마다 'n교 교정용' 표시 (판 나누기 · 원래 PDF 는 그대로)
                형 = "화면용" if q.get("형") == "화면용" else "인쇄용"
                r = py(ne_paths.P("만들기") / "pdf_chulryeok.py", 형, "--원고", q["원고"], "--판", ",".join(q.get("출력") or ["학생용", "교사용", "해설"]))
                if r.returncode:
                    raise RuntimeError(r.stderr[-800:])
                rep = json.loads((ne_paths.P("_work") / "출력" / "마지막_출력.json").read_text(encoding="utf-8"))
                pans = q.get("출력") or ["학생용", "교사용", "해설"]
                srcs = [rep["화면용"][p]["파일"] for p in pans] if 형 == "화면용" else [f"{rep['출고 묶음']}/수능파이널_{p}_인쇄용.pdf" for p in pans]
                d = ne_paths.P("_work") / "교정용" / 단계; d.mkdir(parents=True, exist_ok=True)
                import fitz
                files = []
                for src, p in zip(srcs, pans):
                    doc = fitz.open(ne_paths.P(src))
                    for pg in doc:
                        b = pg.cropbox
                        pg.insert_text((b.x0 + 12, b.y0 + 16), f"{단계} 교정용 · 인쇄소에 보내지 않음", fontname="korea", fontsize=8, color=(0.9, 0, 0.07), overlay=True)
                    out = d / f"수능파이널_{int(회)}회_{p}_{단계}_교정용_{형}.pdf"
                    doc.save(out); doc.close(); files.append(ne_paths.rel(out))
                JOBS[jid].update(상태="끝", 파일=files, 검사=rep.get("검사"))
            elif kind in ("화면용", "출고"):                               # C (2026-11-16): 만들기/pdf_chulryeok.py — 화면용(대화형) · 인쇄용(재단선 · PDF/X)
                if kind == "출고" and q.get("협업"):                          # 교정 협업 (11/25): 인쇄소용 인쇄용 PDF 는 최종 확정 뒤에만 (확정 단추 = 내 작업)
                    import hyeobeop as HB
                    if HB.지금단계(HB.읽기(q.get("권", "파이널"), 회)) != "최종" or next(x for x in HB.읽기(q.get("권", "파이널"), 회)["단계"] if x["이름"] == "최종")["상태"] != "확정":
                        raise RuntimeError("인쇄소용 인쇄용 PDF 는 최종 확정 뒤에만 — 최종 확정은 내 작업에서")
                확정전 = kind == "출고" and 확정상태(q)["상태"] != "확정"       # 확정 → 출고 게이트 (2026-11-17) — 교정지 · 화면용은 언제나
                if 확정전 and not q.get("확정전"):                            # 11/20 명진: 확정 전이면 화면이 한 번 더 묻고, 그래도 만들면 '확정 전' 표시를 남기고 만듦
                    raise RuntimeError(f"인쇄용 출고는 확정 뒤에만 — {int(회)}회는 아직 검수 중이에요 (확정은 관리자)")
                r = py(ne_paths.P("만들기") / "pdf_chulryeok.py", "화면용" if kind == "화면용" else "인쇄용", "--원고", q["원고"], "--판", ",".join(q.get("출력") or ["학생용", "교사용", "해설"]))   # 고른 책만 짬 (11/20)
                if r.returncode:
                    raise RuntimeError(r.stderr[-800:])
                rep = json.loads((ne_paths.P("_work") / "출력" / "마지막_출력.json").read_text(encoding="utf-8"))
                pans = q.get("출력") or ["학생용", "교사용", "해설"]
                if kind == "화면용":
                    files = [rep["화면용"][p]["파일"] for p in pans]
                else:
                    묶음 = rep["출고 묶음"]
                    files = [f"{묶음}/수능파이널_{p}_인쇄용.pdf" for p in pans] + [f"{묶음}/최종_기록.txt"]
                    if 확정전:
                        표시 = f"{묶음}/확정전_인쇄소에_보내지_말_것.txt"
                        (ne_paths.P(표시)).write_text(f"확정 전 인쇄용 PDF — {int(회)}회 · 원고 {q.get('원고', '')} · {time.strftime('%Y-%m-%d %H:%M')}\n확정 (관리자) 뒤 다시 출고한 묶음만 인쇄소에 보냅니다.\n", encoding="utf-8")
                        files.append(표시)
                if kind == "출고":                                           # 활동 기록 (12/7)
                    from serve_parts import activity
                    activity.남기기("출고", activity.누구(q), f"인쇄용 PDF 출고 — {' · '.join(pans)}" + (" (확정 전 — 인쇄소에 보내지 않음)" if 확정전 else ""), q.get("권", "파이널"), 회)
                JOBS[jid].update(상태="끝", 파일=files, 검사=rep.get("검사"), **({"경고": "확정 전 출고예요 — 인쇄소에 보내지 마세요 (묶음에 표시 파일을 남겼어요)"} if 확정전 else {}))
            elif kind == "바뀐곳":
                전, 후 = q["전"], 단계
                if not (ne_paths.P("_work") / "교정" / 후 / "기록.json").exists():
                    raise RuntimeError(f"{후} 교정지를 먼저 만드세요")
                목록 = ne_paths.P("_work") / "교정" / 전 / "교정목록.json"
                r = py(ne_paths.P("만들기") / "gyojeong.py", "2교", "--전", f"_work/교정/{전}", "--후", f"_work/교정/{후}", *(["--목록", ne_paths.rel(목록)] if 목록.exists() else []))
                out = {p: json.loads((ne_paths.P("_work") / "교정" / 후 / f"바뀐곳_{p}.json").read_text(encoding="utf-8")) for p in ("학생용", "교사용", "해설")}
                st = ne_paths.P("_work") / "교정" / 후 / "반영상태.json"
                JOBS[jid].update(상태="끝" if r.returncode == 0 else "멈춤", 바뀐곳=out, 반영상태=json.loads(st.read_text(encoding="utf-8")) if st.exists() else [], 파일=[f"_work/교정/{후}/{후}_교정지_{p}_바뀐곳.pdf" for p in out], 오류=r.stderr[-800:] if r.returncode else "")
        except Exception as e:
            JOBS[jid].update(상태="멈춤", 오류=str(e))
        모음 = q.get("모음") or ""                                       # PDF 출고 한 번 = 한 폴더 (11/20 명진: 교정 · 출력 폴더에 흩어져 뭘 봐야 할지 모름)
        if JOBS[jid].get("상태") == "끝" and re.fullmatch(r"\d{2}회_\d{8}-\d{6}", 모음):
            d = ne_paths.P("_work") / "PDF출고" / 모음; d.mkdir(parents=True, exist_ok=True)
            옮김 = []
            for f in JOBS[jid].get("파일") or []:
                if (ne_paths.P(f)).exists():
                    shutil.copy2(ne_paths.P(f), d / pathlib.Path(f).name); 옮김.append(f"_work/PDF출고/{모음}/{pathlib.Path(f).name}")
            JOBS[jid]["파일"] = 옮김                                       # 원래 자리 (교정 · 출력) 는 그대로 — 다음 교정 · 바뀐 곳이 거기서 읽음
        if JOBS[jid].get("상태") == "멈춤":                               # 화면에 보일 '왜 안 됐는지' 한 줄
            err = (JOBS[jid].get("오류") or "").strip().splitlines()
            JOBS[jid]["까닭"] = next((l.strip() for l in reversed(err) if l.strip() and not l.startswith(" ")), "알 수 없음")[:300]
        JOBS[jid]["끝"] = time.strftime("%H:%M:%S")
    threading.Thread(target=work, daemon=True).start()
    return JOBS[jid]
