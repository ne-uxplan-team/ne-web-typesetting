#!/usr/bin/env python3
"""원고 다시 넣기 검사 (12/10, specs/001-round1-reimport — quickstart 표 7줄). 헌법 IV — 다시 돌릴 수 있게.

실제 _work 는 건드리지 않음: _work 를 임시 폴더에 복사 (NE_WORK_DIR) 하고, 권 설정 (data/manuscripts) 도 임시 사본으로 돌림
(ms-import 가 권 설정의 버전 · 엔진입력을 고치므로 — ne_paths '원고' 자리를 사본으로). 끝나면 임시 폴더를 지움.

  python -I -X utf8 tools/checks/reimport_check.py "<조판용 JSON>"          서버 처리 함수 (/api/ms-import) 를 직접 불러 7줄 + 두 파일 넣기
  python -I -X utf8 tools/checks/reimport_check.py "<조판용 JSON>" --ui     + 사본 위 시험 서버 (PORT 8899 · 교정툴 8793) 에서 화면 확인 (playwright · Edge)
     --shot <png>  확인 창 찍기 (--ui 일 때)

검사 줄 (통과 / 실패):
  1 합본 1개로 다시 넣기   버전 +1 · 문항 수 그대로 · 본문/해설로 나뉨 (교정툴 merge 문제 없음)
  2 3점                    21 · 30 · 33 · 34 · 37 · 39 · 42 = 3점 (지금 원고에서) · 경고에 이어받음 · 옮김 원고 [3점]
  3 기록 비우기 체크        교정 · 반영기록 · 팀원 · 지난 교정 메모 · 코멘트 0건, _옛/<시각>/기록/ 건수 = 비우기 전, 단계 그대로
  4 기록 비우기 안 함       협업 교정 · 메모 그대로
  5 보관 실패               400 '이전 원고를 보관하지 못해' · 원고 · 기록 · 권 설정 변화 0
  6 PM 아닌 사람 기록비우기  400 'PM 만'
  7 25번 도표               도표 SVG 있음 · 경고 'CSV 로 그림'
  (+) 두 파일 넣기          지금처럼 됨 (합본 아님)
"""
import os, sys, json, shutil, hashlib, tempfile, time, socket, subprocess, glob

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REAL_WORK = os.path.join(ROOT, '_work')
REAL_MANU = os.path.join(ROOT, 'data', 'manuscripts')
뺄 = shutil.ignore_patterns('출력', 'PDF출고', '교정용', '받은서체', '크롬', '미리보기', '__pycache__')   # 검사에 안 쓰는 큰 폴더
회차, 권, 회 = 'FINAL-01', '파이널', '01'
PM, 편집자 = '박서경', '손원희'
기대3점 = [21, 30, 33, 34, 37, 39, 42]
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')


