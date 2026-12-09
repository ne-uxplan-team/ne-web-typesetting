"""25번(도표) 봉투의 source_data → 흑백 시험지형 인라인 SVG → 봉투 graph_image.

usage:
  python scripts/graph_svg.py <회차 또는 봉투 JSON> [--force] [--check]
    · 도표 봉투마다 graph_image가 비어 있으면 채운다(--force: 있어도 다시 그림). 덮기 전 파일은 .backup/에.
    · --check: 쓰지 않고 검사만(없음·깨짐·오류 마커).

- 그리는 것은 scripts/generate_svg.py(도표 SVG 전달 패키지 v1.4의 결정적 생성기 — 모델 호출 없음, 샘플과 같은 출력).
  입력 = source_data.graph_render_info + chart_data_csv + data_roles.series_dimension.ordered_values.
- source_data에 graph_render_info가 없거나 지원 밖(4계열 이상·가로 누적·값이 모두 0 등)이면 그리지 않고 이유를 알려 준다.
  그런 문항은 references/graph_svg/(프롬프트 v1.4)로 모델에게 그리게 하거나 source_data를 채운 뒤 다시 돌린다.
- 검사(validate): <svg>로 시작해 </svg>로 끝남 · XML로 읽힘 · 요소는 svg/rect/line/path/text만 · on* 속성·href·javascript: 없음 ·
  data-error 마커 없음 · viewBox 있음.
"""
import argparse
import datetime
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_svg import build_svg  # noqa: E402

ALLOWED = {"svg", "rect", "line", "path", "text"}


def leaves(env):
    return (env.get("problems") or []) if env.get("type") == "set" else [env]


def is_graph(env):
    return any(l.get("q_type_code") == "graph" for l in leaves(env))


def spec(env):
    """→ (render_info, csv, series) 또는 (None, 이유)."""
    sd = env.get("source_data") or {}
    ri, csv_text = sd.get("graph_render_info"), sd.get("chart_data_csv")
    if not isinstance(ri, dict) or not ri.get("title") or not csv_text:
        return None, "source_data에 graph_render_info(제목 포함)·chart_data_csv가 없음"
    try:
        series = sd["data_roles"]["series_dimension"]["ordered_values"]
    except (KeyError, TypeError):
        series = None
    rows = [r.split(",") for r in csv_text.strip().splitlines()]
    header = rows[0][1:]
    names = [s for s in (series or header) if s in header] or header
    if len(names) > 3:
        return None, f"계열이 {len(names)}개(3개까지 지원)"
    if ri.get("orientation") == "horizontal" and ri.get("bar_mode") == "stacked":
        return None, "가로 누적 막대는 지원하지 않음"
    try:
        vals = [float(x) for r in rows[1:] for x in r[1:]]
    except ValueError:
        return None, "CSV 값에 숫자가 아닌 것이 있음"
    if not vals or all(v == 0 for v in vals):
        return None, "값이 모두 0"
    ri = dict(ri)
    if ri.get("bar_mode") != "stacked":   # 패키지 권고: 1계열 single, 2계열 이상 grouped로 정규화
        ri["bar_mode"] = "single" if len(names) == 1 else "grouped"
    return (ri, csv_text, series), None


def make_svg(env):
    """→ (svg, None) 또는 (None, 이유)."""
    sp, why = spec(env)
    if sp is None:
        return None, why
    try:
        svg = build_svg(*sp)
    except Exception as e:  # noqa: BLE001
        return None, f"그리기 실패: {type(e).__name__}: {e}"
    bad = validate(svg)
    return (svg, None) if not bad else (None, "; ".join(bad))


def validate(svg):
    """문제 목록(없으면 [])."""
    if not isinstance(svg, str) or not svg.strip():
        return ["graph_image 비어 있음"]
    s = svg.strip()
    out = []
    if not s.startswith("<svg") or not s.endswith("</svg>"):
        out.append("<svg>…</svg> 한 덩어리가 아님(잘렸을 수 있음)")
    if 'data-error=' in s:
        out.append("오류 마커(data-error) — 그리지 못한 도표")
    try:
        root = ET.fromstring(s)
    except ET.ParseError as e:
        return out + [f"XML로 읽히지 않음: {e}"]
    if "viewBox" not in root.attrib:
        out.append("viewBox 없음")
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag not in ALLOWED:
            out.append(f"허용 밖 요소 <{tag}>")
        for k, v in el.attrib.items():
            name = k.split("}")[-1].lower()
            if name.startswith("on") or name == "href" or "javascript:" in str(v).lower():
                out.append(f"허용 밖 속성 {name}")
    return sorted(set(out))


def items_of(doc):
    if isinstance(doc, dict) and isinstance(doc.get("items"), list):
        return doc["items"]
    if isinstance(doc, list):
        return doc
    return [doc]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="도표 봉투 graph_image(SVG) 채우기·검사")
    ap.add_argument("path")
    ap.add_argument("--force", action="store_true", help="이미 있어도 다시 그림")
    ap.add_argument("--check", action="store_true", help="쓰지 않고 검사만")
    a = ap.parse_args()
    doc = json.load(open(a.path, encoding="utf-8"))
    changed, problems = 0, 0
    for env in items_of(doc):
        if not is_graph(env):
            continue
        q = env.get("q_number") or env.get("group_range")
        cur = env.get("graph_image")
        if a.check:
            bad = validate(cur) if cur else ["graph_image 없음"]
            print(f"Q{q}: " + ("OK" if not bad else "; ".join(bad)))
            problems += bool(bad)
            continue
        if cur and not a.force:
            bad = validate(cur)
            print(f"Q{q}: 이미 있음 — " + ("OK" if not bad else "; ".join(bad) + " (--force로 다시 그리기)"))
            problems += bool(bad)
            continue
        svg, why = make_svg(env)
        if svg is None:
            print(f"Q{q}: 그리지 않음 — {why}")
            problems += 1
            continue
        env["graph_image"] = svg
        changed += 1
        print(f"Q{q}: graph_image 채움 ({len(svg):,}자)")
    if changed and not a.check:
        bdir = os.path.join(os.path.dirname(os.path.abspath(a.path)), ".backup")
        os.makedirs(bdir, exist_ok=True)
        shutil.copy2(a.path, os.path.join(bdir, datetime.datetime.now().strftime("%Y%m%d-%H%M%S_") + os.path.basename(a.path)))
        tmp = a.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        os.replace(tmp, a.path)
        print(f"저장: {a.path} (원래 파일은 .backup/)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
