# 교재 웹 조판 — 수능SYNC 파이널

원고 JSON 을 브라우저에서 디자인 규칙대로 자동 조판하고, 교정 · 확정을 거쳐 인쇄용 PDF 를 만드는 도구.
첫 책은 수능SYNC 파이널 독해 모의고사.

- 조판 엔진 · 화면: 김명진 (UX기획팀)
- 저장소 · 구조 정리 · 교정 연결 · 사용자 화면: 박혜련 (UX기획팀)
- 교정툴 1208 판 (12/9): 이선영 (`proofing/`)

자세한 지도는 [`docs/구조.md`](docs/구조.md) — 폴더 역할 · 논리 경로 ↔ 실제 폴더 · 켜는 법.
엔진 쪽 안내 (작업 규칙 · 브랜치 · PR) 는 [`docs/engine/README.md`](docs/engine/README.md).

## 브랜치

| 브랜치 | 무엇 | 누가 |
|---|---|---|
| `main` | 기준 — PR merge 로만 바뀜 | (PR 로) 모두 |
| `dev-hr` | 박혜련 작업 브랜치 | 박혜련 |
| `dev-mj` | 김명진 작업 브랜치 | 김명진 |

흐름 (12/9):

- **박혜련** — `dev-hr` 에서 작업. 출고 전 · Render 목업을 바꿀 때 GitHub 에서 PR (`dev-hr` → `main`).
- **김명진** — 작업 전에 `dev-hr` 을 `dev-mj` 로 받고 (`git pull origin dev-hr`), 자기 작업은 `dev-mj` 에 커밋 · push → 박혜련이 `dev-hr` 로 받음 (`git pull origin dev-mj`).

작업 순서: `git switch dev-<이니셜>` → 받기 (위) → 작업 → `git status` (서체 · 자료 · 중간 결과 없나) → commit → push (자기 브랜치). main 은 PR 로만 — 바로 push 하지 않는다.

## 켜기 (로컬)

```bash
pip install -r requirements.txt
PORT=8810 python server/render.py   # → http://127.0.0.1:8810/ (교정툴 8780 도 같이 켬)
```

- `python server/serve.py` (8802) 는 옛 방식 — 엔진 화면만, 교정툴 · 더한 메뉴 없음.

- 윈도는 `start.bat` 을 더블클릭 — 서버 (8810) · 교정툴 (8780) 을 켜고 브라우저를 엶. 파일 안 `NE_USER` 에 그 PC 주인 이름.
- PDF 출고 · 교정지에는 크롬 (없으면 엣지) 이 필요.

## 폴더

| 폴더 | 무엇 |
|---|---|
| `app/pages/` · `app/ui/` | 화면 HTML · 화면 공통 (JS · CSS) |
| `server/` | 서버 — `serve.py` (입구) · `serve_parts/` (기능별) · `render.py` (Render · LAN) |
| `engine/` | 조판 엔진 (브라우저 JS) |
| `pipeline/` | 파이썬 도구 — 원고 입구 · 템플릿 만들기 · 교정지 · PDF 출고 · 경로 표 `ne_paths.py` |
| `proofing/` | 교정툴 1208 판 (12/9) |
| `data/` | `formats/` 디자인틀 정본 · `formats-built/` 만든 결과 (손으로 고치지 않음) · `manuscripts/` 권 설정 · `seed/` 작업 데이터 처음 상태 · `users.json` |
| `tools/` | `checks/` 검사 · `mcp/` AI 교정 · `refactor/` 구조 정리 스크립트 |
| `docs/` | 문서 — `engine/` 은 김명진 문서 |
| `_work/` | 실행 중 데이터 — git 밖 |

## 커밋하지 않는 것

`.gitignore` 가 막음: 서체 파일 · 원고 내용 · `_work/` · `data/assets/` · `.pdf` · `.idml` · `.indd` · 개인 설정.
이미 들어 있는 무료 서체 · `data/seed/` · `data/assets/` · `data/manuscripts/원고 1125/` 는 Render 목업의 처음 상태라 그대로 둔다 (11/30 결정).
