#!/usr/bin/env python3
"""리팩터링 전 · 후가 똑같이 도는지 비교 (2026-11-30). 두 폴더 (복사본) 를 같은 차례로 돌려 결과를 맞댄다.

  python tools/refactor/비교.py <전 폴더> <후 폴더> [--밖작업] [--pdf] [--화면]

  1 파이썬 문법 (py_compile)
  2 서버 GET — 저장소 파일 모두 (serve.py 의 Quiet 그대로)
  3 서버 POST — /api/… 읽기 · 쓰기 몇 가지 (응답 + 그 뒤 _work 파일)
  4 --화면  Edge 로 화면을 열어 서버가 받은 요청 목록
  5 --pdf   serve.py --pdf (크롬 · 엣지) 로 문제지 PDF → 쪽 수 · 글
  6 만들기  도구/enjin_geomsa.py 출력 · 만들기/template_build.py 결과 (편집기/포맷)
  --밖작업  후 폴더의 _work 를 밖으로 옮기고 NE_WORK_DIR 로 돌림 (2 _work 설정 시험)

폴더는 지워도 되는 복사본이어야 함 (서버가 _work 에 씀).
"""
import argparse, hashlib, json, os, pathlib, re, shutil, socket, subprocess, sys, time, urllib.parse, urllib.request

EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
화면들 = ["편집기/교재.html", "편집기/시리즈.html?권=파이널", "편집기/권편집기.html?권=파이널&회=01", "편집기/조판.html?판=문제지&권=파이널&회=01",
        "편집기/조판.html?판=해설&권=파이널&회=01", "편집기/시스템시트.html?권=파이널", "편집기/틀관리.html?권=파이널", "편집기/내작업.html", "편집기/관리자.html"]
API들 = [  # (창구, 몸) — 차례대로 (쓰는 것도 있음)
    ("편집읽기", {"권": "파이널", "회": "01"}), ("검수", {"나": "김명진"}), ("작업목록", {}), ("확정상태", {"권": "파이널", "회": "01"}),
    ("버전이름", {"권": "파이널", "회": "01"}), ("교정목록", {"단계": "1교"}), ("기록", {}), ("협업", {"일": "보기", "권": "파이널", "회": "01", "누가": "김명진"}),
    ("협업", {"일": "함께", "권": "파이널", "누가": "김명진"}), ("은행", {"권": "파이널", "회": "01", "번호": 18}),
    ("편집저장", {"권": "파이널", "회": "01", "메모": [{"쪽": 1, "글": "비교 시험"}]}), ("편집읽기", {"권": "파이널", "회": "01"}),
    ("일상태", {"id": "없음"}), ("없는창구", {}),
]
옛주소들 = ["편집기/홈.html", "편집기/검수.html", "편집기/교재목록.html"]       # 6 옛 주소 — 따로 봄
예상한_새요청 = {"200 GET /편집기/사용자.json"}                              # 1 사용자 목록 — 머리.js 가 새로 읽는 파일
SERVER = r'''
import sys, importlib.util, pathlib, urllib.parse
from http.server import ThreadingHTTPServer
root, port, log = pathlib.Path(sys.argv[1]), int(sys.argv[2]), open(sys.argv[3], "w", encoding="utf-8")
sys.argv = sys.argv[:1]
spec = importlib.util.spec_from_file_location("serve", root / "편집기" / "serve.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class H(m.Quiet):
    def log_request(self, code="-", size="-"):
        log.write(f"{code} {self.command} {urllib.parse.unquote(self.path)}\n"); log.flush()
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
'''


def 빈포트():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def 해시(b):
    return hashlib.sha1(b).hexdigest()[:12]