# ---------- T001 시험용 사본 만들기 · 지우기 ----------
class 사본:
    """임시 폴더 = 원본 사본 (base) + 시험마다 새로 까는 작업 폴더 (work · manu). with 로 쓰면 끝날 때 지움"""
    def __init__(self):
        self.d = tempfile.mkdtemp(prefix='reimport_check_')
        self.base_work, self.base_manu = os.path.join(self.d, 'base_work'), os.path.join(self.d, 'base_manu')
        self.work, self.manu = os.path.join(self.d, 'work'), os.path.join(self.d, 'manu')
        shutil.copytree(REAL_WORK, self.base_work, ignore=뺄)
        shutil.copytree(REAL_MANU, self.base_manu)
        self.새로()

    def 새로(self):
        for a, b in ((self.base_work, self.work), (self.base_manu, self.manu)):
            if os.path.exists(b): shutil.rmtree(b)
            shutil.copytree(a, b)

    def 지우기(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def __enter__(self): return self
    def __exit__(self, *a): self.지우기()


def 길바꾸기(work, manu):
    """서버 모듈을 불러오기 전에 — _work · 권 설정 자리를 사본으로 (ne_paths 표 한 곳)"""
    os.environ['NE_WORK_DIR'] = work
    os.environ.pop('NE_USER', None)                                       # PC 이름 고정 없이 (이름마다 권한 확인)
    for p in (os.path.join(ROOT, 'pipeline'), os.path.join(ROOT, 'server')):
        if p not in sys.path: sys.path.insert(0, p)
    import ne_paths
    ne_paths.폴더['_work'], ne_paths.폴더['원고'] = work, manu
    ne_paths._옮김 = {k: os.path.abspath(v) for k, v in ne_paths.폴더.items() if os.path.abspath(v) != os.path.join(ne_paths.ROOT_S, *k.split('/'))}
    ne_paths.WORK = __import__('pathlib').Path(work)
    return ne_paths


# ---------- 작은 도구 ----------
def 해시(p):
    return hashlib.sha1(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None


def 찍기(c):
    """원고 · 기록 · 권 설정 파일들의 해시 (변화 0 확인용)"""
    db = os.path.join(c.work, 'BB_DB', 회차)
    fs = [os.path.join(db, f) for f in os.listdir(db) if os.path.isfile(os.path.join(db, f))]
    fs += [os.path.join(c.work, '협업', f'{권}_{회}.json'), os.path.join(c.work, '교정툴', f'{회차}.json'),
           os.path.join(c.work, '교정툴', 'comments', f'{회차}.json'), os.path.join(c.manu, f'권_{권}.json')]
    return {os.path.relpath(f, c.d): 해시(f) for f in fs}


def 권회(c):
    K = json.load(open(os.path.join(c.manu, f'권_{권}.json'), encoding='utf-8'))
    return next(r for r in K['회'] if r.get('회차') == 회차)


결과 = []
def 줄(n, 이름, ok, 글=''):
    결과.append((n, 이름, bool(ok), 글))
    print(f"[{'통과' if ok else '실패'}] {n} {이름}" + (f" — {글}" if 글 else ''), flush=True)


# ---------- T015 서버 처리 함수 직접 ----------
def 서버검사(파일):
    D = json.load(open(파일, encoding='utf-8'))
    with 사본() as c:
        길바꾸기(c.work, c.manu)
        from serve_parts import api, editlock
        import bbdb, hyeobeop as HB, proofing_link as PL, suneung_sae as SS
        sys.path.insert(0, os.path.join(ROOT, 'proofing', 'tool', 'scripts'))
        import merge_split

        def 넣기(누가, **덧):
            editlock.처리({'일': '잡기', '권': 권, '회': 회, '누가': 누가})
            q = {'권': 권, '회': 회, '_누가': 누가, '새형식': {'본문': D, '해설': D, '이름': [os.path.basename(파일)], '합본': True}, '확인': True, **덧}
            try:
                return api.edit_api('/api/ms-import', q), None
            except ValueError as e:
                return None, str(e)
            finally:
                editlock.처리({'일': '놓기', '권': 권, '회': 회, '누가': 누가})

        # --- A: PM 이 합본 1개로 다시 넣기 + 기록 비우기 (줄 1 · 2 · 3 · 7) ---
        전r = 권회(c); 전B = json.load(open(os.path.join(c.work, 'BB_DB', 회차, os.path.basename(bbdb.엔진입력({'BB_DB': 회차}))), encoding='utf-8'))
        전h, 전t = HB.기록수(권, 회), PL.기록수(회차)
        전단계 = json.load(open(HB.파일(권, 회), encoding='utf-8'))['단계']
        전본문 = 해시(os.path.join(bbdb.폴더(회차), '본문.json'))
        전BBr = sorted(f for f in os.listdir(bbdb.폴더(회차)) if f.startswith('BB_r'))
        미리 = api.edit_api('/api/ms-import', {**{'권': 권, '회': 회, '_누가': PM, '새형식': {'본문': D, '해설': D, '합본': True}}, '미리': True}) \
            if editlock.처리({'일': '잡기', '권': 권, '회': 회, '누가': PM}) else None
        editlock.처리({'일': '놓기', '권': 권, '회': 회, '누가': PM})
        r, err = 넣기(PM, 기록비우기=True)
        if err:
            for n in '1237': 줄(n, '(A 넣기 실패)', False, err)
        else:
            A, H = bbdb.읽기(회차)
            _, 문제 = merge_split.merge(A, H)
            본문에해설 = sorted({k for o in A['items'] for x in [o] + list(o.get('problems') or []) for k in x if k in PL.해설칸})
            해설에본문 = sorted({k for o in H['items'] for x in [o] + list(o.get('problems') or []) for k in x if k in PL.본문칸})
            줄('1', '합본 1개로 다시 넣기', r['버전'] == int(전r.get('버전') or 0) + 1 and r['문항'] == len(전B['items']) and r.get('합본') and not 문제 and not 본문에해설 and not 해설에본문,
              f"v{전r.get('버전')} → v{r['버전']} · 문항 {len(전B['items'])} → {r['문항']} · 미리 기록있음 {미리 and 미리.get('기록있음')} · merge 문제 {len(문제)} · 본문에 해설칸 {본문에해설} · 해설에 본문칸 {해설에본문}")
            삼 = sorted(o['q_number'] for o, s in api._문항들(A) if SS._pts(o, s) in (3, '3'))
            옮김 = json.load(open(os.path.join(bbdb.폴더(회차), '옮김_본문.json'), encoding='utf-8'))
            표시 = sorted(int(m['번호']) for m in 옮김['문항'] if '[3점]' in str(m.get('발문') or '') + str(m.get('배점') or '')) + \
                sorted(int(s['번호']) for m in 옮김['문항'] for s in m.get('문항') or [] if '[3점]' in str(s.get('발문') or ''))
            경고3 = [w for w in r['경고'] if w.startswith('3점')]
            줄('2', '3점 이어받기', 삼 == 기대3점 and sorted(표시) == 기대3점 and any('이어받음 (21 · 30 · 33 · 34 · 37 · 39 · 42)' in w for w in 경고3),
              f"3점 {삼} · 옮김 원고 [3점] {sorted(표시)} · 경고 {경고3}")
            후h, 후t = HB.기록수(권, 회), PL.기록수(회차)
            후단계 = json.load(open(HB.파일(권, 회), encoding='utf-8'))['단계']
            보관 = os.path.join(c.work, *r['보관'].split('/')[1:]) if r.get('보관') else ''   # '_work/BB_DB/…' (논리 경로) → 사본 자리
            기록 = os.path.join(보관, '기록')
            옛h = json.load(open(os.path.join(기록, f'협업_{권}_{회}.json'), encoding='utf-8')) if os.path.isdir(기록) else {}
            옛side = os.path.join(기록, f'교정툴_{회차}.json')
            옛t = {'메모': 0, '코멘트': 0}
            if os.path.isfile(옛side):
                import copy as _c
                sd = json.load(open(옛side, encoding='utf-8'))
                옛t['메모'] = PL._메모빼기(_c.deepcopy(sd.get('top') or {})) + sum(PL._메모빼기(_c.deepcopy(v)) for v in (sd.get('items') or {}).values())
            cp = os.path.join(기록, f'교정툴_코멘트_{회차}.json')
            옛t['코멘트'] = len(json.load(open(cp, encoding='utf-8')).get('comments') or []) if os.path.isfile(cp) else 0
            옛원고 = sorted(f for f in os.listdir(보관) if f.startswith('BB_r')) if 보관 and os.path.isdir(보관) else []
            ok3 = (후h == {'교정': 0, '반영기록': 0, '팀원': 0} and 후t == {'메모': 0, '코멘트': 0} and 후단계 == 전단계
                   and len(옛h.get('교정') or []) == 전h['교정'] and len(옛h.get('팀원') or {}) == 전h['팀원'] and 옛t == 전t
                   and 해시(os.path.join(보관, '본문.json')) == 전본문 and 옛원고 == 전BBr
                   and any(w.startswith('교정 기록 비움 — 보관:') for w in r['경고']))
            줄('3', '기록 비우기 체크', ok3, f"전 협업 {전h} · 교정툴 {전t} → 후 {후h} · {후t} · 보관 협업 교정 {len(옛h.get('교정') or [])} · 팀원 {len(옛h.get('팀원') or {})} · 교정툴 {옛t} · "
              f"단계 그대로 {후단계 == 전단계} · 옛 본문 보관 {해시(os.path.join(보관, '본문.json')) == 전본문} · 옛 BB_r {len(옛원고)}/{len(전BBr)} · 보관 {r.get('보관')}")
            svg = os.path.isfile(os.path.join(bbdb.폴더(회차), '도표_25.svg'))
            경고도 = [w for w in r['경고'] if '도표' in w]
            줄('7', '25번 도표', svg and '25번 도표 그림 없음 — CSV 로 그림' in 경고도, f"도표_25.svg {'있음' if svg else '없음'} · 경고 {경고도}")
            print('   응답 경고:', r['경고'], flush=True)

        # --- B: 기록 비우기 안 함 (줄 4) ---
        c.새로()
        전h, 전t = HB.기록수(권, 회), PL.기록수(회차)
        전side, 전cm = 해시(PL.옆파일(회차)), 해시(PL._코멘트파일(회차))
        r, err = 넣기(PM)
        후h, 후t = HB.기록수(권, 회), PL.기록수(회차)
        줄('4', '기록 비우기 안 함', not err and 후h == 전h and 후t == 전t and 해시(PL.옆파일(회차)) == 전side and 해시(PL._코멘트파일(회차)) == 전cm
          and not any(w.startswith('교정 기록 비움') for w in (r or {}).get('경고', [])),
          err or f"협업 {전h} → {후h} · 교정툴 {전t} → {후t}")

        # --- C: 보관 실패 (줄 5) — _옛 자리에 파일을 두어 보관 폴더를 못 만들게 ---
        c.새로()
        옛 = os.path.join(bbdb.폴더(회차), '_옛')
        shutil.rmtree(옛, ignore_errors=True); open(옛, 'w').write('보관 막음 (검사)')
        전 = 찍기(c)
        r, err = 넣기(PM, 기록비우기=True)
        후 = 찍기(c)
        바뀐 = [k for k in 전 if 전[k] != 후.get(k)] + [k for k in 후 if k not in 전]
        줄('5', '보관 실패 → 무변경', r is None and err and err.startswith('이전 원고를 보관하지 못해 넣지 않았어요') and not 바뀐, f"{err} · 바뀐 파일 {바뀐 or '없음'}")

        # --- D: PM 아닌 사람이 기록비우기 (줄 6) ---
        c.새로()
        전 = 찍기(c)
        r, err = 넣기(편집자, 기록비우기=True)
        후 = 찍기(c)
        줄('6', 'PM 아닌 사람 기록비우기 → 400', r is None and err == '교정 기록 비우기는 PM 만 할 수 있어요' and 전 == 후, f"{편집자}: {err}")

        # --- (+) 두 파일 넣기 그대로 ---
        c.새로()
        A2, H2 = api._합본나누기(D)
        editlock.처리({'일': '잡기', '권': 권, '회': 회, '누가': PM})
        try:
            r = api.edit_api('/api/ms-import', {'권': 권, '회': 회, '_누가': PM, '새형식': {'본문': A2, '해설': H2, '이름': ['본문', '해설']}, '확인': True}); err = None
        except ValueError as e:
            r, err = None, str(e)
        editlock.처리({'일': '놓기', '권': 권, '회': 회, '누가': PM})
        줄('+', '두 파일 넣기 그대로', r and not r.get('합본') and r['버전'] == int(권회(c).get('버전') or 0) and r['버전'] == int(json.load(open(os.path.join(c.base_manu, f'권_{권}.json'), encoding='utf-8'))['회'][0].get('버전') or 0) + 1,
          err or f"v{r['버전']} · 문항 {r['문항']} · 합본 {r.get('합본')}")


# ---------- 화면 확인 (--ui) — 사본 위 시험 서버 ----------
def 포트열림(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(('127.0.0.1', port)) == 0


def 서버켜기(c, port=8899, proof=8793):
    for p in (port, proof):
        if 포트열림(p): raise RuntimeError(f'포트 {p} 가 이미 쓰이고 있어요 — 시험 서버를 켤 수 없어요')
    env = {k: v for k, v in os.environ.items() if k not in ('NE_USER', 'RENDER')}
    env.update(PORT=str(port), NE_PROOF_PORT=str(proof), NE_WORK_DIR=c.work, PYTHONIOENCODING='utf-8')
    log = open(os.path.join(c.d, 'server.log'), 'w', encoding='utf-8')
    p = subprocess.Popen([sys.executable, '-X', 'utf8', os.path.abspath(__file__), '--serve', c.work, c.manu], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(150):
        if 포트열림(port): return p
        if p.poll() is not None: break
        time.sleep(0.2)
    서버끄기(p)
    raise RuntimeError('시험 서버가 안 켜졌어요 — ' + open(os.path.join(c.d, 'server.log'), encoding='utf-8').read()[-800:])


def 서버끄기(p, ports=(8899, 8793)):
    """시험 서버와 그 아래 교정툴 서버 (자식) 까지 — 윈도는 taskkill /T"""
    if p and p.poll() is None:
        if os.name == 'nt': subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
        else: p.kill()
        try: p.wait(10)
        except Exception: pass
    for _ in range(50):
        if not any(포트열림(x) for x in ports): return True
        time.sleep(0.2)
    return False


def 화면검사(파일, shot=None):
    from playwright.sync_api import sync_playwright
    with 사본() as c:
        p = None
        try:
            p = 서버켜기(c)
            base = 'http://127.0.0.1:8899'
            with sync_playwright() as pw:
                b = pw.chromium.launch(channel='msedge', headless=True)

                def 열기(누가):
                    ctx = b.new_context(viewport={'width': 1400, 'height': 900})
                    ctx.add_init_script(f"try{{localStorage.setItem('사용자', {json.dumps(누가)}); localStorage.setItem('교정_지면', '0');}}catch(e){{}}")
                    ctx.route('**://127.0.0.1:8780/**', lambda r: r.abort())   # 진짜 교정툴 (8780 — 다른 세션) 에 안 닿게
                    ctx.route('**://localhost:8780/**', lambda r: r.abort())
                    pg = ctx.new_page()
                    pg.goto(f'{base}/proofing?book=%ED%8C%8C%EC%9D%B4%EB%84%90&round=01', wait_until='domcontentloaded')
                    try:
                        pg.wait_for_selector('#lock-on', timeout=60000)
                    except Exception:
                        if shot: pg.screenshot(path=os.path.splitext(shot)[0] + '_fail.png')
                        print('   lock-bar:', pg.inner_html('#lock-bar')[:300], flush=True)
                        raise
                    pg.click('#lock-on')
                    pg.wait_for_selector('.lock-msg.mine', timeout=10000)
                    return ctx, pg

                # 편집자 — 다시 넣기 메뉴가 막혀 있고, 보내도 확인 창 · 체크 상자 없이 막힘
                ctx, pg = 열기(편집자)
                pg.click('#more-btn')
                막힘 = pg.get_attribute('#ms-import', 'aria-disabled') == 'true'
                D = json.load(open(파일, encoding='utf-8'))
                j = pg.evaluate("D => fetch('/api/ms-import', {method: 'POST', body: JSON.stringify({권: '파이널', 회: '01', 새형식: {본문: D, 해설: D, 합본: true}})}).then(r => r.json())", D)
                창 = pg.query_selector('#ne-dialog') is not None or pg.query_selector('#ne-dialog-check') is not None
                줄('UI-1', '편집자 — 체크 상자 없음', 막힘 and not 창 and 'PM' in (j.get('오류') or ''), f"메뉴 막힘 {막힘} · 창 {창} · 응답 {j.get('오류')}")
                ctx.close()

                # PM — 파일 하나 고르기 → 확인 창 (체크 상자 + 건수) → 체크 → Enter → 합본 넣기
                ctx, pg = 열기(PM)
                보낸 = []
                pg.on('request', lambda rq: 보낸.append(rq.post_data) if rq.url.endswith('/api/ms-import') and rq.method == 'POST' else None)
                pg.click('#more-btn')
                with pg.expect_file_chooser() as fc:
                    pg.click('#ms-import')
                fc.value.set_files(파일)
                pg.wait_for_selector('#ne-dialog', timeout=20000)
                라벨 = pg.inner_text('#ne-dialog label.check') if pg.query_selector('#ne-dialog label.check') else ''
                if shot:
                    pg.screenshot(path=shot)
                # 키보드: 처음 초점 = [확인] · Tab 이 창 밖으로 안 나감 · Space 로 체크 · Enter 로 확인
                처음 = pg.evaluate("document.activeElement && document.activeElement.matches('[data-yes]')")
                안 = []
                for _ in range(4):
                    pg.keyboard.press('Tab'); 안.append(pg.evaluate("!!document.activeElement.closest('#ne-dialog')"))
                pg.focus('#ne-dialog-check'); pg.keyboard.press('Space')
                체크됨 = pg.is_checked('#ne-dialog-check')
                with pg.expect_response(lambda rs: rs.url.endswith('/api/ms-import') and rs.request.post_data and '"확인":true' in rs.request.post_data, timeout=120000) as rr:
                    pg.keyboard.press('Enter')
                res = rr.value.json()
                q = json.loads([x for x in 보낸 if x and '"확인":true' in x][-1])
                줄('UI-2', 'PM — 파일 하나로 합본 넣기 · 체크 상자 건수', q['새형식'].get('합본') is True and q.get('기록비우기') is True and not res.get('오류') and res.get('합본')
                  and '교정 ' in 라벨 and '팀원 ' in 라벨 and '메모 ' in 라벨 and 처음 and all(안) and 체크됨,
                  f"체크 상자 '{라벨}' · 첫 초점 확인 {처음} · Tab 창 안 {안} · 체크 {체크됨} · 요청 합본 {q['새형식'].get('합본')} 기록비우기 {q.get('기록비우기')} · "
                  f"응답 v{res.get('버전')} {res.get('문항')}문항 · 오류 {res.get('오류')}")
                pg.wait_for_selector('#ne-dialog', timeout=20000)                # 넣은 뒤 경고가 여러 줄 → 내용 창
                뒤창 = pg.inner_text('#ne-dialog')
                줄('UI-3', '넣은 뒤 내용 창', '[조판 지면] 에서 쪽 수 · 넘침을 확인해 주세요' in 뒤창 and '이어받음' in 뒤창, 뒤창.replace('\n', ' / ')[:300])
                pg.keyboard.press('Escape')
                ctx.close()
                b.close()
        finally:
            꺼짐 = 서버끄기(p)
            줄('UI-4', '시험 서버 끔 (8899 · 8793 닫힘)', 꺼짐, '')


def 시험서버(work, manu):
    """--serve — 사본 길로 server/render.py 를 켬 (서버켜기 가 부름)"""
    길바꾸기(work, manu)
    import runpy
    sys.argv = [os.path.join(ROOT, 'server', 'render.py')]
    runpy.run_path(sys.argv[0], run_name='__main__')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--serve']:
        시험서버(a[1], a[2]); sys.exit(0)
    if not a or not os.path.isfile(a[0]):
        print(__doc__); sys.exit(2)
    shot = a[a.index('--shot') + 1] if '--shot' in a else None
    서버검사(a[0])
    if '--ui' in a:
        화면검사(a[0], shot)
    실패 = [x for x in 결과 if not x[2]]
    print(f"\n합계: 통과 {len(결과) - len(실패)} · 실패 {len(실패)}", flush=True)
    sys.exit(1 if 실패 else 0)
