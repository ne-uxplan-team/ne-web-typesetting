"""serve.py 조각 — 활동 기록 (12/7, dev-hr). 관리 › 활동 기록 화면 (app/pages/admin-activity.html) 이 읽음.

- 남기는 일: 확정 · 출고 · 디자인 적용 · 원고 넣기 (서버 켬은 12/7 뺌 — 누가 비고 다시 켤 때마다 쌓여 진짜 기록이 묻힘). 원고 수정 (교정 반영 포함) 은 따로 남기지 않고 BB DB 이력 (_work/BB_DB/<회차>/이력.jsonl) 을 그대로 읽음
- 파일: _work/활동/<PC 이름>.jsonl — PC 마다 제 파일에만 한 줄씩 덧붙임. 공유 폴더에서 여러 PC 가 한 파일에 같이 쓰면 줄이 섞일 수 있어서 나눔 (잠금 없이)
- 누가 = 화면 이름 칩에서 고른 이름 (header-addon.js 가 모든 POST 에 _누가 로 실어 보냄) → 없으면 켜기 파일의 NE_USER. 로그인 전이라 스스로 고른 이름
- 기록이 안 써져도 (폴더 권한 등) 하던 일은 막지 않음
"""
import json, os, re, socket, time
import ne_paths


def _폴더():
    return ne_paths.P("_work") / "활동"


def PC():
    return re.sub(r'[\\/:*?"<>|\s]', "_", socket.gethostname() or "PC")


def 누구(q):
    return (q or {}).get("누가") or (q or {}).get("_누가") or os.environ.get("NE_USER", "").strip()


