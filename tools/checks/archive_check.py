#!/usr/bin/env python3
"""보관 기록 보기 검사 (12/10) — /api/archive-list · /api/archive-read (server/serve_parts/archive.py). 서버를 띄우지 않고 창구 함수 (edit_api) 를 직접 부름.

실제 _work 는 건드리지 않음: 1회 (FINAL-01) 보관 폴더의 기록 · 이력 · 활동 기록만 임시 폴더에 복사해 NE_WORK_DIR 로 돌림 (교 보관은 그 사본에 만들어 봄).
끝나면 임시 폴더를 지움. seed (data/seed — Render 처음 상태) 는 읽기만 해서 따로 한 번 더 봄 (--seed, 아래 자식 실행).

  python -I -X utf8 tools/checks/archive_check.py

검사 줄 (통과 / 실패)
  1 정상            첫 화면 (전체) = 책 · 회마다 보관 수 · 1210_115310 = 수정 17 (교정 16 + 목록에 없는 메모 1) · 코멘트 3 · 팀원 4 · 이력 0 (같은 고침이라 합침) (목록 · 읽기 둘 다) · 종류 = 다시 넣기 · 교정 기록 비움
  2 권한            PM (관리자) · 최고관리자 = 됨 / 편집자 · 디자이너 · 이름 없음 = 거절 (두 창구 다)
  3 경로 조작       보관 '../…' · '..' · 절대 경로 · '기록' · 권 '../…' · 회 '1/..' = 거절
  4 없는 이름       '0101_000000' · '5교' = 거절
  5 기록/ 없는 보관 1207_150441 = 기록 없음 · 이력만 · 손 이름 (16시18분원고) 은 손이름 칸
  6 교 보관         _work/교정툴/교/FINAL-01_1교.json (+ comments) 이 있으면 목록에 '교 확정' · 수정 17 (메모) · 코멘트 3
  7 활동 기록       12/10 '원고 넣기' 줄 → 보관 1210_115310 (내용 글에서) · 새 줄은 보관 칸으로 남음
  8 seed            data/seed 에도 1210_115310 이 같은 건수 (Render 처음부터 보임)
"""
import os, sys, json, shutil, tempfile, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REAL_WORK = os.path.join(ROOT, '_work')
SEED = os.path.join(ROOT, 'data', 'seed')
회차, 권, 회, 보관 = 'FINAL-01', '파이널', '01', '1210_115310'
PM, 최고, 편집자, 디자이너 = '박서경', '박혜련', '손원희', '기지영'
기대 = {'수정': 17, '코멘트': 3, '팀원': 4, '이력': 0, '교정': 16, '메모': 17}   # 12/10 수정 = 교정 16 + 교정 목록에 없는 메모 1 (나머지 메모 16 · 이력 21 은 같은 고침이라 합침)
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')
결과 = []


def 줄(이름, 됨, 글=''):
    결과.append(됨)
    print(f"{'통과' if 됨 else '실패'}  {이름}" + (f" — {글}" if 글 else ''), flush=True)


def 사본():
    """임시 _work — 1회 _옛 의 이력 · 기록/ (엔진 입력 BB_r 은 뺌) · 활동 기록"""
    d = tempfile.mkdtemp(prefix='archive_check_')
    src = os.path.join(REAL_WORK, 'BB_DB', 회차, '_옛')
    for x in os.listdir(src):
        os.makedirs(os.path.join(d, 'BB_DB', 회차, '_옛', x))
        if os.path.isfile(os.path.join(src, x, '이력.jsonl')): shutil.copy2(os.path.join(src, x, '이력.jsonl'), os.path.join(d, 'BB_DB', 회차, '_옛', x))
        if os.path.isdir(os.path.join(src, x, '기록')): shutil.copytree(os.path.join(src, x, '기록'), os.path.join(d, 'BB_DB', 회차, '_옛', x, '기록'))
    if os.path.isdir(os.path.join(REAL_WORK, '활동')): shutil.copytree(os.path.join(REAL_WORK, '활동'), os.path.join(d, '활동'))
    return d


def 부르기(path, q):
    from serve_parts.api import edit_api
    try:
        return edit_api(path, q)
    except Exception as e:                                                # 서버는 예외 = 400 {오류}
        return {'오류': str(e)}


