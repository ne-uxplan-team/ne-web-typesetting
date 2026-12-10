# 변경 기록 (Change Log) — 교재 웹조판 명세

- 기준일: 2026-12-08. 작성: 박혜련 (UX기획팀) — 초안.
- 요구사항 · 정책 · 화면 · 데이터 · 인수 조건이 바뀔 때마다 CHG 하나를 씀 (Delta Spec). 꼴은 3장.
- CHG 를 쓴 뒤 그 문서들을 고치고, 요구사항이 바뀐 경우에만 Spec Revision 을 올림 ([00_README.md](00_README.md)).
- 문구 · 디자인 값 · 화면만 바꾸는 단순 수정은 CHG 없이 해도 됨 ([AI_협업_지침.md](AI_협업_지침.md) 2장).

## 1. CHG 목록

| ID | 날짜 | 대상 명세 | Spec Revision | 내용 | 상태 |
|---|---|---|---|---|---|
| CHG-001 | 2026-12-08 | 00 ~ 09 · README · AI_협업_지침 (모두 새로) | 0 → 1 | 명세 묶음 첫 판. 프로토타입 (`dev-hr` 12/8) 과 11/24 ~ 12/8 결정을 SDD 6계층 (L1 PRD ~ L6 AC) 으로 정리. 미결 (07) · 구현 차이 (09) · 변경 기록 (08) 을 따로 둠 | 검토 중 |
| CHG-002 | 2026-12-10 | 01 · 02 · 03 · 04 · 05 · 06 · 09 · 00_ID_목록 · README | 1 → 2 | 원고 다시 넣기 — 보관 먼저 (GAP-28) · 합본 1개 파일 넣기 · 3점 이어받기 · 교정 기록 비우기 (확인 창 체크 상자, PM 만) · 도표 CSV 경고. 실제 1회 v5 넣음 | 구현됨 (12/10) |
| CHG-003 | 2026-12-10 | 03 · 05 | 2 (그대로) | Claude 제안 — 활동 기록에 안 남김 · 받아 저장한 칸에 'Claude 제안' 표시 (이력 · 교정 목록 · 활동 기록) | 구현됨 (12/10) |
| CHG-004 | 2026-12-10 | 00_ID_목록 · README · 01 · 02 · 03 · 04 · 05 · 06 · 07 · 09 | 2 → 3 | 보관 기록 보기 — 관리 › 보관 기록 (SCR-16, 보기만 · PM · 최고관리자) · `/api/archive-list` · `/api/archive-read` · 활동 기록 줄에서 엶 · 화면 말 '원고 고침' → '원고 수정' | 구현됨 (12/10) |

### CHG-001 명세 묶음 첫 판

| 항목 | 내용 |
|---|---|
| 대상 명세 | `docs/spec/` 전체 |
| Base Revision | 0 (없음 — 옛 문서 `docs/기획/PRD.md` (11/24) · `docs/명세/*` 가 바탕) |
| 대상 ID | REQ 103 · ACT 10 · UC 17 · SCR 19 · POL 62 · ENT 23 · AC 143 · OPEN 24 · GAP 53 |
| 변경 목적 | 결정이 여러 문서 · 메신저에 흩어져 있고 프로토타입과 어긋남. AX팀에 넘길 기준 명세를 하나로 만듦 |
| ADDED | 명세 묶음 전체. 12/8 3단계에 작성자 넷의 '추가 제안 ID' 를 모아 등록 (REQ 4 · SCR 3 · POL 11 · ENT 4 · OPEN 7, 번호 바꿈은 00 7-1) |
| MODIFIED | — (첫 판) |
| REMOVED | — |
| AC | AC-01-01 ~ AC-17-05 (06_Acceptance.md) |
| Out of Scope | 코드 고치기 (09 의 GAP 은 목록만) · Confluence 게시 · 옛 문서 지우기 |
| 관련 Jira | (없음) |
| 상태 | 검토 중 |

### CHG-002 원고 다시 넣기 — 보관 먼저 · 합본 1개 파일 · 3점 이어받기 · 교정 기록 비우기

