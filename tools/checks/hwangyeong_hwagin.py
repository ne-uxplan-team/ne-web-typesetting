#!/usr/bin/env python3
"""환경 확인 — 이 컴퓨터에서 수능 파이널 웹조판이 돌아갈 준비가 됐는지 한 번에 (2026-11-23, 개발자 인수인계용).

쓰는 법: python3 도구/hwangyeong_hwagin.py        → 항목마다 ✔ / ✘ / △ (없어도 되는 것) + 빠진 것 받는 법
보는 것: 파이썬 판 · 꾸러미 (requirements.txt) · 크롬 · Ghostscript · 서체 파일 (지금 책 세트 D 가 쓰는 44개) · 엔진 입력 (권 설정 1회 원고) · 원고 그림 · 포트 8802
아무것도 고치거나 받지 않음 (읽기만).
"""
import os, sys, re, shutil, socket, importlib
for _s in (sys.stdout, sys.stderr): hasattr(_s, 'reconfigure') and _s.reconfigure(errors='replace')   # 윈도 cp949 창 · 파이프에서도 ⚠ ✔ 때문에 멈추지 않게 (2026-11-23)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
sys.path.insert(0, ne_paths.at('편집기'))
FMT = ne_paths.at('편집기/포맷/기본_SYNC/권_파이널_1차')
나쁨 = 0


def 줄(ok, 무엇, 말=''):
    global 나쁨
    표 = {True: '✔', False: '✘', None: '△'}[ok]
    if ok is False: 나쁨 += 1
    print(f"  {표} {무엇}" + (f" — {말}" if 말 else ''))


print('수능 파이널 웹조판 — 환경 확인\n')
v = sys.version_info
줄(v >= (3, 9), f"파이썬 {v.major}.{v.minor}.{v.micro}", '' if v >= (3, 9) else '3.9 이상 필요')
if os.name == 'nt':
    줄(os.environ.get('PYTHONUTF8') == '1', '윈도 PYTHONUTF8=1', '' if os.environ.get('PYTHONUTF8') == '1' else 'PowerShell: $env:PYTHONUTF8="1" 뒤 다시')

for 이름, 모듈 in (('pymupdf', 'fitz'), ('pikepdf', 'pikepdf'), ('pillow', 'PIL'), ('fonttools', 'fontTools')):
    try:
        importlib.import_module(모듈); 줄(True, f"꾸러미 {이름}")
    except Exception:
        줄(False, f"꾸러미 {이름}", 'pip3 install -r requirements.txt')

try:
    import serve
    c = serve.find_chrome()
    줄(bool(c), '크롬 (PDF · 조판 결과)', c or 'Google Chrome 설치 필요')
except Exception as e:
    줄(False, '크롬 찾기', str(e))
gs = shutil.which('gs') or shutil.which('gswin64c')
줄(True if gs else None, 'Ghostscript (판 검사 도구만)', gs or '없어도 조판 · PDF 는 됨 — 판 검사를 하려면 brew install ghostscript')

# 서체 — 지금 책 (세트 D) 의 fonts.css 가 부르는 파일
css = os.path.join(FMT, '세트_D', 'fonts.css')
if os.path.exists(css):
    need = sorted(set(re.findall(r'url\("\.\./fonts/([^"]+)"\)', open(css, encoding='utf-8').read())))
    here = set(os.listdir(os.path.join(FMT, 'fonts'))) if os.path.isdir(os.path.join(FMT, 'fonts')) else set()
    got = set(os.listdir(ne_paths.at('_work/받은서체'))) if os.path.isdir(ne_paths.at('_work/받은서체')) else set()
    없음 = [f for f in need if f not in here]
    if not 없음: 줄(True, f"서체 파일 {len(need)}개 (편집기/포맷/…/fonts)")
    elif all(f in got for f in 없음): 줄(False, f"서체 {len(없음)}개가 _work/받은서체 에만 있음", 'python3 만들기/template_build.py 로 복사')
    else:
        줄(False, f"서체 파일 {len(없음)}/{len(need)}개 없음", '문서/서체_목록_개발자.md 대로 받아 _work/받은서체/ 에 넣고 template_build — 예: ' + ' · '.join(없음[:4]))
else:
    줄(False, '서체 연결 (세트_D/fonts.css)', 'python3 만들기/template_build.py')
줄(os.path.exists(os.path.join(FMT, '세트.json')), '서체 세트 목록 (세트.json — 이 컴퓨터 서체로 만듦, git 밖)', '' if os.path.exists(os.path.join(FMT, '세트.json')) else 'python3 만들기/template_build.py')

# 원고 — 권 설정 1회가 지금 읽는 엔진 입력 하나만 본다 (11/13 옛 샘플 원고 자료/샘플_1회/ 는 더 안 봄, 2026-12-07)
sys.path.insert(0, ne_paths.at('만들기'))
try:
    import bbdb; 입력rel = bbdb.지금원고() or '_work/원고/BB_FINAL_01.json'           # 권 설정 1회 지금 원고 (BB DB 회 = DB 마지막 엔진 입력, 2026-11-24)
except Exception:
    입력rel = '_work/원고/BB_FINAL_01.json'
입력 = ne_paths.at(입력rel)
if 입력rel.startswith('_work/BB_DB/'):                                   # 원고팀 새 형식 · BB DB (2026-11-25 ~)
    방법 = f'원고 DB zip 을 풀어 그 안 파일을 {os.path.dirname(입력rel)}/ 에 (전달_안내 4-3) — 또는 python3 만들기/bbdb.py --넣기 <본문.json> <해설.json>'
else:                                                                   # 옛 길 (권 설정을 옛 원고로 되돌렸을 때)
    방법 = 'python3 만들기/eunhaeng.py --넣기 <본문.json> <해설.json>'
줄(os.path.exists(입력), f'엔진 입력 ({입력rel})', '' if os.path.exists(입력) else 방법)
if os.path.exists(입력):                                                # 원고가 부르는 그림 (25번 도표 등) — 엔진 입력과 같은 폴더
    그림 = sorted({os.path.basename(m) for m in re.findall(r'"([^"]+\.svg)"', open(입력, encoding='utf-8').read())})
    없는그림 = [g for g in 그림 if not os.path.exists(os.path.join(os.path.dirname(입력), g))]
    if 그림:
        줄(True if not 없는그림 else None, f"원고 그림 {len(그림)}개 ({' · '.join(그림)})", '' if not 없는그림 else f"없음: {' · '.join(없는그림)} — 없으면 그 자리는 빈 틀 (원고 DB zip 에 함께 있음)")

s = socket.socket()
try:
    s.bind(('127.0.0.1', 8802)); 줄(True, '포트 8802 비어 있음 (serve.py)')
except OSError:
    줄(None, '포트 8802 사용 중', '이미 이 폴더 서버가 켜져 있으면 괜찮음')
finally:
    s.close()

print('\n' + ('준비 끝 — python3 편집기/serve.py → http://127.0.0.1:8802/편집기/교재.html' if not 나쁨 else f'✘ {나쁨}개를 먼저 — 전달_안내.md 4장'))
sys.exit(1 if 나쁨 else 0)
