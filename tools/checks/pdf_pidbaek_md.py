#!/usr/bin/env python3
"""피드백 PDF 주석 → 수정 내역 기록 md (11/26 명진 · 실장님 '히스토리 남기는 포맷')

편집자가 슬랙으로 보내는 '주석 단 PDF' 를 그대로 받아서, 한 건 = 한 덩어리 md 로 바꿉니다.
  - 번호 (예: F2-07) · 쪽 (펼침면 왼/오) · 요청한 사람 · 날짜 · 요청 원문
  - 자리 그림 (주석 둘레를 잘라 낸 PNG) · 첨부 파일 · 빨간 선 같은 표시도 그 건에 붙임
  - 갈래 ①값 ②부품·규칙 ③원고 넣어 보기 ④결정 ⑤원고 고치기 — 낱말로 짐작 (사람이 고쳐 씀)
  - 처리 · 엔진 반영 · 상태 칸 — 사람이 채움. 다시 돌려도 채운 칸은 남고, 새 주석만 새 번호로 붙음
  - 디자이너 설명 (시안 단 사람의 주석) 은 할 일이 아니라 따로 모음. 그 설명에 단 답글은 할 일

쓰기:
  python3 도구/pdf_pidbaek_md.py "<피드백.pdf>" [--머리 F2] [--제목 "2차 시안"] [--디자이너 "기 지영"] [--만들곳 폴더]
  기본 만들곳 = _work/피드백/<파일 이름 첫 덩어리>/  (git 밖 — 저작물 그림이 들어가요)
"""
import argparse, re, sys, unicodedata
from datetime import datetime
from pathlib import Path

try:
    import fitz
except ImportError:
    sys.exit("PyMuPDF 가 필요해요: pip install pymupdf")

ROOT = Path(__file__).resolve().parent.parent.parent   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
갈래이름 = {"①": "① 값", "②": "② 부품 · 규칙", "③": "③ 원고 넣어 보기", "④": "④ 결정", "⑤": "⑤ 원고 고치기"}
남길칸 = ("- 갈래", "- 처리", "- 엔진 반영", "- 상태", "- 메모")   # 다시 돌려도 사람이 쓴 그대로 두는 줄


def 날짜(s):
    m = re.match(r"D:(\d{14})", s or "")
    return datetime.strptime(m.group(1), "%Y%m%d%H%M%S") if m else None


def 짐작(글):
    """갈래 짐작 — 여러 개일 수 있음. 못 고르면 ②."""
    t = 글.replace(" ", "")
    갈 = []
    if ("->" in 글 or "→" in 글) and "수정하겠" in t or re.search(r"정답을.*입력", 글):
        갈.append("⑤")
    if "원고" in 글 and re.search(r"넣어|입력해|긴|샘플원고", t):
        갈.append("③")
    요청 = re.search(r"부탁|주세요|주시면|해주|수정해|가능할까|어떨까", t)
    if re.search(r"좋은것같습니다|좋을것같습니다|나은것같습니다|하겠습니다|진행하는게", t) and not 요청:
        갈.append("④")
    if re.search(r"pt|포인트|크기|두께|굵|얇|색|축소|줄여|줄이|작아|서체|폰트|어둡|밝|여백|간격", 글):
        갈.append("①")
    if re.search(r"위치|이동|추가|삭제|빼|넣어주|한번만|처음|들여쓰기|구분|분리|아이콘디자인|도형|2단|기준|옮길|띄어쓰기|헤드|경우", t):
        갈.append("②")
    return [g for g in "①②③④⑤" if g in 갈] or ["②"]


def 주석들(doc):
    out = []
    for p in doc:
        for a in p.annots():
            out.append({"쪽": p.number, "xref": a.xref, "irt": a.irt_xref, "종류": a.type[1], "rect": fitz.Rect(a.rect),
                        "누가": (a.info.get("title") or "").strip(), "날짜": 날짜(a.info.get("creationDate")),
                        "글": (a.info.get("content") or "").strip(), "annot": a, "붙음": [], "답글": []})
    return out