| 항목 | 내용 |
|---|---|
| 대상 명세 | 01_PRD.md · 02_UseCases.md (UC-04 · 05 · 6-1 · G3) · 03_Screens.md (2-1 · SCR-07) · 04_Policies.md (POL-MS-05 지금 구현) · 05_Data.md (ENT-ManuscriptVersion · ENT-Item · 4-3 · 6장 ③) · 06_Acceptance.md · 09_구현_차이.md (GAP-28) · 00_ID_목록.md (9장) · 00_README.md (Spec Revision) |
| Base Revision | 1 |
| 대상 ID | REQ-MS-001 · 003 · 008 · 010 · 011 · 013 · UC-04 · UC-05 · SCR-07 · POL-MS-05 · ENT-ManuscriptVersion · ENT-ManuscriptChange · ENT-Item · AC-04-04 · 05 · AC-05-02 · 10 · 12 ~ 17 · GAP-28 |
| 변경 목적 | 12/9 1회 개정판 (교정툴 1208 판 「조판용 JSON 받기」 — 본문+해설 합본 1개 파일, 3점 정보 없음) 을 1회에 넣어야 함. 그대로는 ① 두 파일만 받아 넣을 수 없고 ② 문제지 [3점] 7곳이 빠지고 ③ 옛 교정 기록 · 팀원 진행이 새 원고와 맞지 않게 남고 ④ 다시 넣기가 새 원고를 먼저 써서 옛 원고가 사라짐 (GAP-28). 근거: 12/9 박혜련 결정 ('1회 교정 기록 지워도 돼') · 12/10 박혜련 결정 (Q1 · Q2 — 비우는 범위 · 교정 단계 그대로 · '교정 기록 비우기' 는 확인 창 체크 상자 화면 기능, PM 만 · 기본 해제). spec-kit `specs/001-round1-reimport/` 로 진행 |
| ADDED | AC-05-12 (합본 1개 파일로 다시 넣기) · AC-05-13 (3점 이어받기) · AC-05-14 (교정 기록 비우기 체크) · AC-05-15 (안 비우기) · AC-05-16 (PM 아님 '기록비우기' 400) · AC-05-17 (도표 CSV 경고 · 넣은 뒤 확인 안내) |
| MODIFIED | REQ-MS-001 · 008: 두 파일 → 두 파일 **또는 합본 1개 파일** (파일 내용으로 알아봄).<br>REQ-MS-003: 3점 없음 경고 → `points` · `_report.three_point` 를 다 읽고, 하나도 없으면 지금 원고에서 문항 번호대로 이어받고 경고 (지금 원고도 없으면 경고만).<br>REQ-MS-010: `_옛/<시각>/` 보관 → **새 원고를 쓰기 전에** 회 폴더 지금 파일 전부 보관 · 실패하면 아무것도 안 바꿈 + '교정 기록 비우기' 체크 상자 (PM 만 · 기본 해제 — 교정 목록 · 반영 기록 · 팀원 진행 · 교정툴 지난 교정 메모 · 코멘트를 `_옛/<시각>/기록/` 에 보관 뒤 비움, 교정 단계 · 활동 기록 · 조판 메모는 그대로, 서버도 PM 확인).<br>REQ-MS-011: 원고 넣기 줄에 넣은 꼴 · 3점 이어받음 · 기록 비움 (건수) · 보관 위치를 남김.<br>REQ-MS-013: 그림 파일이 없고 CSV 가 있으면 CSV 로 그리고 경고.<br>UC-04 · UC-05 흐름 · SCR-07 확인 창 (브라우저 confirm → 작은 창 + 체크 상자) · 05 보관 · 3점 읽는 순서 · AC-04-04 · 05 문구 · AC-05-02 · 10 의 [G3] 뗌 |
| REMOVED | — |
| AC | AC-05-12 ~ 17 (새로) · AC-04-04 · AC-04-05 · AC-05-02 · AC-05-10 (고침) |
| 구현 (12/10) | `app/pages/proofing.html` (파일 하나 = 합본 판정 · 안내 글 · 넣은 뒤 알림 / 내용 창) · `app/ui/header-addon.js` (확인 창 `neDialog` + 체크 상자) · `server/serve_parts/api.py` (`/api/ms-import` 합본 나누기 · 3점 이어받기 · 기록 비우기 · 보관 실패 400 · 도표 경고 · 활동 기록) · `pipeline/bbdb.py` (보관 먼저) · `pipeline/hyeobeop.py` · `pipeline/proofing_link.py` (`기록비우기` · `기록수`). 검사 `tools/checks/reimport_check.py` — `_work` 사본에서 12/12 통과 |
| 계획과 다르게 한 것 | ① 합본은 화면이 같은 내용을 본문 · 해설 양쪽에 실어 보내고, 서버가 `proofing_link` 해설칸 으로 본문 · 해설로 **나눠** 넣음 (두 파일에 같은 내용을 두면 교정툴 저장이 한쪽에만 써서 '값이 두 파일에서 다름' 이 남). 이때 `_report.three_point` → `points`. ② 검사 스크립트는 `_work` 에 더해 권 설정 (`data/manuscripts`) 도 임시 사본으로 돌림 (넣기가 버전 · 엔진입력을 고치므로) |
| 실제 넣기 (12/10 11:53, 박혜련) | 1회 v4 → v5 · 문항 28 (엔진 입력 기준) · 3점 21 · 30 · 33 · 34 · 37 · 39 · 42 이어받음 · 교정 기록 비움 (교정 16 · 팀원 4 · 메모 17 · 코멘트 3) → `_work/BB_DB/FINAL-01/_옛/1210_115310/기록/` · 단계 '1교 진행 중' 그대로 · 조판 문제지 14쪽 · 해설 12쪽 · 넘침 0 |
| Out of Scope | 넣기 막기 보강 (GAP-26) · 같은 원고 · 옛 원고 판정 (GAP-27) · 파일 회 ≠ 화면 회 (OPEN-21 · GAP-40) · 넣기 결과 조판 요약을 서버가 만들기 (쪽 수 · 넘침은 [조판 지면] 에서 확인) · 단계가 2교 이상일 때 되돌릴지 · 교정툴 원본 (`proofing/tool/viewer`) · Render seed 반영 (사용자가 따로 정함) |
| 관련 Jira | (없음) |
| 상태 | 구현됨 (12/10) — 커밋 전 |

