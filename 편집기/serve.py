#!/usr/bin/env python3
"""조판 화면 서버 + PDF — 폴더를 http://127.0.0.1:8802/ 로 보여 주고, --pdf 면 화면 없는 크롬으로 PDF.

쓰는 법:
  python3 편집기/serve.py                         → http://127.0.0.1:8802/편집기/조판.html?판=문제지
  python3 편집기/serve.py --pdf 문제지 _work/조판/문제지_01.pdf   (판: 문제지 | 해설 | OMR — OMR 은 --시작쪽 · --장수)
find_chrome · chrome_pdf 는 내신백신 v2 편집기/serve.py (← Grammar Inside 2) 에서 복사 (2026-11-12, 읽기만 해서).
"""
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "만들기"))          # 콘텐츠틀 입구 · 문제은행 (문제 변경하기)
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "_work" / "크롬"
UTF8 = lambda: {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}   # 윈도: 하위 파이썬도 UTF-8 로 찍게 — 없으면 cp949 라 ⚠ ✔ 를 못 찍고 멈춤 (2026-11-23 내신백신 윈도 시험)
PORT = 8802   # 이 폴더 고정 (2026-11-12 사용자) — 내신백신 8801 과 겹치지 않게


def 크롬버전(chrome):
    """찍는 크롬의 전체 버전 (157.0.8103.79) — 맥 · 리눅스 = --version, 윈도우 = chrome.exe 옆 버전 폴더 이름 (윈도우 크롬은 --version 을 안 찍음). 못 찾으면 '' (11/20)"""
    try:
        for d in os.listdir(os.path.dirname(chrome)):
            if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", d): return d
        out = subprocess.run([chrome, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20).stdout
        m = re.search(r"\d+\.\d+\.\d+\.\d+", out or "")
        return m[0] if m else ""
    except Exception:
        return ""


def find_chrome():
    cands = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):      # 윈도우 (편집 개발자 PC — 2026-11-17): 크롬 · 엣지 기본 설치 자리
        b = os.environ.get(v)
        if b: cands += [os.path.join(b, "Google", "Chrome", "Application", "chrome.exe"), os.path.join(b, "Microsoft", "Edge", "Application", "msedge.exe")]
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        p = shutil.which(n)
        if p: cands.append(p)
    cands += sorted(glob.glob(os.path.expanduser("~/Library/Caches/ms-playwright/chromium-*/chrome-mac/Chromium.app/Contents/MacOS/Chromium")))
    return next((c for c in cands if os.path.exists(c)), None)


def chrome_run(chrome, url, extra, stamp):
    WORK.mkdir(parents=True, exist_ok=True)
    args = [chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
            "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw", "--font-render-hinting=none",
            "--virtual-time-budget=60000", f"--user-data-dir={WORK / ('prof_' + stamp)}", *extra, url]
    try:
        return subprocess.run(args, capture_output=True, timeout=600)   # 해설 한 회(17쪽)를 여럿 함께 찍으면 4분을 넘김 (2026-11-16)
    finally:
        shutil.rmtree(WORK / ("prof_" + stamp), ignore_errors=True)


def chrome_pdf(chrome, url, out, stamp):
    r = chrome_run(chrome, url, [f"--print-to-pdf={out}"], stamp)
    if not pathlib.Path(out).exists() or pathlib.Path(out).stat().st_size < 1000:
        return False, r.stderr.decode("utf-8", "replace")[-600:]
    return True, ""


def chrome_result(chrome, url, stamp):
    """조판 화면이 남긴 결과 (쪽 · 경고) — <pre id=result>"""
    r = chrome_run(chrome, url, ["--dump-dom"], stamp)
    html = r.stdout.decode("utf-8", "replace")
    a = html.find('<pre id="result">')
    if a < 0:
        return {"멈춤": "결과 없음"}
    import html as H
    return json.loads(H.unescape(html[a + 17:html.find("</pre>", a)]) or "{}")


BASE = ROOT / "포맷"                                                # 시리즈(기본_SYNC) · 권(파이널) 포맷 JSON 만
LOG = BASE / "기본_SYNC" / "변경기록.json"


def _get(d, path):
    for k in path: d = d[k]
    return d


def _set(d, path, v):
    for k in path[:-1]: d = d.setdefault(k, {})
    if v is None: d.pop(path[-1], None)
    else: d[path[-1]] = v


def apply_changes(changes, who="시스템시트", undo_of=None):
    """기본 세팅 JSON 고치기 — 포맷/기본_SYNC/ 안 .json 만. 바꿈 = [{파일, 경로[], 전, 후}] → 변경 기록 + template_build"""
    done = []
    sys.path.insert(0, str(ROOT / "만들기")); import jeongbon            # 디자인 정본 (2026-11-23) — 피그마 정본 칸은 피그마 판 반영으로만
    if not undo_of: jeongbon.막기(changes, who)
    for c in changes:
        f = (ROOT / c["파일"]).resolve()
        if BASE.resolve() not in f.parents or f.suffix != ".json" or not f.exists():
            raise ValueError("고칠 수 없는 파일: " + c["파일"])
        if f.name in ("세트.json", "출처.json"):
            raise ValueError("만든 파일은 고치지 않음: " + c["파일"])
        d = json.loads(f.read_text(encoding="utf-8"))
        try: now = _get(d, c["경로"])
        except (KeyError, TypeError): now = None
        if now != c.get("전"):
            raise ValueError(f"값이 그새 바뀜 ({c['파일']} {'/'.join(map(str, c['경로']))}: {now!r} ≠ {c.get('전')!r}) — 새로 고친 뒤 다시")
        _set(d, c["경로"], c["후"])
        f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        done.append(c)
    log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
    rec = {"번호": (max([r.get("번호", 0) for r in log] or [0]) + 1), "언제": time.strftime("%Y-%m-%dT%H:%M:%S"), "어디서": who,
           "바뀐것": [{"파일": c["파일"], "무엇": "/".join(map(str, c["경로"])), "전": c.get("전"), "후": c["후"]} for c in done], "_바꿈": done}
    if undo_of: rec["되돌림"] = undo_of
    log.append(rec)
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "만들기" / "template_build.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())
    return {"번호": rec["번호"], "바뀐것": rec["바뀐것"], "만들기": r.stdout.strip().splitlines()[-3:]}


