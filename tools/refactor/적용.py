#!/usr/bin/env python3
"""소스 구조 리팩터링 — 손으로 고치지 않고 이 스크립트로 바꾼다 (2026-11-30, dev-hr).

명진님이 원본에서 계속 작업하므로, 새 소스 (dev-mj) 를 받으면 그 위에 이 스크립트를 다시 돌린다.
기능은 그대로 (리팩터링). 바꾸는 것 네 가지:

  1 사용자   ui/머리.js · 만들기/hyeobeop.py 에 따로 박힌 시연 사용자 목록 → 편집기/사용자.json 한 곳
  2 _work   작업 폴더 위치를 환경 변수 NE_WORK_DIR 로 바꿀 수 있게 (기본 = 저장소/_work, 그대로)
  3 경로     ROOT 와 붙이던 곳 (os.path.join(ROOT, …) · ROOT / … · relpath(…, ROOT)) → 만들기/ne_paths.py 한 곳을 거침
             코드 · JSON · 화면 주소는 지금처럼 '논리 경로' (_work/… · 포맷/…) 를 쓰고, 실제 폴더는 ne_paths.py 표가 정함
             (화면 HTML · JS 는 안 고침 — 서버가 주소를 실제 폴더로 바꿔 줌)
  4 serve.py 962 줄 한 파일 → 편집기/serve_parts/ 여러 파일 (serve.py 는 입구 · main 만, 이름은 모두 그대로 다시 내보냄)
  5 seed    _work 를 git 에서 뺌. git 에 있던 _work (시연 처음 상태) 는 seed/ 로 — 서버가 켜질 때 _work 가 없으면 seed/ 를 복사
  6 옛 주소  넘기기만 하던 화면 (홈 · 검수 · 교재목록.html) 을 지우고 서버가 새 주소로 넘김 (302)

쓰는 법:
  python tools/refactor/적용.py [대상 폴더 (기본 = 이 저장소)] [--단계 1,2,3,4]
  - 이미 바뀐 곳은 건너뜀 (두 번 돌려도 같음)
  - 예상한 꼴을 못 찾으면 멈추고 알려 줌 (새 소스에서 꼴이 바뀐 것 → 이 스크립트를 고쳐야 함)
확인: python tools/refactor/비교.py (전 · 후 서버 응답 · 화면 요청 · 만들기 결과 비교)
"""
import argparse, ast, json, os, re, sys, pathlib

SELF = pathlib.Path(__file__).resolve()


class 멈춤(Exception):
    pass


# ---------------------------------------------------------------- 소스 자르기 도움 (ast 위치는 UTF-8 바이트)

class 소스:
    def __init__(self, text):
        self.text = text
        self.b = text.encode("utf-8")
        self.줄시작 = [0]
        for i, c in enumerate(self.b):
            if c == 0x0A:
                self.줄시작.append(i + 1)
        self.tree = ast.parse(text)

    def 자리(self, node):
        return (self.줄시작[node.lineno - 1] + node.col_offset, self.줄시작[node.end_lineno - 1] + node.end_col_offset)

    def 글(self, a, b):
        return self.b[a:b].decode("utf-8")


def 고치기(src, 대상, 바꿈):
    """대상(node) 들을 바꿈(node, render) 결과로. 겹치면 바깥 것이 안쪽 것을 render 로 품음"""
    S = 소스(src)
    자리들 = sorted(((S.자리(n), n) for n in 대상), key=lambda x: (x[0][0], -x[0][1]))

    def render(a, b, 제외=None):
        out, i = [], a
        for (s, e), n in 자리들:
            if n is 제외 or s < i or e > b:
                continue
            out.append(S.글(i, s))
            out.append(바꿈(n, lambda m: render(*S.자리(m))))
            i = e
        out.append(S.글(i, b))
        return "".join(out)

    return render(0, len(S.b)), len(자리들)


# ---------------------------------------------------------------- 2 · 3 경로 한 곳