class 서버:
    def __init__(self, root, env, 로그):
        self.port = 빈포트()
        self.p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", SERVER, str(root), str(self.port), str(로그)], env=env, cwd=root)
        for _ in range(100):
            try:
                urllib.request.urlopen(self.url("편집기/교재.html"), timeout=1); return
            except Exception:
                time.sleep(0.2)
        raise RuntimeError("서버가 안 켜짐")

    def url(self, p):
        return f"http://127.0.0.1:{self.port}/" + urllib.parse.quote(p, safe="/?=&")

    def get(self, p):
        try:
            with urllib.request.urlopen(self.url(p), timeout=30) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, b""

    def get_그대로(self, p):                                             # 넘기기 (302) 를 따라가지 않고
        class 안따라감(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k): return None
        try:
            with urllib.request.build_opener(안따라감).open(self.url(p), timeout=30) as r:
                return [r.status, "화면 파일" if b"location.replace" in r.read() else "?"]
        except urllib.error.HTTPError as e:
            return [e.code, urllib.parse.unquote(e.headers.get("Location") or "")]

    def post(self, 창구, 몸):
        req = urllib.request.Request(self.url("api/" + 창구), data=json.dumps(몸, ensure_ascii=False).encode("utf-8"), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def 끔(self):
        self.p.terminate(); self.p.wait()


def 작업파일(work):
    return {p.relative_to(work).as_posix(): 해시(p.read_bytes()) for p in sorted(work.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def 돌리기(root, env, work, a, 결과폴더):
    R = {}
    R["문법"] = []
    for f in sorted(root.rglob("*.py")):
        if "__pycache__" in f.parts: continue
        try: compile(f.read_bytes(), str(f), "exec")
        except SyntaxError as e: R["문법"].append(f"{f.relative_to(root)}: {e}")
    로그 = 결과폴더 / "요청.log"
    S = 서버(root, env, 로그)
    try:
        파일들 = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
                     and not p.relative_to(root).as_posix().startswith(("_work/", "seed/", "편집기/serve_parts/")) and p.name not in ("ne_paths.py", "사용자.json") and "리팩터링" not in p.parts
                     and p.relative_to(root).as_posix() not in 옛주소들)
        R["옛 주소"] = {}                                                  # 비교 안 함 — 전 = 화면 파일이 넘김, 후 = 서버가 302
        for p in 옛주소들:
            for q in ("", "?권=파이널", "?칸=수능"):
                R["옛 주소"][p + q] = S.get_그대로(p + q)
        파일들 += sorted("_work/" + p.relative_to(work).as_posix() for p in work.rglob("*") if p.is_file())
        R["GET"] = {}
        for p in 파일들:
            c, b = S.get(p)
            R["GET"][p] = (c, 해시(b) if not p.endswith(".py") and p not in ("편집기/ui/머리.js", "만들기/hyeobeop.py") else "(바뀐 소스)")
        R["GET 폴더"] = {p: S.get(p)[0] for p in ["", "편집기/", "_work/", "_work/원고/"]}
        R["POST"] = []
        for 창구, 몸 in API들:
            c, b = S.post(창구, 몸)
            try: j = json.loads(b)
            except Exception: j = b[:200].decode("utf-8", "replace")
            R["POST"].append([창구, c, j])
        R["작업 (POST 뒤)"] = 작업파일(work)
        if a.화면:
            edge = next((e for e in EDGE if os.path.exists(e)), None)
            R["화면 요청"] = {}
            for i, 화면 in enumerate(x for x in 화면들 if a.화면만 in x):                              # 화면마다 프로필 따로 (같이 쓰면 앞 엣지에 넘기고 끝나 버림)
                줄들 = set()
                for 번 in range(2):                                      # 두 번 열어 합침 — 권편집기 iframe 안 도표 그림이 엣지 시간 제한과 겹쳐 가끔 빠짐 (전 · 후 어느 쪽이든)
                    앞줄 = len(로그.read_text(encoding="utf-8").splitlines())     # 서버가 로그를 열어 둔 채라 비우지 않고, 여기부터만 셈
                    subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={결과폴더 / f'edge{i}_{번}'}", "--virtual-time-budget=20000",
                                    f"--screenshot={결과폴더 / f'화면{i}.png'}", "--window-size=1400,1000", S.url(화면)],
                                   capture_output=True, timeout=180)
                    n, 조용 = -1, 0                                      # 엣지가 먼저 끝나도 요청이 뒤따라 옴 → 로그가 3초 조용할 때까지
                    for _ in range(120):
                        m = len(로그.read_text(encoding="utf-8").splitlines())
                        조용 = 조용 + 1 if m == n else 0
                        if 조용 >= 6: break
                        n = m; time.sleep(0.5)
                    줄들 |= {re.sub(r"([?&]t=)\d+", r"\1…", x) for x in 로그.read_text(encoding="utf-8").splitlines()[앞줄:]}   # t= 는 화면이 붙이는 시각 (캐시 피함)
                R["화면 요청"][화면] = sorted(줄들 - 예상한_새요청 - {"404 GET /favicon.ico"})
    finally:
        S.끔()
    if a.pdf:
        out = 결과폴더 / "문제지.pdf"
        r = subprocess.run([sys.executable, "-X", "utf8", str(root / "편집기" / "serve.py"), "--pdf", "문제지", str(out)], cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        R["PDF"] = {"끝코드": r.returncode, "출력": r.stdout.strip().splitlines()[-3:], "오류": r.stderr.strip()[-300:]}
        if out.exists():
            import fitz
            d = fitz.open(out)
            R["PDF"].update(쪽=d.page_count, 글=해시("".join(pg.get_text() for pg in d).encode("utf-8")))
    r = subprocess.run([sys.executable, "-X", "utf8", str(root / "도구" / "enjin_geomsa.py")], cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    R["엔진 검사"] = [r.returncode, r.stdout.strip().splitlines()[-5:]]
    r = subprocess.run([sys.executable, "-X", "utf8", str(root / "만들기" / "template_build.py")], cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    R["template_build"] = [r.returncode, r.stdout.strip().splitlines()[-5:], r.stderr.strip()[-300:]]
    R["template_build 결과"] = {p.relative_to(root).as_posix(): 해시(p.read_bytes()) for p in sorted((root / "편집기" / "포맷").rglob("*.json"))}
    return R


def 맞대기(A, B, 이름="", 깊이=0):
    다름 = []
    if isinstance(A, dict) and isinstance(B, dict):
        for k in sorted(set(A) | set(B), key=str):
            if k not in A or k not in B:
                다름.append(f"{이름}/{k}: {'전에만' if k in A else '후에만'} 있음")
            else:
                다름 += 맞대기(A[k], B[k], f"{이름}/{k}", 깊이 + 1)
    elif isinstance(A, list) and isinstance(B, list) and len(A) == len(B):
        for i, (x, y) in enumerate(zip(A, B)):
            다름 += 맞대기(x, y, f"{이름}[{i}]", 깊이 + 1)
    elif A != B:
        다름.append(f"{이름}: 전 {json.dumps(A, ensure_ascii=False)[:300]}  ≠  후 {json.dumps(B, ensure_ascii=False)[:300]}")
    return 다름


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("전"); ap.add_argument("후")
    ap.add_argument("--밖작업", action="store_true"); ap.add_argument("--pdf", action="store_true"); ap.add_argument("--화면", action="store_true")
    ap.add_argument("--빈작업", action="store_true", help="후 폴더의 _work 를 지우고 켬 (seed/ 로 시작하는지)")
    ap.add_argument("--화면만", default="", help="이 글이 든 화면만 (예: 권편집기)")
    a = ap.parse_args()
    결과 = {}
    for 이름 in ("전", "후"):
        root = pathlib.Path(getattr(a, 이름)).resolve()
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
        env.pop("NE_WORK_DIR", None)
        work = root / "_work"
        if 이름 == "후" and a.밖작업:
            밖 = root.parent / (root.name + "_밖작업")
            if 밖.exists(): shutil.rmtree(밖)
            shutil.move(str(work), str(밖))
            env["NE_WORK_DIR"] = str(밖); work = 밖
        if 이름 == "후" and a.빈작업:                                    # _work 없이 켬 → 서버가 seed/ 로 시작해야 함
            shutil.rmtree(work)
        폴더 = root.parent / f"비교_{이름}"
        if 폴더.exists(): shutil.rmtree(폴더)
        폴더.mkdir()
        print(f"{이름}: {root}{' (NE_WORK_DIR=' + str(work) + ')' if 'NE_WORK_DIR' in env else ''}", flush=True)
        결과[이름] = 돌리기(root, env, work, a, 폴더)
        (폴더 / "결과.json").write_text(json.dumps(결과[이름], ensure_ascii=False, indent=1), encoding="utf-8")
    옛전, 옛후 = 결과["전"].pop("옛 주소"), 결과["후"].pop("옛 주소")
    옛 = {k: (옛전.get(k), 옛후.get(k)) for k in 옛후}
    print("옛 주소 (전 → 후):")
    for k, (x, y) in 옛.items():
        print(f"  {k}: {x} → {y}")
    다름 = 맞대기(결과["전"], 결과["후"])
    print(f"GET {len(결과['후']['GET'])} 개 · POST {len(API들)} 개" + (f" · 화면 요청 {len(결과['후'].get('화면 요청', []))} 개" if a.화면 else "") + (f" · PDF {결과['후'].get('PDF', {}).get('쪽')} 쪽" if a.pdf else ""))
    print("문법 오류:", 결과["후"]["문법"] or "없음")
    print(f"다른 곳 {len(다름)}:")
    for d in 다름:
        print("  " + d)
    sys.exit(1 if 다름 or 결과["후"]["문법"] else 0)


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        hasattr(_s, "reconfigure") and _s.reconfigure(encoding="utf-8", errors="replace")
    main()