### CHG-003 Claude 제안 — 활동 기록에서 빼고, 받아 저장한 칸에 'Claude 제안' 표시

| 항목 | 내용 |
|---|---|
| 대상 명세 | 03_Screens.md (2-2 [Claude로 맞추기] · SCR-11) · 05_Data.md (ENT-Correction) |
| Base Revision | 2 (REQ · POL · AC 는 그대로 — 올리지 않음) |
| 대상 ID | SCR-07 (2-2) · SCR-11 · ENT-Correction · ENT-ManuscriptChange |
| 변경 목적 | 12/9 [Claude로 맞추기] 는 저장 전 제안인데 활동 기록에 'Claude 맞춤 안' 줄로 남아 헷갈림 ('안' = 아님으로 읽힘). 반대로 제안을 받아 저장하면 '원고 수정 — ○○' 로만 남아 Claude 에서 왔는지 알 수 없었음. 근거: 12/10 박혜련 ('관리에 굳이 안 써도 될 것 같다' · '클로드로 고쳤다는 표시를 하면 어떨까') |
| ADDED | 이력 줄 `Claude` · `Claude키` · 교정 목록 `Claude제안` · 활동 기록 '· Claude 제안 n칸' · 내 작업 교정 줄 'Claude 제안' 표시 ('Claude 만' 거르기에 듦) |
| MODIFIED | 2-2 활동 기록 문장 · SCR-11 내용 칸 |
| REMOVED | 활동 기록 일 'Claude' 남기기 · 거르기 단추 [Claude 맞춤 안] (12/9 에 남은 줄은 '모든 일' 에 'Claude 제안' 배지로 보임) |
| 구현 (12/10) | `pipeline/proofing_link.py` (`_claude새칸` · `_claude표시` — 저장에서 새로 생긴 `_report.edits` by `claude` 를 옆 파일과 비교해 가림) · `pipeline/hyeobeop.py` (`직접수정기록` · `_claude칸`) · `server/serve_parts/activity.py` · `server/serve_parts/claude_run.py` (남기기 뺌) · `app/pages/admin-activity.html` · `app/pages/my-work.html`. 저장 계산 확인 (파일 안 씀): 20번 해석 = Claude · 문제 해설 = 사람 → 이력 `Claude: ['해석']` · 교정 목록 해석 줄만 `Claude제안` · 같은 기록 다시 저장하면 0 |
| Out of Scope | MCP `submit_correction` 의 'Claude' 표시 (그대로) · 교정툴 원본 |
| 상태 | 구현됨 (12/10) — 커밋 전 |