NE_PATHS = '''"""경로 한 곳 (2026-11-30, tools/refactor/적용.py 가 만듦).

코드 · JSON · 화면 주소는 '논리 경로' 를 씀 — 저장소 뿌리에서 본 자리 (예: _work/원고/BB_FINAL_01.json · 포맷/파이널).
논리 경로의 첫 폴더가 실제로 어디 있는지는 아래 '폴더' 표 한 곳이 정함. 폴더를 옮기면 여기만 고침.

  at(*조각)  → 실제 경로 (str)       os.path.join(ROOT, …) 대신
  P(*조각)   → 실제 경로 (Path)      ROOT / … 대신
  rel(경로)  → 논리 경로 (str, /)    os.path.relpath(…, ROOT) · .relative_to(ROOT) 대신
  real(경로) → 저장소 안 경로를 표에 따라 실제 경로로 (서버가 주소 → 파일 찾을 때)

환경 변수
  NE_WORK_DIR   작업 폴더 (_work) 를 저장소 밖에 둘 때. 없으면 저장소/_work (지금과 같음)
"""
import os, pathlib

ROOT_S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = pathlib.Path(ROOT_S)

# 논리 이름 → 실제 폴더. 기본은 모두 저장소 안 같은 이름
폴더 = {
    "_work": os.environ.get("NE_WORK_DIR") or os.path.join(ROOT_S, "_work"),   # 작업 결과 · 편집 상태 · 원고 사본 (서버가 씀)
    "원고": os.path.join(ROOT_S, "원고"),                                       # 권 설정 · 목록 · 조립표
    "자료": os.path.join(ROOT_S, "자료"),                                       # 참고 자료 (git 밖)
    "포맷": os.path.join(ROOT_S, "포맷"),                                       # 디자인틀 정본
    "편집기": os.path.join(ROOT_S, "편집기"),                                   # 화면 · 엔진 · 만든 포맷 · 서버
    "만들기": os.path.join(ROOT_S, "만들기"),                                   # 파이썬 도구
    "도구": os.path.join(ROOT_S, "도구"),                                       # 검사 도구
    "문서": os.path.join(ROOT_S, "문서"),
}
_옮김 = {k: os.path.abspath(v) for k, v in 폴더.items() if os.path.abspath(v) != os.path.join(ROOT_S, k)}
WORK = pathlib.Path(폴더["_work"])


def at(*조각):
    p = os.path.join(ROOT_S, *[str(x) for x in 조각])
    if not _옮김:
        return p                                                        # 기본 — os.path.join(ROOT, …) 와 똑같은 글
    return real(p)


def P(*조각):
    return pathlib.Path(at(*조각))


def real(p):
    """저장소 안 자리 → 표에 따른 실제 자리 (옮긴 폴더가 없으면 그대로)"""
    p = str(p)
    if not _옮김:
        return p
    r = os.path.relpath(os.path.abspath(p), ROOT_S)
    첫, _, 나머지 = r.replace(os.sep, "/").partition("/")
    if 첫 in _옮김:
        return os.path.join(_옮김[첫], *[x for x in 나머지.split("/") if x])
    return p


def rel(p):
    """실제 자리 → 논리 경로 (/ 로)"""
    a = os.path.abspath(str(p))
    for 이름, 실제 in sorted(_옮김.items(), key=lambda x: -len(x[1])):
        if a == 실제 or a.startswith(실제 + os.sep):
            return "/".join([이름] + [x for x in os.path.relpath(a, 실제).split(os.sep) if x not in ("", ".")])
    return os.path.relpath(a, ROOT_S).replace(os.sep, "/")


SEED = os.path.join(ROOT_S, "seed")                                    # _work 처음 상태 (git 에 있는 시연 데이터 — _work 는 git 밖)


def seed_work():
    """_work 가 없거나 비었으면 seed/ 를 복사해 시작 (새로 받은 저장소 · Render 가 다시 켜질 때). 이미 있으면 그대로"""
    import shutil
    w = 폴더["_work"]
    if os.path.isdir(SEED) and not (os.path.isdir(w) and os.listdir(w)):
        shutil.copytree(SEED, w, dirs_exist_ok=True)
        return True
    return False
'''

경로_대상 = ["만들기/*.py", "도구/*.py", "편집기/serve.py", "편집기/serve_parts/*.py"]
PKG = "serve_parts"


def _이름(n, x):
    return isinstance(n, ast.Name) and n.id == x


def _os_path(f, 이름):
    return isinstance(f, ast.Attribute) and f.attr == 이름 and isinstance(f.value, ast.Attribute) and f.value.attr == "path" and _이름(f.value.value, "os")


