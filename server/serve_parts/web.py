"""serve.py 조각 — HTTP 처리 (파일 보여 주기 · POST 받기 · PDF 올림) · 서버 켜기. tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""
import serve_parts.common  # noqa — sys.path (만들기) 를 먼저
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
from serve_parts.common import LOG, PORT, ROOT, UTF8, 조판결과
from serve_parts.design import apply_changes, 서체비교
from serve_parts.api import edit_api
from serve_parts import activity                                 # 활동 기록 (12/7)


def _디자인가능(q):
    """12/8 디자인 값 반영 · 되돌리기 · 피그마 판 적용 = PM/팀장 (관리자 · 최고관리자) · 디자이너만 — users.json 역할로 확인 (화면 header.js '디자인가능' 과 같게).
    누가 = 화면이 실어 보낸 이름 (_누가) · 켜기 파일로 이름을 고정한 PC (NE_USER) 면 그 이름만"""
    import hyeobeop as H
    누가 = activity.누구(q)
    고정 = os.environ.get("NE_USER", "").strip()
    역할 = next((u for u in H.사용자들 if u["이름"] == 누가), {}).get("역할")
    if not 누가 or (고정 and 누가 != 고정) or 역할 not in ("관리자", "디자이너"):
        raise ValueError("디자인 값 반영 · 되돌리기는 PM/팀장 · 디자이너만 할 수 있어요")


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
    d = ne_paths.P("_work") / "교정" / 단계
    if not (d / "기록.json").exists():
        raise ValueError(f"{단계} 교정지가 없습니다 — 교정지 PDF 를 먼저")
    (d / name).write_bytes(data)
    pdfs = sorted(ne_paths.rel(p) for p in d.glob("*_주석.pdf"))
    r = subprocess.run([sys.executable, str(ne_paths.P("만들기") / "gyojeong.py"), "목록", *pdfs], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())
    if r.returncode:
        raise RuntimeError(r.stderr[-600:])
    return {"넣음": name, "주석PDF": pdfs, "목록": json.loads((d / "교정목록.json").read_text(encoding="utf-8"))}


# 옛 주소 (2026-11-30 — 넘기기만 하던 화면 파일을 지우고 서버가 넘김. tools/refactor/적용.py)
_옛주소 = {"/편집기/홈.html": "my-work.html", "/편집기/검수.html": "my-work.html", "/편집기/교재목록.html": "칸"}
# 2026-12-02 화면 주소 영문 — /편집기/<한글>.html → /editor/<영문>.html (즐겨찾기 · 옛 링크). /편집기/ 아래 부품 (ui · 엔진 · 포맷) 은 그대로 열림 (ne_paths 표)
_옛화면 = {"교재.html": "books.html", "시리즈.html": "series.html", "권편집기.html": "book-editor.html", "내작업.html": "my-work.html",
          "조판.html": "typeset.html", "시스템시트.html": "design-system.html", "틀관리.html": "templates.html", "관리자.html": "admin-settings.html",
          "피그마판_미리보기.html": "figma-preview.html"}                       # 12/7 dev-mj 새 화면 (디자이너 도구 — 피그마 플러그인 판 미리 보기)
_옛주소.update({"/편집기/" + a: b for a, b in _옛화면.items()})
_옛주소.update({"/편집기/" + b: b for b in _옛화면.values()})              # /편집기/books.html 처럼 앞만 옛것


def 옛주소(path):
    u = urllib.parse.urlsplit(path)
    새 = _옛주소.get(urllib.parse.unquote(u.path))
    if not 새:
        return None
    if 새 == "칸":
        칸 = urllib.parse.parse_qs(u.query).get("field", [""])[0]                # 12/7 주소 키 영문 (?field=)
        return urllib.parse.quote("/editor/series.html") + "?" + urllib.parse.urlencode({"field": 칸}) if 칸 else urllib.parse.quote("/editor/books.html")
    return urllib.parse.quote("/editor/" + 새) + ("?" + u.query if u.query else "")


class Quiet(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def send_head(self):                                             # 옛 주소 → 새 주소 (GET · HEAD)
        새 = 옛주소(self.path)
        if 새:
            self.send_response(302); self.send_header("Location", 새); self.end_headers()
            return None
        return super().send_head()

    def translate_path(self, path):                                  # 주소 (논리 경로) → 실제 폴더 (만들기/ne_paths.py — _work 를 밖에 둘 때)
        return ne_paths.real(super().translate_path(path))

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")                 # 고친 기본 세팅을 바로 읽게
        super().end_headers()

    def _json(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):                                                  # 12/9 GET /api/claude-run (?check=1 · ?id=) — 나머지는 파일 (send_head)
        u = urllib.parse.urlsplit(self.path)
        if urllib.parse.unquote(u.path) == "/api/claude-run":
            from serve_parts import claude_run
            try:
                return self._json(200, claude_run.GET(self, urllib.parse.parse_qs(u.query)))
            except Exception as e:
                return self._json(400, {"오류": str(e)})
        return super().do_GET()

    def do_POST(self):                                                 # 이 컴퓨터(127.0.0.1)에서만 — 로그인 · 권한은 나중 단계 (문서/기본세팅_안내.md)
        try:
            if urllib.parse.unquote(self.path) == "/api/annot":
                return self._json(200, upload_pdf(self))
            n = int(self.headers.get("Content-Length") or 0)
            q = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            path = urllib.parse.unquote(self.path)
            if path.startswith("/api/typeset-result"):                            # --pdf: 조판 화면이 짠 결과 (쪽 · 경고) 를 보내 둠 → 크롬을 한 번만 띄움 (2026-11-19 — 전엔 결과 읽기 · PDF 찍기로 두 번 짬)
                열쇠 = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("key", [""])[0]
                조판결과[urllib.parse.unquote(열쇠)] = q
                return self._json(200, {"됨": True})
            # 권한 자리 (2026-11-17): /api/apply · /api/revert 는 관리자만 — 12/8 코드리뷰: 서버도 확인 (users.json 역할 관리자 · 디자이너 = 화면 '디자인가능' 과 같게). 진짜 권한은 회사 로그인을 붙일 때
            if path in ("/api/apply", "/api/revert") or (path == "/api/figma-pan" and q.get("적용")):
                _디자인가능(q)
            if path == "/api/apply":
                r = apply_changes(q["바꿈"])
                activity.남기기("디자인", activity.누구(q), f"디자인 값 반영 — 바뀐 칸 {len(q['바꿈'])}", q.get("권", ""))   # 활동 기록 (12/7)
                return self._json(200, r)
            if path == "/api/revert":
                log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []
                rec = next(r for r in log if r.get("번호") == q["번호"])
                inv = [{"파일": c["파일"], "경로": c["경로"], "전": c["후"], "후": c.get("전")} for c in reversed(rec["_바꿈"])]
                r = apply_changes(inv, "되돌리기", rec["번호"])
                activity.남기기("디자인", activity.누구(q), f"디자인 되돌리기 — 변경 #{rec['번호']}", q.get("권", ""))
                return self._json(200, r)
            if path == "/api/font-compare":
                return self._json(200, 서체비교(q))
            if path == "/api/figma-pan":                               # 피그마 판 내보내기 파일 (엔진용_디자인시스템판_<덩>.json) → 검사 + 바꿀 칸 (figma_pan_import --바꿈) · 적용 = 아래 apply_changes (변경 기록 · 되돌리기 · template_build 같은 길)
                X = q["내용"]
                if X.get("꼴") != "수능파이널-디자인시스템판-내보내기/2" or X.get("덩어리") not in ("본문", "해설"):
                    raise ValueError("피그마 판 [엔진으로 내보내기] 파일이 아니에요 (엔진용_디자인시스템판_본문 · 해설.json)")
                f = ne_paths.P("_work") / "피그마판" / f"받은_{X['덩어리']}.json"; f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(X, ensure_ascii=False), encoding="utf-8")
                r = subprocess.run([sys.executable, str(ne_paths.P("만들기") / "figma_pan_import.py"), str(f), "--바꿈"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8(), cwd=ROOT)
                if r.returncode:
                    raise RuntimeError(r.stderr[-600:])
                j = json.loads(r.stdout)
                if q.get("적용"):
                    if j["막힘"]:
                        raise ValueError("이름 안 맞음 · 직접 값 · 확인 필요 서체가 있어 반영 안 함")
                    res = apply_changes(j["바꿈"], "피그마 판") if j["바꿈"] else None
                    sys.path.insert(0, str(ne_paths.P("만들기"))); import jeongbon
                    jeongbon.반영됨("피그마 판 (교재 시스템)", X["덩어리"])          # 바뀐 칸이 없어도 — 이 반영부터 피그마가 정본 (2026-11-23)
                    activity.남기기("디자인", activity.누구(q), f"디자인 반영 — 피그마 판 ({X['덩어리']}) · 바뀐 칸 {len(j['바꿈'])}", q.get("권", ""))
                    return self._json(200, {**j, "적용": res, "정본": "피그마"})
                return self._json(200, j)
            if path == "/api/claude-run":                              # 12/9 교정 화면 [Claude로 맞추기] — 이 PC 의 Claude Code 를 뒤에서 (serve_parts/claude_run.py)
                from serve_parts import claude_run
                return self._json(200, claude_run.시작(q, self))
            if path == "/api/log":
                return self._json(200, json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else [])
            if path == "/api/line-diff":                                 # 세트로 문제지를 찍어 영어 줄 % (1분쯤)
                sid = q.get("세트", "B"); out = str(ne_paths.P("_work") / "조판" / f"시트_{sid}.pdf")
                r = subprocess.run([sys.executable, str(ne_paths.P("편집기", "serve.py")), "--pdf", "문제지", out, "--세트", sid, "--원고", "_work/원고/BB_SYNC_01.json"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())
                j = subprocess.run([sys.executable, str(ne_paths.P("도구") / "juldaejo.py"), "문제지", out, "6", "2", "13"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())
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
