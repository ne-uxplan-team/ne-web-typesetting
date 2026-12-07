"""본문·해설 두 파일로 나눠 둔 회차를 회차 파일 하나로 합친다.

usage:
  python merge_split.py <본문.json> <해설.json> [-o <합친.json>]
  python merge_split.py <폴더>            # 폴더 안의 [번호_]본문_<이름>.json + [번호_]해설_<이름>.json 짝을 모두 합침

- 합친 파일: {"set", "guide", "items": [봉투…]} — 교정 툴·검증기·조판이 읽는 한 파일 회차 형식.
  이름은 <이름>.json(예: 01_본문_FINAL-01.json + 02_해설_FINAL-01.json → FINAL-01.json), 두 파일과 같은 폴더에.
- 짝 맞추기: 문항 번호(q_number), 세트는 group_range, 세트 안 하위 문항은 q_number.
- 본문 쪽 키 순서를 따르고 해설 쪽 키를 뒤에 붙인다. 같은 키에 값이 다르면 합치지 않고 멈춘다(어느 쪽이 맞는지 사람이 정함).
- 한쪽에만 있는 문항이 있으면 알려 주고 멈춘다. 이미 같은 이름의 합친 파일이 있으면 덮기 전에 .backup/에 남긴다.
- 25번(도표)은 문항 생성 스킬이 낸 PNG(chart_image, data/assets/)를 쓴다. SVG(graph_image)는 붙이지 않는 것이 기본 —
  필요하면 --svg 로 source_data에서 그려 붙일 수 있다(graph_svg.py).
  이미 graph_image가 있으면 그대로 두고, 그릴 수 없으면(도표 데이터 없음 등) 이유만 알려 주고 합치기는 계속한다.
  (예전 --no-svg 는 이제 기본값이라 받아만 둔다.)
"""
import argparse
import datetime
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import graph_svg  # noqa: E402 — 25번 도표 SVG

PAIR_RE = re.compile(r"^(?:\d+[_\-\s]*)?(본문|해설)[_\-\s]+(.+)\.json$", re.I)
ID_KEYS = ("type", "q_number", "group_range")


def items_of(doc):
    return doc["items"] if isinstance(doc, dict) and isinstance(doc.get("items"), list) else doc


def key(e):
    return e.get("q_number") if e.get("q_number") is not None else tuple(e.get("group_range") or [])


def label(k):
    return f"{k[0]}-{k[-1]}번" if isinstance(k, tuple) else f"{k}번"


def merge(body, exp):
    """반환: (합친 문서, 문제 목록). 문제가 있으면 합친 문서는 쓰지 말 것."""
    problems = []
    bi, ei = items_of(body), items_of(exp)
    emap = {key(e): e for e in ei}
    only_b = [key(b) for b in bi if key(b) not in emap]
    bkeys = {key(b) for b in bi}
    only_e = [key(e) for e in ei if key(e) not in bkeys]
    problems += [f"{label(k)}: 해설 파일에 없음" for k in only_b] + [f"{label(k)}: 본문 파일에 없음" for k in only_e]

    def put(dst, src, where):
        for k, v in src.items():
            if k in ID_KEYS or k == "problems":
                continue
            if k in dst and dst[k] != v:
                problems.append(f"{where}: '{k}' 값이 두 파일에서 다름")
                continue
            dst[k] = v

    out = []
    for b in bi:
        m = json.loads(json.dumps(b, ensure_ascii=False))
        e = emap.get(key(b))
        if e is None:
            out.append(m)
            continue
        put(m, e, label(key(b)))
        if e.get("problems"):
            pe = {p.get("q_number"): p for p in e["problems"]}
            for p in m.get("problems") or []:
                if p.get("q_number") in pe:
                    put(p, pe[p.get("q_number")], f"{label(key(b))}/{p.get('q_number')}번")
                else:
                    problems.append(f"{label(key(b))}/{p.get('q_number')}번: 해설 파일 세트에 없음")
        out.append(m)
    doc = {}
    for src in (body, exp):
        if isinstance(src, dict):
            for k, v in src.items():
                if k == "items":
                    continue
                if k in doc and doc[k] != v:
                    problems.append(f"파일 머리: '{k}' 값이 두 파일에서 다름({doc[k]!r} / {v!r})")
                doc.setdefault(k, v)
    doc["items"] = out
    return doc, problems