# ---------------------------------------------------------------- 권 편집기 (편집기/권편집기.html) — 원고 넣기 · 저장 · 교정지 · 주석 · 바뀐 곳 · 출고
# 바탕: 내신백신 v2 편집기 앱.js (작업 저장 · 교정지 PDF · 단계) 의 흐름을 읽고 이 폴더 도구(만들기/gyojeong.py)로 새로 씀 (2026-11-12)
EDIT = ROOT / "_work" / "편집"
JOBS = {}


_서체이름 = {}
def 서체이름(파일):
    """서체 파일 → 서체가 스스로 밝힌 이름 (name 표 4번 · 한글 이름 먼저). 파일은 편집기/포맷/**/fonts/ 에서 찾음 (git 밖)"""
    if 파일 not in _서체이름:
        이름 = 파일
        try:
            from fontTools.ttLib import TTFont
            p = next((ROOT / "편집기" / "포맷").glob(f"**/fonts/{파일}"), None) or next((pathlib.Path(d) / 파일 for d in ("/Library/Fonts", pathlib.Path.home() / "Library/Fonts", "/System/Library/Fonts/Supplemental") if (pathlib.Path(d) / 파일).exists()), None)   # 맥 서체 폴더는 읽기만
            if p:
                t = TTFont(str(p), fontNumber=0, lazy=True)["name"]
                고름 = [r for r in t.names if r.nameID == 4]
                r = next((r for r in 고름 if r.platformID == 3 and r.langID == 0x412), None) or next((r for r in 고름 if r.platformID == 3), None) or (고름[0] if 고름 else None)
                if r: 이름 = r.toUnicode()
        except Exception:
            pass
        _서체이름[파일] = 이름
    return _서체이름[파일]