def 경로_고치기(text, 도구파일):
    S = 소스(text)
    대상 = []
    for n in ast.walk(S.tree):
        if isinstance(n, ast.Call) and _os_path(n.func, "join") and n.args and _이름(n.args[0], "ROOT") and not n.keywords:
            대상.append(n)
        elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) and _이름(n.left, "ROOT"):
            대상.append(n)
        elif isinstance(n, ast.Call) and _os_path(n.func, "relpath") and len(n.args) == 2 and _이름(n.args[1], "ROOT"):
            대상.append(n)
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "as_posix" and not n.args
              and isinstance(n.func.value, ast.Call) and isinstance(n.func.value.func, ast.Attribute)
              and n.func.value.func.attr == "relative_to" and len(n.func.value.args) == 1 and _이름(n.func.value.args[0], "ROOT")):
            대상.append(n)
    # .relative_to(ROOT) 가 as_posix 없이 쓰였으면 따로
    품은 = {id(n.func.value) for n in 대상 if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "as_posix"}
    for n in ast.walk(S.tree):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "relative_to"
                and len(n.args) == 1 and _이름(n.args[0], "ROOT") and id(n) not in 품은):
            대상.append(n)

    def 바꿈(n, r):
        if isinstance(n, ast.BinOp):
            return f"ne_paths.P({r(n.right)})"
        f = n.func
        if f.attr == "join":
            return "ne_paths.at(" + ", ".join(r(a) for a in n.args[1:]) + ")"
        if f.attr == "relpath":
            return f"ne_paths.rel({r(n.args[0])})"
        if f.attr == "as_posix":
            return f"ne_paths.rel({r(f.value.func.value)})"
        if f.attr == "relative_to":
            return f"pathlib.Path(ne_paths.rel({r(f.value)}))"
        raise 멈춤(f"모르는 꼴 {ast.dump(n)[:80]}")

    if not 대상:
        return text, 0
    new, k = 고치기(text, 대상, 바꿈)
    # import ne_paths — 첫 import 묶음 뒤
    S2 = 소스(new)
    if not any(isinstance(n, ast.Import) and any(a.name == "ne_paths" for a in n.names) for n in S2.tree.body):
        # 자리: 맨 위에서 ne_paths 를 처음 쓰는 문장 바로 앞 (없으면 첫 def · class 앞의 마지막 import 뒤).
        # 그 앞에 sys.path 에 만들기 를 더하는 줄이 있으면 (serve.py) 그 뒤가 됨
        처음 = next((n for n in S2.tree.body if any(isinstance(x, ast.Name) and x.id == "ne_paths" for x in ast.walk(n))), None)
        if 처음:
            줄 = 처음.lineno - 1
            while 줄 > 0 and new.split("\n")[줄 - 1].lstrip().startswith("#"):   # 그 문장 위 주석 줄 위로
                줄 -= 1
        else:
            끝 = None
            for n in S2.tree.body:
                if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                    break
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    끝 = n
            if not 끝:
                raise 멈춤("import 줄을 못 찾음")
            줄 = 끝.end_lineno
        lines = new.split("\n")
        넣을 = ["import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)"]
        if 도구파일:
            넣을.insert(0, "import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), '만들기'))")
        lines[줄:줄] = 넣을
        new = "\n".join(lines)
        if "pathlib.Path(ne_paths.rel(" in new and not re.search(r"^import .*\bpathlib\b|^from pathlib", new, re.M):
            raise 멈춤("pathlib 이 없는데 relative_to 를 바꿈")
    return new, k


