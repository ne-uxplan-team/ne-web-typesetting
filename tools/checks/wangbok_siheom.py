#!/usr/bin/env python3
"""피그마 ↔ 엔진 왕복 시험 — 가짜 내보내기로 (피그마 없이): 그대로 · 색 하나 · 부품 하나 · 서체 하나를 고쳐 되읽고 다시 찍어 판을 견줌.

쓰는 법: python3 도구/wangbok_siheom.py     (기본 세팅을 _work/왕복/기본_백업 에 떠 두고, 끝나면 되돌림)
"""
import os, sys, json, shutil, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('도구'))
import pan_geomsa as PG
from PIL import Image, ImageChops
W = ne_paths.at('_work/왕복')
F = ne_paths.at('포맷')                                     # 시리즈 · 권 포맷 모두 떠 둠


def sh(*a):
    r = subprocess.run(a, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'})
    if r.returncode: print(r.stderr[-800:])
    return r.stdout


def make(tag, pans=('학생', '교사', '해설')):
    sh(sys.executable, ne_paths.at('만들기/template_build.py'))
    out = {}
    for p in pans:
        raw = f'{W}/{tag}_{p}_raw.pdf'
        r = json.loads(sh(sys.executable, ne_paths.at('편집기/serve.py'), '--pdf', '해설' if p == '해설' else '문제지', raw, '--원고', '_work/원고/BB_SYNC_01.json', *(['--교사'] if p == '교사' else [])) or '{}')
        fin = f'{W}/{tag}_{p}.pdf'
        sh(sys.executable, ne_paths.at('만들기/pdf_chulgo.py'), {'학생': '학생용', '교사': '교사용', '해설': '해설'}[p], raw, fin, '--세트', r.get('세트') or 'B')
        out[p] = {'pdf': fin, '쪽': r.get('쪽수'), '경고': len(r.get('경고', []))}
    return out


def plates_diff(a, b, tag):
    A, B = PG.seps(a, tag + 'a', 50), PG.seps(b, tag + 'b', 50)
    res = {}
    for pg in A:
        for ink, f in A[pg].items():
            g = B.get(pg, {}).get(ink)
            if not g: continue
            d = sum(1 for v in ImageChops.difference(Image.open(f).convert('L'), Image.open(g).convert('L')).getdata() if v)
            res[ink] = res.get(ink, 0) + d
    if len(A) != len(B): res['쪽수'] = f'{len(A)} → {len(B)}'
    return res


def main():
    os.makedirs(W, exist_ok=True)
    bak = os.path.join(W, '기본_백업'); shutil.rmtree(bak, ignore_errors=True); shutil.copytree(F, bak)
    R = []
    try:
        base = make('기준')
        # 0) 그대로 (처음 받기 = 부품 모양 등록) → 다시 그대로 → 바뀐 것 0
        sh(sys.executable, ne_paths.at('도구/figma_gajja.py'), f'{W}/0.json'); sh(sys.executable, ne_paths.at('만들기/figma_import.py'), f'{W}/0.json', '--적용')
        out = sh(sys.executable, ne_paths.at('만들기/figma_import.py'), f'{W}/0.json')
        R.append({'시험': '그대로 내보내기 → 되읽기', '바뀐것': out.splitlines()[0]})
        # 1) 해설 별색 화면색 하나
        sh(sys.executable, ne_paths.at('도구/figma_gajja.py'), f'{W}/1.json', '--색', '해설-별색=#e8731a'); print(sh(sys.executable, ne_paths.at('만들기/figma_import.py'), f'{W}/1.json', '--적용').splitlines()[0])
        c1 = make('색', ('해설',))
        R.append({'시험': '해설 별색 화면색 #f7941d → #e8731a', '판 차이 (픽셀)': plates_diff(base['해설']['pdf'], c1['해설']['pdf'], '색'), '쪽': c1['해설']['쪽']})
        # 2) 부품 하나 (교사용 체크 모양)
        sh(sys.executable, ne_paths.at('도구/figma_gajja.py'), f'{W}/2.json', '--색', '해설-별색=#e8731a', '--부품', '교사용_체크'); print(sh(sys.executable, ne_paths.at('만들기/figma_import.py'), f'{W}/2.json', '--적용').splitlines()[0])
        c2 = make('부품', ('교사',))
        R.append({'시험': '교사용 체크 모양 바꿈', '판 차이 (픽셀)': plates_diff(base['교사']['pdf'], c2['교사']['pdf'], '부품'), '쪽': c2['교사']['쪽']})
        # 3) 서체 하나 (한글 고딕 보통 → Pretendard Regular)
        sh(sys.executable, ne_paths.at('도구/figma_gajja.py'), f'{W}/3.json', '--색', '해설-별색=#e8731a', '--부품', '교사용_체크', '--서체', '한글 고딕 보통=Pretendard Regular')
        print(sh(sys.executable, ne_paths.at('만들기/figma_import.py'), f'{W}/3.json', '--적용').splitlines()[0])
        c3 = make('서체', ('학생', '해설'))
        R.append({'시험': '서체: 한글 고딕 보통 Noto Sans KR Medium → Pretendard Regular (세트 F)',
                  '문제지 판 차이': plates_diff(base['학생']['pdf'], c3['학생']['pdf'], '서체s'), '해설 판 차이': plates_diff(base['해설']['pdf'], c3['해설']['pdf'], '서체h'),
                  '쪽': {'문제지': c3['학생']['쪽'], '해설': c3['해설']['쪽']}, '경고': c3['학생']['경고'] + c3['해설']['경고']})
        R.append({'변경기록': json.load(open(os.path.join(F, '변경기록.json'), encoding='utf-8'))[-1]['바뀐것'][:3]})
    finally:
        shutil.rmtree(F); shutil.copytree(bak, F)                      # 기본 세팅 되돌림
        sh(sys.executable, ne_paths.at('만들기/template_build.py'))
    json.dump(R, open(os.path.join(W, '결과.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for r in R: print(json.dumps(r, ensure_ascii=False))


if __name__ == '__main__':
    main()
