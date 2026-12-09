#!/usr/bin/env python3
"""서체 글자 검사 — 인쇄 PDF 1회분 글자를 서체 '역할'로 나눠, 후보 서체 글자표(cmap)에 없는 글자를 찾는다.

쓰는 법: python3 도구/seoche_geulja.py <결과.json>
역할은 PDF 에 박힌 원래 서체(PostScript 이름)로 정한다 (ROLE_OF). 원문자(①~⑳ 등)는 서체와 상관없이 '원문자'.
"""
import sys, os, re, json, unicodedata
from collections import defaultdict
import fitz
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
P = ne_paths.at('자료/SYNC_원본/독해15회/PDF/내지P/인쇄용/수능 SYNC 실전 독해 모의고사 15회_')
SOURCES = [(P + '내지(최종)학생용.pdf', range(6, 19)), (P + '정답(최종).pdf', range(2, 13))]

ROLE_OF = [  # (PostScript 이름 정규식, 역할)
    (r'^TimesNewRoman', '영어 본문'),
    (r'^(YDVYMjO|RixMj|AdobeMyungjo)', '한글 명조'),
    (r'^(YDVYGO|KoreanTITGD|EliceDX|PyeongChang|Jalnan|YoonGulim|TTOmni|SDGyeokdong|AppleGothic)', '한글 고딕'),
    (r'^(DINPro|BebasNeue)', '숫자'),
    (r'^(UniversLT|Helvetica)', '영어 고딕'),
]
CIRCLED = re.compile(r'[①-⓿㈀-㋿❶-➓]')

FD = [os.path.expanduser('~/Library/Fonts'), '/Library/Fonts', '/System/Library/Fonts/Supplemental']
CANDIDATES = {  # 역할 → [(후보 이름, 파일, 라이선스)]
    '영어 본문': [('Tinos', 'Tinos-Regular.ttf', 'OFL-1.1')],
    '한글 명조': [('Noto Serif KR (CJK kr SemiBold 로 시험)', 'NotoSerifCJKkr-SemiBold.otf', 'OFL-1.1'),
              ('마루부리', 'MaruBuri-Regular.otf', '확인 필요 (파일 안 라이선스 이름표 없음)')],
    '한글 고딕': [('Noto Sans KR', 'NotoSansKR-Regular.otf', 'OFL-1.1'), ('Pretendard', 'Pretendard-Regular.otf', 'OFL-1.1')],
    '숫자': [('Roboto Bold', 'Roboto-Bold.ttf', 'OFL-1.1'), ('Tinos Bold', 'Tinos-Bold.ttf', 'OFL-1.1')],
    '영어 고딕': [('Roboto', 'Roboto-Regular.ttf', 'OFL-1.1'), ('Pretendard', 'Pretendard-Regular.otf', 'OFL-1.1')],
    '원문자': [('Noto Sans KR', 'NotoSansKR-Regular.otf', 'OFL-1.1'), ('마루부리', 'MaruBuri-Regular.otf', '확인 필요 (파일 안 라이선스 이름표 없음)'),
            ('Noto Serif KR', 'NotoSerifCJKkr-SemiBold.otf', 'OFL-1.1'), ('Pretendard', 'Pretendard-Regular.otf', 'OFL-1.1'),
            ('Tinos', 'Tinos-Regular.ttf', 'OFL-1.1')],
}


def find_font(name):
    for d in FD:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return None


def role(ps):
    ps = re.sub(r'^[A-Z]{6}\+', '', ps)
    for pat, r in ROLE_OF:
        if re.search(pat, ps):
            return r
    return '기타:' + ps


def collect():
    chars = defaultdict(lambda: defaultdict(int))
    for path, pages in SOURCES:
        d = fitz.open(path)
        for n in pages:
            pg = d[n - 1]
            for b in pg.get_text('dict', clip=pg.trimbox)['blocks']:
                for l in b.get('lines', []):
                    for s in l['spans']:
                        r = role(s['font'])
                        for ch in s['text']:
                            if unicodedata.category(ch)[0] in 'CZ':  # 제어 · 공백
                                continue
                            chars['원문자' if CIRCLED.match(ch) else r][ch] += 1
    return chars


def label(ch):
    try:
        return unicodedata.name(ch)
    except ValueError:
        return '?'


def main(out):
    chars = collect()
    res = {'sources': [[os.path.basename(p), f'{min(r)}~{max(r)}'] for p, r in SOURCES], 'roles': {}}
    for r, cs in sorted(chars.items()):
        row = {'n_kinds': len(cs), 'n_chars': sum(cs.values()), 'candidates': []}
        for name, fn, lic in CANDIDATES.get(r, []):
            fp = find_font(fn)
            if not fp:
                row['candidates'].append({'name': name, 'file': fn, 'license': lic, 'missing_file': True})
                continue
            cmap = TTFont(fp, fontNumber=0, lazy=True).getBestCmap()
            miss = sorted((c for c in cs if ord(c) not in cmap), key=ord)
            row['candidates'].append({'name': name, 'file': fn, 'license': lic, 'n_missing': len(miss),
                                      'missing': [{'ch': c, 'U': f'U+{ord(c):04X}', 'name': label(c), 'count': cs[c]} for c in miss]})
        if r == '원문자' or len(cs) < 120:
            row['chars'] = ''.join(sorted(cs, key=ord))
        res['roles'][r] = row
        print(f"== {r}: {len(cs)}종 {sum(cs.values())}자")
        for c in row['candidates']:
            if c.get('missing_file'):
                print(f"   {c['name']}: 파일 없음")
            else:
                print(f"   {c['name']}: 빠짐 {c['n_missing']} " + ' '.join(f"{m['ch']}({m['U']})" for m in c['missing'][:25]))
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main(sys.argv[1])
