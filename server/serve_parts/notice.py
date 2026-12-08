"""serve.py 조각 — 알림 읽음 (12/7, dev-hr). 알림 종 '새 원고 도착' 을 사람마다 읽으면 사라지게.

- 파일: _work/알림/읽음.json = {이름: {"<권>:<회차>": 읽은 버전}} — 로그인 전이라 이름 칩 이름으로
- 새 원고 = 회마다 마지막으로 받은 원고 (/api/inspect '원고'). 그 사람이 읽은 버전보다 새것만 남김
- 읽음 = 알림 [회 열기] 를 누르거나 조판 화면에서 그 회를 열 때 (header-addon.js) — 그때 권 설정의 그 회 버전을 적음
"""
import json, threading
import ne_paths

_잠금 = threading.Lock()


def _파일():
    return ne_paths.P("_work") / "알림" / "읽음.json"


def _읽기():
    p = _파일()
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except Exception:
        return {}


def 거르기(원고, 나, 권):
    """/api/inspect '원고' 목록에서 이 사람이 이미 읽은 버전은 뺌 (이름이 없으면 그대로)"""
    if not 나:
        return 원고
    R = _읽기().get(나, {})
    return [w for w in 원고 if int(w.get("버전") or 0) > int(R.get(f"{권}:{w.get('회차')}") or 0)]


def 읽음(나, 권, 회):
    """그 회의 지금 버전 (권 설정) 을 이 사람이 읽은 것으로"""
    if not 나:
        raise ValueError("누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩")
    K = json.loads(ne_paths.P("원고", f"권_{권}.json").read_text(encoding="utf-8"))
    r = next((x for x in K["회"] if int(x["회"]) == int(회)), None)
    if not r or not r.get("회차"):
        return {"읽음": False}
    with _잠금:
        D = _읽기()
        D.setdefault(나, {})[f"{권}:{r['회차']}"] = int(r.get("버전") or 0)
        p = _파일(); p.parent.mkdir(parents=True, exist_ok=True)
        t = p.with_suffix(".tmp"); t.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8"); t.replace(p)
    return {"읽음": True, "회차": r["회차"], "버전": r.get("버전")}
