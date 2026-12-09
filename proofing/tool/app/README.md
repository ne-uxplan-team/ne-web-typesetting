# 정답 및 해설 교정 툴 (ver2)

봉투 JSON을 교재형 화면(A4 폭, 문제 아래로 정답 및 해설이 흐름)으로 보면서 고치고, **지문을 고치면 Claude API가 연계 요소(해석·해설·구문 해설 등)를 다시 써 주는** 로컬 툴.

## 준비 (처음 한 번)

```bash
pip install -U anthropic
```

## API 키
서버를 띄운 뒤 화면 위쪽 **API 키** 버튼에서 넣는다(키가 없으면 처음에 입력 칸이 열려 있음).
- **확인 후 사용**: 서버가 Anthropic에 비용 없는 조회로 키를 확인한 뒤 쓴다. 형식이 틀리거나 거부된 키는 받지 않는다.
- **이 PC에 기억**: 사용자 폴더 `~/.ne_answer_key_tool/api_key`에 저장해 다음 실행 때 자동으로 쓴다. 공용 PC에서는 고르지 않는다.
- **지우기**: 서버 메모리와 기억된 파일에서 키를 지운다.
- 키는 이 PC의 서버(127.0.0.1)에만 전달되고, 화면에는 끝 4자리만 보인다. 다른 사이트 페이지가 이 서버로 요청을 보내는 것은 막혀 있다.
- 환경변수 `ANTHROPIC_API_KEY`가 있으면 그것을 먼저 쓴다(화면에 "환경변수"로 표시, 화면에서 지울 수 없음).

## 실행

```bash
python app/server.py --data <봉투 JSON 파일 또는 폴더>
```

브라우저에서 `http://127.0.0.1:8780` 을 연다(이 PC에서만 접속됨). 폴더를 주면 위쪽 목록에서 파일을 고른다.

**회차 = JSON 한 파일.** 본문·해설 두 파일(`[번호_]본문_<이름>.json` + `[번호_]해설_<이름>.json`)로 나뉜 회차는 `python scripts/merge_split.py <본문> <해설>`(또는 폴더) / 사용자 폴더의 `본문해설_합치기.bat`으로 먼저 `<이름>.json` 하나로 합친다 — 25번은 이때 `graph_image`(도표 SVG)도 `graph_svg.make_svg`로 붙인다(이미 있으면 그대로, `--no-svg`로 끔)(문항 번호·세트 group_range·하위 q_number로 짝, 한쪽에만 있는 문항·값이 다른 칸이 있으면 멈춤).
내부 도장(`_answer_key`)이 없는 봉투(합친 파일 등)는 검증기에서 도장·3점 기록 검사를 빼고 내용만 본다(3점은 빈칸 31~34의 오답 분석 유무로 판정).

- `--port 8790` 포트 바꾸기
- `--fake` API 없이 가짜 응답으로 흐름만 시험
- `--edge <경로>` PDF 파일 만들 때 쓸 Edge 지정(기본 자동으로 찾음, `none`이면 끄고 인쇄 창만)
- 모델·effort(Claude로 반영): 환경변수 `AK_MODEL`(기본 `claude-sonnet-5-5`), `AK_EFFORT`(기본 `medium`) — 2026-11-24부터 수정 요청과 같은 Sonnet 5.5 · medium(전에는 Opus 5.5 · high)

## 화면에서 하는 일