def 잘라그림(doc, 쪽, rects, 파일):
    """주석 둘레를 잘라 PNG — 주석 네모 · 아이콘이 보이게 그대로 그림."""
    page = doc[쪽]
    r = fitz.Rect(rects[0])
    for x in rects[1:]: r |= x
    if r.width < 120:  r.x0 -= (120 - r.width) / 2; r.x1 = r.x0 + 120   # 메모 아이콘처럼 작으면 둘레를 넉넉히
    if r.height < 80:  r.y0 -= (80 - r.height) / 2; r.y1 = r.y0 + 80
    r = fitz.Rect(r.x0 - 70, r.y0 - 45, r.x1 + 70, r.y1 + 45) & page.rect
    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=r, annots=True)
    try:                                           # 이 건의 표시만 파란 테로 — 옆 주석 네모와 헷갈리지 않게
        from PIL import Image, ImageDraw
        im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        d = ImageDraw.Draw(im)
        for x in rects[:1]:
            d.rectangle([(x.x0 - r.x0 - 4) * 2, (x.y0 - r.y0 - 4) * 2, (x.x1 - r.x0 + 4) * 2, (x.y1 - r.y0 + 4) * 2], outline=(37, 87, 184), width=5)
        im.save(파일)
    except ImportError:
        pix.save(파일)


def 옛기록(md):
    """이미 있는 md 에서 열쇠 → (번호, 사람이 쓴 줄들)."""
    if not md.exists(): return {}
    out, 지금 = {}, None
    for 줄 in md.read_text(encoding="utf-8").splitlines():
        m = re.match(r"### (\S+) ·", 줄)
        if m: 지금 = {"번호": m.group(1), "줄": {}}; continue
        k = re.match(r"<!-- 열쇠: (.+?) -->", 줄)
        if k and 지금: out[k.group(1)] = 지금; continue
        if 지금 and 줄.startswith(남길칸):
            지금["줄"][줄.split(":")[0]] = 줄
    return out


