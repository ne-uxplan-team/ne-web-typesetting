#!/usr/bin/env python3
"""Render 목업 서버 — 명진님 프로토타입 (2026-11-25 zip) 의 편집기/serve.py 를 고치지 않고 불러와 바깥에서 열리게만 한다.

- 주소: Render = 0.0.0.0 · 로컬 = 127.0.0.1 · 사내망 = 환경 변수 NE_HOST=0.0.0.0 (12/9) · 포트 = 환경 변수 PORT (Render 가 줌, 없으면 10000)
- '/' → 첫 화면 (/login → /editor/books.html)
- PDF: Render 는 끔 (크롬 · 고스트스크립트 없음 — 막고 안내 글만). 로컬은 크롬이 있으면 켬 (2026-12-02)
- 교정툴 서버 (proofing/, 8780) 도 같이 켬 (2026-12-02 로컬 · 12/9 Render 도 — Render 는 /proof/… 로 넘겨 줌)
- Render 만 (12/9): 서체 띠 안 띄움 · 사용자 추가 · 시연 초기화 막음 · 원고 파일이 없는 회 (2회) 는 '원고 없음' 으로
- 서체 파일은 브라우저가 저장해 두게 (serve.py 는 모든 파일에 no-store → 글자 범위마다 같은 서체를 다시 받아 메모리가 모자람)
- 저장은 서버 디스크 (_work/) — 서버가 다시 켜지면 처음 상태로 (목업이라 괜찮음)
- 파일은 화면이 읽는 것만 내보냄 (아래 '내보낼_파일'). serve.py 는 저장소 폴더 전체를 보여 주므로
  (127.0.0.1 전용이라 괜찮았음) 바깥에 열 때는 소스 · 문서 · 받은 원고 · 협업 · 편집 기록 · 폴더 목록을 막음 (2026-11-30)
- 감싸는 층 (2026-12-01, docs/구조.md): 로그인 · 권한 화면
  · 짧은 주소 /login · /account · /admin/users · /admin/activity · /no-access · /proofing → app/pages/*.html, /web/… → app/ui/ 의 js · css · json
  · 명진님 화면 (/editor/*.html → app/pages/) 에는 /web/header-addon.js 를 끼워 넣음 (GNB '관리' · 이름 칩 내 계정 · 로그아웃)
- 2026-12-02 역할별 구조로 옮김 (serve_render.py → server/render.py). 같은 날 화면 주소 영문 (/편집기/교재.html → /editor/books.html, 옛 주소는 302). 데이터 주소 (/포맷/… · /원고/…) 는 그대로 —
  주소 → 실제 폴더는 pipeline/ne_paths.py 표가 정함
"""
import io, os, re, sys, pathlib, posixpath, importlib.util, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parent.parent                # 저장소 뿌리 (server/ 의 부모, 2026-12-02 serve_render.py → server/render.py)
spec = importlib.util.spec_from_file_location("serve", ROOT / "server" / "serve.py")
serve = importlib.util.module_from_spec(spec)
sys.argv = sys.argv[:1]
spec.loader.exec_module(serve)                            # 불러오기만 — serve.py 의 main 은 돌지 않음

