# Render 목업 — 수능SYNC 파이널 프로토타입 (2026-11-25 zip, f605f60)

명진님 프로토타입 zip 을 그대로 쓰고, Render 에서 열리게 입구 (`serve_render.py`) 만 더함. 원본 파일은 고치지 않음.

- 켜기: `python serve_render.py` (포트 = 환경 변수 `PORT`, 없으면 10000) → `/` 가 첫 화면 (`편집기/교재.html`)
- Render: New → Web Service → 이 저장소 → Runtime **Docker** → Free
- PDF 출고 · 교정지 · 서체 비교 · 줄 대조는 꺼 둠 (크롬 없음)
- 저장 (`_work/`) 은 서버가 다시 켜지면 zip 의 처음 상태로
- 로그인 없음 — 시연용

## zip 에서 뺀 것
| 뺀 것 | 이유 |
|---|---|
| `설치/` (파이썬 설치 파일 · 꾸러미) · `편집기 열기.bat/.command` | 윈도 · 맥 PC 용 |
| 상용 서체 — DIN Pro · Helvetica Neue · Univers · Times New Roman · a타이틀고딕3 · 이름 없는 OTF 2개 | 라이선스 (웹 배포 불가). 비교용 A 세트 (SYNC 원본) 에만 쓰임 → A 세트를 고르면 다른 서체로 보임 |
| 엘리스 DX널리체 · 평창체 | 라이선스 확인 중 (사내만). 지금 책 (D 세트) 의 해설 회 제목 · 회 숫자 → 다른 서체로 보임 |
| Paperlogy · Pretendard | 어느 세트도 쓰지 않음 |

남긴 서체 (무료 OFL / Apache): `서체_라이선스.md`.
