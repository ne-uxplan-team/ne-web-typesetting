#!/usr/bin/env python3
"""포맷 읽기 — '물려받고 덮어쓰기' (인디자인 부모 · 자식 마스터처럼).

권 포맷(포맷/파이널/)의 파일은 맨 위 '_물려받는곳' 에 부모 파일을 적고, 바뀌는 칸만 갖는다.
읽을 때: 부모 → 자식 차례로 합침 — 사전(dict)은 칸마다 깊게 합치고, 목록 · 값은 자식 것이 이김, '_지움': [칸 이름] 은 부모 칸을 지움.

    import format_load as FL
    FL.load('색.json')                    # 권 '파이널' 기준으로 합친 값
    FL.load('색.json', 권=None)           # 시리즈(기본_SYNC) 값만
    FL.source('색.json', ['토큰', '해설-별색', '화면'])   # 그 칸이 정의된 파일 (고칠 때 어느 파일에 쓰나)
"""
import os, json, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
BOOK = {'파이널': ne_paths.at('포맷/파이널')}
SERIES = ne_paths.at('포맷/기본_SYNC')


def _read(p):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


def chain(name, 권='파이널'):
    """[부모 파일, …, 자식 파일] — 있는 것만"""
    files = []
    p = os.path.join(BOOK[권], name) if 권 else os.path.join(SERIES, name)
    seen = set()
    while p and os.path.exists(p) and p not in seen:
        seen.add(p)
        files.insert(0, p)
        d = _read(p)
        par = d.get('_물려받는곳') if isinstance(d, dict) else None
        p = ne_paths.at(par) if par else None
    if 권 and not files:                                              # 권에 그 파일이 없으면 시리즈 것 그대로
        files = chain(name, None)
    elif 권 and files and os.path.dirname(files[0]) == BOOK[권]:      # 권 파일이 부모를 안 적었으면 같은 이름 시리즈 파일을 부모로
        s = os.path.join(SERIES, name)
        if os.path.exists(s) and s not in files:
            files.insert(0, s)
    return files


def merge(a, b):
    if not (isinstance(a, dict) and isinstance(b, dict)):
        return copy.deepcopy(b)
    out = copy.deepcopy(a)
    for k in b.get('_지움', []):
        out.pop(k, None)
    for k, v in b.items():
        if k in ('_지움',):
            continue
        out[k] = merge(out[k], v) if k in out and isinstance(out[k], dict) and isinstance(v, dict) else copy.deepcopy(v)
    return out


def load(name, 권='파이널'):
    d = None
    for p in chain(name, 권):
        x = _read(p)
        d = x if d is None else merge(d, x)
    return d


def source(name, path, 권='파이널'):
    """그 칸(경로)을 마지막으로 정한 파일 (상대 경로). 아무 데도 없으면 권 파일 (새로 덮어쓸 곳)"""
    hit = None
    for p in chain(name, 권):
        d = _read(p)
        try:
            for k in path:
                d = d[k]
            hit = p
        except (KeyError, TypeError, IndexError):
            pass
    return ne_paths.rel(hit or os.path.join(BOOK[권] if 권 else SERIES, name)).replace(os.sep, '/')


def source_map(name, 권='파이널'):
    """합친 값의 칸 경로('/'로 이음, 2단계까지) → 정의한 파일 — 시스템 시트가 고칠 파일을 고를 때"""
    out = {}
    for p in chain(name, 권):
        d = _read(p)
        rel = ne_paths.rel(p).replace(os.sep, '/')
        def walk(x, pre, depth):
            if not isinstance(x, dict) or depth > 2:
                return
            for k, v in x.items():
                if k.startswith('_'):
                    continue
                key = pre + [k]
                out['/'.join(key)] = rel
                walk(v, key, depth + 1)
        walk(d, [], 0)
    return out
