#!/usr/bin/env python3
"""엔진 원본 대조 — 내신백신 v2 에서 복사한 엔진 넷 (style · compose · frame · draw) 이 원본과 어디가 다른지 (2026-11-20)

원본 폴더는 읽기만 한다 (~/Desktop/내신백신_웹조판_v2/ — CLAUDE.md 원칙 6).
고친 묶음마다 '수능 파이널:' 표시가 그 묶음 안이나 바로 위 3줄 안에 있는지 보고, 없으면 '표시 없음' 으로 알린다.
결과: 문서/엔진_원본차이.md (다시 돌리면 같은 표) · 표시 없는 묶음이 있으면 끝 코드 1

    python3 도구/enjin_wonbon_daejo.py
"""
import difflib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
원본 = pathlib.Path.home() / "Desktop" / "내신백신_웹조판_v2" / "편집기" / "엔진"
파일들 = ["style.js", "compose.js", "frame.js", "draw.js"]
표시 = "수능 파이널"


def 묶음(a, b):
    """원본 a · 우리 b 줄 목록 → [(우리 줄 시작, 끝, 원본 줄 수, 표시 있음, 첫 줄)]"""
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        새 = b[j1:j2]
        둘레 = b[max(0, j1 - 3):j2]                                       # 묶음 안 + 바로 위 3줄
        첫 = (새[0] if 새 else "(지움) " + a[i1]).strip()
        out.append((j1 + 1, j2, i2 - i1, any(표시 in l for l in 둘레) or (not 새 and any(표시 in l for l in b[max(0, j1 - 3):j1 + 1])), 첫))
    return out


import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
def main():
    if not 원본.exists():
        sys.exit(f"원본 폴더 없음: {원본}")
    줄 = ["# 엔진 원본 차이 — 내신백신 v2 복사 엔진 넷", "",
         "`python3 도구/enjin_wonbon_daejo.py` 가 만듦 (다시 돌리면 같은 표). 원본 = `~/Desktop/내신백신_웹조판_v2/편집기/엔진/` (읽기만).",
         "고친 곳마다 '수능 파이널:' 표시가 있어야 원본이 바뀌었을 때 우리 고침을 다시 얹을 수 있어요.", "",
         "| 파일 | 고친 묶음 | 표시 없음 |", "|---|---|---|"]
    본문, 없음합 = [], 0
    for f in 파일들:
        a = (원본 / f).read_text(encoding="utf-8").split("\n")   # splitlines 는 글 속 U+2028 같은 글자에서도 끊어 줄 번호가 밀림
        b = (ne_paths.P("편집기") / "엔진" / f).read_text(encoding="utf-8").split("\n")   # splitlines 는 글 속 U+2028 같은 글자에서도 끊어 줄 번호가 밀림
        m = 묶음(a, b)
        없음 = [x for x in m if not x[3]]
        없음합 += len(없음)
        줄.append(f"| `{f}` | {len(m)} | {len(없음) or '—'} |")
        본문 += ["", f"## {f}", "", "| 우리 줄 | 원본 줄 수 | 표시 | 첫 줄 |", "|---|---|---|---|"]
        for s, e, n, ok, 첫 in m:
            본문.append(f"| {s}{'–' + str(e) if e > s else ''} | {n} | {'✔' if ok else '**없음**'} | `{첫[:90].replace('|', '¦')}` |")
    줄 += 본문
    (ne_paths.P("문서") / "엔진_원본차이.md").write_text("\n".join(줄) + "\n", encoding="utf-8")
    print(f"문서/엔진_원본차이.md — 표시 없는 묶음 {없음합}")
    sys.exit(1 if 없음합 else 0)


if __name__ == "__main__":
    main()
