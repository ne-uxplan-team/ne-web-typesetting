#!/usr/bin/env python3
"""Render 목업 서버 — 명진님 프로토타입 (2026-11-25 zip) 의 편집기/serve.py 를 고치지 않고 불러와 바깥에서 열리게만 한다.

- 주소: 0.0.0.0 · 포트 = 환경 변수 PORT (Render 가 줌, 없으면 10000)
- '/' → 첫 화면 (편집기/교재.html)
- PDF 는 끔: 크롬 · 고스트스크립트가 없어 PDF 를 만드는 창구는 막고 안내 글만 돌려줌
- 서체 파일은 브라우저가 저장해 두게 (serve.py 는 모든 파일에 no-store → 글자 범위마다 같은 서체를 다시 받아 메모리가 모자람)
- 저장은 서버 디스크 (_work/) — 서버가 다시 켜지면 처음 상태로 (목업이라 괜찮음)
- 파일은 화면이 읽는 것만 내보냄 (아래 '내보낼_파일'). serve.py 는 저장소 폴더 전체를 보여 주므로
  (127.0.0.1 전용이라 괜찮았음) 바깥에 열 때는 소스 · 문서 · 받은 원고 · 협업 · 편집 기록 · 폴더 목록을 막음 (2026-11-30)
"""
import os, re, sys, pathlib, posixpath, importlib.util, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("serve", ROOT / "편집기" / "serve.py")
serve = importlib.util.module_from_spec(spec)
sys.argv = sys.argv[:1]
spec.loader.exec_module(serve)                            # 불러오기만 — serve.py 의 main 은 돌지 않음

PORT = int(os.environ.get("PORT", "10000"))
첫화면 = "/편집기/교재.html"
서체끝 = (".ttf", ".otf", ".woff", ".woff2")
PDF_창구 = {"/api/일", "/api/일상태", "/api/주석", "/api/줄대조", "/api/서체비교", "/api/폴더열기"}
안내 = "목업에서는 PDF 를 만들지 않습니다 (화면 · 조판 미리 보기만)"


def 길(p):
    return urllib.parse.unquote(urllib.parse.urlsplit(p).path)


# 화면 · 엔진이 브라우저에서 직접 읽는 파일 (fetch · img) — 2026-11-30 편집기/*.html · ui · 엔진 의 fetch 를 보고 정함
그림끝 = r"\.(svg|png|jpe?g|gif|webp)"
내보낼_파일 = [re.compile(p, re.I) for p in (
    r"편집기/(?!.*__pycache__/)[^?]*(?<!\.py)(?<!\.pyc)(?<!\.md)",   # 화면 · ui · 엔진 · 만든 포맷 (template · fonts) — 파이썬 · 문서는 뺌
    r"포맷/.+\.json",                                             # 디자인틀 (분류표 · 목록 · 시리즈 · 권)
    r"원고/[^/]+\.json",                                          # 원고 목록 · 권 설정 (원고/원고 */ 받은 원고는 뺌)
    r"원고/파이널/.+\.json",                                      # 조립표
    r"자료/참고_표지/[^/]+(\.json|" + 그림끝[1:] + r")",           # 시리즈 화면 표지
    r"_work/(원고|시연|BB_DB/[^/]+)/BB_[^/]+\.json",              # 엔진 입력 (권 설정 › 회 › 엔진입력 · 시연 · 편집본)
    r"_work/(원고|원고/그림|BB_DB/[^/]+)/[^/]+" + 그림끝,          # 원고 그림 · 도표
)]


def 내보내도_됨(p):
    p = posixpath.normpath(p).lstrip("/")
    if p.startswith("..") or p.endswith("/"):
        return False
    return any(r.fullmatch(p) for r in 내보낼_파일)


class 처리(serve.Quiet):
    def send_head(self):                                          # GET · HEAD 둘 다 여기를 지남
        p = 길(self.path)
        if not 내보내도_됨(p) or os.path.isdir(self.translate_path(self.path)):   # 폴더 목록도 막음
            self.send_error(404)
            return None
        return super().send_head()

    def end_headers(self):
        if 길(self.path).lower().endswith(서체끝):
            self.send_header("Cache-Control", "public, max-age=86400")
            return SimpleHTTPRequestHandler.end_headers(self)
        return super().end_headers()

    def do_GET(self):
        if 길(self.path) == "/":
            self.send_response(302); self.send_header("Location", urllib.parse.quote(첫화면)); self.end_headers(); return
        return super().do_GET()

    def do_POST(self):
        if 길(self.path) in PDF_창구:
            n = int(self.headers.get("Content-Length") or 0)
            if n: self.rfile.read(n)
            return self._json(400, {"오류": 안내})
        return super().do_POST()


if __name__ == "__main__":
    print(f"목업 서버 http://0.0.0.0:{PORT}/", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), 처리).serve_forever()
