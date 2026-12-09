"""serve.py 조각 — 디자인틀 고치기 (적용 · 되돌리기 · 변경 기록) · 서체 이름 · 서체 비교. tools/refactor/적용.py 가 serve.py 에서 그대로 옮김 (고치려면 이 파일을)."""
import serve_parts.common  # noqa — sys.path (만들기) 를 먼저
import os, re, sys, glob, json, shutil, pathlib, subprocess, threading, argparse, time, urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
from serve_parts.common import BASE, LOG, ROOT, UTF8, _서체이름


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
    sys.path.insert(0, str(ne_paths.P("만들기"))); import jeongbon            # 디자인 정본 (2026-11-23) — 피그마 정본 칸은 피그마 판 반영으로만
    if not undo_of: jeongbon.막기(changes, who)
    for c in changes:
        f = (ne_paths.P(c["파일"])).resolve()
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
    r = subprocess.run([sys.executable, str(ne_paths.P("만들기") / "template_build.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", env=UTF8())
    return {"번호": rec["번호"], "바뀐것": rec["바뀐것"], "만들기": r.stdout.strip().splitlines()[-3:]}
def 서체이름(파일):
    """서체 파일 → 서체가 스스로 밝힌 이름 (name 표 4번 · 한글 이름 먼저). 파일은 편집기/포맷/**/fonts/ 에서 찾음 (git 밖)"""
    if 파일 not in _서체이름:
        이름 = 파일
        try:
            from fontTools.ttLib import TTFont
            p = next(ne_paths.P("편집기", "포맷").glob(f"**/fonts/{파일}"), None) or next((pathlib.Path(d) / 파일 for d in ("/Library/Fonts", pathlib.Path.home() / "Library/Fonts", "/System/Library/Fonts/Supplemental") if (pathlib.Path(d) / 파일).exists()), None)   # 맥 서체 폴더는 읽기만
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
    out = ne_paths.P("_work") / "서체비교"; out.mkdir(parents=True, exist_ok=True)
    def one(i, x):
        pdf = out / f"비교_{i}.pdf"
        args = [sys.executable, str(ne_paths.P("편집기", "serve.py")), "--pdf", "문제지", str(pdf), "--서체자리"] + (["--세트", x["세트"]] if x.get("세트") else []) + (["--서체법칙", x["법칙"]] if x.get("법칙") else [])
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