PORT = int(os.environ.get("PORT", "10000"))
RENDER = bool(os.environ.get("RENDER"))                   # Render 가 RENDER=true 를 줌 — 없으면 이 PC (로컬)
첫화면 = "/login"                                       # 로그인부터 (12/2) — 들어가면 /editor/books.html (app/pages/login.html)
서체끝 = (".ttf", ".otf", ".woff", ".woff2")
# PDF (2026-12-02): 크롬이 있으면 (로컬) PDF 창구를 열고, 없으면 (Render) 막고 안내만.
# 폴더 열기 (12/7): Render 만 막음 — 서버 컴퓨터의 탐색기를 여는 일이라 바깥 서버에선 뜻이 없음. 이 PC (로컬) 에서는 엶
크롬 = None if RENDER else serve.find_chrome()
PDF_창구 = (set() if 크롬 else {"/api/job", "/api/job-status", "/api/annot", "/api/line-diff", "/api/font-compare"})
막은_창구 = PDF_창구 | ({"/api/open-folder"} if RENDER else set())
안내 = "목업에서는 PDF 를 만들지 않습니다 (화면 · 조판 미리 보기만)"
폴더_안내 = "폴더 열기는 이 PC 에서 켠 서버 (start.bat) 에서만 돼요"
# 교정툴 (2026-12-02): 로컬이면 교정툴 서버 (proofing/, 포트 8780) 도 같이 켬 — 따로 교정툴_실행.bat 을 안 돌려도 됨
교정툴 = ROOT / "proofing" / "tool" / "app" / "server.py"
교정툴_포트 = int(os.environ.get("NE_PROOF_PORT") or 8780)          # 12/9 시험용으로만 바꿈 (로컬 화면은 8780 고정)
# 12/9 Render 웹 교정 — Render 는 포트 하나 · https 라 교정툴 (안쪽 8780) 을 같은 주소 /proof/… 로 넘겨 줌 (로컬은 지금처럼 8780 을 바로 엶)
교정길 = "/proof"
막은_교정창구 = {"/api/key", "/api/revise", "/api/refresh", "/api/usage", "/api/pdf"}   # 공개 서버에 API 키를 남기지 않게 · Claude 호출 (12/9 GAP-05 — 교정툴도 403) · PDF (Edge) 없음
# 12/9 Render 만 막는 쓰기 — 로그인이 없어 누구나 관리자를 고를 수 있으므로 (사용자 추가 · 시연 초기화)
막은_안내 = {"/api/user-add": "목업에서는 사용자를 추가하지 않아요"}
# PC 마다 이름 고정 (12/7) — 켜기 파일 (start.bat) 의 NE_USER. 있으면 화면이 고르기 없이 그 사람으로 (users.json 에 '고정' 을 실어 보냄) · 서버도 다른 이름의 쓰기를 거절 (serve_parts/api.py)
고정 = os.environ.get("NE_USER", "").strip()
사용자파일 = ("/editor/users.json", "/편집기/users.json")


def 길(p):
    return urllib.parse.unquote(urllib.parse.urlsplit(p).path)


# 화면 · 엔진이 브라우저에서 직접 읽는 파일 (fetch · img) — 2026-11-30 편집기/*.html · ui · 엔진 의 fetch 를 보고 정함
그림끝 = r"\.(svg|png|jpe?g|gif|webp)"
내보낼_파일 = [re.compile(p, re.I) for p in (
    r"(편집기|editor)/(?!.*__pycache__/)[^?]*(?<!\.py)(?<!\.pyc)(?<!\.md)",   # 화면 · ui · 엔진 · 만든 포맷 (template · fonts) — 파이썬 · 문서는 뺌
    r"포맷/.+\.json",                                             # 디자인틀 (분류표 · 목록 · 시리즈 · 권)
    r"원고/[^/]+\.json",                                          # 원고 목록 · 권 설정 (원고/원고 */ 받은 원고는 뺌)
    r"원고/파이널/.+\.json",                                      # 조립표
    r"자료/참고_표지/[^/]+(\.json|" + 그림끝[1:] + r")",           # 시리즈 화면 표지
    r"_work/(원고|BB_DB/[^/]+)/BB_[^/]+\.json",                   # 엔진 입력 (권 설정 › 회 › 엔진입력 · 편집본)
    r"_work/미리보기/[^/]+\.json",                                # 저장 없이 미리 보기 엔진 입력 (12/7 교정 화면 — pipeline/proofing_link.py 미리)
    r"_work/(원고|원고/그림|BB_DB/[^/]+)/[^/]+" + 그림끝,          # 원고 그림 · 도표
)] + ([] if RENDER else [re.compile(r"_work/(교정용|교정|출력)/.+\.pdf", re.I)])   # 12/7 만든 PDF [열기] — 이 PC 에서만 (Render 는 PDF 를 안 만들고, 상용 서체 PDF 가 바깥에 나가지 않게)


def 내보내도_됨(p):
    p = posixpath.normpath(p).lstrip("/")
    if p.startswith("..") or p.endswith("/"):
        return False
    return any(r.fullmatch(p) for r in 내보낼_파일)


# 감싸는 층 — 우리 화면 (2026-12-02 web/ → app/pages (html) · app/ui (js · css · mock). 주소 /web/… 는 그대로)
PAGES = ROOT / "app" / "pages"
WEB = ROOT / "app" / "ui"
화면길 = {"/login": "login.html", "/account": "account.html", "/admin/users": "admin-users.html",
         "/admin/activity": "admin-activity.html", "/no-access": "no-access.html",
         "/proofing": "proofing.html",                             # 교정 (교정툴 1208 판 (12/9) 을 띄움, 12/2 편집기/교정.html 에서 옮김)
         "/admin/archive": "archive.html"}                         # 12/10 관리 › 보관 기록 (보기만 — PM · 최고관리자, /api/archive-*)
