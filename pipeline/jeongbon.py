#!/usr/bin/env python3
"""디자인 정본 지킴 (2026-11-23) — 앞으로 디자인 소스는 피그마가 정본.

  포맷/파이널_1차/정본.json   상태 (IDML → 피그마) · 피그마 칸 (반영 도구가 넣는 칸) · 엔진 칸 · 아직 칸
  포맷/파이널_1차/피그마_반영본.json   마지막 피그마 반영 때의 피그마 칸 값 (직접 고친 곳 찾기용)

쓰는 법:
  python3 만들기/jeongbon.py              → 상태 + 피그마 반영 뒤 직접 고친 곳 (있으면 끝 코드 1)
  python3 만들기/jeongbon.py --반영됨 <누가>  → (반영 도구가 부름) 상태 = 피그마 · 반영본 새로 적기
불러 쓰기: 막기(바꿈, 누가) — 교재 시스템 · 손 고침이 피그마 칸을 고치려 하면 ValueError (피그마에서 고치라는 안내)
          검사() — 반영본과 다른 피그마 칸 목록 (template_build · 교정지 점검표가 경고로 보여 줌)
"""
import os, sys, json, datetime
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
FMT = ne_paths.at('포맷', '파이널_1차')
JP, SNAP = os.path.join(FMT, '정본.json'), os.path.join(FMT, '피그마_반영본.json')
안내 = "피그마가 정본인 값이에요 — 피그마 디자인 시스템 판에서 고친 뒤 [엔진으로 내보내기] 로 넣어 주세요 (문서/피그마_정본_흐름.md)"


def 표():
    return json.load(open(JP, encoding='utf-8')) if os.path.exists(JP) else {'상태': '없음', '피그마': {'칸': []}}


def _맞나(pat, path):
    return len(path) >= len(pat) and all(p == '*' or str(p) == str(q) for p, q in zip(pat, path))


def 피그마칸(rel, path, T=None):
    """rel = 포맷/파이널_1차 안 상대 경로 (예 '본문/스타일.json') · path = 칸 경로 — 피그마 정본 칸이면 True"""
    T = T or 표()
    return any(c['파일'] == rel and _맞나(c['경로'], list(path)) for c in T['피그마']['칸'])


def _값들(T):
    """지금 디자인틀의 피그마 칸 값 → {'<파일>|<경로>': 값}"""
    out = {}
    for c in T['피그마']['칸']:
        p = os.path.join(FMT, c['파일'])
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding='utf-8'))
        def walk(x, pat, at):
            if not pat:
                out['|'.join([c['파일'], *map(str, at)])] = x; return
            if not isinstance(x, dict):
                return
            keys = [k for k in x if not str(k).startswith('_')] if pat[0] == '*' else ([pat[0]] if pat[0] in x else [])
            for k in keys:
                walk(x[k], pat[1:], at + [k])
        walk(d, c['경로'], [])
    return out


def 검사():
    """피그마 반영 뒤 직접 고친 피그마 칸 — [(칸, 반영본, 지금)]. 상태가 피그마가 아니면 빈 목록"""
    T = 표()
    if T.get('상태') != '피그마' or not os.path.exists(SNAP):
        return []
    old, now = json.load(open(SNAP, encoding='utf-8'))['값'], _값들(T)
    return [(k, old.get(k), now.get(k)) for k in sorted(set(old) | set(now)) if old.get(k) != now.get(k)]


def 막기(바꿈, 누가):
    """교재 시스템 [적용] 등 — 피그마 정본 칸을 피그마 반영이 아닌 길로 고치면 막음. 바꿈 = [{파일 (ROOT 기준), 경로}]"""
    T = 표()
    if T.get('상태') != '피그마' or 누가 == '피그마 판':
        return
    pre = ne_paths.rel(FMT).replace(os.sep, '/') + '/'          # 윈도도 / 로 맞대기 (2026-11-23)
    바꿈 = [{**c, '파일': c['파일'].replace('\\', '/')} for c in 바꿈]
    hit = [c for c in 바꿈 if c['파일'].startswith(pre) and 피그마칸(c['파일'][len(pre):], c['경로'], T)]
    if hit:
        raise ValueError(f"{안내} — 막힌 칸: " + ' · '.join(f"{c['파일'][len(pre):]} {'/'.join(map(str, c['경로']))}" for c in hit[:6]))


def 반영됨(누가, 덩어리=None):
    """피그마 판 반영 직후 — 상태 = 피그마 (첫반영 날 적음) · 반영본 = 지금 피그마 칸 값"""
    T = 표(); now = datetime.datetime.now().isoformat(timespec='seconds')
    T['상태'] = '피그마'
    T['첫반영'] = T.get('첫반영') or now
    T.setdefault('마지막반영', {})[덩어리 or '전체'] = {'때': now, '누가': 누가}
    json.dump(T, open(JP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'_': '마지막 피그마 반영 때의 피그마 칸 값 — 만들기/jeongbon.py 검사() 가 지금 값과 맞댐 (손으로 고치지 않음)', '때': now, '값': _값들(T)},
              open(SNAP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    if '--반영됨' in sys.argv:
        i = sys.argv.index('--반영됨'); 반영됨(sys.argv[i + 1] if len(sys.argv) > i + 1 else '손', sys.argv[i + 2] if len(sys.argv) > i + 2 else None); print('정본 = 피그마'); sys.exit(0)
    T = 표(); d = 검사()
    print(f"디자인 정본: {T.get('상태')}" + (f" (첫 반영 {T['첫반영']})" if T.get('첫반영') else ' — 피그마 첫 반영 전'))
    for k, o, n in d[:30]:
        print(f"  ⚠ 피그마 반영 뒤 직접 고침: {k}: {o!r} → {n!r}")
    if d:
        print('  ' + 안내); sys.exit(1)
