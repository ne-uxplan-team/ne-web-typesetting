#!/usr/bin/env python3
"""서체 허용 검사 — 쓰인 서체 = 디자이너 IDML 서체 + 대체 목록에 오른 것만 (2026-11-17 서체 원칙). 그 밖은 실패.

쓰는 법: python3 만들기/seoche_heoyong.py <조판 PDF> [더 …]    → 포맷 › 서체.json › 허용 · 대체 로 판정 (JSON)
교정지 점검표 (만들기/gyojeong.py) · 출고 점검표 (만들기/pdf_chulryeok.py) 가 부름:
  pdf_fonts(파일들)  — PDF 에 박힌 서체가 허용 › IDML서체 (PostScript 이름 앞부분) 안인가 · Type 3 0
  daeche(대체글자)   — 조판 화면이 센 '다른 서체가 그린 글자' (fonts.json › 대체) 가 서체.json › 대체 목록 안인가
허용이 없는 포맷 (이전 기준 SYNC) 은 '해당 없음'.
"""
import os, sys, re, json
import fitz

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import format_dir as FD


def rule():
    T = FD.load('서체.json') or {}                                     # 고른 포맷 (NB_FORMAT · 목록 켜진 것) — format_dir
    return T.get('허용'), T.get('대체') or []


def pdf_fonts(files):
    H, _ = rule()
    if not H:
        return {'판정': '해당 없음', '_': '이 포맷엔 허용 목록 없음'}
    seen, bad, t3 = set(), {}, 0
    for f in files:
        ok_pre = list((H.get('IDML서체_해설') if '해설' in os.path.basename(f) and H.get('IDML서체_해설') else H['IDML서체']).values())   # 해설 = 해설 IDML 서체 (2026-11-20)
        for pg in fitz.open(f):
            for x in pg.get_fonts():
                if x[2] == 'Type3':
                    t3 += 1; continue
                n = (x[3] or '').split('+')[-1]
                seen.add(n)
                if not any(re.sub(r'[\s-]', '', n).startswith(re.sub(r'[\s-]', '', p)) for p in ok_pre):   # PyMuPDF 로 넣은 글은 'Noto Sans KR Medium' 꼴 이름 — 빈칸 · 하이픈 빼고 견줌
                    bad.setdefault(n, set()).add(os.path.basename(f))
    return {'판정': not bad and not t3, '쓰인 서체': sorted(seen), '허용 밖': {k: sorted(v) for k, v in bad.items()}, 'Type 3': t3}


def _in(ch, spec):
    for part in re.findall(r'.-.|.', spec):
        if len(part) == 3 and part[1] == '-' and part[0] <= ch <= part[2]: return True
        if part == ch: return True
    return False


def daeche(rows):
    H, L = rule()
    if not H:
        return {'판정': '해당 없음'}
    밖 = [r for r in rows if not any(r['파일'] == x['파일'] and _in(r['글자'], x['글자']) for x in L)]
    return {'판정': not 밖, '대체 글자': sorted({f"{r['글자']} → {r['파일']}" for r in rows}), '목록 밖': 밖}


if __name__ == '__main__':
    print(json.dumps(pdf_fonts(sys.argv[1:]), ensure_ascii=False, indent=1))