WEB_파일 = re.compile(r"(mock/)?[^/]+\.(js|css|json)", re.I)          # /web/ 아래 내보낼 것 (html 은 짧은 주소로만)
덧붙임 = '<script src="/web/header-addon.js"></script>\n'.encode("utf-8")
글꼴 = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json"}


class 처리(serve.Quiet):
    def _보냄(self, 파일, 끼움=False):                              # 파일을 직접 읽어 보냄 (끼움 = 명진님 화면에 머리 덧붙이기)
        data = 파일.read_bytes()
        if RENDER and 파일.name == "proofing.html":                     # 12/9 교정 화면이 교정툴을 /proof/ 로 부르게
            data = data.replace(b"<head>", b"<head><script>window.NE_RENDER = true;</script>", 1)
        if 끼움 and b"ui/header.js" in data and 덧붙임 not in data:   # header.js (옛 머리.js) 를 부르는 화면만
            data = data.replace(b"</body>", 덧붙임 + b"</body>", 1)
        self.send_response(200)
        self.send_header("Content-Type", 글꼴.get(파일.suffix.lower(), "application/octet-stream") + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        return io.BytesIO(data)

    def send_head(self):                                          # GET · HEAD 둘 다 여기를 지남
        p = 길(self.path)
        if p in 화면길:
            return self._보냄(PAGES / 화면길[p])
        if (고정 or RENDER) and p in 사용자파일:                         # 이 PC 주인 이름을 실어 보냄 → header.js 가 고르기 없이 그 사람으로
            import json
            d = json.loads(pathlib.Path(self.translate_path(self.path)).read_text(encoding="utf-8"))
            if 고정: d["고정"] = 고정
            if RENDER: d["render"] = True                                # 12/8 관리 › 사용자 — Render 에서 추가한 사람은 다시 켜면 사라진다는 안내를 보이게
            data = json.dumps(d, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return io.BytesIO(data)
        if p.startswith("/web/"):
            r = posixpath.normpath(p[len("/web/"):])
            if WEB_파일.fullmatch(r) and (WEB / r).is_file():
                return self._보냄(WEB / r)
            self.send_error(404)
            return None
        if not 내보내도_됨(p) or os.path.isdir(self.translate_path(self.path)):   # 폴더 목록도 막음
            self.send_error(404)
            return None
        if re.fullmatch(r"/(편집기|editor)/[^/]+\.html", p):
            f = pathlib.Path(self.translate_path(self.path))
            if f.is_file():
                return self._보냄(f, 끼움=True)
        return super().send_head()                                # 옛 주소 넘기기 · 나머지 파일

    def send_response(self, code, message=None):
        self._응답 = code                                                 # 12/7 — 서체 캐시는 받은 것 (200) 만
        return super().send_response(code, message)

    def end_headers(self):
        o = self.headers.get("Origin") or ""                              # 12/7 교정툴 (8780) 이 조판 디자인 (엔진 style.js · 서체 세트 · 템플릿 · 서체 파일) 을 읽게 — 읽기 (GET · HEAD) 만, 교정툴 주소만
        서체 = 길(self.path).lower().endswith(서체끝)
        if self.command in ("GET", "HEAD") and re.fullmatch(rf"https?://[^/:]+:{교정툴_포트}", o):
            self.send_header("Access-Control-Allow-Origin", o); self.send_header("Vary", "Origin")
        elif 서체:
            self.send_header("Vary", "Origin")                                # 12/7 — 조판 화면 (같은 주소) 이 받은 서체를 브라우저가 교정툴 (8780) 에 그대로 쓰면 허용 머리가 없어 막힘 (CORS) → 부른 곳마다 따로 캐시
        if 서체 and getattr(self, "_응답", 200) == 200:
            self.send_header("Cache-Control", "public, max-age=86400")
            return SimpleHTTPRequestHandler.end_headers(self)
        return super().end_headers()                                      # 없는 서체 (404) 는 no-store — 전엔 404 도 하루 캐시라 서체를 나중에 넣어도 브라우저가 계속 '없음' 으로 기억했음 (12/7 SS4fit)

    def _교정툴_길(self):
        p = 길(self.path)
        return RENDER and (p == 교정길 or p.startswith(교정길 + "/"))

    def _교정툴로(self):
        """12/9 Render — /proof/… 를 안쪽 교정툴 (127.0.0.1:8780) 로 넘김. 교정툴 화면은 /api/… 처럼 맨 앞 / 주소를 쓰므로 화면 html 의 주소 앞에 /proof 를 붙여 보냄"""
        import urllib.request, urllib.error
        p = self.path[len(교정길):]
        p = p if p.startswith("/") else "/" + p
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else None
        if self.command == "POST":
            o, host = self.headers.get("Origin"), self.headers.get("Host", "")
            if o and o not in (f"https://{host}", f"http://{host}"):
                return self._json(403, {"error": "다른 출처의 요청은 받지 않습니다"})
        if 길(p) in 막은_교정창구:                                        # 12/9 GET (/api/usage) 도 막음
            if 길(p) == "/api/pdf":
                return self._json(400, {"error": "목업 (Render) 에서는 PDF 를 만들지 않아요 — 이 PC 에서 켠 교정툴에서"})
            return self._json(403, {"error": "웹조판 교정툴에서는 API 키 · Claude 호출을 쓰지 않아요 — AI 교정은 Claude Code (ne-typeset) 로 해 주세요"})
        req = urllib.request.Request(f"http://127.0.0.1:{교정툴_포트}{p}", data=body, method=self.command)
        if self.headers.get("Content-Type"):
            req.add_header("Content-Type", self.headers["Content-Type"])
        try:
            r = urllib.request.urlopen(req, timeout=600); code = r.status
        except urllib.error.HTTPError as e:
            r, code = e, e.code
        except Exception:
            return self._json(502, {"error": "교정툴이 꺼져 있어요"})
        data = r.read()
        if 길(p) in ("/", "/index.html") and "text/html" in (r.headers.get("Content-Type") or ""):
            t = data.decode("utf-8")
            for a in ('"/api/', "`/api/", '"/assets/"'):
                t = t.replace(a, a[0] + 교정길 + a[1:])
            data = t.encode("utf-8")
        self.send_response(code)
        for h in ("Content-Type", "Content-Disposition", "Cache-Control"):
            if r.headers.get(h): self.send_header(h, r.headers[h])
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_HEAD(self):
        if self._교정툴_길(): return self._교정툴로()
        return super().do_HEAD()

    def do_GET(self):
        if self._교정툴_길(): return self._교정툴로()
        if 길(self.path) == "/api/proof-status":                             # 12/10 교정 화면 — 교정툴이 켜는 중이면 스피너 · 멈췄으면 안내 (전엔 Render 에서 502 JSON 이 그대로 보였음)
            return self._json(200, 교정툴_상태())
        if 길(self.path) == "/":
            self.send_response(302); self.send_header("Location", urllib.parse.quote(첫화면)); self.end_headers(); return
        return super().do_GET()

    def do_POST(self):
        if self._교정툴_길(): return self._교정툴로()
        if 길(self.path) in 막은_창구 or (RENDER and 길(self.path) in 막은_안내):
            n = int(self.headers.get("Content-Length") or 0)
            if n: self.rfile.read(n)
            return self._json(400, {"오류": 막은_안내.get(길(self.path)) if RENDER and 길(self.path) in 막은_안내 else 폴더_안내 if 길(self.path) == "/api/open-folder" else 안내})
        if RENDER and 길(self.path) == "/api/collab":                     # 12/9 Render 만 — 시연 초기화 막음 (나머지 협업 일은 그대로)
            n = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(n) if n else b""
            try:
                import json
                일 = (json.loads(body.decode("utf-8") or "{}") or {}).get("일")
            except Exception:
                일 = None
            if 일 == "초기화":
                return self._json(400, {"오류": "목업에서는 시연 초기화를 하지 않아요"})
            self.rfile = io.BytesIO(body)
        if RENDER and 길(self.path) == "/api/font-check":                # 12/9 Render 만 — 서체 일부를 안 올려서 (라이선스) 서체 없음 · 서체에 없는 글자 띠가 늘 뜸 → 띠 안 띄움 (로컬은 그대로 검사)
            n = int(self.headers.get("Content-Length") or 0)
            if n: self.rfile.read(n)
            return self._json(200, {"없음": [], "빠짐": {}})
        return super().do_POST()


교정툴_켬 = {"p": None, "시작": None}                                   # 12/10 교정툴 상태 (/api/proof-status) — 이 서버가 띄운 프로세스 · 띄운 때
교정툴_기다림 = 120                                                    # 띄운 뒤 이 초까지는 '켜는 중' (Render 는 깨어날 때 원고를 읽느라 수십 초)


def 교정툴_상태():
    """12/10 교정 화면이 교정툴을 열기 전에 물음 — 켜짐 · 켜는중 · 멈춤 (프로세스가 꺼짐) · 안켜짐 (기다려도 안 열림) · 없음 (교정툴 파일 없음)"""
    import socket, time
    with socket.socket() as s:
        s.settimeout(1)
        if s.connect_ex(("127.0.0.1", 교정툴_포트)) == 0:
            return {"상태": "켜짐"}
    if not 교정툴.is_file():
        return {"상태": "없음"}
    p, t = 교정툴_켬["p"], 교정툴_켬["시작"]
    if p is None:                                                      # 이 서버가 띄우지 않음 (켤 때 이미 다른 교정툴이 있었는데 꺼짐)
        return {"상태": "멈춤"}
    if p.poll() is not None:
        return {"상태": "멈춤", "끝코드": p.returncode}
    지남 = int(time.time() - t)
    return {"상태": "켜는중" if 지남 < 교정툴_기다림 else "안켜짐", "초": 지남}


def 교정툴_켜기():
    """8780 이 비어 있으면 교정툴 서버를 띄우고, 이 서버가 꺼질 때 같이 끔. 12/9 Render 도 켬 (안쪽 127.0.0.1 만 · 바깥은 /proof/ 로 넘김)."""
    import socket, subprocess, atexit, time
    if not 교정툴.is_file():
        return
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 교정툴_포트)) == 0:
            print(f"교정툴: 이미 켜져 있음 (포트 {교정툴_포트})", flush=True)
            return
    교정툴_켬["시작"] = time.time()
    p = 교정툴_켬["p"] = subprocess.Popen([sys.executable, str(교정툴), "--typeset", str(ROOT), "--port", str(교정툴_포트)] + (["--edge", "none"] if RENDER else []),   # 12/7 사본 (proofing/data) 대신 조판 원고 (pipeline/proofing_link.py)
                         cwd=str(ROOT), env={**os.environ, "PYTHONIOENCODING": "utf-8", "NE_SITE": f"http://127.0.0.1:{PORT}"})   # 12/8 NE_SITE = 교정툴이 저장 전에 회 편집 잠금을 물을 곳
    atexit.register(p.terminate)
    print(f"교정툴: 같이 켬 (포트 {교정툴_포트})", flush=True)


