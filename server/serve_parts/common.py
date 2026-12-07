"""serve.py 조각 — 공통 — import · 상수 · 전역 (JOBS 등 같은 dict 를 모든 조각이 나눠 씀). tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent.parent / "pipeline"))          # 콘텐츠틀 입구 · 문제은행 (문제 변경하기)
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
WORK = ne_paths.P("_work") / "크롬"
UTF8 = lambda: {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}   # 윈도: 하위 파이썬도 UTF-8 로 찍게 — 없으면 cp949 라 ⚠ ✔ 를 못 찍고 멈춤 (2026-11-23 내신백신 윈도 시험)
PORT = 8802   # 이 폴더 고정 (2026-11-12 사용자) — 내신백신 8801 과 겹치지 않게


BASE = ne_paths.P("포맷")                                                # 시리즈(기본_SYNC) · 권(파이널) 포맷 JSON 만
LOG = BASE / "기본_SYNC" / "변경기록.json"


# ---------------------------------------------------------------- 권 편집기 (편집기/book-editor.html) — 원고 넣기 · 저장 · 교정지 · 주석 · 바뀐 곳 · 출고
# 바탕: 내신백신 v2 편집기 앱.js (작업 저장 · 교정지 PDF · 단계) 의 흐름을 읽고 이 폴더 도구(만들기/gyojeong.py)로 새로 씀 (2026-11-12)
EDIT = ne_paths.P("_work") / "편집"
JOBS = {}


_서체이름 = {}


HWAK = ne_paths.P("_work") / "검수" / "확정.json"                             # 회차마다 확정 기록 {"<권>_<회>": {버전, 이름, 시각}} (2026-11-17)


조판결과 = {}                                                        # 열쇠 → 조판 결과 (--pdf 한 번 찍기)

ne_paths.seed_work()                                                 # _work 가 없으면 seed/ 로 시작 (새로 받은 저장소 · Render, 2026-11-30)