def 단계_경로(T, 알림):
    (T / "만들기" / "ne_paths.py").write_text(NE_PATHS, encoding="utf-8", newline="\n")
    합 = 0
    for 무늬 in 경로_대상:
        for f in sorted(T.glob(무늬)):
            if f.name == "ne_paths.py":
                continue
            text = f.read_text(encoding="utf-8")
            new, k = 경로_고치기(text, f.parent.name == "도구")
            if k:
                f.write_text(new, encoding="utf-8", newline="")
                합 += k
                알림(f"  {f.relative_to(T).as_posix()}: {k} 곳")
    # 서버: 주소 → 실제 폴더 (serve.py 의 Quiet 에 translate_path)
    sp = T / "편집기" / "serve.py"
    text = sp.read_text(encoding="utf-8")
    나뉜 = [f.read_text(encoding="utf-8") for f in (T / "편집기" / PKG).glob("*.py")]
    if not any("def translate_path" in t for t in [text] + 나뉜):
        S = 소스(text)
        q = next((n for n in S.tree.body if isinstance(n, ast.ClassDef) and n.name == "Quiet"), None)
        init = q and next((n for n in q.body if isinstance(n, ast.FunctionDef) and n.name == "__init__"), None)
        if not init:
            raise 멈춤("serve.py › class Quiet › __init__ 을 못 찾음")
        lines = text.split("\n")
        lines[init.end_lineno:init.end_lineno] = [
            "",
            "    def translate_path(self, path):                                  # 주소 (논리 경로) → 실제 폴더 (만들기/ne_paths.py — _work 를 밖에 둘 때)",
            "        return ne_paths.real(super().translate_path(path))",
        ]
        sp.write_text("\n".join(lines), encoding="utf-8", newline="")
        알림("  편집기/serve.py: Quiet.translate_path 더함")
    알림(f"경로: {합} 곳 바꿈")


# ---------------------------------------------------------------- 1 사용자 목록 한 곳

def 단계_사용자(T, 알림):
    js = T / "편집기" / "ui" / "머리.js"
    py = T / "만들기" / "hyeobeop.py"
    out = T / "편집기" / "사용자.json"
    jt, pt = js.read_text(encoding="utf-8"), py.read_text(encoding="utf-8")
    if "사용자.json" in jt and "사용자.json" in pt:
        알림("사용자: 이미 바뀜")
        return
    S = 소스(pt)
    값 = {}
    for n in S.tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("사용자들", "다른사람"):
            값[n.targets[0].id] = (ast.literal_eval(n.value), n)
    if set(값) != {"사용자들", "다른사람"}:
        raise 멈춤("hyeobeop.py 에서 사용자들 · 다른사람 = [...] 을 못 찾음")
    m = re.search(r"\n(\s*)const 사용자들 = (\[.*?\n\s*\]);[^\n]*", jt, re.S)
    if not m:
        raise 멈춤("머리.js 에서 const 사용자들 = [...] 을 못 찾음")
    js값 = json.loads(re.sub(r"([{,]\s*)([^\s:\"{},\[\]]+)\s*:", r'\1"\2":', re.sub(r",(\s*[\]}])", r"\1", m.group(2))))
    if js값 != 값["사용자들"][0]:
        raise 멈춤("머리.js 와 hyeobeop.py 의 사용자 목록이 다름 — 어느 쪽이 맞는지 정해야 함")
    data = {"_": "시연용 사용자 (로그인 전) — 화면 (ui/머리.js) 과 서버 (만들기/hyeobeop.py) 가 같이 읽음. 다른사람 = 시연 처음 데이터에만 (바꿔 들어갈 수 없음)",
            "사용자들": 값["사용자들"][0], "다른사람": 값["다른사람"][0]}
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    # 파이썬: 두 줄을 파일 읽기로
    a_s, a_e = S.자리(값["사용자들"][1])
    b_s, b_e = S.자리(값["다른사람"][1])
    if not a_e <= b_s:
        raise 멈춤("hyeobeop.py 사용자들 · 다른사람 순서가 다름")
    줄끝 = lambda i: S.b.find(b"\n", i) if S.b.find(b"\n", i) >= 0 else len(S.b)
    새 = (S.글(0, a_s)
          + "_사람 = json.load(open(ne_paths.at('편집기/사용자.json'), encoding='utf-8'))   # 시연용 사용자 — 화면과 같은 파일 (편집기/사용자.json)\n"
          + "사용자들 = _사람['사용자들']\n"
          + "다른사람 = _사람['다른사람']                                              # 시연 처음 데이터에만 (바꿔 들어갈 수는 없음)"
          + S.글(줄끝(b_e), len(S.b)))
    사이 = S.글(줄끝(a_e) + 1, b_s).strip()
    if 사이:
        raise 멈춤(f"hyeobeop.py 사용자들 · 다른사람 사이에 다른 줄이 있음: {사이[:60]}")
    if not re.search(r"^import .*\bjson\b", 새, re.M):
        raise 멈춤("hyeobeop.py 에 import json 이 없음")
    if "import ne_paths" not in 새:
        lines = 새.split("\n")
        i = max(k for k, l in enumerate(lines[:40]) if l.startswith(("import ", "from ")))
        lines.insert(i + 1, "import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)")
        새 = "\n".join(lines)
    py.write_text(새, encoding="utf-8", newline="")
    # 화면: 같은 파일을 동기로 읽음 (다른 화면 코드가 window.내정보 를 바로 씀 — 기다리지 않게)
    들여 = m.group(1)
    jt = (jt[:m.start()] + "\n" + 들여
          + "// 시연용 사용자 — 편집기/사용자.json (서버 만들기/hyeobeop.py 와 같은 파일). 동기로 읽음: 다른 화면 코드가 window.내정보 를 바로 씀\n" + 들여
          + 'const 사용자들 = (() => { const x = new XMLHttpRequest(); x.open("GET", new URL("../사용자.json", document.currentScript.src), false); x.send(); return JSON.parse(x.responseText).사용자들; })();'
          + jt[m.end():])
    js.write_text(jt, encoding="utf-8", newline="")
    알림(f"사용자: 편집기/사용자.json ({len(data['사용자들'])} + {len(data['다른사람'])} 명) · 머리.js · hyeobeop.py")