def write(path, doc):
    if os.path.isfile(path):
        bdir = os.path.join(os.path.dirname(path), ".backup")
        os.makedirs(bdir, exist_ok=True)
        shutil.copy2(path, os.path.join(bdir, datetime.datetime.now().strftime("%Y%m%d-%H%M%S_") + os.path.basename(path)))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def pairs_in(folder):
    halves = {}
    for f in sorted(os.listdir(folder)):
        m = PAIR_RE.match(f)
        if m:
            halves.setdefault(m.group(2), {})["body" if m.group(1) == "본문" else "exp"] = os.path.join(folder, f)
    return [(n, h["body"], h["exp"]) for n, h in sorted(halves.items()) if "body" in h and "exp" in h]


def add_svg(doc):
    """도표 봉투에 graph_image가 없으면 그려 붙인다. 반환: 알림 줄 목록."""
    notes = []
    for env in items_of(doc):
        if not graph_svg.is_graph(env):
            continue
        q = env.get("q_number") or env.get("group_range")
        if env.get("graph_image"):
            notes.append(f"Q{q} 도표 SVG: 이미 있음 — 그대로 둠")
            continue
        svg, why = graph_svg.make_svg(env)
        if svg:
            env["graph_image"] = svg
            notes.append(f"Q{q} 도표 SVG: 붙임({len(svg):,}자)")
        else:
            notes.append(f"Q{q} 도표 SVG: 못 붙임 — {why} (툴의 25번 카드 [SVG 도표 만들기]로 다시)")
    return notes


def run(body_path, exp_path, out_path, svg=False):
    load = lambda p: json.load(open(p, encoding="utf-8"))
    doc, problems = merge(load(body_path), load(exp_path))
    print(f"\n[{os.path.basename(body_path)} + {os.path.basename(exp_path)}]")
    if problems:
        print("  합치지 않았습니다 — 아래를 먼저 고쳐 주세요:")
        for p in problems:
            print("   -", p)
        return False
    notes = add_svg(doc) if svg else []
    write(out_path, doc)
    for line in notes:
        print("  " + line)
    n = sum(len(e.get("problems") or [None]) for e in doc["items"])
    print(f"  → {out_path}  (봉투 {len(doc['items'])}개 · 문항 {n}개 · set={doc.get('set')!r})")
    return True


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="본문·해설 두 파일 → 회차 파일 하나")
    ap.add_argument("paths", nargs="+", help="본문.json 해설.json  또는  폴더")
    ap.add_argument("-o", "--out", help="합친 파일 경로(두 파일을 줄 때만)")
    ap.add_argument("--svg", action="store_true", help="25번 도표 SVG(graph_image)를 source_data로 그려 붙임(기본은 안 붙임 — 도표는 PNG)")
    ap.add_argument("--no-svg", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    jobs = []
    if len(a.paths) == 1 and os.path.isdir(a.paths[0]):
        for name, b, e in pairs_in(a.paths[0]):
            jobs.append((b, e, os.path.join(a.paths[0], name + ".json")))
        if not jobs:
            print("이 폴더에 [번호_]본문_<이름>.json + [번호_]해설_<이름>.json 짝이 없습니다.")
            return 1
    else:
        files = [p for p in a.paths if p.lower().endswith(".json")]
        tag = {p: (PAIR_RE.match(os.path.basename(p)) or [None, None, None]) for p in files}
        body = next((p for p in files if tag[p][1] == "본문"), None)
        exp = next((p for p in files if tag[p][1] == "해설"), None)
        if len(files) == 2 and not (body and exp):   # 이름 규칙이 아니면 주어진 순서(본문, 해설)
            body, exp = files
        if not (body and exp):
            print("본문 파일과 해설 파일을 함께 주세요(파일 이름에 '본문'·'해설'이 들어가면 순서는 상관없음).")
            return 1
        stem = tag[body][2] if tag[body][2] else os.path.splitext(os.path.basename(body))[0] + "_합침"
        jobs.append((body, exp, a.out or os.path.join(os.path.dirname(os.path.abspath(body)), stem + ".json")))
    ok = all([run(*j, svg=a.svg) for j in jobs])
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