def 서체비교(q):
    """서체 비교 미리보기 (교재 시스템, 2026-11-19) — 세트마다 문제지를 크롬 따로 (탭 밖) 짜서 본문 시작 쪽 한 장 그림 + 쪽 수 · 넘침 (11/20 명진 — 도비라 빼고 한 쪽만 크게).
    화면 탭 안에서 조판 셋을 겹쳐 돌리면 서체 수백 벌을 불러 탭이 죽어서 서버로 옮김. 중간 PDF 는 그림으로 바꾼 뒤 지움 (상용 서체 PDF 를 남기지 않게)"""
    import fitz
    from concurrent.futures import ThreadPoolExecutor
    out = ROOT / "_work" / "서체비교"; out.mkdir(parents=True, exist_ok=True)
    def one(i, x):
        pdf = out / f"비교_{i}.pdf"
        args = [sys.executable, str(ROOT / "편집기" / "serve.py"), "--pdf", "문제지", str(pdf), "--서체자리"] + (["--세트", x["세트"]] if x.get("세트") else []) + (["--서체법칙", x["법칙"]] if x.get("법칙") else [])
        r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())
        try:
            res = json.loads(r.stdout or "{}")
        except Exception:
            return {"오류": (r.stderr or r.stdout)[-300:]}
        if not pdf.exists():
            return {"오류": res.get("pdf오류") or "PDF 없음"}
        d = fitz.open(pdf); 쪽 = res.get("쪽") or list(range(1, len(d) + 1))
        p = (res.get("문항쪽") or {}).get("18") or 쪽[0]
        k = 쪽.index(p) if p in 쪽 else 0
        pm = d[k].get_pixmap(dpi=160)
        pm = fitz.Pixmap(fitz.csRGB, pm) if pm.n != 3 else pm
        글 = [[*g[:4], 서체이름(g[4]), g[5]] for g in (res.get("서체자리") or [])]   # 글 자리마다 서체 이름 · pt — 그림 위 마우스 자리에 (11/20 명진. PDF 글은 SYNC 한글이 Type3 라 이름이 없어 조판 화면에서 잼)
        png = out / f"비교_{i}.png"; pm.save(png); d.close(); pdf.unlink(missing_ok=True)
        return {"그림": f"_work/서체비교/{png.name}?t={int(time.time() * 1000)}", "글": 글, "쪽수": res.get("쪽수"), "넘침": len(res.get("넘침문항") or []), "경고": res.get("경고") or []}
    with ThreadPoolExecutor(2) as ex:
        return {"보기": list(ex.map(lambda a: one(*a), enumerate(q.get("세트들") or [])))}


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
                r = py(ROOT / "만들기" / "gyojeong.py", "묶음", "--회", 회, "--단계", d, "--원고", q["원고"], "--이름", 버전이름({**q, "단계": d}), *memo)
                rec = json.loads((ROOT / "_work" / "교정" / d / "기록.json").read_text(encoding="utf-8"))
                pans = q.get("출력") or ["학생용", "교사용", "해설"]
                JOBS[jid].update(상태="끝" if r.returncode == 0 else "멈춤", 파일=[f"_work/교정/{d}/{d}_교정지_{p}.pdf" for p in pans], 점검표=rec.get("점검표"), 지문={k: v["판"] for k, v in rec["지문"].items()}, 오류=r.stderr[-800:] if r.returncode else "")
            elif kind == "교정용":                                         # 교정 협업 (11/25): 최종 확정 전 PDF — 인쇄용 · 화면용을 그대로 짠 뒤 사본 쪽마다 'n교 교정용' 표시 (판 나누기 · 원래 PDF 는 그대로)
                형 = "화면용" if q.get("형") == "화면용" else "인쇄용"
                r = py(ROOT / "만들기" / "pdf_chulryeok.py", 형, "--원고", q["원고"], "--판", ",".join(q.get("출력") or ["학생용", "교사용", "해설"]))
                if r.returncode:
                    raise RuntimeError(r.stderr[-800:])
                rep = json.loads((ROOT / "_work" / "출력" / "마지막_출력.json").read_text(encoding="utf-8"))
                pans = q.get("출력") or ["학생용", "교사용", "해설"]
                srcs = [rep["화면용"][p]["파일"] for p in pans] if 형 == "화면용" else [f"{rep['출고 묶음']}/수능파이널_{p}_인쇄용.pdf" for p in pans]
                d = ROOT / "_work" / "교정용" / 단계; d.mkdir(parents=True, exist_ok=True)
                import fitz
                files = []
                for src, p in zip(srcs, pans):
                    doc = fitz.open(ROOT / src)
                    for pg in doc:
                        b = pg.cropbox
                        pg.insert_text((b.x0 + 12, b.y0 + 16), f"{단계} 교정용 · 인쇄소에 보내지 않음", fontname="korea", fontsize=8, color=(0.9, 0, 0.07), overlay=True)
                    out = d / f"수능파이널_{int(회)}회_{p}_{단계}_교정용_{형}.pdf"
                    doc.save(out); doc.close(); files.append(out.relative_to(ROOT).as_posix())
                JOBS[jid].update(상태="끝", 파일=files, 검사=rep.get("검사"))
            elif kind in ("화면용", "출고"):                               # C (2026-11-16): 만들기/pdf_chulryeok.py — 화면용(대화형) · 인쇄용(재단선 · PDF/X)
                if kind == "출고" and q.get("협업"):                          # 교정 협업 (11/25): 인쇄소용 인쇄용 PDF 는 최종 확정 뒤에만 (확정 단추 = 내 작업)
                    import hyeobeop as HB
                    if HB.지금단계(HB.읽기(q.get("권", "파이널"), 회)) != "최종" or next(x for x in HB.읽기(q.get("권", "파이널"), 회)["단계"] if x["이름"] == "최종")["상태"] != "확정":
                        raise RuntimeError("인쇄소용 인쇄용 PDF 는 최종 확정 뒤에만 — 최종 확정은 내 작업에서")
                확정전 = kind == "출고" and 확정상태(q)["상태"] != "확정"       # 확정 → 출고 게이트 (2026-11-17) — 교정지 · 화면용은 언제나
                if 확정전 and not q.get("확정전"):                            # 11/20 명진: 확정 전이면 화면이 한 번 더 묻고, 그래도 만들면 '확정 전' 표시를 남기고 만듦
                    raise RuntimeError(f"인쇄용 출고는 확정 뒤에만 — {int(회)}회는 아직 검수 중이에요 (확정은 관리자)")
                r = py(ROOT / "만들기" / "pdf_chulryeok.py", "화면용" if kind == "화면용" else "인쇄용", "--원고", q["원고"], "--판", ",".join(q.get("출력") or ["학생용", "교사용", "해설"]))   # 고른 책만 짬 (11/20)
                if r.returncode:
                    raise RuntimeError(r.stderr[-800:])
                rep = json.loads((ROOT / "_work" / "출력" / "마지막_출력.json").read_text(encoding="utf-8"))
                pans = q.get("출력") or ["학생용", "교사용", "해설"]
                if kind == "화면용":
                    files = [rep["화면용"][p]["파일"] for p in pans]
                else:
                    묶음 = rep["출고 묶음"]
                    files = [f"{묶음}/수능파이널_{p}_인쇄용.pdf" for p in pans] + [f"{묶음}/최종_기록.txt"]
                    if 확정전:
                        표시 = f"{묶음}/확정전_인쇄소에_보내지_말_것.txt"
                        (ROOT / 표시).write_text(f"확정 전 인쇄용 PDF — {int(회)}회 · 원고 {q.get('원고', '')} · {time.strftime('%Y-%m-%d %H:%M')}\n확정 (관리자) 뒤 다시 출고한 묶음만 인쇄소에 보냅니다.\n", encoding="utf-8")
                        files.append(표시)
                JOBS[jid].update(상태="끝", 파일=files, 검사=rep.get("검사"), **({"경고": "확정 전 출고예요 — 인쇄소에 보내지 마세요 (묶음에 표시 파일을 남겼어요)"} if 확정전 else {}))
            elif kind == "바뀐곳":
                전, 후 = q["전"], 단계
                if not (ROOT / "_work" / "교정" / 후 / "기록.json").exists():
                    raise RuntimeError(f"{후} 교정지를 먼저 만드세요")
                목록 = ROOT / "_work" / "교정" / 전 / "교정목록.json"
                r = py(ROOT / "만들기" / "gyojeong.py", "2교", "--전", f"_work/교정/{전}", "--후", f"_work/교정/{후}", *(["--목록", 목록.relative_to(ROOT).as_posix()] if 목록.exists() else []))
                out = {p: json.loads((ROOT / "_work" / "교정" / 후 / f"바뀐곳_{p}.json").read_text(encoding="utf-8")) for p in ("학생용", "교사용", "해설")}
                st = ROOT / "_work" / "교정" / 후 / "반영상태.json"
                JOBS[jid].update(상태="끝" if r.returncode == 0 else "멈춤", 바뀐곳=out, 반영상태=json.loads(st.read_text(encoding="utf-8")) if st.exists() else [], 파일=[f"_work/교정/{후}/{후}_교정지_{p}_바뀐곳.pdf" for p in out], 오류=r.stderr[-800:] if r.returncode else "")
        except Exception as e:
            JOBS[jid].update(상태="멈춤", 오류=str(e))
        모음 = q.get("모음") or ""                                       # PDF 출고 한 번 = 한 폴더 (11/20 명진: 교정 · 출력 폴더에 흩어져 뭘 봐야 할지 모름)
        if JOBS[jid].get("상태") == "끝" and re.fullmatch(r"\d{2}회_\d{8}-\d{6}", 모음):
            d = ROOT / "_work" / "PDF출고" / 모음; d.mkdir(parents=True, exist_ok=True)
            옮김 = []
            for f in JOBS[jid].get("파일") or []:
                if (ROOT / f).exists():
                    shutil.copy2(ROOT / f, d / pathlib.Path(f).name); 옮김.append(f"_work/PDF출고/{모음}/{pathlib.Path(f).name}")
            JOBS[jid]["파일"] = 옮김                                       # 원래 자리 (교정 · 출력) 는 그대로 — 다음 교정 · 바뀐 곳이 거기서 읽음
        if JOBS[jid].get("상태") == "멈춤":                               # 화면에 보일 '왜 안 됐는지' 한 줄
            err = (JOBS[jid].get("오류") or "").strip().splitlines()
            JOBS[jid]["까닭"] = next((l.strip() for l in reversed(err) if l.strip() and not l.startswith(" ")), "알 수 없음")[:300]
        JOBS[jid]["끝"] = time.strftime("%H:%M:%S")
    threading.Thread(target=work, daemon=True).start()
    return JOBS[jid]


def _edit(q):
    f = EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _kwon_hoe(q):
    K = json.loads((ROOT / "원고" / f"권_{q.get('권', '파이널')}.json").read_text(encoding="utf-8"))
    return next(r for r in K["회"] if r["회"] == int(q.get("회", "01")))