# ---------------------------------------------------------------- 4 serve.py 나누기

# 조각 이름 → (설명, 이 조각의 첫 함수들). 표에 없는 새 함수는 바로 앞 함수와 같은 조각으로 (명진님 코드는 기능별로 모여 있음)
조각표 = [
    ("chrome", "크롬 찾기 · 크롬으로 PDF · 조판 결과 읽기", ["크롬버전", "find_chrome", "chrome_run", "chrome_pdf", "chrome_result"]),
    ("design", "디자인틀 고치기 (적용 · 되돌리기 · 변경 기록) · 서체 이름 · 서체 비교", ["_get", "_set", "apply_changes", "서체이름", "서체비교"]),
    ("book", "권 · 회 · 편집 상태 · 확정 · 원고 버전 · 문제 바꾸기", ["_edit", "_kwon_hoe", "확정상태", "확정하기", "_sample_paths", "_orig_bb", "교정회차", "버전이름", "시연원고", "_book_keys", "_book_spares", "_build", "_교체반영"]),
    ("jobs", "오래 걸리는 일 (교정지 · PDF 출력 · 출고) — 스레드로", ["run_job"]),
    ("collab", "교정 협업 (시연용)", ["협업", "_협업보기"]),
    ("api", "/api/… 길 나누기 (편집 · 원고 · 검수 · 교정)", ["edit_api"]),
    ("web", "HTTP 처리 (파일 보여 주기 · POST 받기 · PDF 올림) · 서버 켜기", ["upload_pdf", "Quiet", "serve"]),
]
입구에_남김 = {"main"}
PKG = "serve_parts"