### CHG-004 보관 기록 보기 — 관리 › 보관 기록 (보기만)

| 항목 | 내용 |
|---|---|
| 대상 명세 | 01_PRD.md (REQ-MS-011 · 015) · 02_UseCases.md (UC-05 사후 조건 · UC-17) · 03_Screens.md (1-1 지도 · SCR-07 [⋯] · SCR-11 · SCR-16 새로) · 04_Policies.md (1-a #14-1 · POL-AUTH-06 · POL-MS-05) · 05_Data.md (보관 읽기 창구 · ENT-ActivityLog) · 06_Acceptance.md (AC-17-06 ~ 10) · 07_Open-Issues.md (OPEN-25) · 09_구현_차이.md (GAP-56) · 00_ID_목록.md · 00_README.md (Spec Revision) |
| Base Revision | 2 → 3 (REQ · AC 가 바뀜) |
| 대상 ID | REQ-MS-011 · REQ-MS-015 (새로) · UC-05 · UC-17 · SCR-07 · SCR-11 · SCR-16 (새로) · POL-AUTH-06 · POL-MS-05 · ENT-ActivityLog · AC-17-06 ~ 10 (새로) · OPEN-25 (새로) · GAP-56 (새로 · 고침) |
| 변경 목적 | 원고 다시 넣기 · 교정 기록 비우기 · 교 확정 때 보관한 옛 교정 기록 (협업 교정 · 교정툴 지난 교정 메모 · 코멘트 · 팀원 진행 · 원고 수정 이력) 을 서비스 화면에서 볼 곳이 없었음 (파일을 직접 열어야 함). 12/10 1회 v5 다시 넣기로 교정 16 · 메모 17 · 코멘트 3 · 팀원 4 가 `_옛/1210_115310/기록/` 으로 갔음. 근거: 12/10 박혜련 결정 — ① 볼 수 있는 사람 = PM · 최고관리자만 (서버도 막음) ② Render 에서도 처음부터 보이게 (seed) ③ 교 확정 때 보관한 코멘트도 같이 (있으면 보임) · 보기만 (되살리기 없음) · 여는 곳은 관리에서만 (교정 화면 [⋯] 메뉴에는 두지 않음) |
| ADDED | REQ-MS-015 · SCR-16 (`app/pages/archive.html`, 관리 2depth 탭 '보관 기록' · `/admin/archive?book=&round=&at=`) · 창구 `/api/archive-list` (`{전체}` = 책 · 회마다 보관 수 · `{권, 회}` = 보관 목록 · 건수) · `/api/archive-read` (문항별 교정 · 메모 · 코멘트 + 팀원 + 이력 요약) · 활동 기록 '원고 넣기' 줄 `보관` 칸 · 권한표 줄 '보관 기록 보기' · AC-17-06 ~ 10 · OPEN-25 (되살리기) · GAP-56 |
| MODIFIED | REQ-MS-011: 원고 넣기 줄에 보관 이름 칸 · 보관 있는 줄 → 보관 기록으로.<br>SCR-11: 보관이 있는 '원고 넣기' 줄 · 보관 이력 '원고 수정' 줄은 교정 · 조판 화면 대신 보관 기록 그 보관으로.<br>POL-MS-05: 규칙 4 (보관 기록 보기만) · 5 (경로를 화면 값으로 만들지 않음).<br>POL-AUTH-06 · 04 1-a: #14-1 보관 기록 보기 = PM · 최고관리자.<br>(같이 · 단순 수정) 화면 말 '원고 고침' → '원고 수정' (활동 기록 일 이름 · 안내 띠 · 보관 기록 — 기록 열쇠 '고침' 은 그대로, 옛 기록 호환) |
| REMOVED | — |
| AC | AC-17-06 ~ 10 (새로) |
| 구현 (12/10) | `server/serve_parts/archive.py` (새로) · `server/serve_parts/api.py` (창구 둘 · `hyeobeop.관리자인가` — 최고관리자도 참이라 고치지 않음 · '원고 넣기' 활동 줄에 보관 이름) · `server/serve_parts/activity.py` (`남기기(…, 보관=)` · 옛 줄은 내용에서 뽑음) · `server/render.py` (`/admin/archive`) · `app/pages/archive.html` (새로) · `app/pages/admin-activity.html` (`linkOf`) · `app/ui/admin-common.js` (2depth 탭 · 권한표 줄) · `data/seed/BB_DB/FINAL-01/_옛/1210_115310/` (`기록/` 세 파일 + `이력.jsonl`, 141.6 KB). 검사 `tools/checks/archive_check.py` — `_work` 사본 (기록 · 이력 · 활동만) 에서 32 / 32 통과 (seed 포함) · 시험 서버 (8811) 브라우저 확인 |
| 계획과 다르게 한 것 | ① 화면 주소 `/archive` → `/admin/archive` (관리 2depth 탭으로 두면서 — 탭에서 열면 책 · 회 · 보관을 고르는 첫 화면, 그래서 `/api/archive-list {전체}` 를 더함). ② 교정 화면 [⋯] '보관한 기록' 은 만들지 않음 (12/10 박혜련 — 관리에서만). ③ 교 확정 보관 이름 = 'n교' (`<회차>_<n>교.json` 의 n). ④ `hyeobeop.관리자인가` 는 최고관리자를 이미 '관리자' 로 읽어 고치지 않음 |
| Out of Scope | 되살리기 (OPEN-25) · 옛 원고 본문 (`본문.json` 등) 띄우기 · 지금 원고 칸과 잇기 · 교정툴 원본 (`proofing/tool/*`) · 책 단위 PM 범위 (OPEN-13) |
| 관련 Jira | (없음) |
| 상태 | 구현됨 (12/10) — 커밋 전 |

## 2. 명세가 반영한 결정 (날짜순)

CHG-001 이 담은 결정들. 출처 약어는 [01_PRD.md](01_PRD.md) 첫머리 표.

| 날짜 | 결정 | 출처 | 닿은 ID |
|---|---|---|---|
| 2026-11-24 | PRD 11/24 판 — 자동 조판 · 교정 · 출고 흐름. 엔진 · PDF 출고는 다시 짜지 않음. '원고팀 · 개발팀' = 편집자. (원고 정본 = BB · 사람 셋 · '관리자' = 디자인 은 뒤에 바뀜 — X1) | PRD · 결정 11/24 | REQ-TYPE-001 · REQ-OUT-005 · REQ-OUT-006 · ACT-01 · ACT-11 · ACT-12 · POL-AUTH-01 (규칙 3) · X1 |
| 2026-11-26 | 원고 DB = 이 시스템 (BB 에 안 적음) · 1교 → 2교 → 3교 → 최종 · 단계 확정 = PM · 자체 계정 로그인 (뒤에 미결로 — X9) | 결정 11/26 | REQ-MS-012 · REQ-MS-014 · REQ-COLLAB-005 · REQ-COLLAB-006 · POL-MS-06 · POL-PROOF-06 · POL-AUTH-08 · OPEN-01 |
| 2026-11-26 | 서버가 권한을 막음 · 사내망만 · 상용 서체 외부 서버 금지 · 넣기 검사 막기 / 경고 · 같은 원고 · 옛 원고 규칙 · 출고 기록 · 스냅숏 · 출고한 책 디자인 얼림 | 의견1126 2장 | REQ-AUTH-006 · REQ-OPS-003 · REQ-MS-002 · 003 · 006 · 007 · REQ-OUT-006 · 007 · REQ-DESIGN-004 · POL-AUTH-04 · POL-AUTH-10 · POL-DESIGN-02 · POL-DESIGN-04 · POL-MS-01 · POL-MS-02 · POL-OUT-03 |
| 2026-11-30 | 화면은 HTML 그대로 (Next.js 로 옮기지 않음) · 도표 = 확인용 PNG + 데이터 CSV | 11/30 결정 · 회의1201 6장 | REQ-MS-013 · 01_PRD.md C4 · 5-2 |
| 2026-12-01 | 연구원 인터뷰 — 교정툴에 익숙함 · 꾸밈 태그 다섯 · 서버에 API 키 두지 않음 (교정툴 AI 숨김) · 동시 작업 잠금 '불필요' (12/8 에 바뀜 — X5) · 분량 나누기 안 함 | 회의1201 | REQ-PROOF-011 · REQ-PROOF-014 · POL-VAL-01 · POL-PROOF-04 · X5 |
| 2026-12-02 | 웹조판 = AX팀 운영 정식 사내 서비스 (팀장 동의) · 교정툴 v0.4 = 교재 공통 교정 화면 | 12/2 결정 | REQ-PROOF-001 · ACT-13 · 01_PRD.md 1장 · 4장 |
| 2026-12-07 | 역할 넷 · 사람마다 하나 · '관리자' = PM/팀장 · 최고관리자 = 관리자 권한 · 역할별 책 안 탭 · 첫 탭 | 결정 12/7 · 변경1207 | REQ-AUTH-001 · 002 · REQ-BOOK-002 · 003 · ACT-01 ~ 04 · POL-AUTH-01 · 02 · POL-NAV-01 · X4 |
| 2026-12-07 | 교정 = 바로 반영 · PM = 반영 안 함만 (승인 없음) · Claude 교정도 바로 반영 · 'Claude' 표시 · 각자 Claude Code + MCP | 결정 12/7 · 변경1207 #12 · #27 | REQ-PROOF-002 · 005 · 007 · 008 · POL-PROOF-01 · 02 · 04 · POL-DISP-03 · UC-07 · UC-08 · UC-09 · X2 · X3 |
| 2026-12-07 | 원고 다시 넣기 = PM + 확인 창 · 이전 원고 `_옛/<시각>/` 보관 · 인쇄용 출고 = 최종 확정 뒤 · PM 만 · 이름 칩 필수 (이름 없는 쓰기 거절) · 서체 없음 경고 띠 · 새 원고 알림 사람마다 읽음 | 결정 12/7 · 변경1207 #10 · #21 · #26 · #28 | REQ-MS-008 ~ 011 · REQ-OUT-003 · REQ-AUTH-003 · 004 · REQ-DESIGN-005 · REQ-COLLAB-004 · POL-MS-04 · 05 · POL-OUT-01 · POL-AUTH-03 · POL-DESIGN-03 · POL-NOTI-01 · UC-05 · UC-14 |
| 2026-12-08 | 동시 접속 표시 다시 켬 · 회 편집 잠금 (보기 누구나 · 고치기 한 사람) · 작업 기록 = 서버 파일 (DB 는 AX팀과) · 로그인은 회사 계정 연동 필요 (다시 미결) · 권한표 12/8 판 | 결정 12/8 · 권한표 | REQ-COLLAB-008 · 011 · REQ-OPS-001 · 002 · POL-DISP-01 · POL-LOCK-01 ~ 04 · POL-DATA-01 · POL-AUTH-06 · OPEN-01 · OPEN-02 · UC-11 · X5 · X8 · X9 |
| 2026-12-08 | 명세 원본 = 이 저장소 `docs/spec/`. Confluence 에는 게시만 | 12/8 결정 | 00_README.md · AI_협업_지침.md |

## 3. Delta Spec 꼴 (다음 CHG 부터)

요구사항이 바뀌면 아래를 복사해 1장 표에 한 줄 더하고 절을 씀.

```markdown
### CHG-nnn <바꾼 것 한 줄>

| 항목 | 내용 |
|---|---|
| 대상 명세 | 01_PRD.md · 04_Policies.md … (고칠 파일) |
| Base Revision | 지금 Spec Revision (예: 1) |
| 대상 ID | REQ-… · POL-… · AC-… |
| 변경 목적 | 왜 바꾸나 (결정 날짜 · 결정자 · 출처). 메신저 · Jira 댓글이면 결정 기록에 먼저 옮김 |
| ADDED | 새 ID 와 그 내용 (새 ID 는 00_ID_목록.md 에 먼저 넣음) |
| MODIFIED | 바뀐 ID — 전 → 후 |
| REMOVED | 없앤 ID (목록에서 줄을 지우지 않고 '없앰' 표시 · 번호 다시 안 씀) |
| AC | 새로 쓰거나 고친 인수 조건 ID |
| Out of Scope | 이번에 안 바꾸는 것 |
| 관련 Jira | 이슈 키 |
| 상태 | 초안 / 검토 중 / 확정 / 반영됨 (명세 고침) / 구현됨 |
```

- 확정 = 결정자가 승인함. 반영됨 = 명세 파일을 고침. 구현됨 = 코드가 따름 (09 의 GAP 상태도 같이 고침).
- 요구사항 (REQ · POL 규칙 · AC) 이 바뀌면 Spec Revision 을 1 올림. 문구 · 오탈자 · ID 정리만이면 올리지 않음.