| 버튼 | 하는 일 |
|---|---|
| **해설 교정** | 흐름표·순서 표·삽입 표·문제 해설·오답 분석·해석·구문 해설·배경지식을 그 자리에서 고침. B/I/U/형광으로 서식(형광은 같은 버튼으로 켜고 끔 → `<mark>`). 어휘 목록도 이 모드에서 고치기·빼기(✕)·넣기(+ 어휘) — `_report.edits`에 `vocabulary` 전체 전/후로 기록 |
| **지문 교정** | 지문·발문·선지·요약문을 고침. 정답 머리의 번호가 ①~⑤ 목록이 되어 **정답도 바꿈**(`answer_index` + `answer` = 그 선지 글, 선지 없는 유형은 번호 글자). 고친 카드에 **연계 요소 점검**이 뜨고, Claude로 반영은 새 정답 기준으로 해설·오답 분석·선지 해석·순서 표 결론·하이라이트를 다시 씀 |
| **코멘트**(오른쪽 창 탭) | 검토자 여럿이 카드·위치·선택한 부분에 코멘트 → `data/comments/<회차 파일>.json`에 즉시 저장(`/api/comments`, id별 병합 — 같은 id는 `updated`가 늦은 쪽, 삭제는 `deleted` 표시로 남김). 답글·수정·삭제·**고침 완료**(status applied, 번호에 ✓)·**안 고치고 닫기**(status resolved, 번호에 –)·다시 열기·CSV. **Claude로 반영**(코멘트를 수정 요청으로 보냄 — 코멘트 위치가 지문·발문·선지이거나 지문 교정 모드면 지문 수정안 → 카드 제안 → 적용) 또는 **고침 완료**(직접 고침) — 원고 **저장** 때 코멘트가 `applied`로 바뀌고, `_report.edits[].comment`에 코멘트 id가 남음. 검토자 이름·색(빨강·파랑·초록·보라·주황)은 브라우저에 기억, 코멘트에 `color`로 실림(검토자별 색 = 그 사람 최근 코멘트의 색). **내보내기/가져오기**로 코멘트 파일을 메신저·메일로 주고받아 합침(공유 폴더가 없을 때) |
| **수정 요청**(오른쪽 창) | 카드 하나를 골라 글로 요청 → `/api/revise`가 Sonnet 5.5(effort medium, `AK_REVISE_MODEL`·`AK_REVISE_EFFORT`로 바꿈)에 봉투·요청·(있으면) 드래그한 부분·그 카드의 앞선 대화를 보냄 → 답장은 창에, 고친 봉투는 카드의 **제안**(전/후 비교)으로 표시 → 고른 것만 적용. 해설 요청이면 본체(지문·선지·정답·어휘 등)는 바꾸지 않음(건드리면 되돌림), 검증기 ERR면 한 번 더 고치게 함, `_report.revise_log`에 요청 기록. **지문 교정 모드이거나 지문·발문·선지를 골라 둔 요청은 `mode:"body"`** — 지문·발문·선지·선지 해석 수정안만 받고(정답·어휘·각주·도표·해설은 원래대로 둠) 카드에 **Claude 지문 수정안**으로 표시. **적용하고 해설까지 맞추기** = 적용 → 연계 요소 점검 → 이어서 Claude로 반영(정답 성립 재점검) |
| **Claude로 반영** | 지문을 고친 카드에서 누르면 Claude가 해석·해설·유형 블록·오답 분석·구문 해설을 고친 지문에 맞춰 다시 씀 → 바뀐 곳을 전/후로 보여 주고, 고른 것만 적용 |
| **교정 표시** | 저장 전 교정: 바뀐 낱말을 본문 위 별도 층에 주황색으로 칠하고(원고에는 안 섞임) 카드 오른쪽 여백에 메모(누가·어디·전→후). **지난 교정 표시**를 켜면 `_report.edits`의 지난 교정도 보라색으로(칸마다 마지막 기록). 카드 아래 "저장 전 교정 N건"은 접힌 목록 |
| **어휘 순서** | 해설 교정 모드에서 항목에 마우스를 올리면 ▲▼ — `vocabulary` 전체 전/후로 기록 |
| **SVG 도표 만들기**(25번 카드) | `/api/graph_svg` — 봉투 `source_data`(graph_render_info·chart_data_csv·series 순서)로 `scripts/graph_svg.py`(결정적 생성기 `generate_svg.py`)가 흑백 SVG를 그려 `graph_image`에 넣음(API 키 불필요). 화면은 svg/rect/line/path/text만 남기고 on*·href를 걸러 그림. `graph_image`는 본체로 취급(Claude가 건드리지 않음). 회차 파일 전체는 `python scripts/graph_svg.py <파일>`로도 채움 |
| **도표 PNG 넣기**(25번 카드) | 그림을 `data/assets/<JSON 이름>_q25.png`로 저장하고 봉투에 `chart_image: "assets/…png"`를 남김 → 지시문 바로 아래 표시. 서버 없이 열었을 때는 봉투 안에 data URI로 들어감. `chart_image`는 본체로 취급(Claude가 건드리지 않음) |
| **인쇄 창** | 모드 선택: 함께(문제 아래 해설) / 따로(문제 편 → 정답 및 해설 편) / 문제만(교재 디자인) / 정답·해설만(교재 디자인). 문제만은 `viewer/design/sync_final_q.css`(학생용 시안) + 뷰어의 `buildQBook()`이 쪽을 직접 나눔(측정 → 단에 배치, 표지·첫 쪽 머리·쪽 번호 포함, `@page` 여백 0). 정답·해설만은 `viewer/design/sync_final_exp.css`(수능 SYNC 파이널 해설 시안: 225×300mm, 홀짝 여백, `@page` 꼬리말은 뷰어가 `typeset` 칸으로 넣음)와 `viewer/fonts/`(서버 `/fonts/`·`/design/`로 제공)를 씀 — 웹스택 조판에도 두 폴더를 그대로 넘길 수 있음. 주소에 `?print=split`(+`&ppc=1` = 지문마다 새 쪽)처럼 붙이면 그 모드로 열리고 파일을 불러오면 인쇄 준비까지 함. A4 2단으로 인쇄. 인쇄 창에서 대상을 "PDF로 저장"으로 고르면 PDF. 버튼·교정 표시·검수 메모는 빠지고 문제 → 정답 및 해설만 나감. "지문마다 새 쪽"을 켜면 지문마다 새 쪽에서 시작 |
| **조판용 JSON 받기**(초록) | 리뷰 끝에 한 번: 점검(열린 코멘트·`STALE` 카드·남은 제안·`/api/check` ERR·graph_image 없는 25번)을 confirm으로 보여 주고 → 저장(교정이 있으면) → `/api/export` → 만든 파일을 받아 브라우저 다운로드로 내려받음. 서버 없이 열었을 때는 화면 내용에서 `_` 키를 뺀 JSON을 바로 내려받음 |
| **저장 형식 + 저장**(Ctrl+S = JSON) | 저장 버튼 왼쪽 목록으로 고름 — **JSON (회차 파일)**: 디스크에 바로 저장. 덮어쓰기 전 같은 폴더 `.backup/`에 시각 붙여 백업. 저장 직후 검증기 결과(봉투별 ERR) 표시 · **조판용 JSON** → [내보내기] · **PDF 파일** → [PDF 만들기] (아래 "내보내기"). 내보내기 둘은 저장된 파일 기준이라, 저장 안 한 교정이 있으면 먼저 저장할지 묻고 저장 → 내보내기를 이어서 함 |

