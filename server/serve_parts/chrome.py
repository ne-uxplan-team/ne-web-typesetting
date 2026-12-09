"""serve.py 조각 — 크롬 찾기 · 크롬으로 PDF · 조판 결과 읽기. tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""
import serve_parts.common  # noqa — sys.path (만들기) 를 먼저
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
from serve_parts.common import WORK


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
