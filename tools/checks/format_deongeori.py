#!/usr/bin/env python3
"""디자인 시스템을 '본문' · '해설' 두 덩어리로 나눔 (2026-11-18 명진) — 한 번 돌리는 옮김 도구 (돌린 뒤에는 덩어리 파일이 정본).

쓰는 법: python3 도구/format_deongeori.py 파이널_1차        → 포맷/파이널_1차/본문/ · 해설/ (색.json · 스타일.json · 컴포넌트/) 를 만들고, 포맷 바로 아래 색 · 스타일 · 컴포넌트 는 _work/옛_덩어리전/<포맷>/ 로 옮김 (git 기록에도 남음)
값 = 지금 합친 값 (물려받기 풀어서) 을 덩어리마다 따로 적음 — 같이 쓰는 값 (먹 단계 등) 도 따로 (한쪽을 고쳐도 다른 쪽은 그대로).
나누는 기준:
  스타일 역할  본문 = 묶음 '문제지' · '컴포넌트 글' / 해설 = 묶음 '해설' + 해설 판이 쓰는 컴포넌트 글 ('해설 …' · '하시라 글') + 기준 스타일 (Based On) 부모
  색           본문 = 토큰 (해설 별색 빼고) · 판 학생용 · 교사용 · 바꿈 문제지 / 해설 = 토큰 (교사용 별색 빼고) · 판 해설 · 바꿈 해설 + 문제지 (해설 판 컴포넌트 글이 '문제지:…' 색을 씀)
  컴포넌트     본문 = 해설_… 아닌 것 / 해설 = 해설_… + 해설 글에도 쓰는 밑줄 · 빈칸_밑줄
  서체 항목    묶음 '해설' → 해설 (+ 새 항목 '해설 머리 · 하시라') · 나머지 → 본문
지면.json · 서체.json · 포맷.json 은 나누지 않음 (판 짜임 · 서체 세트).
"""
import os, sys, json, shutil, glob
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('만들기'))
import format_dir as FD

해설_컴포넌트글 = ('해설 회 머리 글', '해설 회 머리 번호', '해설 유형 꼬리표', '하시라 글')
같이 = ('밑줄', '빈칸_밑줄')


def W(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def main(n):
    with FD.use(n):
        if FD.덩어리들(n):
            raise SystemExit(f'{n} 은 이미 덩어리로 나뉨')
        home = FD.dir(n)
        S, C = FD.load('스타일.json'), FD.load('색.json')
        chain, x = [], n
        while x: chain.append(x); x = FD.parent(x)
        comps = sorted({os.path.basename(f) for c in chain for f in glob.glob(str(FD.dir(c) / '컴포넌트' / '*.json'))})
        CP = {f: FD.load('컴포넌트/' + f) for f in comps}
    meta = lambda 덩: {'_어디값': {'권': '수능 파이널 독해', '_': f'파이널 디자인틀 1차 · {덩} 덩어리 (2026-11-18 나눔 — 도구/format_deongeori.py)'}, '_물려받는곳': None}
    R = S['역할']
    def close(names):                                                    # 기준 스타일 부모도 함께
        out = set(names); grow = True
        while grow:
            grow = False
            for r in list(out):
                p = (R.get(r) or {}).get('기준')
                if p in R and p not in out: out.add(p); grow = True
        return out
    본 = close([r for r, v in R.items() if v.get('묶음') != '해설'])
    해 = close([r for r, v in R.items() if v.get('묶음') == '해설' or r in 해설_컴포넌트글])
    def 스타일(names, 덩):
        d = {**meta(덩), **{k: v for k, v in S.items() if k not in ('역할', '덮어쓰기', '항목', '_물려받는곳', '_어디값')}}
        d['역할'] = {r: v for r, v in R.items() if r in names}
        d['덮어쓰기'] = {r: v for r, v in S.get('덮어쓰기', {}).items() if r.startswith('_') or r in names}
        H = {k: v for k, v in S.get('항목', {}).items() if not k.startswith('_')}
        if 덩 == '해설':
            d['항목'] = {k: v for k, v in H.items() if v.get('묶음') == '해설'}
            d['항목']['해설 머리 · 하시라'] = {'묶음': '해설', '역할': [r for r in 해설_컴포넌트글 if r in names]}
        else:
            d['항목'] = {k: ({**v, '역할': [r for r in v['역할'] if r not in 해설_컴포넌트글]} if k == '제목 · 머리' else v) for k, v in H.items() if v.get('묶음') != '해설'}
        d['_덩어리'] = 덩
        return d
    TK = C['토큰']
    def 색(덩):
        keep = {t for t in TK if not (덩 == '본문' and t.startswith('해설-')) and not (덩 == '해설' and t.startswith('교사용-'))}
        d = {**meta(덩), **{k: v for k, v in C.items() if k not in ('토큰', '판', '바꿈', '_물려받는곳', '_어디값')}}
        d['토큰'] = {t: v for t, v in TK.items() if t in keep}
        d['판'] = {p: v for p, v in C['판'].items() if p.startswith('_') or (p in ('학생용', '교사용')) == (덩 == '본문')}
        pans = ('문제지',) if 덩 == '본문' else ('해설', '문제지')
        d['바꿈'] = {p: ({r: t for r, t in v.items() if r.startswith('_') or t in keep} if isinstance(v, dict) else v) for p, v in C['바꿈'].items() if p in pans or p.startswith('_') or p == '근거'}
        d['_덩어리'] = 덩
        return d
    old = __import__('pathlib').Path(ROOT) / '_work' / '옛_덩어리전' / n           # 옛 파일 = git 기록 + _work 백업 (포맷 안에는 안 둠)
    for 덩 in ('본문', '해설'):
        W(str(home / 덩 / '스타일.json'), 스타일(본 if 덩 == '본문' else 해, 덩))
        W(str(home / 덩 / '색.json'), 색(덩))
        for f, d in CP.items():
            if d is None: continue
            is해설 = f.startswith('해설_')
            if f == '_목록.json':
                L = d.get('목록', [])
                body = [e for e in L if not str(e.get('키', e.get('파일', ''))).startswith('해설')]
                hs = [{'번호': k + 1, '이름': nm, '키': key, '파일': key + '.json', '쓰는곳': '해설', '변형칸': None, '변형': [], '상태': '임시', '출처': '해설 디자인틀 대기 (이전 기준 값)', '늘어남': False, '글': [], '색': []}
                      for k, (nm, key) in enumerate((('해설 회 머리', '해설_회_머리'), ('해설 칸 제목', '해설_칸_제목'), ('해설 정답표', '해설_정답표'), ('해설 문항 머리', '해설_문항_머리')))]
                W(str(home / 덩 / '컴포넌트' / f), {**d, **meta(덩), '목록': body if 덩 == '본문' else hs, '_덩어리': 덩})
                continue
            if (덩 == '해설') == is해설 or (덩 == '해설' and f[:-5] in 같이):
                W(str(home / 덩 / '컴포넌트' / f), {**d, **meta(덩), '_덩어리': 덩, '_옮김': '합친 값 (물려받기 풀어서) — 2026-11-18'})
    os.makedirs(old, exist_ok=True)
    for f in ('색.json', '스타일.json'):
        if (home / f).exists(): shutil.move(str(home / f), str(old / f))
    if (home / '컴포넌트').exists(): shutil.move(str(home / '컴포넌트'), str(old / '컴포넌트'))
    print(n, '본문 역할', len(본), '· 해설 역할', len(해), '· 컴포넌트', len(CP))


if __name__ == '__main__':
    main(sys.argv[1])
