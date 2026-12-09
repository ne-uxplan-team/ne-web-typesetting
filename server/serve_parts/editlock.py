"""회 편집 잠금 (12/8) — 보기는 누구나, 원고 고치기는 한 회에 한 사람 ([편집하기] 를 먼저 누른 사람).
서버 메모리 (동시 접속 '함께' 와 같은 꼴 — 서버를 다시 켜면 비고, 화면이 15초마다 '살아 있음' 으로 다시 잡음).
- 잡기 · 살아있음 · 놓기 · 넘겨받기 (PM) · 보기 · 확인 (교정툴 서버 8780 이 저장 전에 물어봄)
- 놓임: [편집 끝내기] · 창 닫기 (sendBeacon) · 저장 안 한 고침이 없고 2분 동안 화면이 안 보이거나 응답 없음 · 브라우저가 죽은 경우 30분
- 저장 안 한 고침 (교정툴 EDITS) 이 있으면 비활동으로는 안 풀림 — 내 편집이 날아가지 않게
- 확인(엄격): 그 사람이 잡고 있어야 통과 (교정툴 저장 · 원고 넣기 · Claude 교정 12/9). 확인(느슨): 남이 잡고 있지만 않으면 통과 (반영 안 함 · 원고 칸 저장)"""
import glob, json, os, threading, time
import ne_paths

_잠금 = {}                         # (권, 회 int) → {누가, 잡은때, 마지막, 마지막보임, 고침, 넘겨받음}
_넘김 = {}                         # 넘겨받긴 사람 → {(권, 회): 넘겨받은 사람} — 원래 사람 화면에 알려 줌
_L = threading.RLock()            # 처리('확인') 안에서 확인() 이 다시 잡음 — 같은 스레드가 두 번 잡아도 되게
비활동 = 120                       # 저장 안 한 고침이 없을 때 — 2분
죽음 = 1800                        # 응답이 아예 없을 때 (브라우저가 죽음) — 30분


def _회(v):
    try: return int(str(v).strip().lstrip("0") or 0)
    except ValueError: return 0


def 회차로(회차):
    """교정툴 파일 이름 (BB_DB 회차, 예: FINAL-01) → (권, 회). 권 설정 (data/manuscripts/권_*.json) 의 회 목록에서 찾음"""
    for f in glob.glob(os.path.join(ne_paths.at("원고"), "권_*.json")):
        try: K = json.load(open(f, encoding="utf-8"))
        except Exception: continue
        for r in K.get("회") or []:
            if 회차 and 회차 in (r.get("BB_DB"), r.get("회차")):
                return os.path.basename(f)[2:-5], _회(r.get("회"))
    return None, 0


def _정리():
    지금 = time.time()
    for k, v in list(_잠금.items()):
        if 지금 - v["마지막"] > 죽음 or (not v["고침"] and 지금 - max(v["마지막보임"], v["잡은때"]) > 비활동):
            _잠금.pop(k, None)


def _상태(k, 누가=""):
    v = _잠금.get(k)
    s = {"잠금": ({"누가": v["누가"], "고침": v["고침"], "잡은때": time.strftime("%H:%M", time.localtime(v["잡은때"]))} if v else None)}
    s["나"] = bool(v and v["누가"] == 누가)
    by = (_넘김.get(누가) or {}).get(k)
    if by and not s["나"]: s["넘겨받음"] = by
    return s


def 처리(q):
    import hyeobeop as H
    일, 누가 = q.get("일", "보기"), str(q.get("누가") or q.get("_누가") or "").strip()
    if q.get("회차") and not q.get("권"): 권, 회 = 회차로(q["회차"])
    else: 권, 회 = q.get("권", "파이널"), _회(q.get("회"))
    if not 권 or not 회: raise ValueError("어느 책 · 회인지 몰라요")
    k = (권, 회)
    if 일 != "보기" and 누가 not in {u["이름"] for u in H.사용자들}:
        raise ValueError("누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩")
    지금 = time.time()
    with _L:
        _정리()
        v = _잠금.get(k)
        if 일 == "잡기":
            if v and v["누가"] != 누가:
                return {**_상태(k, 누가), "됨": False}
            _잠금[k] = {"누가": 누가, "잡은때": v["잡은때"] if v else 지금, "마지막": 지금, "마지막보임": 지금, "고침": int(q.get("고침") or 0)}
            (_넘김.get(누가) or {}).pop(k, None)
            return {**_상태(k, 누가), "됨": True}
        if 일 == "살아있음":
            if v and v["누가"] == 누가:
                v["마지막"] = 지금; v["고침"] = int(q.get("고침") or 0)
                if q.get("보임", True): v["마지막보임"] = 지금
            return _상태(k, 누가)
        if 일 == "놓기":
            if v and v["누가"] == 누가: _잠금.pop(k, None)
            return _상태(k, 누가)
        if 일 == "넘겨받기":
            if not H.관리자인가(누가): raise ValueError("넘겨받기는 PM/팀장 (관리자) 만 할 수 있어요")
            if v and v["누가"] != 누가: _넘김.setdefault(v["누가"], {})[k] = 누가
            _잠금[k] = {"누가": 누가, "잡은때": 지금, "마지막": 지금, "마지막보임": 지금, "고침": 0}
            return {**_상태(k, 누가), "됨": True, "넘겨준": v["누가"] if v and v["누가"] != 누가 else "", "넘겨준고침": v["고침"] if v and v["누가"] != 누가 else 0}
        if 일 == "확인":
            확인(권, 회, 누가, q.get("엄격"))
            return {"됨": True}
        return _상태(k, 누가)


def 확인(권, 회, 누가, 엄격=False):
    """원고를 바꾸기 전에 — 남이 편집 중이면 거절. 엄격 = 그 사람이 잡고 있어야 (교정툴 저장 · 원고 넣기)"""
    with _L:
        _정리()
        v = _잠금.get((권, _회(회)))
    if v and v["누가"] != 누가:
        raise ValueError(f"{_회(회)}회는 지금 {v['누가']} 님이 편집 중이에요 — 끝낸 뒤 해 주세요 (PM 은 교정 화면에서 [넘겨받기])")
    if 엄격 and not v:
        raise ValueError(f"{_회(회)}회 편집권이 없어요 — 교정 화면 위쪽 [편집하기] 를 먼저 눌러 주세요")


def 누가편집중(권, 회):
    with _L:
        _정리()
        v = _잠금.get((권, _회(회)))
    return {"누가": v["누가"], "고침": v["고침"]} if v else None