def 남기기(일, 누가, 내용, 권="", 회="", 문항=None, 보관=""):
    """일 = 확정 | 출고 | 디자인 | 원고 | 권한 | Claude (12/9 교정 [Claude로 맞추기] 안 — 저장 전이라 원고 수정 아님, serve_parts/claude_run.py). 문항 = ['18'] (활동 기록 줄 → 교정 화면 그 문항).
    보관 = 원고 넣기 때 옛 원고 · 기록을 옮겨 둔 _옛/<이름> 의 이름 (12/10 — 활동 기록 줄 → 보관 기록 화면)"""
    try:
        회 = f"{int(회):02d}" if str(회).strip().isdigit() else (회 or "")
        rec = {"시각": time.strftime("%Y-%m-%d %H:%M:%S"), "누가": 누가 or "", "일": 일, "권": 권 or "", "회": 회, "내용": 내용, "PC": PC(), **({"문항": 문항} if 문항 else {}),
               **({"보관": 보관} if 보관 else {})}
        d = _폴더(); d.mkdir(parents=True, exist_ok=True)
        with open(d / f"{PC()}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


_자리글 = {"(교정툴 저장 전)", "(교정툴 고침)", "(문항 JSON)", "(문항 JSON 고침)"}   # 이력 전 · 후 에 글 대신 들어간 자리 글 (12/9 전 교정툴 · 문항 JSON 저장)


def _짧은칸(n):
    """'구문 해설 1 › 행' · '선지 3' · '42번 › 문제 해설' · '어휘 › bend' → '구문 해설' · '선지' · '문제 해설' · '어휘' (활동 줄에는 칸 종류만)"""
    for p in str(n or "").split(" › "):
        if re.fullmatch(r"\d+번", p.strip()):                               # 세트 하위 문항 번호 — 건너뜀
            continue
        p = re.sub(r"\s*\(낱말\)$", "", re.sub(r"\s+\d+$", "", p.strip()))
        return p or None
    return None


def _칸바뀜(x):
    """BB 이력 한 줄 → [(칸 이름, 전 조각, 후 조각)] — 칸 이름은 text_check.field_name · bbdb.이름 과 같은 말. 알 수 없으면 None (옛 줄은 '칸 n' 그대로).
    12/9 교정툴 줄 = '칸들' (칸마다 전 · 후 글) · 그 전 교정툴 · 문항 JSON 줄 = 전체전 · 전체후 (문항 덩어리) 를 비교 · 칸 하나 고침 = 경로 · 이름 그대로"""
    import bbdb, text_check as TC
    def 조각(c):
        a, b = c.get("전"), c.get("후")
        if c.get("서식만"):
            return "(서식)", "(서식 바뀜)"
        if isinstance(a, str) and isinstance(b, str):
            p, q, _ = bbdb._다른곳(TC.plain(a), TC.plain(b))
            return p or "(없음)", q or "(지움)"
        return "", ""
    if x.get("칸들"):
        return [(c.get("칸"), *조각(c)) for c in x["칸들"]]
    경로, 전, 후 = x.get("경로") or [], x.get("전체전"), x.get("전체후")
    if len(경로) > 2:                                                     # 칸 하나 (원고 수정 창 · 반영 안 함 · Claude) — 이름 = '18번 · 본문 · 지문'
        nm = str(x.get("이름", "")).split(" · ", 2)
        return [(nm[2], x.get("전") or "(없음)", x.get("후") or "(지움)")] if len(nm) == 3 else None
    if isinstance(전, dict) and isinstance(후, dict):
        return [(c["칸"], *조각(c)) for c in TC.changes(전, 후)] or None
    return None


def _원고고침():
    """BB DB 이력 → 활동 줄. 반영 한 번 (묶음) = 한 줄. 권 설정 (원고/권_*.json) 의 회 › BB_DB 로 권 · 회를 앎.
    12/9 내용 = '교정툴 — 18번 · 지문' 처럼 고친 칸 이름 (전엔 '칸 n') · '칸' = 칸 이름 목록 · '문항' = 문항 번호 (화면이 그 문항으로 가는 길) · '미리' = 전 → 후 조각 (줄에 마우스를 올리면)"""
    import bbdb
    out = []
    for kf in sorted(ne_paths.P("원고").glob("권_*.json")):
        try:
            K = json.loads(kf.read_text(encoding="utf-8"))
        except Exception:
            continue
        권 = kf.stem[2:]
        for r in K.get("회") or []:
            if not r.get("BB_DB"):
                continue
            # 12/7 지금 이력 + 보관 이력 (_옛/<시각>/이력.jsonl — 원고를 다시 넣거나 기록을 비울 때 옮겨 둔 것). 전엔 지금 이력만 읽어서 다시 넣은 뒤 예전 고침이 안 보였음
            판들 = [(None, bbdb.이력(r["BB_DB"]))]
            옛 = os.path.join(bbdb.폴더(r["BB_DB"]), "_옛")
            for x in sorted(os.listdir(옛)) if os.path.isdir(옛) else []:
                p = os.path.join(옛, x, "이력.jsonl")
                if os.path.isfile(p):
                    try:
                        판들.append((x, [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]))
                    except Exception:
                        pass
            for 보관, 이력 in 판들:
                묶음 = {}
                for x in 이력:
                    k = x.get("묶음") or f"n{x.get('번호')}"
                    g = 묶음.get(k)
                    if not g:
                        g = 묶음[k] = {"시각": x.get("시각", ""), "누가": x.get("누가") or "", "일": "고침", "권": 권, "회": f"{int(r['회']):02d}",
                                     "종류": x.get("되돌린묶음") and "되돌리기" or x.get("종류") or "원고 수정", "문항": [], "_칸수": 0, "_칸": {}, "_모름": False, "_미리": [], "_claude": 0}
                    g["_칸수"] += 1
                    g["_claude"] += len(x.get("Claude") or [])                # 12/10 교정툴 [Claude로 맞추기] 제안을 받아 저장한 칸 수 (pipeline/proofing_link.py _claude표시)
                    n = str(x.get("이름", "")).split("번")[0]
                    if n and n not in g["문항"]:
                        g["문항"].append(n)
                    try:
                        바뀜 = _칸바뀜(x)
                    except Exception:
                        바뀜 = None
                    if not 바뀜:
                        g["_모름"] = True
                        if str(x.get("전", "")) not in _자리글:               # 칸 이름은 몰라도 전 · 후 글이 있으면 미리 보기에
                            g["_미리"].append(f"{x.get('이름', '')}: {x.get('전', '')} → {x.get('후', '')}")
                        continue
                    for 칸, 전, 후 in 바뀜:
                        k = _짧은칸(칸)
                        if k and k not in g["_칸"].setdefault(n, []):
                            g["_칸"][n].append(k)
                        if 전 or 후:
                            g["_미리"].append(f"{n}번 {칸}: {전} → {후}")
                for g in 묶음.values():
                    문항 = g["문항"]; 칸수 = g.pop("_칸수"); 칸 = g.pop("_칸"); 모름 = g.pop("_모름"); 미리 = g.pop("_미리")
                    번호 = lambda L: ", ".join(f"{n}번" for n in L[:5]) + (f" 외 {len(L) - 5}문항" if len(L) > 5 else "")
                    이름들 = lambda L: ", ".join(L[:4]) + (f" 외 {len(L) - 4}" if len(L) > 4 else "")
                    if 모름 or not 칸:                                    # 칸 이름을 모르는 옛 줄 — 전처럼 칸 수
                        g["내용"] = f"{g.pop('종류')} — " + (번호(문항) if 문항 else "") + f" · 칸 {칸수}"
                    elif len(문항) == 1:
                        g["내용"] = f"{g.pop('종류')} — {문항[0]}번 · {이름들(칸.get(문항[0], []))}"
                    else:
                        g["내용"] = f"{g.pop('종류')} — " + " · ".join(f"{n}번 {이름들(칸.get(n, []))}".rstrip() for n in 문항[:5]) + (f" 외 {len(문항) - 5}문항" if len(문항) > 5 else "")
                    g["칸"] = sorted({k for L in 칸.values() for k in L})
                    cn = g.pop("_claude")
                    if cn:
                        g["내용"] += f" · Claude 제안 {cn}칸"; g["Claude"] = cn
                    if 미리:
                        잘라 = lambda s: s if len(s) <= 120 else s[:119] + "…"
                        g["미리"] = "\n".join(잘라(s) for s in 미리[:4]) + (f"\n… 외 {len(미리) - 4}곳" if len(미리) > 4 else "")
                    if 보관:                                             # 원고를 다시 넣기 전 판의 고침 — 지금 원고에는 없음 (보관 폴더에 있음)
                        g["내용"] += f" · 원고 다시 넣기 전 (보관 {보관[:4]}_{보관[5:11]})" if not 보관.endswith("기록비움") else " · 기록 비우기 전 (보관)"
                        g["보관"] = 보관
                    out.append(g)
    return out


def 읽기():
    out = []
    d = _폴더()
    for p in sorted(d.glob("*.jsonl")) if d.exists() else []:
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    out = [r for r in out if r.get("일") != "켬"]                     # 12/7 '서버 켬' 은 남기지 않기로 함 — 전에 쌓인 줄도 안 보임
    for r in out:                                                      # 12/10 보관 칸이 없는 옛 '원고 넣기' 줄 — 내용 끝 '보관: …/_옛/<이름>/' 에서 뽑음
        if r.get("일") == "원고" and not r.get("보관"):
            m = re.search(r"보관: \S*?/_옛/([^/\s]+)/", str(r.get("내용") or ""))
            if m: r["보관"] = m.group(1)
    try:
        out += _원고고침()
    except Exception:
        pass
    out = [r for _, r in sorted(enumerate(out), key=lambda x: (x[1].get("시각") or "", x[0]), reverse=True)]   # 같은 초면 나중에 쓴 줄이 위
    return out