def 단계_나누기(T, 알림):
    sp = T / "편집기" / "serve.py"
    text = sp.read_text(encoding="utf-8")
    if f"from {PKG}." in text:
        알림("serve.py: 이미 나뉨")
        return
    S = 소스(text)
    body = S.tree.body
    lines = text.split("\n")

    def 줄(a, b):                                                       # 1부터, a..b 포함
        return "\n".join(lines[a - 1:b])

    정의 = {}                                                            # 이름 → node
    for n in body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            정의[n.name] = n
    표 = {f: 조각 for 조각, _, fs in 조각표 for f in fs}
    빠진 = [f for f in 표 if f not in 정의]
    if 빠진:
        알림(f"  (참고) 표에 있지만 serve.py 에 없는 함수: {빠진}")

    # 각 맨 위 문장 → 조각 (common · 조각 · 입구)
    자리 = []
    지금 = None
    for n in body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            if n.name in 입구에_남김:
                c = "입구"
            elif n.name in 표:
                c = 표[n.name]
            elif 지금:
                c = 지금
                알림(f"  (참고) 표에 없는 함수 {n.name} → 앞 함수와 같은 {c}")
            else:
                raise 멈춤(f"첫 함수 {n.name} 가 표에 없음")
            if c != "입구":
                지금 = c
        elif isinstance(n, ast.If) and "__main__" in ast.unparse(n.test):
            c = "입구"
        elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and n is body[0]:
            c = "docstring"
        else:
            c = "common"                                                 # import · 상수 · sys.path · 전역 dict
        자리.append((n, c))

    # 공통에 갈 대입이 함수를 부르면 안 됨
    for n, c in 자리:
        if c == "common":
            for x in ast.walk(n):
                if isinstance(x, ast.Name) and x.id in 정의:
                    raise 멈춤(f"{n.lineno} 줄 공통 문장이 함수 {x.id} 를 씀 — 나누는 표를 고쳐야 함")

    # 문장마다 원문 (앞 주석 줄 포함: 앞 문장 끝 다음 줄부터)
    덩 = []
    앞끝 = 0
    for n, c in 자리:
        시작 = n.lineno
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.decorator_list:
            시작 = min(d.lineno for d in n.decorator_list)
        덩.append((c, n, 줄(앞끝 + 1, n.end_lineno) if 앞끝 + 1 <= 시작 else 줄(시작, n.end_lineno)))
        앞끝 = n.end_lineno
    꼬리 = "\n".join(lines[앞끝:])

    # 이름 → 정의한 조각
    어디 = {}
    for c, n, _ in 덩:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            어디[n.name] = c
        elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        어디.setdefault(x.id, c)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                어디[(a.asname or a.name).split(".")[0]] = "import"
        elif isinstance(n, (ast.For,)):
            for x in ast.walk(n.target):
                if isinstance(x, ast.Name):
                    어디.setdefault(x.id, c)
    import_줄 = [t for c, n, t in 덩 if isinstance(n, (ast.Import, ast.ImportFrom))]
    import_줄 = [t.strip("\n") for t in import_줄]

    def 쓰는이름(nodes):
        s = set()
        for n in nodes:
            for x in ast.walk(n):
                if isinstance(x, ast.Name):
                    s.add(x.id)
        return s

    순서 = ["common"] + [c for c, _, _ in 조각표]
    모듈글 = {}
    for c in 순서:
        mine = [(n, t) for cc, n, t in 덩 if cc == c]
        if not mine:
            continue
        필요 = {}
        for x in sorted(쓰는이름([n for n, _ in mine])):
            w = 어디.get(x)
            if w and w not in ("import", c, "docstring", "입구"):
                if 순서.index(w) > 순서.index(c):
                    raise 멈춤(f"{c} 가 뒤 조각 {w} 의 {x} 를 씀 — 조각 순서를 바꿔야 함")
                필요.setdefault(w, []).append(x)
            if w == "입구":
                raise 멈춤(f"{c} 가 입구 (serve.py) 의 {x} 를 씀")
        설명 = dict((a, b) for a, b, _ in 조각표).get(c, "공통 — import · 상수 · 전역 (JOBS 등 같은 dict 를 모든 조각이 나눠 씀)")
        머리 = [f'"""serve.py 조각 — {설명}. tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""']
        if c == "common":
            글 = "\n".join(머리) + "\n" + "\n".join(t for _, t in mine).lstrip("\n").replace(
                "pathlib.Path(__file__).resolve().parent.parent", "pathlib.Path(__file__).resolve().parent.parent.parent") + "\n"
        else:
            글 = "\n".join(머리 + [f"import {PKG}.common  # noqa — sys.path (만들기) 를 먼저"] + import_줄 + [f"from {PKG}.{w} import {', '.join(sorted(v))}" for w, v in sorted(필요.items(), key=lambda x: 순서.index(x[0]))])
            글 += "\n" + "\n".join(t for _, t in mine) + "\n"
        if "__file__" in 글 and c != "common":
            raise 멈춤(f"{c} 조각이 __file__ 을 씀 — 자리가 바뀌므로 손봐야 함")
        모듈글[c] = 글

    # 입구 serve.py — docstring + import + 모든 이름 다시 내보냄 + main
    입구들 = [t for c, n, t in 덩 if c == "입구"]
    docstring = next((t for c, n, t in 덩 if c == "docstring"), "")
    내보낼 = {}
    for c, n, _ in 덩:
        if c in 모듈글:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                내보낼.setdefault(c, []).append(n.name)
            elif isinstance(n, (ast.Assign, ast.AnnAssign)):
                for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    for x in ast.walk(t):
                        if isinstance(x, ast.Name) and x.id not in 내보낼.get(c, []):
                            내보낼.setdefault(c, []).append(x.id)
    입구글 = [docstring.strip("\n"),
             "# 2026-11-30: 본문은 serve_parts/ 로 나눔 (tools/refactor/적용.py). 이 파일은 입구 · main 만 — 이름은 모두 그대로 (serve.Quiet 등)",
             "import sys as _sys, pathlib as _pathlib",
             "_sys.path.insert(0, str(_pathlib.Path(__file__).resolve().parent))   # serve_parts (다른 폴더에서 불러도)"]
    입구글 += [f"from {PKG}.{c} import *  # noqa" for c in 순서 if c in 모듈글]
    입구글 += [f"from {PKG}.{c} import {', '.join(v)}  # noqa — _ 로 시작하는 이름도" for c, v in 내보낼.items() if any(x.startswith("_") for x in v)]
    입구글 += [""] + [t for t in 입구들] + [꼬리]
    # 쓰는 이름이 다 있는지 — 입구 main 이 쓰는 것
    (sp.parent / PKG).mkdir(exist_ok=True)
    (sp.parent / PKG / "__init__.py").write_text('"""serve.py 를 나눈 조각들 (2026-11-30, tools/refactor/적용.py). 입구는 편집기/serve.py."""\n', encoding="utf-8", newline="\n")
    for c, g in 모듈글.items():
        (sp.parent / PKG / f"{c}.py").write_text(g, encoding="utf-8", newline="\n")
        알림(f"  편집기/{PKG}/{c}.py: {len(g.splitlines())} 줄")
    sp.write_text("\n".join(입구글).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
    알림(f"  편집기/serve.py: {len(입구글)} → 입구만")


# ---------------------------------------------------------------- 5 _work 를 git 밖으로 · 처음 상태는 seed/

def _git(T, *a):
    import subprocess
    if not (T / ".git").exists():
        return None
    r = subprocess.run(["git", "-C", str(T), "-c", "core.quotepath=off", *a], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise 멈춤(f"git {' '.join(a)}: {r.stderr.strip()[:200]}")
    return r.stdout


def 단계_seed(T, 알림):
    import shutil
    seed, work = T / "seed", T / "_work"
    if not seed.exists():
        추적 = _git(T, "ls-files", "_work")
        목록 = [l for l in 추적.splitlines() if l] if 추적 is not None else \
            [p.relative_to(T).as_posix() for p in sorted(work.rglob("*")) if p.is_file()]   # git 저장소가 아니면 (비교용 복사본) _work 전체
        if not 목록:
            raise 멈춤("_work 에 처음 상태로 쓸 파일이 없음")
        for r in 목록:
            d = seed / r[len("_work/"):]
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(T / r, d)
        알림(f"  seed/: _work 의 {len(목록)} 개 파일 (git 이 추적하던 것) 복사")
    if _git(T, "ls-files", "_work"):
        _git(T, "rm", "-r", "--cached", "-q", "_work")
        알림("  _work: git 추적에서 뺌 (파일은 그대로 · .gitignore 에 이미 있음)")
    cp = T / "편집기" / PKG / "common.py"
    t = cp.read_text(encoding="utf-8")
    if "seed_work()" not in t:
        t = t.rstrip("\n") + "\n\nne_paths.seed_work()                                                 # _work 가 없으면 seed/ 로 시작 (새로 받은 저장소 · Render, 2026-11-30)\n"
        cp.write_text(t, encoding="utf-8", newline="\n")
        알림(f"  편집기/{PKG}/common.py: 서버가 켜질 때 seed_work()")
    di = T / ".dockerignore"
    if di.exists() and "_work" not in di.read_text(encoding="utf-8").split():
        di.write_text(di.read_text(encoding="utf-8").rstrip("\n") + "\n_work\n", encoding="utf-8", newline="\n")
        알림("  .dockerignore: _work (이미지에는 seed/ 만)")
    알림("seed: 끝")


# ---------------------------------------------------------------- 6 옛 주소 화면 → 서버가 넘김

옛주소 = {   # 지운 화면 파일 → (새 화면, 넘기는 법). 화면 파일 안 location.replace 와 같은 일
    "홈.html": "내작업.html",
    "검수.html": "내작업.html",
    "교재목록.html": "칸",                                              # ?칸= 있으면 시리즈.html?칸=… 없으면 교재.html
}
옛주소_코드 = '''

# 옛 주소 (2026-11-30 — 넘기기만 하던 화면 파일을 지우고 서버가 넘김. tools/refactor/적용.py)
_옛주소 = {"/편집기/홈.html": "내작업.html", "/편집기/검수.html": "내작업.html", "/편집기/교재목록.html": "칸"}


def 옛주소(path):
    u = urllib.parse.urlsplit(path)
    새 = _옛주소.get(urllib.parse.unquote(u.path))
    if not 새:
        return None
    if 새 == "칸":
        칸 = urllib.parse.parse_qs(u.query).get("칸", [""])[0]
        return urllib.parse.quote("/편집기/시리즈.html") + "?" + urllib.parse.urlencode({"칸": 칸}) if 칸 else urllib.parse.quote("/편집기/교재.html")
    return urllib.parse.quote("/편집기/" + 새) + ("?" + u.query if u.query else "")
'''


def 단계_옛주소(T, 알림):
    wp = T / "편집기" / PKG / "web.py"
    t = wp.read_text(encoding="utf-8")
    if "def 옛주소" not in t:
        S = 소스(t)
        q = next((n for n in S.tree.body if isinstance(n, ast.ClassDef) and n.name == "Quiet"), None)
        if not q:
            raise 멈춤(f"{PKG}/web.py 에서 class Quiet 를 못 찾음")
        if any(isinstance(n, ast.FunctionDef) and n.name == "send_head" for n in q.body):
            raise 멈춤("Quiet 에 이미 send_head 가 있음 — 옛 주소 넘기기를 손으로 합쳐야 함")
        lines = t.split("\n")
        init = next(n for n in q.body if isinstance(n, ast.FunctionDef) and n.name == "__init__")
        lines[init.end_lineno:init.end_lineno] = [
            "",
            "    def send_head(self):                                             # 옛 주소 → 새 주소 (GET · HEAD)",
            "        새 = 옛주소(self.path)",
            "        if 새:",
            "            self.send_response(302); self.send_header(\"Location\", 새); self.end_headers()",
            "            return None",
            "        return super().send_head()",
        ]
        lines[q.lineno - 1:q.lineno - 1] = 옛주소_코드.strip("\n").split("\n") + ["", ""]
        wp.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        알림(f"  편집기/{PKG}/web.py: 옛 주소 넘기기")
    for 이름 in 옛주소:
        f = T / "편집기" / 이름
        if f.exists():
            글 = f.read_text(encoding="utf-8")
            if "옛 주소" not in 글 or "location.replace" not in 글 or len(글) > 1200:
                raise 멈춤(f"편집기/{이름} 이 넘기기만 하는 옛 화면이 아님 — 지우지 않음")
            if _git(T, "ls-files", f"편집기/{이름}"):
                _git(T, "rm", "-q", f"편집기/{이름}")
            else:
                f.unlink()
            알림(f"  편집기/{이름}: 지움")
    알림("옛 주소: 끝")


# ---------------------------------------------------------------- 실행

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("대상", nargs="?", default=str(SELF.parent.parent.parent))
    ap.add_argument("--단계", default="1,2,3,4,5,6")
    a = ap.parse_args()
    T = pathlib.Path(a.대상).resolve()
    if not (T / "편집기" / "serve.py").exists():
        sys.exit(f"{T} 에 편집기/serve.py 가 없음")
    단계 = set(a.단계.split(","))
    알림 = lambda s: print(s, flush=True)
    try:
        if "2" in 단계 or "3" in 단계:                                    # 2 (_work 설정) 는 3 (경로 한 곳) 위에 섬
            단계_경로(T, 알림)
        if "1" in 단계:
            단계_사용자(T, 알림)
        if "4" in 단계:
            단계_나누기(T, 알림)
        if "5" in 단계:                                                 # 5 · 6 은 4 (serve_parts) 위에 섬
            단계_seed(T, 알림)
        if "6" in 단계:
            단계_옛주소(T, 알림)
    except 멈춤 as e:
        sys.exit(f"멈춤: {e}")
    print("끝 — 확인: python tools/refactor/비교.py")


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        hasattr(_s, "reconfigure") and _s.reconfigure(encoding="utf-8", errors="replace")
    main()
