"""경로 한 곳 (2026-11-30, tools/refactor/적용.py 가 만듦).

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

# 논리 경로 → 실제 폴더 (2026-12-02 역할별 구조로 옮김 — docs/구조.md). 논리 경로 = 옛 자리 · 화면 주소 (/편집기/… · /포맷/…) 그대로.
# 하위 경로도 됨 — 가장 긴 것이 이김 (편집기/엔진 → engine, 나머지 편집기 → app/pages)
폴더 = {
    "_work": os.environ.get("NE_WORK_DIR") or os.path.join(ROOT_S, "_work"),   # 작업 결과 · 편집 상태 · 원고 사본 (서버가 씀)
    "원고": os.path.join(ROOT_S, "data", "manuscripts"),                        # 권 설정 · 목록 · 조립표
    "자료": os.path.join(ROOT_S, "data", "assets"),                             # 참고 자료 (git 밖)
    "포맷": os.path.join(ROOT_S, "data", "formats"),                            # 디자인틀 정본
    "편집기": os.path.join(ROOT_S, "app", "pages"),                             # 화면 (html)
    "편집기/ui": os.path.join(ROOT_S, "app", "ui"),                             # 화면 공통 (머리 · 책 띠 · 스타일)
    "편집기/엔진": os.path.join(ROOT_S, "engine"),                              # 조판 엔진 (JS)
    "편집기/포맷": os.path.join(ROOT_S, "data", "formats-built"),               # 만든 포맷 (template_build.py 가 만듦)
    "편집기/serve.py": os.path.join(ROOT_S, "server", "serve.py"),              # 서버 입구
    "편집기/serve_parts": os.path.join(ROOT_S, "server", "serve_parts"),        # 서버 조각
    "편집기/users.json": os.path.join(ROOT_S, "data", "users.json"),          # 시연용 사용자
    # 화면 주소 영문 (2026-12-02) — /editor/… 도 같은 곳. 화면이 상대 경로 (ui/ · 엔진/ · 포맷/ · ../users.json) 로 읽어서 /editor/ 아래도 같은 짝이 있어야 함
    "editor": os.path.join(ROOT_S, "app", "pages"),
    "editor/ui": os.path.join(ROOT_S, "app", "ui"),
    "editor/엔진": os.path.join(ROOT_S, "engine"),
    "editor/포맷": os.path.join(ROOT_S, "data", "formats-built"),
    "editor/users.json": os.path.join(ROOT_S, "data", "users.json"),
    "만들기": os.path.join(ROOT_S, "pipeline"),                                 # 파이썬 도구 (원고 → 엔진 입력 · PDF)
    "도구": os.path.join(ROOT_S, "tools", "checks"),                            # 검사 도구
    "문서": os.path.join(ROOT_S, "docs", "engine"),
}
_옮김 = {k: os.path.abspath(v) for k, v in 폴더.items() if os.path.abspath(v) != os.path.join(ROOT_S, *k.split("/"))}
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
    a = os.path.abspath(p)
    if a != ROOT_S and not a.startswith(ROOT_S + os.sep):
        return p
    r = os.path.relpath(a, ROOT_S).replace(os.sep, "/")
    for k in sorted(_옮김, key=len, reverse=True):                    # 가장 긴 논리 경로부터
        if r == k or r.startswith(k + "/"):
            return os.path.join(_옮김[k], *[x for x in r[len(k):].split("/") if x])
    return p


def rel(p):
    """실제 자리 → 논리 경로 (/ 로)"""
    a = os.path.abspath(str(p))
    for 이름, 실제 in sorted(_옮김.items(), key=lambda x: -len(x[1])):
        if a == 실제 or a.startswith(실제 + os.sep):
            return "/".join([이름] + [x for x in os.path.relpath(a, 실제).split(os.sep) if x not in ("", ".")])
    return os.path.relpath(a, ROOT_S).replace(os.sep, "/")


SEED = os.path.join(ROOT_S, "data", "seed")                                  # _work 처음 상태 (git 에 있는 시연 데이터 — _work 는 git 밖)


def seed_work():
    """_work 가 없거나 비었으면 seed/ 를 복사해 시작 (새로 받은 저장소 · Render 가 다시 켜질 때). 이미 있으면 그대로"""
    import shutil
    w = 폴더["_work"]
    if os.path.isdir(SEED) and not (os.path.isdir(w) and os.listdir(w)):
        shutil.copytree(SEED, w, dirs_exist_ok=True)
        return True
    return False