HWAK = ROOT / "_work" / "검수" / "확정.json"                             # 회차마다 확정 기록 {"<권>_<회>": {버전, 이름, 시각}} (2026-11-17)


def 확정상태(q):
    """검수 중 → 확정. 확정 = 그때 원고 버전에 붙음 — 새 버전이 오면 저절로 풀려 검수 중 (권 설정 › 회 › 버전)"""
    r = _kwon_hoe(q)
    v = r.get("버전", 1)
    c = (json.loads(HWAK.read_text(encoding="utf-8")) if HWAK.exists() else {}).get(f"{q.get('권', '파이널')}_{int(q.get('회', '01')):02d}")
    if c and c.get("버전") == v:
        return {"상태": "확정", "버전": v, "이름": c.get("이름"), "시각": c.get("시각")}
    out = {"상태": "검수 중", "버전": v}
    if c:
        out["풀림"] = f"v{c.get('버전')} 확정 뒤 새 원고 v{v} 가 와서 다시 검수 중"
    return out


def 확정하기(q):
    if q.get("역할") != "관리자":                                         # 권한 자리 — 지금은 화면 역할 고르기. 진짜 권한은 나중 백엔드 (회사 로그인)
        raise ValueError("확정은 관리자만 할 수 있어요")
    if 시연원고(q.get("원고")):
        raise ValueError("시연 모드 원고는 확정하지 않아요")
    key = f"{q.get('권', '파이널')}_{int(q.get('회', '01')):02d}"
    D = json.loads(HWAK.read_text(encoding="utf-8")) if HWAK.exists() else {}
    if q.get("풀기"):
        D.pop(key, None)
    else:
        D[key] = {"버전": _kwon_hoe(q).get("버전", 1), "이름": q.get("이름") or "", "시각": time.strftime("%Y-%m-%d %H:%M")}
    HWAK.parent.mkdir(parents=True, exist_ok=True)
    HWAK.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")
    return 확정상태(q)


def _sample_paths(q):                                                   # 그 회 원고팀 원고 (본문 · 해설 JSON) — 권 설정에서
    r = _kwon_hoe(q)["원고"]
    return str(ROOT / r["본문"]), str(ROOT / r["해설"])


def _orig_bb(q):                                                        # 권 설정이 가리키는 지금 원고 — BB DB 회는 DB 의 마지막 엔진 입력 (2026-11-24)
    import bbdb
    return bbdb.엔진입력(_kwon_hoe(q)) or f"_work/원고/BB_FINAL_{q.get('회', '01')}.json"


def 교정회차(q):                                                         # 교정 회차 — 화면 단추 없음 (2026-11-18). 넘긴 값 → 권 설정 › 회 › 교정회차 → '1교' (연구개발팀 · KPI 산출물 '1교 내지')
    if q.get("단계"):
        return q["단계"]
    try:
        return _kwon_hoe(q).get("교정회차") or "1교"
    except Exception:
        return "1교"


def 버전이름(q):                                                         # 화면 · 기록 · 교정지 슬러그 · 출고 기록 이름 = 교정 회차 + 원고 차례 (예: 1교 · FINAL-01 v2 (11/20))
    q = {**q, "단계": 교정회차(q)}
    try:
        r = _kwon_hoe(q)
    except Exception:
        return q.get("단계", "")
    날 = (r.get("받은날") or "")[5:].replace("-", "/")
    차례 = f"{r.get('회차', '')} v{r.get('버전', 1)}" + (f" ({날})" if 날 else "")
    return f"{q['단계']} · {차례}" if q.get("단계") else 차례


def 시연원고(path):                                                    # 시연 모드 원고인가 — _work/시연/ 아래 또는 BB 에 '시연' 표시
    if not path:
        return False
    if str(path).startswith("_work/시연/"):
        return True
    try:
        return bool(json.loads((ROOT / path).read_text(encoding="utf-8")).get("시연"))
    except Exception:
        return False


def _book_keys(q):                                                      # 이 책 6회 원고 (최신 버전) 에 쓰인 지문키
    f = ROOT / "_work" / "문제은행" / "실제.json"
    if not f.exists():
        return set()
    R = json.loads(f.read_text(encoding="utf-8"))
    return {r["지문키"] for L in R["회문항"].values() for r in L}


def _book_spares(q):                                                    # 이 책 어느 회든 한 번 쓴 예비 (편집 파일 바꿈) — 그 예비의 id · 지문키
    used = set()
    for f in EDIT.glob(f"{q.get('권', '파이널')}_*.json"):
        for b in (json.loads(f.read_text(encoding="utf-8")).get("바꿈") or {}).values():
            used.add(b); used.add(b.rsplit("-", 1)[-1])
    return used


def _build(q, swap, bank, wdir, out, 시연=False):
    """그 회 원고팀 원고(본문 · 해설 JSON) 에 swap {번호: id} 를 끼워 원고팀 꼴로 남기고 → 콘텐츠틀 입구 → BB"""
    import eunhaeng, suneung_ipgu as SI, json_bb
    본문p, 해설p = _sample_paths(q)
    A, H = (json.loads(pathlib.Path(x).read_text(encoding="utf-8")) for x in (본문p, 해설p))
    miss = [b for b in swap.values() if b not in bank]
    if miss:
        raise ValueError(f"은행에 없는 문항: {', '.join(miss)}")
    for n, bid in sorted(swap.items(), key=lambda t: int(t[0])):
        eunhaeng.put(A, H, n, bank[bid]["본문"], bank[bid]["해설"])
    hoe = q.get("회", "01")
    wd = ROOT / wdir; wd.mkdir(parents=True, exist_ok=True)
    tag = "시연" if 시연 else "FINAL"
    (wd / f"{tag}_{hoe}_본문.json").write_text(json.dumps(A, ensure_ascii=False, indent=1), encoding="utf-8")   # 바꾼 원고 = 원고팀 꼴 그대로 (돌려보낼 수 있게)
    (wd / f"{tag}_{hoe}_해설.json").write_text(json.dumps(H, ensure_ascii=False, indent=1), encoding="utf-8")
    P = SI.make(A, H, str(pathlib.Path(본문p).parent))
    warn = [w for w in P["경고"] if any(w.startswith(f"{n}번") for n in swap)]
    B = json_bb.to_bb(P)
    if _kwon_hoe(q).get("BB_DB"):                                       # BB DB 회: 데이터로 그린 도표 (DB 폴더) 를 엔진이 읽는 자리로
        import bbdb; bbdb.그림이음(B, _kwon_hoe(q)["BB_DB"])
    B["바꿈"] = {n: {"은행": bid, "출처": bank[bid]["출처"], "번호": bank[bid]["번호"], "종류": bank[bid]["종류"]} for n, bid in swap.items()}
    if 시연:
        B["시연"] = sorted(swap, key=int)
    (ROOT / out).write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
    return out, warn, B