def 원고없는_회_감추기():
    """12/9 Render 만 — 권 설정에 회 원고 (엔진입력) 가 있는데 그 파일이 서버에 없으면 (seed 에 없음 — 예: 2회) 그 회를 '원고 없음' 으로.
    Render 는 켤 때마다 git 판에서 시작하므로 권 설정 파일을 그 자리에서 고쳐도 저장소에는 안 남음. 로컬은 손대지 않음"""
    import json
    for f in sorted((ROOT / "data" / "manuscripts").glob("권_*.json")):
        d = json.loads(f.read_text(encoding="utf-8")); 감춤 = []
        for i, r in enumerate(d.get("회") or []):
            e = r.get("엔진입력")
            if e and not (ROOT / e).is_file():
                d["회"][i] = {"회": r.get("회"), "회차": r.get("회차"), "원고": None, "상태": "원고 없음", "시작쪽": r.get("시작쪽"), "확인문구": None}
                감춤.append(r.get("회"))
        if 감춤:
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"{f.name}: 원고 파일이 없는 회 {감춤} → 원고 없음 (Render)", flush=True)


if __name__ == "__main__":
    if RENDER:
        원고없는_회_감추기()
    교정툴_켜기()
    if 고정:
        import json
        이름들 = [u["이름"] for u in json.loads((ROOT / "data" / "users.json").read_text(encoding="utf-8"))["사용자들"]]
        print(f"이 PC 사용자: {고정}" if 고정 in 이름들 else f"⚠ NE_USER '{고정}' 가 data/users.json 사용자들에 없음 — 화면에서 고르기로 둠", flush=True)
    주소 = "0.0.0.0" if RENDER else (os.environ.get("NE_HOST") or "127.0.0.1")   # 로컬은 이 PC 에서만 · 12/9 NE_HOST=0.0.0.0 이면 사내망 (연구원 PC 의 Claude Code · ne-typeset 이 붙음)
    print(f"목업 서버 http://{주소}:{PORT}/ · PDF {'됨 (' + str(크롬) + ')' if 크롬 else '끔'}", flush=True)
    ThreadingHTTPServer((주소, PORT), 처리).serve_forever()
