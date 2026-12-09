# 수능 파이널 웹조판 (suneung-final)

**수능 파이널 독해 모의고사** (6회 · 본책 92쪽 + 해설 별책) 를 `원고 JSON → 브라우저 자동 조판 → 인쇄 PDF` 로 만드는 웹 조판 시제품입니다. 1회 (본문 14쪽 + 해설 16쪽) 가 디자이너 마스터 규칙대로 짜이고 인쇄용 PDF (PDF/X-1a · 별색 분판) 까지 나옵니다.
작성: 김명진 (UX기획팀) · 저장소 관리: (정해지면 적음)

- 무엇 · 상태 · 실행 · 남은 것: [`전달_안내.md`](전달_안내.md)
- 구조 · 워크플로우 · 위험 한 장: [`엔진_구조와_워크플로우.md`](엔진_구조와_워크플로우.md)
- 작업 규칙 · 폴더 지도 (파일마다 하는 일): [`CLAUDE_명진님.md`](CLAUDE_명진님.md)

## 0. 처음 보는 분께

**이게 무엇인가** — 원고팀이 주는 **콘텐츠 JSON** 을, **디자인틀** (디자인 값 JSON — 정본은 피그마) · **책조립틀** (회 · 쪽 짜임) 대로 **브라우저가 자동으로 흘려** 시험지형 쪽을 짜고, 확인 · 검수 · 인쇄 PDF 출고까지 하는 '인쇄 전 마지막 관문' 입니다. 인디자인을 쓰지 않는 방향 (대표님 방침) 의 첫 책.

**여는 법** (맥 기준 — 윈도는 아래 5절 · 폴더는 12/2 역할별 — 옛 이름 ↔ 새 폴더는 [`../구조.md`](../구조.md) 1절)

```bash
pip3 install -r requirements.txt
python3 tools/checks/hwangyeong_hwagin.py            # 준비가 다 됐는지 (서체 · 샘플 원고 · 크롬 · Ghostscript)
python3 pipeline/template_build.py             # 디자인틀 → 화면용 견본 · 서체 연결
python3 server/serve.py                      # → http://127.0.0.1:8802/editor/books.html
```

서체 파일 · 샘플 원고는 저장소에 없습니다 (라이선스 · 사내 자료) — 받는 법은 [`전달_안내.md`](전달_안내.md) 4장.

**어디부터 볼지** — ① [`전달_안내.md`](전달_안내.md) → ② [`조판_구조_개발자.md`](조판_구조_개발자.md) (피그마 = 값 · 엔진 = HTML 안 SVG · PDF — 한 장) → [`엔진_구조와_워크플로우.md`](엔진_구조와_워크플로우.md) → ③ [`화면_지도.md`](화면_지도.md) (화면 · API · 프론트가 맡을 곳) → ④ [`이름_짝표.md`](이름_짝표.md) (우리말 이름 ↔ 영문) → ⑤ [`CLAUDE_명진님.md`](CLAUDE_명진님.md) 4절 폴더 지도.

**구조 한 그림**

```
콘텐츠틀  원고팀 JSON ── pipeline/suneung_ipgu.py (입구 · 검사) ── pipeline/json_bb.py ─┐
책조립틀  data/manuscripts/권_파이널.json · 조립표 ─────────────────────────────┼→ engine/*.js (흘리기 · 그리기, 브라우저) → 화면 · 교정지
디자인틀  data/formats/파이널_1차/ (정본 = 피그마 판 · 인쇄 값은 이 JSON) ── pipeline/template_build.py ┘            ↓
                                                                     pipeline/pdf_chulryeok.py · pdf_chulgo.py (크롬 PDF → 판 나누기 · PDF/X)
```

- 엔진에 책 이름 · 코너 이름 · 글자 크기가 없습니다 (`python3 tools/checks/enjin_geomsa.py` 가 늘 검사).
- 디자인 값 정본 = **피그마 디자인 시스템 판** (2026-11-23 첫 반영). 피그마가 못 담는 인쇄 값 (장평 · 탭 · 간격 규칙 · 별색) 은 `data/formats/파이널_1차/` JSON. 어느 칸이 어디 것인지 `data/formats/파이널_1차/정본.json`.

---

## 1. 브랜치

각자 자기 브랜치에서 작업합니다. main 은 **PR (병합 요청) merge 로만** 바뀌고, 바로 push 하지 않습니다 (아래 흐름).

| 브랜치 | 무엇 | 누가 고치나 |
|---|---|---|
| `main` | **원소스** — PR merge 로만 바뀜 | (PR 로) 모두 |
| `dev-mj` | 김명진 작업 브랜치 | 김명진 |
| `dev-<이니셜>` | 각자 작업 브랜치 | 본인 |

- 작업 브랜치 이름: `dev-` + 이름 이니셜 소문자 (예: `dev-jy`).
- merge 한 뒤 GitHub 의 **Delete branch** 는 누르지 않습니다 (작업 브랜치는 계속 씀).

