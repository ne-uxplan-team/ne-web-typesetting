#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""막대 도표 SVG 생성기 (수능형 영어 도표 / 흑백).

JSON(items[].graph_render_info + graph_source_data) -> inline <svg> 문자열.
지원 케이스: vertical grouped / vertical single / horizontal grouped / vertical stacked(100%).

사용법
  python generate_svg.py <ID>_q25.json                     # 같은 폴더 기준 svg 문자열을 stdout 으로
  python generate_svg.py <ID>_q25.json -o out.svg -j out.json
  python generate_svg.py --all <입력폴더> <출력폴더>        # svg/ , json/ 하위 폴더에 일괄 생성

라이브러리 사용
  from generate_svg import build_svg
  svg = build_svg(render_info_dict, csv_text, ordered_series=[...])

렌더러 규칙: <pattern> 미사용(빗금은 직접 계산한 <path> 선분), 모든 <text> 에 font-family="Caladea",
viewBox 필수, 외부 참조/이미지 없음.
"""
import argparse
import csv
import io
import json
import math
import os
import re
import sys

FONT = "Caladea"
INK = "#000"
GRAY = "#9e9e9e"
LW = 1.5            # 축/막대 선 굵기
W = 820             # 기본 viewBox 폭

# 시스템 상수(폰트 크기)
FS_TITLE, FS_TICK, FS_CAT, FS_VAL, FS_LEG, FS_UNIT = 22, 17, 17, 16, 17, 17

# 막대 모양(범례 순서대로) : (bar_mode, 계열 수) -> fill kinds
def fill_kinds(mode, n):
    extra = ["lightgray", "dark", "white", "gray"]
    if mode == "single":
        base = ["white"]
    elif mode == "stacked":
        base = ["gray", "white", "hatch"]
    elif n == 2:
        base = ["white", "gray"]
    else:
        base = ["hatch", "white", "gray"]
    while len(base) < n:
        base.append(extra[(len(base) - 3) % len(extra)] if len(base) >= 3 else "white")
    return base[:n]

# PNG 가 다른 소수 케이스: 샘플 ID 별 스타일 덮어쓰기
STYLE_OVERRIDES = {}   # 샘플별 예외 없음 (세로형은 카테고리명 항상 표시, 가로형은 항상 생략)

# JSON 에 graph_render_info / graph_source_data 가 비어 있는 샘플 (PNG 에서 옮겨 적음)
FALLBACK_SPECS = {
    "SN-01": {
        "render_info": {
            "chart_family": "bar", "orientation": "vertical", "bar_mode": "stacked",
            "title": "Share of Cereals Allocated to Three Uses in Four Countries, 2022",
            "x_axis": "Country", "x_scale": "categorical", "x_unit": "(Country)",
            "y_axis": "(%)", "y_scale": "linear", "y_unit": "(%)",
        },
        "csv": "Country,Human food,Animal feed,Industrial use\n"
               "China,48,42,10\nUnited States,11,47,42\nIndia,60,32,8\nFrance,20,55,25\n",
        "series": ["Human food", "Animal feed", "Industrial use"],
    },
}


# ----------------------------------------------------------------- helpers
def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def num(x):
    s = ("%.2f" % x).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def tw(s, fs):
    """Caladea(Cambria 호환 세리프) 대략 폭 추정."""
    w = 0.0
    for ch in str(s):
        if ch.isdigit():
            w += 0.52
        elif ch == " ":
            w += 0.24
        elif ch.isupper():
            w += 0.62
        elif ch.isalpha():
            w += 0.48
        else:
            w += 0.34
    return w * fs


def fmt_label(raw):
    """CSV 원문 문자열 서식 유지 + 천 단위 쉼표 (5.0 -> 5.0, 1060 -> 1,060)."""
    raw = raw.strip()
    m = re.fullmatch(r"(-?)(\d+)(\.\d+)?", raw)
    if not m:
        return raw
    sign, ip, dp = m.group(1), m.group(2), m.group(3) or ""
    return sign + "{:,}".format(int(ip)) + dp


def clean_unit(s):
    """'(%)' / '%' / 'Population (millions)' / 'billion dollars' -> 괄호 없는 단위 텍스트."""
    if not s:
        return None
    s = s.strip()
    m = re.fullmatch(r"\(\s*(.*?)\s*\)", s)
    if m:
        return m.group(1)
    return s


def extract_unit(unit, axis_name):
    """단위 필드 우선, 없으면 축 이름의 괄호 안, 그래도 없으면 percent 유추, 마지막으로 축 이름."""
    u = clean_unit(unit)
    if u:
        return u
    if axis_name:
        m = re.search(r"\(([^)]*)\)", axis_name)
        if m and m.group(1).strip():
            return m.group(1).strip()
        if axis_name.strip() in ("%",) or "percent" in axis_name.lower():
            return "%"
        return axis_name.strip()
    return None


def parse_csv(text):
    rows = list(csv.reader(io.StringIO(text.strip("\n"))))
    header, body = rows[0], [r for r in rows[1:] if r]
    cats = [r[0] for r in body]
    return header[1:], cats, body   # 첫 열은 무조건 카테고리


def hatch_path(x0, y0, x1, y1, d=10.0, inset=0.8):
    """사각형 안에 '/' 방향 빗금 선분을 직접 계산(클립 불필요)."""
    x0 += inset; y0 += inset; x1 -= inset; y1 -= inset
    if x1 <= x0 or y1 <= y0:
        return ""
    segs = []
    c = math.ceil((x0 + y0) / d) * d
    end = x1 + y1
    while c <= end:
        xa = max(x0, c - y1)
        xb = min(x1, c - y0)
        if xb - xa > 0.5:
            segs.append("M%s %sL%s %s" % (num(xa), num(c - xa), num(xb), num(c - xb)))
        c += d
    return "".join(segs)


def nice_axis(maxv, plot_len, clear_px, forced=None):
    """0 시작 눈금: (top, step).  규칙: 눈금 칸 수는 항상 4, top = 4*step.
    step 은 {1,2,3,5} x 10^p 중 (top >= vmax 이고 막대 위 라벨 여유 (top-vmax)/top*plot_len >= clear_px)
    를 만족하는 가장 작은 값."""
    if forced:
        return forced
    for p in range(-3, 10):
        for m in (1, 2, 3, 5):
            step = round(m * 10.0 ** p, 6)
            top = 4 * step
            if top >= maxv - 1e-9 and (top - maxv) / top * plot_len >= clear_px - 1e-9:
                return top, step
    return maxv, maxv


def ticks(vmax, step):
    out, i = [], 0
    while i * step <= vmax + 1e-9:
        out.append(round(i * step, 6))
        i += 1
    return out


class Svg:
    def __init__(self):
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, fs, anchor="start", weight=None):
        w = ' font-weight="%s"' % weight if weight else ""
        self.add('<text x="%s" y="%s" font-family="%s" font-size="%s" text-anchor="%s"%s fill="%s">%s</text>'
                 % (num(x), num(y), FONT, num(fs), anchor, w, INK, esc(s)))

    def line(self, x1, y1, x2, y2, w=LW):
        self.add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"/>'
                 % (num(x1), num(y1), num(x2), num(y2), INK, num(w)))

    def rect(self, x, y, w, h, kind):
        fill = {"white": "#fff", "hatch": "#fff", "gray": GRAY, "lightgray": "#d6d6d6", "dark": "#5e5e5e"}[kind]
        self.add('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="%s" stroke-width="%s"/>'
                 % (num(x), num(y), num(w), num(h), fill, INK, num(LW)))
        if kind == "hatch":
            d = hatch_path(x, y, x + w, y + h)
            if d:
                self.add('<path d="%s" fill="none" stroke="%s" stroke-width="1.2"/>' % (d, INK))


def draw_title(svg, title, cx, size=FS_TITLE, maxw=W - 20):
    lines = title.split("\n")
    fs = size
    widest = max(tw(l, fs) for l in lines)
    if widest > maxw:
        fs = max(14, size * maxw / widest)
    for i, l in enumerate(lines):
        svg.text(cx, 34 + i * 25, l, fs, "middle")
    return len(lines)


def legend_swatch(svg, x, y, kind):
    svg.rect(x, y, 30, 20, kind)


def legend_block_size(names, fs=FS_LEG):
    return 30 + 17 + max(tw(n, fs) for n in names), 32 * len(names)


def draw_legend_vertical(svg, x, y, names, kinds):
    for i, (n, k) in enumerate(zip(names, kinds)):
        legend_swatch(svg, x, y + 32 * i, k)
        svg.text(x + 47, y + 32 * i + 15.5, n, FS_LEG)


# ----------------------------------------------------------------- vertical (grouped / single)
def build_vertical(ri, names, cats, vals, raws, opts):
    mode = ri["bar_mode"]
    N, C = len(names), len(cats)
    kinds = fill_kinds(mode, N)
    vunit = extract_unit(ri.get("y_unit"), ri.get("y_axis"))
    cname = clean_unit(ri.get("x_unit")) or clean_unit(ri.get("x_axis"))
    show_cname = opts.get("show_category_name", True) and bool(cname)
    title = ri["title"]
    nlines = len(title.split("\n"))

    unit_txt = "(%s)" % vunit if vunit else None
    left = 80
    if unit_txt:
        left = max(left, math.ceil(tw(unit_txt, FS_UNIT)) + 20 + 13)
    right = W - 20
    top = 60 + 25 * (nlines - 1)
    ph = 362
    bottom = top + ph
    pw = right - left
    slot = pw / C
    gw = 0.78 * slot
    bw = gw / N if mode != "single" else gw
    vmax = max(max(r) for r in vals)

    percent = (vunit or "").strip() == "%"
    forced = (100, 20) if percent and 20 <= vmax <= 100 else None
    ymax, step = nice_axis(vmax, ph, 0.06 * ph, forced)

    # 범례 위치(상단 좌/우 중 막대와 겹치지 않는 쪽) — 범례가 있는 경우만
    legend_pos = None
    if mode != "single":
        lw_, lh_ = legend_block_size(names)
        while legend_pos is None:
            for pos in ("left", "right"):
                lx = left + 14 if pos == "left" else right - 14 - lw_
                ly = top + 15
                hit = False
                for ci in range(C):
                    for si in range(N):
                        bx0 = left + slot * ci + (slot - gw) / 2 + bw * si
                        btop = bottom - vals[ci][si] / ymax * ph - 22
                        if bx0 < lx + lw_ + 4 and bx0 + bw > lx - 4 and btop < ly + lh_ + 4:
                            hit = True
                if not hit:
                    legend_pos = (pos, lx, ly)
                    break
            else:
                ymax += step      # 둘 다 겹치면 축을 한 칸 늘린다
    sv = Svg()
    cname_y = bottom + 60
    H = (bottom + 98) if show_cname else (bottom + 50)
    sv.add('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">' % (W, H, W, H))
    sv.add('<rect x="0" y="0" width="%d" height="%d" fill="#fff"/>' % (W, H))
    draw_title(sv, title, (left + right) / 2)
    if unit_txt:
        sv.text(left - 13, top - 14, unit_txt, FS_UNIT, "end")
    # y ticks
    for t in ticks(ymax, step):
        y = bottom - t / ymax * ph
        sv.line(left - 6, y, left, y)
        sv.text(left - 10, y + 6, num(t), FS_TICK, "end")
    # bars + labels
    cat_fs = FS_CAT
    widest = max(tw(c, cat_fs) for c in cats)
    if widest > slot - 8:
        cat_fs = max(12, cat_fs * (slot - 8) / widest)
    for ci in range(C):
        gx = left + slot * ci + (slot - gw) / 2
        for si in range(N):
            v = vals[ci][si]
            h = v / ymax * ph
            x = gx + bw * si
            sv.rect(x, bottom - h, bw, h, kinds[si])
            lab = fmt_label(raws[ci][si])
            fs = FS_VAL
            if tw(lab, fs) > bw - 1 and mode != "single":
                fs = max(12, fs * (bw - 1) / tw(lab, fs))
            sv.text(x + bw / 2, bottom - h - 5, lab, fs, "middle")
        cx = left + slot * (ci + 0.5)
        sv.line(cx, bottom, cx, bottom + 6)
        sv.text(cx, bottom + 28, cats[ci], cat_fs, "middle")
    sv.add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width="%s"/>'
           % (num(left), num(top), num(pw), num(ph), INK, num(LW)))
    if show_cname:
        sv.text(right, cname_y, "(%s)" % cname, FS_UNIT, "end")
    if legend_pos:
        draw_legend_vertical(sv, legend_pos[1], legend_pos[2], names, kinds)
    sv.add("</svg>")
    return "\n".join(sv.parts)


# ----------------------------------------------------------------- horizontal grouped
def build_horizontal(ri, names, cats, vals, raws, opts):
    N, C = len(names), len(cats)
    kinds = fill_kinds("grouped", N)
    vunit = extract_unit(ri.get("x_unit"), ri.get("x_axis"))
    title = ri["title"]
    nlines = len(title.split("\n"))
    maxlab = max(tw(c, FS_CAT) for c in cats)
    left = max(90, math.ceil(maxlab) + 34)
    right = W - 30
    top = 60 + 25 * (nlines - 1)
    slot = 86 if N <= 3 else 86 + 16 * (N - 3)
    ph = slot * C
    bottom = top + ph
    pw = right - left
    gw = 0.78 * slot
    bh = gw / N
    vmax = max(max(r) for r in vals)
    # 라벨 폭까지 포함해 축 최대값 결정
    lab_w = max(tw(fmt_label(r), FS_VAL) for row in raws for r in row) + 8
    xmax, step = nice_axis(vmax, pw, lab_w)

    # 범례: 오른쪽 아래 → 오른쪽 위 → 왼쪽 아래 → 왼쪽 위
    lw_, lh_ = legend_block_size(names)
    legend = None
    while legend is None:
        for pos in ("br", "tr", "bl", "tl"):
            lx = right - 14 - lw_ if pos[1] == "r" else left + 14
            ly = bottom - 12 - lh_ + 12 if pos[0] == "b" else top + 12
            ly = bottom - 14 - (lh_ - 12) if pos[0] == "b" else top + 12
            hit = False
            for ci in range(C):
                for si in range(N):
                    by0 = top + slot * ci + (slot - gw) / 2 + bh * si
                    bx1 = left + vals[ci][si] / xmax * pw + lab_w
                    if by0 < ly + lh_ and by0 + bh > ly - 4 and bx1 > lx - 4 and (left + 0) < lx + lw_:
                        hit = True
            if not hit:
                legend = (lx, ly)
                break
        else:
            xmax += step
    sv = Svg()
    H = bottom + 80
    sv.add('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">' % (W, H, W, H))
    sv.add('<rect x="0" y="0" width="%d" height="%d" fill="#fff"/>' % (W, H))
    draw_title(sv, title, (left + right) / 2)
    for t in ticks(xmax, step):
        x = left + t / xmax * pw
        sv.line(x, bottom, x, bottom + 6)
        sv.text(x, bottom + 26, num(t), FS_TICK, "middle")
    for ci in range(C):
        gy = top + slot * ci + (slot - gw) / 2
        for si in range(N):
            v = vals[ci][si]
            w = v / xmax * pw
            y = gy + bh * si
            sv.rect(left, y, w, bh, kinds[si])
            sv.text(left + w + 3, y + bh / 2 + 5, fmt_label(raws[ci][si]), FS_VAL - 1, "start")
        cy = top + slot * (ci + 0.5)
        sv.line(left - 6, cy, left, cy)
        sv.text(left - 12, cy + 6, cats[ci], FS_CAT, "end")
    sv.add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width="%s"/>'
           % (num(left), num(top), num(pw), num(ph), INK, num(LW)))
    if vunit:
        sv.text((left + right) / 2, bottom + 56, "(%s)" % vunit, FS_UNIT - 1, "middle")
    draw_legend_vertical(sv, legend[0], legend[1], names, kinds)
    sv.add("</svg>")
    return "\n".join(sv.parts)


# ----------------------------------------------------------------- vertical stacked (100%)
def build_stacked(ri, names, cats, vals, raws, opts):
    N, C = len(names), len(cats)
    kinds = fill_kinds("stacked", N)
    vunit = extract_unit(ri.get("y_unit"), ri.get("y_axis"))
    cname = clean_unit(ri.get("x_unit")) or clean_unit(ri.get("x_axis"))
    show_cname = opts.get("show_category_name", True) and bool(cname)
    title = ri["title"]
    nlines = len(title.split("\n"))
    unit_txt = "(%s)" % vunit if vunit else None
    left = 80
    if unit_txt:
        left = max(left, math.ceil(tw(unit_txt, FS_UNIT)) + 20 + 13)
    right = W - 100
    top = 60 + 25 * (nlines - 1)
    ph = 322
    bottom = top + ph
    pw = right - left
    unit = pw / (C - 0.1)           # xlim [-0.45, C-0.55]
    bw = 0.55 * unit
    # 100% 누적: 합이 100 이 아니면 정규화하지 않고 합 그대로 100 기준(원본 값 유지)
    sv = Svg()
    H = bottom + 108
    sv.add('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">' % (W, H, W, H))
    sv.add('<rect x="0" y="0" width="%d" height="%d" fill="#fff"/>' % (W, H))
    draw_title(sv, title, (left + right) / 2)
    if unit_txt:
        sv.text(left - 13, top - 14, unit_txt, FS_UNIT, "end")
    for t in range(0, 101, 20):
        y = bottom - t / 100 * ph
        sv.line(left - 6, y, left, y)
        sv.text(left - 10, y + 6, str(t), FS_TICK, "end")
    for ci in range(C):
        cx = left + unit * (0.45 + ci)
        acc = 0.0
        for si in range(N):
            v = vals[ci][si]
            y1 = bottom - acc / 100 * ph
            h = v / 100 * ph
            sv.rect(cx - bw / 2, y1 - h, bw, h, kinds[si])
            lab = fmt_label(raws[ci][si])
            fs = FS_VAL
            ly = y1 - h / 2 + 5.5
            if kinds[si] == "hatch":      # 빗금 위 가독성: 흰 배경 박스
                lw2 = tw(lab, fs) + 6
                sv.add('<rect x="%s" y="%s" width="%s" height="%s" fill="#fff"/>'
                       % (num(cx - lw2 / 2), num(ly - 14), num(lw2), num(19)))
            sv.text(cx, ly, lab, fs, "middle")
            acc += v
        sv.line(cx, bottom, cx, bottom + 6)
        sv.text(cx, bottom + 28, cats[ci], FS_CAT, "middle")
    sv.add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width="%s"/>'
           % (num(left), num(top), num(pw), num(ph), INK, num(LW)))
    if show_cname:
        sv.text(W - 20, bottom + 28, "(%s)" % cname, FS_UNIT, "end")
    # 하단 가로 범례(범례 순서 = 아래→위 누적 순서)
    items = [30 + 14 + tw(n, FS_LEG) for n in names]
    gap = 34
    total = sum(items) + gap * (N - 1)
    x = (left + right) / 2 - total / 2
    cy = bottom + 70
    for n, k, wi in zip(names, kinds, items):
        legend_swatch(sv, x, cy - 10, k)
        sv.text(x + 44, cy + 5.5, n, FS_LEG)
        x += wi + gap
    sv.add("</svg>")
    return "\n".join(sv.parts)


# ----------------------------------------------------------------- public API
def build_svg(ri, csv_text, ordered_series=None, opts=None):
    opts = opts or {}
    header, cats, body = parse_csv(csv_text)
    names = [s for s in (ordered_series or header) if s in header] or header
    idx = [header.index(n) + 1 for n in names]
    raws = [[r[i] for i in idx] for r in body]
    vals = [[float(x) for x in row] for row in raws]
    orient, mode = ri.get("orientation", "vertical"), ri.get("bar_mode", "grouped")
    if mode == "stacked":
        return build_stacked(ri, names, cats, vals, raws, opts)
    if orient == "horizontal":
        return build_horizontal(ri, names, cats, vals, raws, opts)
    return build_vertical(ri, names, cats, vals, raws, opts)


def spec_for_item(item, sample_id):
    ri, sd = item.get("graph_render_info"), item.get("graph_source_data")
    if ri and sd and sd.get("chart_data_csv"):
        try:
            series = sd["data_roles"]["series_dimension"]["ordered_values"]
        except Exception:
            series = None
        return ri, sd["chart_data_csv"], series, False
    fb = FALLBACK_SPECS.get(sample_id)
    if fb:
        return fb["render_info"], fb["csv"], fb["series"], True
    return None


def sample_id_of(path):
    return re.sub(r"_q\d+\.json$", "", os.path.basename(path))


def process_json(path):
    """-> (svg_list, json_text_with_graph_image, notes)"""
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    data = json.loads(raw)
    sid = sample_id_of(path)
    svgs, notes = [], []
    for it in data.get("items", []):
        sp = spec_for_item(it, sid)
        if not sp:
            continue
        ri, csv_text, series, fallback = sp
        svg = build_svg(ri, csv_text, series, STYLE_OVERRIDES.get(sid, {}))
        it["graph_image"] = svg
        svgs.append(svg)
        if fallback:
            notes.append("graph_render_info/graph_source_data 가 null 이라 PNG 에서 옮긴 내장 스펙 사용")
    indent = 2 if re.match(r"\{\s*\n  \"", raw) else None
    return svgs, json.dumps(data, ensure_ascii=False, indent=indent), notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="JSON 파일 (--all 이면 입력 폴더)")
    ap.add_argument("dst", nargs="?", help="--all 일 때 출력 폴더")
    ap.add_argument("-o", "--svg-out")
    ap.add_argument("-j", "--json-out")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    if a.all:
        os.makedirs(os.path.join(a.dst, "svg"), exist_ok=True)
        os.makedirs(os.path.join(a.dst, "json"), exist_ok=True)
        for fn in sorted(os.listdir(a.src)):
            if not fn.endswith("_q25.json"):
                continue
            svgs, js, notes = process_json(os.path.join(a.src, fn))
            base = fn[:-5]
            with open(os.path.join(a.dst, "svg", base + ".svg"), "w", encoding="utf-8", newline="\n") as f:
                f.write(svgs[0] + "\n")
            with open(os.path.join(a.dst, "json", fn), "w", encoding="utf-8", newline="\n") as f:
                f.write(js)
            print(fn, "OK", ("; ".join(notes)))
        return
    svgs, js, notes = process_json(a.src)
    if a.svg_out:
        with open(a.svg_out, "w", encoding="utf-8", newline="\n") as f:
            f.write(svgs[0] + "\n")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(svgs[0])
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as f:
            f.write(js)


if __name__ == "__main__":
    main()