## 내보내기 (`data/exports/`)

회차 파일과 같은 폴더의 `exports/`에 쓴다(작업 대상 목록 `*.json`에는 안 잡힘). 같은 이름이면 덮어씀. 만들면 위쪽에 경로와 **열기 · 내려받기**(`GET /api/export?name=<파일 이름>` — exports/ 안의 `.json`·`.pdf` 이름만 받음, `&download=1`이면 내려받기)가 뜬다.

| | 파일 | 만드는 법 |
|---|---|---|
| 조판용 JSON | `<회차>_조판용.json` | `POST /api/export {file}` — 저장된 회차 파일을 읽어 `_`로 시작하는 키를 **모든 깊이에서** 뺌. 구문 해설의 `modified`(본문 수정 기록 — 검증기 대조용)도 뺌. 배경지식 출처(`background.sources`·`checked`)는 남김. 그 밖에는 그대로 |
| PDF 파일 | `<회차>_<함께\|따로\|문제만\|정답해설만>.pdf` | `POST /api/pdf {file, mode, per_card}` — 서버가 Microsoft Edge를 headless로 돌려(`--headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf`, 임시 프로필) `/render?file=…&print=<mode>`(저장된 회차 파일을 내장한 뷰어)를 PDF로. `mode`는 4개 중 하나만, `file`은 작업 대상 목록 안의 이름만 받고 명령 인자는 전부 서버가 정함. 한 번에 하나씩 |