흐름 (12/9):

- **박혜련** — `dev-hr` 에서 작업. 출고 전 · Render 목업을 바꿀 때 PR (`dev-hr` → `main`).
- **김명진** — 작업 전에 `dev-hr` 을 `dev-mj` 로 받고 (`git pull origin dev-hr`), 자기 작업은 `dev-mj` 에 → 박혜련이 `dev-hr` 로 받음 (`git pull origin dev-mj`).

## 2. main 에 올리는 법

### 처음 한 번

```bash
git clone https://github.com/ne-uxplan-team/<저장소 이름>.git
cd <저장소 이름>
git config --global pull.rebase false   # main 을 받아 올 때 묻는 창이 뜨지 않게
git switch dev-<이니셜>                  # 내 작업 브랜치로
```

### 그다음부터

```bash
git switch dev-<이니셜>
git pull origin dev-hr           # 먼저 받기 — 김명진: dev-hr · 박혜련: dev-mj
# … 작업 …
git status                       # 서체 · 자료 · _work 가 섞이지 않았는지
git add -A
git commit -m "무엇을 왜 고쳤나"
git push                         # 자기 브랜치로
```

main 에는 박혜련이 출고 전 · Render 목업을 바꿀 때 GitHub 에서 **PR (dev-hr → main)** 을 열고 **Merge pull request** 로 합칩니다.

## 3. 올리면 안 되는 것

| 무엇 | 왜 |
|---|---|
| 서체 파일 (`*.otf` · `*.ttf` · `*.ttc` · `*.woff*`) | 라이선스. 이름 · 받는 곳만 [`서체_목록_개발자.md`](서체_목록_개발자.md) |
| `data/assets/` (옛 `자료/` — 디자이너 IDML · 인쇄 PDF · 원고팀 원고 · 참고 교재) · `data/manuscripts/원고 */` | 저작물 · 사내 자료 · 용량 |
| `_work/` (중간 결과 · 받은 원고 · 기준선 · PDF) | 다시 만들 수 있음 / 사내 자료 |
| `*.pdf` · `*.idml` · `*.indd` | 저작물 |
| `tools/checks/figma_plugin/code.js` | 디자이너 지면 그림이 들어 있음 — `python3 tools/checks/figma_plugin/build.py` 로 만듦 |
| `.claude/settings.json` · `CLAUDE.local.md` · `.mcp.json` · `.env` · 개인 경로 · 비밀번호 · 토큰 | 개인 설정 · 보안 |

`.gitignore` 에 다 들어 있습니다 (새로 더하는 것만 막음 — 이미 들어 있는 무료 서체 · `data/seed/` · `data/assets/` 는 Render 목업 처음 상태로 남김, 11/30). 그래도 `git status` 로 한 번 더.

## 4. 약속

- **main 에 바로 push · force-push 하지 않습니다** — main 은 PR merge 로만 바뀝니다.
- 다른 사람 작업 브랜치는 고치지 않습니다.
- 커밋 메시지는 한국어로 '무엇을 왜'.
- **조판 결과가 바뀌는 고침** (엔진 · 디자인틀) 은 PR 전에 기준선 맞대기 (`전달_안내.md` 4-6) — 다른 곳이 뜻밖에 바뀌지 않았는지.
- **디자인 값** (서체 · 크기 · 행간 · 자간 · 화면색 · 상자 여백 · 선) 은 피그마가 정본 — JSON 을 손으로 고치면 `python3 pipeline/jeongbon.py` 가 알려 줍니다. 피그마 판에서 고친 뒤 [엔진으로 내보내기] → 반영.
- 충돌 (conflict) 이 나면 혼자 풀지 말고 저장소 관리자에게. 큰 변경 (폴더 · 파일 이름 · 실행 방법) 은 PR 에 적어 주세요.

## 5. 실행 (요약)

```bash
pip3 install -r requirements.txt
python3 tools/checks/hwangyeong_hwagin.py
python3 pipeline/template_build.py
python3 server/serve.py                                   # → http://127.0.0.1:8802/editor/books.html
python3 server/serve.py --pdf 문제지 _work/조판/문제지_01.pdf   # 조판 PDF 한 판 (크롬 화면 없이)
```

- 맥에서는 `편집기 열기.command`, 윈도에서는 `start.bat` 을 더블클릭해도 됩니다 (서버 + 브라우저).
- **윈도**: `PYTHONUTF8` 없이도 돌도록 고쳐 두었습니다 (하위 스크립트에 UTF-8 을 넘기고, 출력은 못 찍는 기호를 `?` 로 바꿈 — 내신백신 윈도 시험에서 나온 cp949 ⚠ 멈춤). 그래도 켜 두면 가장 안전합니다 — PowerShell: `$env:PYTHONUTF8="1"; python server/serve.py` (`전달_안내.md` 7-1).
- Node 는 필요 없습니다. 화면 코드는 빌드 없는 그냥 JS · HTML 입니다.