def _교체반영(q, 문항=None, id=None):
    """문제 교체를 원고에 (문제 교체 창과 같은 길 — 원고팀 원고에 끼우고 입구부터). 문항=None 이면 지금 바꿈 그대로 다시 짬 (교정 반영 뒤)"""
    f = EDIT / f"{q.get('권', '파이널')}_{q.get('회', '01')}.json"
    E = _edit(q)
    swap = dict(E.get("바꿈") or {})
    if 문항 is not None:
        if id: swap[str(문항)] = id
        else: swap.pop(str(문항), None)
    bank = {}
    for g in (ROOT / "_work" / "문제은행_시연" / "시연.json", ROOT / "_work" / "문제은행" / "실제.json"):   # 시연: 교정자가 고른 후보는 수능 DX 시연 은행 (예비가 아직 없어서)
        if g.exists():
            G = json.loads(g.read_text(encoding="utf-8"))
            for L in (G.get("은행") or G.get("예비") or {}).values():
                for x in L: bank[x["id"]] = x
    out = _orig_bb(q)
    if swap:
        out, _, _ = _build(q, swap, bank, "_work/원고/편집", f"_work/원고/BB_FINAL_{q.get('회', '01')}_편집.json")
    E.update(원본원고=_orig_bb(q), 원고=out, 바꿈=swap, 저장=time.strftime("%Y-%m-%d %H:%M:%S"))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding="utf-8")
    return E


def 협업(q):
    """교정 협업 (시연 2026-11-25, 만들기/hyeobeop.py) — 일: 읽기 · 초기화 · 올리기 · 제출 · 본쪽 · 반영 · 반영안함 · 되돌리기 · 메모확인 · 단계확정 · 최종확정 · 함께"""
    import hyeobeop as H
    권, 회 = q.get("권", "파이널"), q.get("회", "01")
    qq = {"권": 권, "회": 회}
    일, 누가 = q.get("일", "읽기"), q.get("누가") or ""
    관리자 = next((u for u in H.사용자들 if u["이름"] == 누가), {}).get("역할") == "관리자"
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
            bank = json.loads((ROOT / "_work" / "문제은행_시연" / "시연.json").read_text(encoding="utf-8"))["은행"]
            x = next((x for L in bank.values() for x in L if x["id"] == q["은행"]), {})
            q["출처"] = f"{re.sub(r' 학력평가.*| 시험지', '', x.get('출처', ''))} · {x.get('번호', '')}번" if x else q["은행"]
        새 = H.교정올리기(D, 누가, q)
        H.쓰기(D, 권, 회)
        return {"올림": 새, **_협업보기(H, D, qq, 누가)}
    if 일 == "제출":
        n = H.제출(D, 누가); H.쓰기(D, 권, 회)
        return {"제출": n, **_협업보기(H, D, qq, 누가)}
    if 일 == "원문":                                                     # 교정 한 줄의 원고 JSON 원문 (내 작업 딱지 → 팝업, 11/25 명진) — 수정은 바뀐 곳 표시, 교체는 바꿔 넣는 문항 JSON
        c = next((c for c in D["교정"] if c["id"] == q.get("id")), None)
        if not c: raise ValueError("그 교정을 찾지 못했어요")
        J = lambda o: json.dumps(o, ensure_ascii=False, indent=1)
        if c["종류"] == "교체":
            bank = {}
            for g in (ROOT / "_work" / "문제은행_시연" / "시연.json", ROOT / "_work" / "문제은행" / "실제.json"):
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
    if 일 == "반영안함":
        한 = H.반영안함(D, set(q.get("ids") or []), 누가, q.get("사유") or ""); H.쓰기(D, 권, 회)
        return {"반영안함": 한, **_협업보기(H, D, qq, 누가)}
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
        v = _협업보기(H, D, qq, 누가)
        if v["요약"]["승인대기"]: raise ValueError(f"승인 대기가 {v['요약']['승인대기']}개 남았어요 — 모두 승인 · 반영 안 함 · 확인한 뒤 확정해요")
        if H.지금단계(D) == "최종": raise ValueError("최종 확정은 [최종 확정] 으로")
        한 = H.단계확정(D, 누가); H.쓰기(D, 권, 회)
        return {"확정": 한, **_협업보기(H, D, qq, 누가)}
    if 일 == "최종확정":
        if H.지금단계(D) != "최종": raise ValueError("3교 확정 뒤에 최종 확정해요")
        v = _협업보기(H, D, qq, 누가)
        if v["요약"]["승인대기"]: raise ValueError(f"승인 대기가 {v['요약']['승인대기']}개 남았어요 — 먼저 승인 · 반영 안 함 · 확인해요")
        H.단계확정(D, 누가); H.쓰기(D, 권, 회)
        확정하기({**qq, "역할": "관리자", "이름": 누가})                   # 인쇄용 출고 게이트 (기존 확정) 도 같이
        return {"확정": "최종", **_협업보기(H, D, qq, 누가)}
    return _협업보기(H, D, qq, 누가)


def _협업보기(H, D, q, 누가):
    E = _edit(q)
    메모들 = [{"id": k, **m} for k, m in (E.get("메모") or {}).items() if not m.get("지움")]
    교정 = [c for c in D["교정"] if c.get("제출") or c["누가"] == 누가]
    for c in 교정: c = {k: v for k, v in c.items() if k not in ("전체전", "전체후")}
    출고 = {}
    f = ROOT / "_work" / "출력" / "마지막_출력.json"                       # 최종 단계 점검 — 마지막 출고 기록 (넘치는 쪽 · 판 검사 · 서체)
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