def 시작(work):
    os.environ['NE_WORK_DIR'] = work; os.environ['NE_USER'] = ''
    sys.path.insert(0, os.path.join(ROOT, 'server')); sys.path.insert(0, os.path.join(ROOT, 'pipeline'))


def 건수맞음(c):
    return all(c.get(k) == v for k, v in 기대.items()), ' · '.join(f"{k} {c.get(k)}" for k in 기대)


def seed_검사():
    시작(SEED)                                                             # 읽기만 (archive 는 쓰지 않음)
    L = 부르기('/api/archive-list', {'권': 권, '회': 회, '누가': PM})
    b = next((x for x in L.get('보관') or [] if x['이름'] == 보관), None)
    됨, 글 = 건수맞음((b or {}).get('건수') or {})
    줄('8 seed — data/seed 에 1210_115310', bool(b) and 됨, 글 if b else L.get('오류') or '목록에 없음')
    return 0 if all(결과) else 1


def main():
    work = 사본()
    try:
        시작(work)
        # 1 정상
        L = 부르기('/api/archive-list', {'권': 권, '회': 회, '누가': PM})
        b = next((x for x in L.get('보관') or [] if x['이름'] == 보관), None)
        됨, 글 = 건수맞음((b or {}).get('건수') or {})
        줄('1 정상 — 목록 건수', bool(b) and 됨 and b['종류'] == '다시 넣기 · 교정 기록 비움' and b['단계'] == '1교', 글 + (f" · {b['종류']} · {b['단계']}" if b else ''))
        R = 부르기('/api/archive-read', {'권': 권, '회': 회, '보관': 보관, '누가': PM})
        n = {k: sum(len(g[k]) for g in R.get('문항들') or []) for k in ('수정', '코멘트')}
        됨 = n == {k: 기대[k] for k in n} and len(R.get('팀원') or []) == 4 and len(R.get('이력') or []) == 0
        반영안함 = [x for g in R.get('문항들') or [] for x in g['수정'] if x.get('상태') == '반영 안 함']
        줄('1 정상 — 읽기 건수 · 반영 안 함 사유', 됨 and len(반영안함) == 4 and all(x['사유'] for x in 반영안함), f"{n} · 팀원 {len(R.get('팀원') or [])} · 이력 {len(R.get('이력') or [])} · 반영 안 함 {len(반영안함)}")
        긴 = [x for g in R.get('문항들') or [] for x in g['수정'] if x.get('전체') and len(x['전체']['전']) > 320]
        줄('1 정상 — 긴 글은 바뀐 곳만 · 칸 전체는 따로', bool(긴) and all(len(x['전']) <= 320 and len(x['후']) <= 320 for x in 긴) and any(len(x['전체']['전']) > len(x['전']) for x in 긴))
        L0 = 부르기('/api/archive-list', {'전체': True, '누가': PM})                # 관리 › 보관 기록 첫 화면 — 책 · 회 고르기
        r0 = next((x for x in L0.get('회들') or [] if x['회차'] == 회차), {})
        줄('1 정상 — 첫 화면 책 · 회 목록', r0.get('회') == 회 and r0.get('보관수') == len(L['보관']), f"{r0}")
        # 2 권한
        for 누가, 돼야 in ((최고, True), (PM, True), (편집자, False), (디자이너, False), ('', False)):
            for p in ('/api/archive-list', '/api/archive-read'):
                r = 부르기(p, {'권': 권, '회': 회, '보관': 보관, '누가': 누가})
                줄(f"2 권한 — {누가 or '(이름 없음)'} {p}", ('오류' not in r) == 돼야, r.get('오류', ''))
        # 3 경로 조작 · 4 없는 이름
        for 이름, q in (('보관 ../', {'보관': '../' + 보관}), ('보관 ..', {'보관': '..'}), ('보관 ../../..', {'보관': '../../../data'}),
                        ('보관 ..\\', {'보관': '..\\_옛\\' + 보관}), ('보관 절대 경로', {'보관': os.path.join(work, 'BB_DB', 회차, '_옛', 보관)}),
                        ('보관 하위 폴더', {'보관': 보관 + '/기록'}), ('보관 기록', {'보관': '기록'}), ('권 ../', {'권': '../manuscripts/권_파이널', '보관': 보관}),
                        ('회 1/..', {'회': '1/..', '보관': 보관}), ('4 없는 이름', {'보관': '0101_000000'}), ('4 없는 교', {'보관': '5교'}), ('4 빈 이름', {'보관': ''})):
            r = 부르기('/api/archive-read', {'권': 권, '회': 회, '누가': PM, **q})
            줄(f"{'3 경로 조작' if not 이름.startswith('4') else '4'} — {이름[2:] if 이름.startswith('4') else 이름}", '오류' in r, r.get('오류', '오류 없이 읽힘'))
        # 5 기록/ 없는 보관
        b2 = next((x for x in L['보관'] if x['이름'] == '1207_150441'), {})
        R2 = 부르기('/api/archive-read', {'권': 권, '회': 회, '보관': '1207_150441', '누가': PM})
        줄('5 기록/ 없는 보관 — 1207_150441', b2.get('기록') is False and b2.get('이력있음') and not R2.get('문항들') and len(R2.get('이력') or []) == b2['건수']['이력'] > 0,
          f"기록 {b2.get('기록')} · 이력 {b2.get('건수', {}).get('이력')}")
        b3 = next((x for x in L['보관'] if x['이름'].endswith('16시18분원고')), {})
        줄('5 손 이름 보관', b3.get('손이름') == '16시18분원고' and not b3.get('기록') and not b3.get('이력있음'), f"{b3.get('종류')} · {b3.get('손이름')}")
        # 6 교 보관 — 사본에만 만들어 봄 (proofing_link.교보관 꼴: {items: [봉투], _gyo} + comments/<회차>_<n>교.json)
        k = os.path.join(work, 'BB_DB', 회차, '_옛', 보관, '기록')
        옆 = json.load(open(os.path.join(k, f'교정툴_{회차}.json'), encoding='utf-8'))
        doc = {'set': 회차, 'items': [{'q_number': int(q), **v} for q, v in 옆['items'].items()], '_gyo': {'n': 1, '이름': '1교', 'closed_at': '2026-12-10T15:00:00', 'by': PM}}
        gd = os.path.join(work, '교정툴', '교'); os.makedirs(os.path.join(gd, 'comments'))
        json.dump(doc, open(os.path.join(gd, f'{회차}_1교.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        shutil.copy2(os.path.join(k, f'교정툴_코멘트_{회차}.json'), os.path.join(gd, 'comments', f'{회차}_1교.json'))
        L6 = 부르기('/api/archive-list', {'권': 권, '회': 회, '누가': PM})
        g = next((x for x in L6.get('보관') or [] if x['이름'] == '1교'), {})
        R6 = 부르기('/api/archive-read', {'권': 권, '회': 회, '보관': '1교', '누가': PM})
        n6 = {k2: sum(len(x[k2]) for x in R6.get('문항들') or []) for k2 in ('수정', '코멘트')}   # 교 보관은 교정 목록이 없어 메모 17 = 수정 17
        줄('6 교 보관 — 목록 · 읽기', g.get('종류') == '교 확정' and g.get('단계') == '1교' and g['건수']['수정'] == 17 and g['건수']['코멘트'] == 3 and n6 == {'수정': 17, '코멘트': 3} and L6['보관'][0]['이름'] == '1교',
          f"{g.get('종류')} · {g.get('건수')} · 맨 위 {L6['보관'][0]['이름'] if L6.get('보관') else '—'}")
        # 7 활동 기록
        from serve_parts import activity
        옛줄 = [r for r in activity.읽기() if r.get('일') == '원고' and r.get('보관')]
        줄('7 활동 기록 — 옛 원고 넣기 줄에서 보관 이름', any(r['보관'] == 보관 for r in 옛줄), ', '.join(sorted({r['보관'] for r in 옛줄})))
        activity.남기기('원고', PM, '원고 넣기 — 검사', 권, 회, 보관='0101_000000')
        새 = [json.loads(l) for f in os.listdir(os.path.join(work, '활동')) for l in open(os.path.join(work, '활동', f), encoding='utf-8') if l.strip()]
        줄('7 활동 기록 — 새 줄 보관 칸', any(r.get('보관') == '0101_000000' and r.get('내용') == '원고 넣기 — 검사' for r in 새))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    s = subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.abspath(__file__), '--seed'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(s.stdout.strip() or s.stderr.strip()[-800:])
    결과.append(s.returncode == 0)
    print(f"\n{sum(결과)} / {len(결과)} 통과" + ('' if all(결과) else ' — 실패 있음'))
    return 0 if all(결과) else 1


if __name__ == '__main__':
    sys.exit(seed_검사() if '--seed' in sys.argv else main())