import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--머리", help="번호 머리 (예: F2). 없으면 파일 이름의 'N차' → FN")
    ap.add_argument("--제목", help="이 차수 이름 (예: 2차 시안). 없으면 파일 이름")
    ap.add_argument("--디자이너", help="시안을 단 사람 (설명은 할 일에서 뺌). 없으면 가장 먼저 단 사람")
    ap.add_argument("--만들곳")
    o = ap.parse_args()

    src = Path(o.pdf).expanduser()
    이름 = unicodedata.normalize("NFC", src.stem)
    머리 = o.머리 or ("F" + (re.search(r"(\d+)차", 이름) or [None, "1"])[1])
    책 = 이름.split("_")[0]
    곳 = Path(o.만들곳).expanduser() if o.만들곳 else ne_paths.P("_work") / "피드백" / 책
    그림곳 = 곳 / "그림" / 머리
    그림곳.mkdir(parents=True, exist_ok=True)
    md = 곳 / f"{머리}_{이름}.md"

    doc = fitz.open(src)
    A = 주석들(doc)
    if not A: sys.exit("주석이 없어요")
    by = {a["xref"]: a for a in A}
    디자이너 = o.디자이너 or min((a for a in A if a["날짜"]), key=lambda a: a["날짜"])["누가"]

    # 1) 답글은 부모에 붙임 · 글 없는 표시(선 · 잉크 · 첨부)는 같은 쪽 같은 사람의 가장 가까운 시각 주석에 붙임
    본 = []
    for a in A:
        if a["irt"] and a["irt"] in by: by[a["irt"]]["답글"].append(a); continue
        if a["종류"] in ("Popup",): continue
        if a["종류"] == "FileAttachment" or (not a["글"] and a["종류"] not in ("Text",)):
            짝 = [b for b in A if b is not a and b["쪽"] == a["쪽"] and b["누가"] == a["누가"] and b["글"] and not b["irt"] and b["종류"] != "FileAttachment"]
            if 짝 and a["날짜"]:
                min(짝, key=lambda b: abs((b["날짜"] - a["날짜"]).total_seconds()) if b["날짜"] else 1e12)["붙음"].append(a); continue
        if a["글"] or a["붙음"]: 본.append(a)
    for a in A:                                   # 글 있는 잉크처럼 따로 선 것도 놓치지 않게
        if a not in 본 and a["글"] and not a["irt"] and not any(a in b["붙음"] for b in A): 본.append(a)

    설명 = [a for a in 본 if a["누가"] == 디자이너]
    할일 = [a for a in 본 if a["누가"] != 디자이너]
    for a in 설명:                                 # 디자이너 설명에 단 답글 = 할 일
        for r in a["답글"]:
            if r["누가"] != 디자이너: r["부모"] = a; 할일.append(r)
    할일.sort(key=lambda a: (a["쪽"], a["rect"].x0 >= doc[a["쪽"]].rect.width / 2, a["rect"].y0, a["날짜"] or datetime.min))

    옛 = 옛기록(md)
    쓴번호 = [int(v["번호"].split("-")[-1]) for v in 옛.values() if re.match(rf"{머리}-\d+$", v["번호"])]
    다음 = max(쓴번호, default=0) + 1

    def 쪽말(a):
        w = doc[a["쪽"]].rect.width
        펼침 = w > doc[a["쪽"]].rect.height * 1.2
        return f"PDF {a['쪽'] + 1}쪽" + ((" 왼쪽" if a["rect"].x0 < w / 2 else " 오른쪽") if 펼침 else "")

    def 첨부꺼내기(a, 번호):
        out = []
        for b in a["붙음"]:
            if b["종류"] == "FileAttachment":
                try:
                    pg = doc[b["쪽"]]; an = pg.load_annot(b["xref"])   # 쪽 돌기가 끝나면 주석 손잡이가 풀려서 다시 잡음
                    info = an.file_info; 데 = an.get_file()
                    fn = info.get("filename") or "file"
                    try: fn = fn.encode("latin-1").decode("utf-8")   # 아크로뱃이 한글 이름을 깨뜨려 넣는 경우
                    except (UnicodeEncodeError, UnicodeDecodeError): pass
                    f = 그림곳 / f"{번호}_첨부_{unicodedata.normalize('NFC', fn)}"
                    f.write_bytes(데); out.append(f)
                except Exception as e:
                    print(f"  ! {번호} 첨부를 꺼내지 못했어요: {e}")
        return out

    블록, 새로 = [], 0
    for a in 할일:
        열쇠 = f"{a['누가']}|{a['날짜'].strftime('%Y%m%d%H%M%S') if a['날짜'] else a['xref']}"
        if 열쇠 in 옛: 번호, 사람줄 = 옛[열쇠]["번호"], 옛[열쇠]["줄"]
        else: 번호, 사람줄 = f"{머리}-{다음:02d}", {}; 다음 += 1; 새로 += 1
        그림 = 그림곳 / f"{번호}.png"
        잘라그림(doc, a["쪽"], [a["rect"]] + [b["rect"] for b in a["붙음"]] + ([a["부모"]["rect"]] if a.get("부모") else []), 그림)
        첨부 = 첨부꺼내기(a, 번호)
        rel = lambda f: f.relative_to(곳).as_posix()
        표시 = [b["종류"] for b in a["붙음"] if b["종류"] != "FileAttachment"]
        글 = a["글"].replace("\r", "\n")
        요약 = re.sub(r"\s+", " ", 글)[:28] + ("…" if len(글) > 28 else "")
        L = [f"### {번호} · {쪽말(a)} · {요약}", f"<!-- 열쇠: {열쇠} -->"]
        if a.get("부모"): L.append(f"- 디자이너 설명에 단 답: “{re.sub(chr(10), ' / ', a['부모']['글'])[:80]}”")
        L.append(f"- 요청 ({a['누가']} · {a['날짜']:%m-%d %H:%M}):" if a["날짜"] else f"- 요청 ({a['누가']}):")
        L += [f"  > {x}" for x in 글.split("\n") if x.strip()]
        for r in a["답글"]:
            L.append(f"  - 답글 ({r['누가']}{' · ' + format(r['날짜'], '%m-%d') if r['날짜'] else ''}): {re.sub(chr(10), ' / ', r['글'])}")
        L.append(f"- 자리: ![{번호}]({rel(그림)})" + (f" — 표시 {', '.join(표시)} 같이 그림" if 표시 else ""))
        for f in 첨부: L.append(f"- 첨부: [{f.name}](<{rel(f)}>)")   # 이름에 빈칸이 있어도 링크가 되게
        L.append(사람줄.get("- 갈래", f"- 갈래: {' · '.join(갈래이름[g] for g in 짐작(글))} (짐작)"))
        L.append(사람줄.get("- 처리", "- 처리: "))
        L.append(사람줄.get("- 엔진 반영", "- 엔진 반영: "))
        L.append(사람줄.get("- 상태", "- 상태: [ ] 반영 · [ ] 편집자 확인"))
        if "- 메모" in 사람줄: L.append(사람줄["- 메모"])
        블록.append("\n".join(L))

    # 2) 요약 (상태 칸에서 셈)
    전체 = len(블록)
    반영 = sum("[x] 반영" in b for b in 블록)
    확인 = sum("[x] 편집자 확인" in b for b in 블록)
    갈래수 = {g: sum(갈래이름[g] in b.split("- 갈래:")[1].split("\n")[0] for b in 블록) for g in "①②③④⑤"}
    제목 = o.제목 or 이름
    head = [f"# {책} · {제목} — 수정 내역", "",
            f"- 원본: `{src.name}` (주석 {len(A)}개 · 할 일 {전체}건) · 번호 머리 **{머리}** · 만든 날 {datetime.now():%Y-%m-%d}",
            f"- 진행: 반영 **{반영}/{전체}** · 편집자 확인 **{확인}/{전체}**",
            "- 갈래 (짐작 포함): " + " · ".join(f"{갈래이름[g]} {갈래수[g]}" for g in "①②③④⑤"),
            "",
            "> 쓰는 법 — `갈래` 는 짐작이니 맞게 고치고 '(짐작)' 을 지워요. `처리` 에 무엇을 어떻게 바꿨는지 (전 → 후),",
            "> `엔진 반영` 에 변경기록 번호 · 날짜, 끝나면 `[x] 반영`. 다음 차수 PDF 로 편집자가 보면 `[x] 편집자 확인`.",
            "> 이 파일을 다시 만들어도 갈래 · 처리 · 엔진 반영 · 상태 · 메모 줄은 그대로 남고, 새 주석만 새 번호로 붙어요.",
            "> 갈래: ① 값 (디자인틀 값) · ② 부품 · 규칙 (디자이너) · ③ 원고 넣어 보기 (엔진으로 바로 확인) · ④ 결정 (결정 기록) · ⑤ 원고 고치기 (원고팀)",
            ""]
    if 설명:
        head += [f"## 디자이너 설명 ({디자이너}) — 할 일 아님, 참고", ""]
        for a in sorted(설명, key=lambda a: a["쪽"]):
            head.append(f"- {쪽말(a)}: " + re.sub(r"\s*\n\s*", " / ", a["글"]))
        head.append("")
    head += ["## 할 일", "", ""]
    md.write_text("\n".join(head) + "\n\n".join(블록) + "\n", encoding="utf-8")
    빠진 = [v["번호"] for k, v in 옛.items() if k not in {f"{a['누가']}|{a['날짜'].strftime('%Y%m%d%H%M%S') if a['날짜'] else a['xref']}" for a in 할일}]
    print(f"만듦: {md}\n  할 일 {전체}건 (새로 {새로}) · 반영 {반영} · 확인 {확인} · 디자이너 설명 {len(설명)}")
    if 빠진: print(f"  ! 옛 기록에는 있는데 이번 PDF 에 없는 번호: {', '.join(빠진)} (주석이 지워졌나 봐요 — md 에서는 빠졌어요)")


if __name__ == "__main__":
    main()
