#!/usr/bin/env python3
"""조판 화면 서버 + PDF — 폴더를 http://127.0.0.1:8802/ 로 보여 주고, --pdf 면 화면 없는 크롬으로 PDF.

쓰는 법:
  python3 server/serve.py                         → http://127.0.0.1:8802/editor/typeset.html?part=q
  python3 server/serve.py --pdf 문제지 _work/조판/문제지_01.pdf   (판: 문제지 | 해설 | OMR — OMR 은 --시작쪽 · --장수)
find_chrome · chrome_pdf 는 내신백신 v2 편집기/serve.py (← Grammar Inside 2) 에서 복사 (2026-11-12, 읽기만 해서).
"""
# 2026-11-30: 본문은 serve_parts/ 로 나눔 (tools/refactor/적용.py). 이 파일은 입구 · main 만 — 이름은 모두 그대로 (serve.Quiet 등)
import sys as _sys, pathlib as _pathlib
_sys.path.insert(0, str(_pathlib.Path(__file__).resolve().parent))   # serve_parts (다른 폴더에서 불러도)
from serve_parts.common import *  # noqa
from serve_parts.chrome import *  # noqa
from serve_parts.design import *  # noqa
from serve_parts.book import *  # noqa
from serve_parts.jobs import *  # noqa
from serve_parts.collab import *  # noqa
from serve_parts.api import *  # noqa
from serve_parts.web import *  # noqa
from serve_parts.common import ROOT, WORK, UTF8, PORT, BASE, LOG, EDIT, JOBS, _서체이름, HWAK, 조판결과  # noqa — _ 로 시작하는 이름도
from serve_parts.design import _get, _set, apply_changes, 서체이름, 서체비교  # noqa — _ 로 시작하는 이름도
from serve_parts.book import _edit, _kwon_hoe, 확정상태, 확정하기, _sample_paths, _orig_bb, 교정회차, 버전이름, _book_keys, _book_spares, _build, _교체반영  # noqa — _ 로 시작하는 이름도
from serve_parts.collab import 협업, _협업보기  # noqa — _ 로 시작하는 이름도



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
    ap.add_argument("--원고", default="", help="원고 JSON (폴더 기준 경로) — 2교 등")
    ap.add_argument("--해설시작", default="", help="해설 첫 쪽 번호 (별책 — 회마다 이어서)")
    ap.add_argument("--본문쪽", default="", help="해설 회 머리 「본문 p.N」 — 그 회가 본책에서 시작하는 쪽 (2026-11-20)")
    ap.add_argument("--빠른정답", action="store_true", help="해설 끝에 빠른 정답 쪽 (책 마지막 회가 아니어도 — 시험용)")   # 12/7 dev-mj 반영
    ap.add_argument("--시작쪽", default="", help="OMR 판: 첫 쪽 번호 (책 쪽 — 앞면은 늘 홀수 쪽, 2026-12-02)")
    ap.add_argument("--장수", default="", help="OMR 판: 몇 장 (기본 = 권 설정 회 수)")
    a = ap.parse_args()
    if not a.pdf:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), Quiet)
        print(f"http://127.0.0.1:{PORT}/editor/typeset.html?part=q", flush=True)
        srv.serve_forever()
    판, out = a.pdf
    chrome = find_chrome()
    if not chrome:
        raise SystemExit("크롬을 찾지 못했습니다")
    srv = serve(0)                                                     # --pdf = 빈 포트에 제 서버 (조판 결과를 이 프로그램이 받게 — 8802 화면 서버와 따로, 2026-11-19)
    port = srv.server_address[1] if srv else PORT
    url = f"http://127.0.0.1:{port}/" + urllib.parse.quote("editor/typeset.html") + "?" + urllib.parse.urlencode({"part": {"해설": "exp", "OMR": "omr"}.get(판, "q"),"round": a.회, **({"layout": a.짜기} if a.짜기 else {}), **({"tighten": a.좁힘} if a.좁힘 else {}), **({"loosen": a.늘림} if a.늘림 else {}), **({"set": a.세트} if a.세트 else {}), **({"fontRule": a.서체법칙} if a.서체법칙 else {}), **({"teacher": "1"} if a.교사 else {}), **({"quickAns": "1"} if a.빠른정답 else {}), **({"ms": a.원고.replace(os.sep, "/")} if a.원고 else {}), **({"expStart": a.해설시작} if a.해설시작 else {}), **({"bodyPages": a.본문쪽} if a.본문쪽 else {}), **({"startPage": a.시작쪽} if a.시작쪽 else {}), **({"sheets": a.장수} if a.장수 else {}), **({"format": os.environ["NB_FORMAT"]} if os.environ.get("NB_FORMAT") else {})})   # 12/7 주소 키 영문 (CLI 옵션 이름 --원고 등은 그대로) · 판 (문제지 · 해설 · OMR) → part=q|exp|omr (12/8 OMR 이어 줌)   # 포맷 = 환경 NB_FORMAT (없으면 권 설정 포맷)
    if a.서체자리: url += "&fontSlot=1"
    stamp = f"{int(time.time() * 1000)}_{os.getpid()}"   # 함께 찍을 때 크롬 프로필 폴더가 겹치지 않게 (2026-11-16)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    url += "&" + urllib.parse.urlencode({"resultKey": stamp})             # 조판 화면이 결과를 서버에 보냄 → 크롬 한 번 (PDF 찍기) 으로 결과까지 (2026-11-19 — 해설 93 초의 절반이 두 번째 짜기)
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