def edit_api(path, q):
    if path == "/api/협업":
        return 협업(q)
    if path == "/api/원고넣기" and q.get("새형식"):                     # 원고팀 새 형식 (본문 · 해설) → 그 회 BB DB 새로 · 권 설정 이음 (2026-11-24)
        import bbdb, suneung_sae as SS
        N = q["새형식"]; A, H = N.get("본문"), N.get("해설")
        if not (SS.is_new(A) and SS.is_new(H)):
            raise ValueError("원고팀 새 형식 (set · items) 본문 · 해설 두 파일이 아니에요")
        if A.get("set") != H.get("set"):
            raise ValueError(f"본문 ({A.get('set')}) 과 해설 ({H.get('set')}) 회차가 달라요")
        K = json.loads((ROOT / "원고" / f"권_{q.get('권', '파이널')}.json").read_text(encoding="utf-8"))
        r = next((x for x in K["회"] if x.get("회차") == A.get("set")), None)
        if not r:
            raise ValueError(f"권 설정에 {A.get('set')} 회가 없어요")
        up = ROOT / "_work" / "원고" / "올림" / time.strftime("%m%d_%H%M%S"); up.mkdir(parents=True, exist_ok=True)
        ps = []
        for k, d in (("본문", A), ("해설", H)):
            p = up / f"{A['set']}_{k}.json"; p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"); ps.append(str(p))
        회차, 엔진입력 = bbdb.넣기(*ps)
        dbr = f"_work/BB_DB/{회차}"
        r.update({"원고": {"본문": f"{dbr}/옮김_본문.json", "해설": f"{dbr}/옮김_해설.json"}, "약속": None, "엔진입력": 엔진입력, "BB_DB": 회차,
                  "상태": f"원고팀 새 형식 · BB DB ({time.strftime('%Y-%m-%d')})", "버전": int(r.get("버전") or 0) + 1, "받은날": time.strftime("%Y-%m-%d")})
        (ROOT / "원고" / f"권_{q.get('권', '파이널')}.json").write_text(json.dumps(K, ensure_ascii=False, indent=1), encoding="utf-8")
        B = json.loads((ROOT / 엔진입력).read_text(encoding="utf-8"))
        f = EDIT / f"{q.get('권', '파이널')}_{r['회']:02d}.json"           # 새 원고 = 교체 풀림 (교체는 옛 원고 기준)
        if f.exists():
            E = json.loads(f.read_text(encoding="utf-8")); E.update(원고=엔진입력, 바꿈={}); f.write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding="utf-8")
        return {"원고": 엔진입력, "문항": len(B["items"]), "회차": 회차, "버전": r["버전"], "회들": K["회"], "경고": (B.get("BB_DB") or {}).get("경고", [])}
    if path == "/api/원고넣기":                                          # 원고 JSON (BB 꼴) — 검사 후 _work/원고/올림/
        B = q["내용"]
        if not isinstance(B, dict) or not isinstance(B.get("items"), list) or not B["items"]:
            raise ValueError("원고 JSON 꼴이 아닙니다 (items 가 없음)")
        name = pathlib.Path(q.get("이름") or "원고.json").name
        dst = ROOT / "_work" / "원고" / "올림" / f"{time.strftime('%m%d_%H%M%S')}_{name}"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(B, ensure_ascii=False), encoding="utf-8")
        return {"원고": dst.relative_to(ROOT).as_posix(), "문항": len(B["items"]), "회": B.get("set")}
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
        if not E.get("원고") or 시연원고(E.get("원고")) or not (ROOT / E["원고"]).exists():   # 저장된 원고 파일이 없어졌으면 (지운 시험 버전 등) 권 설정 엔진 입력으로 (2026-11-24)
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
                B = json.loads((ROOT / (E.get("원고") if E.get("원고") and not 시연원고(E.get("원고")) else _orig_bb({"권": 권, "회": 회}))).read_text(encoding="utf-8"))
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
        rf = ROOT / "_work" / "문제은행" / "실제.json"
        if rf.exists():
            R = json.loads(rf.read_text(encoding="utf-8"))
            for 회차, info in R.get("회원고", {}).items():
                v = info["버전들"][-1]
                비교 = next((c for c in reversed(R.get("비교", [])) if c.get("회차") == 회차 and c.get("후") == f"v{v['버전']}"), {})   # 원고 두 버전 문항 단위 비교 (만들기/eunhaeng.py diff — 지문 · 선지 · 정답 · 해설)
                원고.append({"회": f"{int(re.sub(r'[^0-9]', '', 회차) or 1):02d}", "회차": 회차, "버전": v["버전"], "받은날": v["받은날"], "문항": v.get("문항"), "바뀐 번호": v.get("바뀐 번호") or [],
                           "바뀐 문항": 비교.get("목록") or [{"번호": n, "바뀜": []} for n in v.get("바뀐 번호") or []]})
        K = json.loads((ROOT / "원고" / f"권_{권}.json").read_text(encoding="utf-8"))
        for r in K["회"]:                                                # BB DB 회 = 권 설정 (원고팀 새 형식 — 문제은행 회원고 기록 밖, 2026-11-24)
            if not r.get("BB_DB"): continue
            try: n = len(json.loads((ROOT / _orig_bb({"권": 권, "회": r["회"]})).read_text(encoding="utf-8"))["items"])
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
        return 확정하기(q)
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
        return {"파일": f.relative_to(ROOT).as_posix(), "저장": rec["저장"]}
    if path == "/api/작업목록":                                          # 홈 '이어서 작업하기' — 저장된 편집 (_work/편집/<권>_<회>.json)
        out = []
        for f in sorted(EDIT.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            d = json.loads(f.read_text(encoding="utf-8"))
            out.append({"권": d.get("권"), "회": d.get("회"), "교재명": d.get("교재명"), "단계": d.get("단계"), "저장": d.get("저장")})
        return out
    if path == "/api/은행":                                              # 문제 변경 후보 — 실제: 그 번호 예비 문항 (원고팀 JSON) · 시연 모드: 시연 은행 (수능 DX) 같은 유형
        word = (q.get("찾기") or "").lower()
        if q.get("시연"):
            f = ROOT / "_work" / "문제은행_시연" / "시연.json"
            if not f.exists():
                return {"없음": "시연 은행이 없습니다 — python3 만들기/eunhaeng.py --시연", "목록": []}
            L = json.loads(f.read_text(encoding="utf-8"))["은행"].get(q.get("유형코드") or "", [])
            used = _book_keys(q)
        else:
            f = ROOT / "_work" / "문제은행" / "실제.json"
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
        R = json.loads((ROOT / "_work" / "문제은행" / "실제.json").read_text(encoding="utf-8")) if swap else {"예비": {}}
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
        D = json.loads((ROOT / "_work" / "문제은행_시연" / "시연.json").read_text(encoding="utf-8"))["은행"]
        bank = {x["id"]: x for L in D.values() for x in L}
        hoe = q.get("회", "01")
        out, warn, B = _build(q, swap, bank, "_work/시연", f"_work/시연/BB_시연_{hoe}.json", 시연=True)
        return {"원고": out, "바꿈": swap, "경고": warn}
    if path == "/api/일":
        return run_job(q["종류"], q)
    if path == "/api/일상태":
        return JOBS.get(q["번호"], {"상태": "없음"})
    if path == "/api/교정목록":                                          # 그 단계 교정 목록 (+ 다음 단계 반영 상태)
        f = ROOT / "_work" / "교정" / q["단계"] / "교정목록.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    if path == "/api/폴더열기":                                          # 만든 PDF 폴더를 Finder 로 (이 컴퓨터에서만 — 127.0.0.1)
        p = (ROOT / q["경로"]).resolve()
        if ROOT.resolve() not in p.parents:
            raise ValueError("이 폴더 밖")
        if os.name == "nt":                                              # 윈도 = 탐색기 (2026-11-23)
            subprocess.run(["explorer", "/select,", str(p)] if p.is_file() else ["explorer", str(p)])
        else:
            subprocess.run(["open", "-R", str(p)] if p.is_file() else ["open", str(p)])
        return {"열림": p.relative_to(ROOT).as_posix()}
    if path == "/api/편집기록":                                          # 메모(M-) · 문제 변경(B-) → 그 단계 교정 목록 (13번과 같은 번호 체계). 옛 손보기 S- 줄은 지움
        d = ROOT / "_work" / "교정" / pathlib.Path(q["단계"]).name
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
        f = ROOT / "_work" / "교정" / q["단계"] / "교정목록.json"
        rows = json.loads(f.read_text(encoding="utf-8"))
        for r in rows:
            if r["번호"] == q["번호"]:
                for k in ("나누기(확정)", "상태", "메모"):
                    if k in q: r[k] = q[k]
        f.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return rows
    return None


def upload_pdf(handler):
    """주석 PDF 넣기 — 몸통 = PDF 바이트, 머리 X-Stage · X-Name (URL 인코딩 — 머리 이름은 영문만 됨) → _work/교정/<단계>/<이름> → 교정 목록"""
    n = int(handler.headers.get("Content-Length") or 0)
    data = handler.rfile.read(n)
    if not data.startswith(b"%PDF"):
        raise ValueError("PDF 가 아닙니다")
    단계 = pathlib.Path(urllib.parse.unquote(handler.headers.get("X-Stage") or "1교")).name
    name = pathlib.Path(urllib.parse.unquote(handler.headers.get("X-Name") or "주석.pdf")).name
    if not name.endswith("_주석.pdf"):
        name = name[:-4] + "_주석.pdf"
    d = ROOT / "_work" / "교정" / 단계
    if not (d / "기록.json").exists():
        raise ValueError(f"{단계} 교정지가 없습니다 — 교정지 PDF 를 먼저")
    (d / name).write_bytes(data)
    pdfs = sorted(p.relative_to(ROOT).as_posix() for p in d.glob("*_주석.pdf"))
    r = subprocess.run([sys.executable, str(ROOT / "만들기" / "gyojeong.py"), "목록", *pdfs], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())
    if r.returncode:
        raise RuntimeError(r.stderr[-600:])
    return {"넣음": name, "주석PDF": pdfs, "목록": json.loads((d / "교정목록.json").read_text(encoding="utf-8"))}


조판결과 = {}                                                        # 열쇠 → 조판 결과 (--pdf 한 번 찍기)


class Quiet(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")                 # 고친 기본 세팅을 바로 읽게
        super().end_headers()

    def _json(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_POST(self):                                                 # 이 컴퓨터(127.0.0.1)에서만 — 로그인 · 권한은 나중 단계 (문서/기본세팅_안내.md)
        try:
            if urllib.parse.unquote(self.path) == "/api/주석":
                return self._json(200, upload_pdf(self))
            n = int(self.headers.get("Content-Length") or 0)
            q = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            path = urllib.parse.unquote(self.path)
            if path.startswith("/api/조판결과"):                            # --pdf: 조판 화면이 짠 결과 (쪽 · 경고) 를 보내 둠 → 크롬을 한 번만 띄움 (2026-11-19 — 전엔 결과 읽기 · PDF 찍기로 두 번 짬)
                열쇠 = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("열쇠", [""])[0]
                조판결과[urllib.parse.unquote(열쇠)] = q
                return self._json(200, {"됨": True})
            # 권한 자리 (2026-11-17): /api/적용 · /api/되돌리기 는 관리자만 — 지금은 화면에서만 막음. 백엔드 (회사 로그인) 를 붙일 때 여기서 사용자 역할 확인
            if path == "/api/적용":
                return self._json(200, apply_changes(q["바꿈"]))
            if path == "/api/되돌리기":
                log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
                rec = next(r for r in log if r.get("번호") == q["번호"])
                inv = [{"파일": c["파일"], "경로": c["경로"], "전": c["후"], "후": c.get("전")} for c in reversed(rec["_바꿈"])]
                return self._json(200, apply_changes(inv, "되돌리기", rec["번호"]))
            if path == "/api/서체비교":
                return self._json(200, 서체비교(q))
            if path == "/api/피그마판":                               # 피그마 판 내보내기 파일 (엔진용_디자인시스템판_<덩>.json) → 검사 + 바꿀 칸 (figma_pan_import --바꿈) · 적용 = 아래 apply_changes (변경 기록 · 되돌리기 · template_build 같은 길)
                X = q["내용"]
                if X.get("꼴") != "수능파이널-디자인시스템판-내보내기/2" or X.get("덩어리") not in ("본문", "해설"):
                    raise ValueError("피그마 판 [엔진으로 내보내기] 파일이 아니에요 (엔진용_디자인시스템판_본문 · 해설.json)")
                f = ROOT / "_work" / "피그마판" / f"받은_{X['덩어리']}.json"; f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(X, ensure_ascii=False), encoding="utf-8")
                r = subprocess.run([sys.executable, str(ROOT / "만들기" / "figma_pan_import.py"), str(f), "--바꿈"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8(), cwd=ROOT)
                if r.returncode:
                    raise RuntimeError(r.stderr[-600:])
                j = json.loads(r.stdout)
                if q.get("적용"):
                    if j["막힘"]:
                        raise ValueError("이름 안 맞음 · 직접 값 · 확인 필요 서체가 있어 반영 안 함")
                    res = apply_changes(j["바꿈"], "피그마 판") if j["바꿈"] else None
                    sys.path.insert(0, str(ROOT / "만들기")); import jeongbon
                    jeongbon.반영됨("피그마 판 (교재 시스템)", X["덩어리"])          # 바뀐 칸이 없어도 — 이 반영부터 피그마가 정본 (2026-11-23)
                    return self._json(200, {**j, "적용": res, "정본": "피그마"})
                return self._json(200, j)
            if path == "/api/기록":
                return self._json(200, json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else [])
            if path == "/api/줄대조":                                 # 세트로 문제지를 찍어 영어 줄 % (1분쯤)
                sid = q.get("세트", "B"); out = str(ROOT / "_work" / "조판" / f"시트_{sid}.pdf")
                r = subprocess.run([sys.executable, str(ROOT / "편집기" / "serve.py"), "--pdf", "문제지", out, "--세트", sid, "--원고", "_work/원고/BB_SYNC_01.json"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())
                j = subprocess.run([sys.executable, str(ROOT / "도구" / "juldaejo.py"), "문제지", out, "6", "2", "13"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())
                return self._json(200, {"세트": sid, "결과": json.loads(r.stdout or "{}"), "줄": j.stdout.strip().splitlines()[-1] if j.stdout.strip() else ""})
            r = edit_api(path, q)
            if r is not None:
                return self._json(200, r)
            return self._json(404, {"오류": "없는 창구"})
        except Exception as e:
            return self._json(400, {"오류": str(e)})


def serve(port=PORT):
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", port), Quiet)
    except OSError:                                                    # 이미 켜진 이 폴더 서버(8802)가 있으면 그것을 씀
        return None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", nargs=2, metavar=("판", "결과.pdf"))
    ap.add_argument("--회", default="01")
    ap.add_argument("--짜기", default="")
    ap.add_argument("--좁힘", default="")
    ap.add_argument("--늘림", default="")
    ap.add_argument("--세트", default="")
    ap.add_argument("--서체법칙", default="", help="원본 = 항목마다 따로 정한 서체를 풀고 세트 규칙대로 (서체 비교)")
    ap.add_argument("--서체자리", action="store_true", help="본문 시작 쪽 글마다 서체 파일 · 자리 (서체 비교 마우스 풍선)")
    ap.add_argument("--교사", action="store_true", help="교사용 켜기 (정답 체크)")
    ap.add_argument("--빠른정답", action="store_true", help="해설 끝에 빠른 정답 쪽 (책 마지막 회가 아니어도 — 시험용)")
    ap.add_argument("--원고", default="", help="원고 JSON (폴더 기준 경로) — 2교 등")
    ap.add_argument("--해설시작", default="", help="해설 첫 쪽 번호 (별책 — 회마다 이어서)")
    ap.add_argument("--본문쪽", default="", help="해설 회 머리 「본문 p.N」 — 그 회가 본책에서 시작하는 쪽 (2026-11-20)")
    ap.add_argument("--시작쪽", default="", help="OMR 판: 첫 쪽 번호 (책 쪽 — 앞면은 늘 홀수 쪽, 2026-12-02)")
    ap.add_argument("--장수", default="", help="OMR 판: 몇 장 (기본 = 권 설정 회 수)")
    a = ap.parse_args()
    if not a.pdf:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), Quiet)
        print(f"http://127.0.0.1:{PORT}/편집기/조판.html?판=문제지", flush=True)
        srv.serve_forever()
    판, out = a.pdf
    chrome = find_chrome()
    if not chrome:
        raise SystemExit("크롬을 찾지 못했습니다")
    srv = serve(0)                                                     # --pdf = 빈 포트에 제 서버 (조판 결과를 이 프로그램이 받게 — 8802 화면 서버와 따로, 2026-11-19)
    port = srv.server_address[1] if srv else PORT
    url = f"http://127.0.0.1:{port}/" + urllib.parse.quote(f"편집기/조판.html") + "?" + urllib.parse.urlencode({"판": 판, "회": a.회, **({"짜기": a.짜기} if a.짜기 else {}), **({"좁힘": a.좁힘} if a.좁힘 else {}), **({"늘림": a.늘림} if a.늘림 else {}), **({"세트": a.세트} if a.세트 else {}), **({"서체법칙": a.서체법칙} if a.서체법칙 else {}), **({"교사": "1"} if a.교사 else {}), **({"빠른정답": "1"} if a.빠른정답 else {}), **({"원고": a.원고.replace(os.sep, "/")} if a.원고 else {}), **({"해설시작": a.해설시작} if a.해설시작 else {}), **({"본문쪽": a.본문쪽} if a.본문쪽 else {}), **({"시작쪽": a.시작쪽} if a.시작쪽 else {}), **({"장수": a.장수} if a.장수 else {}), **({"포맷": os.environ["NB_FORMAT"]} if os.environ.get("NB_FORMAT") else {})})   # 포맷 = 환경 NB_FORMAT (없으면 권 설정 포맷)
    if a.서체자리: url += "&서체자리=1"
    stamp = f"{int(time.time() * 1000)}_{os.getpid()}"   # 함께 찍을 때 크롬 프로필 폴더가 겹치지 않게 (2026-11-16)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    url += "&" + urllib.parse.urlencode({"결과열쇠": stamp})             # 조판 화면이 결과를 서버에 보냄 → 크롬 한 번 (PDF 찍기) 으로 결과까지 (2026-11-19 — 해설 93 초의 절반이 두 번째 짜기)
    ok, err = chrome_pdf(chrome, url, os.path.abspath(out), stamp)
    res = 조판결과.pop(stamp, None)
    if res is None: res = chrome_result(chrome, url, stamp + "r")      # 결과가 안 왔으면 예전처럼 한 번 더 (안전장치)
    res["pdf"] = out if ok else None
    v = 크롬버전(chrome)
    if v: res["크롬"] = re.sub(r"/[\d.]+$", "/" + v, res.get("크롬") or "Chrome/") if "/" in (res.get("크롬") or "/") else v   # 브라우저가 알려 준 이름 + 전체 버전
    if not ok:
        res["pdf오류"] = err
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
