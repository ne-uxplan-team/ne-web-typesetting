#!/usr/bin/env python3
"""문서 → PDF 한 장 — 간단한 마크다운 (# 제목 · 표 · 목록 · 글) 을 HTML 로 바꿔 헤드리스 크롬으로 A4 PDF.

쓰는 법: python3 도구/munseo_pdf.py 문서/디자인틀_1차_확인.md      → 문서/디자인틀_1차_확인.pdf (git 밖 — *.pdf)
"""
import os, re, sys, time, html

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
CSS = """@page{size:A4;margin:7mm}body{font:7pt/1.28 "Pretendard","Noto Sans KR",sans-serif;color:#1D1717}
h1{font-size:12pt;margin:0 0 1.5mm}h2{font-size:8.4pt;margin:1.8mm 0 0.6mm}p,li{margin:0.4mm 0}ul{margin:0.6mm 0;padding-left:4mm}
table{border-collapse:collapse;width:100%;font-size:6.3pt;line-height:1.18}th,td{border:0.3pt solid #c8c8c8;padding:0.4mm 1mm;text-align:left;vertical-align:top}
th{background:#F3F3F3;font-weight:700}code{font:7.4pt ui-monospace,Menlo,monospace}"""


def inline(t):
    t = html.escape(t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    return re.sub(r'`(.+?)`', r'<code>\1</code>', t)


def convert(md):
    out, lines, i = [], md.split('\n'), 0
    while i < len(lines):
        l = lines[i]
        if l.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                if not re.match(r'^\|[-| :]+\|$', lines[i]): rows.append([c.strip() for c in lines[i].strip('|').split('|')])
                i += 1
            out.append('<table>' + ''.join('<tr>' + ''.join(f'<{"th" if k == 0 else "td"}>{inline(c)}</{"th" if k == 0 else "td"}>' for c in r) + '</tr>' for k, r in enumerate(rows)) + '</table>')
            continue
        if l.startswith('- '):
            items = []
            while i < len(lines) and lines[i].startswith('- '): items.append(f'<li>{inline(lines[i][2:])}</li>'); i += 1
            out.append('<ul>' + ''.join(items) + '</ul>'); continue
        m = re.match(r'^(#{1,3}) (.*)', l)
        if m: out.append(f'<h{len(m.group(1))}>{inline(m.group(2))}</h{len(m.group(1))}>')
        elif l.strip(): out.append(f'<p>{inline(l)}</p>')
        i += 1
    return '\n'.join(out)


import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
def main(src):
    p = ne_paths.at(src)
    h = f'<!doctype html><meta charset=utf-8><style>{CSS}</style>' + convert(open(p, encoding='utf-8').read())
    tmp = ne_paths.at('_work', os.path.basename(p) + '.html'); open(tmp, 'w', encoding='utf-8').write(h)
    sys.path.insert(0, ne_paths.at('편집기')); import serve
    out = os.path.splitext(p)[0] + '.pdf'
    ok, err = serve.chrome_pdf(serve.find_chrome(), 'file://' + tmp, out, str(int(time.time() * 1000)))
    print('PDF', out if ok else err)


if __name__ == '__main__':
    main(sys.argv[1])
