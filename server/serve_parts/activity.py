"""serve.py 조각 — 활동 기록 (12/7, dev-hr). 관리 › 활동 기록 화면 (app/pages/admin-activity.html) 이 읽음.

- 남기는 일: 확정 · 출고 · 디자인 적용 · 원고 넣기 · 서버 켬. 원고 고침 (교정 반영 포함) 은 따로 남기지 않고 BB DB 이력 (_work/BB_DB/<회차>/이력.jsonl) 을 그대로 읽음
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


def 남기기(일, 누가, 내용, 권="", 회=""):
    """일 = 확정 | 출고 | 디자인 | 원고 | 켬"""
    try:
        회 = f"{int(회):02d}" if str(회).strip().isdigit() else (회 or "")
        rec = {"시각": time.strftime("%Y-%m-%d %H:%M:%S"), "누가": 누가 or "", "일": 일, "권": 권 or "", "회": 회, "내용": 내용, "PC": PC()}
        d = _폴더(); d.mkdir(parents=True, exist_ok=True)
        with open(d / f"{PC()}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _원고고침():
    """BB DB 이력 → 활동 줄. 반영 한 번 (묶음) = 한 줄. 권 설정 (원고/권_*.json) 의 회 › BB_DB 로 권 · 회를 앎"""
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
            묶음 = {}
            for x in bbdb.이력(r["BB_DB"]):
                k = x.get("묶음") or f"n{x.get('번호')}"
                g = 묶음.get(k)
                if not g:
                    g = 묶음[k] = {"시각": x.get("시각", ""), "누가": x.get("누가") or "", "일": "고침", "권": 권, "회": f"{int(r['회']):02d}",
                                 "종류": x.get("되돌린묶음") and "되돌리기" or x.get("종류") or "원고 수정", "문항": [], "칸": 0}
                g["칸"] += 1
                n = str(x.get("이름", "")).split("번")[0]
                if n and n not in g["문항"]:
                    g["문항"].append(n)
            for g in 묶음.values():
                문항 = g.pop("문항"); 칸 = g.pop("칸")
                g["내용"] = f"{g.pop('종류')} — " + (", ".join(f"{n}번" for n in 문항[:5]) + (f" 외 {len(문항) - 5}문항" if len(문항) > 5 else "") if 문항 else "") + f" · 칸 {칸}"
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
    try:
        out += _원고고침()
    except Exception:
        pass
    out = [r for _, r in sorted(enumerate(out), key=lambda x: (x[1].get("시각") or "", x[0]), reverse=True)]   # 같은 초면 나중에 쓴 줄이 위
    return out