**조판용 JSON 모양** — 원고와 같은 봉투 구조(`{set, guide, items:[봉투…]}`, 장문은 `type:"set"` + `problems[]`)에서 내부 필드(`_report`·`_trace`·`_answer_key` 등 `_…` 전부)와 `syntax_notes[].modified`만 빠진다(배경지식 출처는 남음 — 책 끝 출처 목록 등에 쓸 수 있게):
```
{ "set": "…", "guide": {…},
  "items": [
    { "type", "q_number", "q_type", "q_type_code", "genre", "band", "stem", "passage" | "passage_blocks", "summary_passage",
      "choices", "answer", "answer_index", "choice_translations", "choice_translations_shown", "footnote",
      "interpretation", "explanation", "distractor_rationale", "flow_table", "order_table", "insertion_guide",
      "syntax_notes", "vocabulary", "background", "chart_image", "source_data", … },
    { "type": "set", "group_range": [41, 42], "passage", "interpretation", "vocabulary", "syntax_notes", "background",
      "problems": [ { "q_number", "stem", "choices", "answer", "answer_index", "explanation", "distractor_rationale", … } ] } ] }
```
- 글 안의 서식은 태그 그대로: `<b> <i> <u> <mark>`(해석 하이라이트), 줄바꿈 `\n`/`<br>`.
- `chart_image`는 **회차 파일 폴더 기준** 상대 경로(`assets/<회차>_q25.png`) — exports/ 기준이면 `../assets/…`.
- 화면에 있는 필드만 있는 게 아니라 봉투에 있던 `_` 아닌 필드는 모두 남는다(조판 쪽이 안 쓰는 필드는 무시).

**Edge 찾기**: `--edge <msedge.exe 경로>` > PATH의 `msedge` > `%ProgramFiles(x86)%`·`%ProgramFiles%`·`%LOCALAPPDATA%`의 `Microsoft\Edge\Application\msedge.exe`. 못 찾으면(`--edge none`으로 일부러 끌 수도 있음) 화면이 알려 주고 인쇄 창을 대신 연다. 서버 없이 HTML을 바로 열었을 때도 PDF 파일은 인쇄 창으로, 조판용 JSON은 지금 화면 내용으로 `<회차>_조판용.json` 다운로드.

### 지문을 고쳤을 때 자동으로 잡는 것(기계적)
- 바뀐 문장 목록
- 구문 해설 문장이 고친 지문과 달라졌는지
- 키워드 en이 지문에서 사라졌는지
- 원래 지문에 있던 어휘 표제어·각주 단어가 사라졌는지(어휘 칸에서 취소선)
- 선지가 바뀌었는지

### Claude로 반영할 때 Claude가 하는 일
- 고친 문장과 관련된 해설 요소만 다시 씀(관련 없는 곳은 그대로)
- 구문 해설 문장이 바뀌었으면 새 문장으로 다시 쓰고, 구문 요소가 없어졌으면 후보에서 바꿈
- **정답이 여전히 성립하는지 다시 풀어 봄** → `answer_check: OK | RISK` (RISK면 해설을 억지로 맞추지 않고 이유를 적음)
- 어휘는 고치지 않고(사전 없음) `vocab_changes`에 사라진 표제어·새 후보만 남김
- 응답은 서버에서 검증기(`schema_check_v2`)로 바로 검사, ERR가 있으면 한 번 더 고치게 함
- 본체(지문·선지·정답·어휘)는 사람이 고친 값으로 고정 — Claude가 건드리면 되돌림

### 기록
- 고친 내용은 봉투 `_report.edits`에 `{path, before, after, at, by}`로 남음 (`by`: `viewer` 해설 교정 / `viewer-body` 지문 교정 / `claude` Claude 반영)
- Claude 반영 기록은 `_report.refresh_log`, 정답 점검은 `_report.answer_check`
- 저장했는데 아직 반영 안 한 카드는 `_report.stale`로 남아 다음에 열면 다시 표시됨

## 비용(대략)
- 시스템 프롬프트(스킬 정본·교재 실물·구문 예시, 약 25만 자)를 1시간 캐시한다. 첫 호출은 캐시 쓰기 비용이 들고, 1시간 안의 다음 호출부터는 캐시 읽기 값만 든다.
- Claude로 반영과 수정 요청은 둘 다 Sonnet 5.5를 쓴다(모델을 환경변수로 따로 바꾸면 캐시도 모델마다 따로 쓴다).
- 호출마다 사용량(입력·캐시 읽기·캐시 쓰기·출력 토큰)을 제안 화면 아래에 표시한다.
- 거절(refusal) 대비로 서버 측 fallback(`fallbacks: "default"`)을 켜 두었다.

## 서버 없이
`viewer/answer_key_viewer.html`을 브라우저로 직접 열어도 보기·해설 교정·지문 교정·연계 점검까지는 된다. 이때 저장은 `<원본>_교정.json` 다운로드(조판용 JSON은 `<원본>_조판용.json` 다운로드, PDF 파일은 인쇄 창)이고, Claude로 반영·수정 요청은 꺼진다.
