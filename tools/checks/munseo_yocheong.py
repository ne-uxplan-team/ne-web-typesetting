#!/usr/bin/env python3
"""컴포넌트 요청 시트 — 포맷/파이널/컴포넌트_요청시트.json → 문서/컴포넌트_요청시트.md (동료가 채울 표) + 문서/컴포넌트_요청시트.pdf (전달용 1~2쪽, git 밖)

쓰는 법: python3 도구/munseo_yocheong.py   (PDF 는 화면 없는 크롬 — 편집기/serve.py 의 chrome_pdf)
"""
import os, re, sys, json, html, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
J = json.load(open(ne_paths.at('포맷/파이널/컴포넌트_요청시트.json'), encoding='utf-8'))
E = lambda s: html.escape(str(s if s not in (None, '') else '—'))
J_ = lambda xs: ' · '.join(xs) if xs else '—'


짧게 = lambda t: re.sub(r'\s*\([^)]*\)', '', str(t or '')).split(' — ')[0].strip() or '—'   # 괄호 · 줄표 뒤 설명 빼고 (2026-11-17 '꼭 필요한 것만')
쓰는곳 = {'선택지 줄 앞': '선택지 줄이 있는 문항', '지문 안 원문자': '①~⑤가 지문 안에 있는 문항 (25 · 29 · 30 · 35 · 38 · 39)'}


def 표들():
    """요청 시트 = 표 넷 (서체 · 컬러 · 디자인 요소 · 변형) — 설명 글 없이 채울 칸만"""
    T = [('① 서체', ['이름', '쓰는 곳', '서체', '크기', '행간', '자간', '굵기'], [[x['이름'], x['쓰는 곳'], '', '', '', '', ''] for x in J['서체']]),
         ('② 컬러', ['판', '이름', '정할 것'], [[c['판'], c['이름'], 짧게(c['받을 것'].replace('없음 — ', '없음 · '))] for c in J['컬러']]),
         ('③ 디자인 요소', ['이름', '변형', '크기', '텍스트 스타일', '색'], [[d['이름'], J_(d['변형']), 짧게(d['크기']), J_(d['쓰는 글']), J_(d['쓰는 색'])] for d in J['디자인 요소']])]
    for d in [d for d in J['디자인 요소'] if d.get('변형 칸')]:
        T.append((f"{d['이름']} — 변형 (지금 둘 다 같은 임시 모양)", ['변형', '쓰는 곳', '위치', '크기', '글줄과의 관계 (겹침 / 앞에 붙음)'],
                  [[v['변형'], 쓰는곳.get(v['변형'], v['쓰는 곳']), '', '', ''] for v in d['변형 칸']]))
    return T


def md():
    L = ['# 컴포넌트 요청 시트 — 수능 파이널 독해', '']
    for h, cols, rows in 표들():
        L += [f'## {h}', '', '| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)]
        L += ['| ' + ' | '.join(r) + ' |' for r in rows] + ['']
    open(ne_paths.at('문서/컴포넌트_요청시트.md'), 'w', encoding='utf-8').write('\n'.join(L))


def pdf():
    css = """@page{size:A4;margin:11mm}body{font:9.5pt/1.45 "Pretendard","Noto Sans KR",sans-serif;color:#1D1717}
    h1{font-size:14pt;margin:0 0 3mm}h2{font-size:10.5pt;margin:4mm 0 1.5mm}
    table{border-collapse:collapse;width:100%;font-size:7.6pt;line-height:1.25}th,td{border:0.3pt solid #c8c8c8;padding:0.7mm 1.4mm;text-align:left;vertical-align:top}
    th{background:#F3F3F3;font-weight:700}td:first-child{white-space:nowrap}td.빈{width:13mm}.쪽2{break-before:page}"""
    parts = []
    for k, (h, cols, rows) in enumerate(표들()):
        body = ''.join('<tr>' + ''.join(f'<td class=빈></td>' if v == '' else f'<td>{E(v)}</td>' for v in r) + '</tr>' for r in rows)
        parts.append(f'<div{" class=쪽2" if k == 1 else ""}><h2>{E(h)}</h2><table><tr>' + ''.join(f'<th>{E(c)}</th>' for c in cols) + f'</tr>{body}</table></div>')
    h = f'<!doctype html><meta charset=utf-8><title>컴포넌트 요청 시트</title><style>{css}</style><h1>컴포넌트 요청 시트 — 수능 파이널 독해</h1>' + ''.join(parts)
    src = ne_paths.at('_work/요청시트.html'); open(src, 'w', encoding='utf-8').write(h)
    sys.path.insert(0, ne_paths.at('편집기')); import serve
    out = ne_paths.at('문서/컴포넌트_요청시트.pdf')
    ok, err = serve.chrome_pdf(serve.find_chrome(), 'file://' + src, out, str(int(time.time() * 1000)))
    print('PDF', out if ok else err)


if __name__ == '__main__':
    md(); pdf()
