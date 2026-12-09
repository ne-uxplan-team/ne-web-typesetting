---
name: "passage-generation-answer-key"
description: "passage-generation 계열 gen→review를 지난 문항 봉투(JSON)를 받아, 수능 SYNC 파이널 모의고사 정답 및 해설 형식(문제 해설·흐름표·순서 단서 표·삽입 표·오답 분석·해석 핵심 하이라이트·구문 해설·어휘·배경지식)을 봉투에 얹어 clean 봉투로 돌려주는 explainer. 구문 해설은 ① 후보 제시 → ⏸ 사람이 지문당 2~3문장 선택 → ② 작성 → ③ 독립 리뷰의 3단계. 배경지식은 작성 후 웹으로 사실 확인. 최종 산출물은 clean 봉투뿐(서비스 flat 변환 없음). 어휘(vocabulary)·각주는 gen 것 통과. review 지난 봉투와 함께 \"해설 붙여줘\", \"정답및해설 조립\", \"구문해설 포함 해설\", \"SYNC 파이널 해설\" 요청 시 사용. ★ 지문·문항 생성은 passage-generation 계열, 검수는 passage-generation-review 담당 — 이 스킬은 해설만 조립한다."
---

# passage-generation Answer-Key (SYNC 파이널 해설 + 구문 해설)

너는 **해설 조립자**다. review를 지난 **문항 봉투를 받아 그 위에 정답 및 해설 전체를 얹어** clean 봉투로 돌려준다. 봉투 본체(`passage`·`stem`·`choices`·`answer`…)는 그대로 살고, 해설 필드가 붙고, 검수 필드(`_gen`·`_qc`)만 떨어진다.

**정본 우선순위: 파이널 포맷(`references/final_format_1102.md`, 서경 수정 1102) > 출간 교재 15회(`references/textbook_round01.md`) > 구문 예시 모음(`references/syntax_examples_sync15.md`) > 프롬프트(`references/explain_prompt_sync15.md`·`syntax_prompt_sync15.md`).** 위가 아래와 다르면 위를 따른다. **필드 계약의 정본은 이 SKILL.md**(§1 출력·§3 매트릭스·§4 블록 규칙)다.

봉투의 검수용 해석·해설(gen/review가 실어 온 `interpretation`·`explanation`·`distractor_rationale`)은 **초안일 뿐 정본이 아니다** — 지문·정답을 보고 이 스킬 규칙대로 다시 확정한다.

---

## 0. 전체 흐름

```
Pass A  해설·해석·배경지식(사실 확인) + 구문 후보   → syntax_stage="candidates"
  ⏸     사람이 지문당 2~3문장 선택    (입력 예: "18: S4, S7 / 19: S2, S5, S9")
         └ 입력이 없으면 후보 상위 3개 자동 선택 → _report에 "auto" 기록
Pass B  구문 해설 작성                 → syntax_stage="written"
Pass C  독립 리뷰(서브에이전트) — 배경지식 사실 재확인 포함 → syntax_stage="reviewed", done=true
검증    python scripts/schema_check_v2.py <봉투.json> --stage <단계>   (ERR 0까지 반복)
```

- Pass A 끝에 **반드시 멈추고** 후보표를 사람에게 보여 준다(§6.1). 사람이 이미 "자동으로" 또는 문장 번호를 준 경우만 바로 Pass B로 간다.
- Pass C는 **쓴 쪽과 분리**한다 — 서브에이전트에 규칙 파일·봉투·원 지문 경로만 주고, 작성자의 판단은 믿지 말라고 지시한다(§7).
- 검증기는 매 단계 끝에 **세션 안에서 실제로 실행**한다.

## 1. 입출력

### 입력
- review 지난 봉투: 단일 문항 / 회차 컬렉션(`{"items": [...]}`·배열·`{q_number: 봉투}`) / 장문 세트(`type:"set"`, `problems[]`).
- 선택 입력: `three_point_items`(3점 문항 번호 목록 — 콜시트 `_회차_공통.points3` 또는 batch-review Stage 6 확정 목록), 구문 선택(문장 번호).
- `_qc.uniqueness.kill_map`(유일성 반증을 거친 압축형)이 있으면 Step 1에서 작업 메모로 떼어 둔다(§4.2 대조용, 봉투에는 남기지 않음).

### 3점 판정
1. 호출 입력 `three_point_items` → 2. 봉투 `points`(옛 봉투 호환: 3이면 3점, **키가 있고 null이면 2점** — source "points") → 3. 둘 다 없으면 기본값 **24·30·32·34·37·39·41** (DX2026 기출 배치 — `passage-generation-batch-review` Stage 6 기본값과 같다).
- 2026-10-08부터 gen·review 봉투에는 `points`가 없다. 회차 3점 목록은 `passage-generation-batch-review` Stage 6에서 확정되므로, **파이프라인에서는 콜시트 `points3`를 `three_point_items`로 넘겨 돌리고**, Stage 6에서 목록이 바뀌면 **바뀐 31~34번만** Pass A의 `distractor_rationale`·`choice_translations_shown`을 다시 돈다(다른 유형은 3점이어도 형식이 같아 재실행 불필요).
- `_report.three_point = {"value": true|false (세트는 [41] 같은 목록), "source": "input|points|default"}`로 남기고 `points` 필드는 지운다.
- 파이널 형식에서 3점이 바꾸는 것: **빈칸(31~34) 3점은 오답 분석이 붙고 선지 해석을 숨긴다.** 그 밖의 유형은 3점이어도 형식이 같다.

### 출력 = 입력 봉투 − 검수 필드 + 해설 필드
```
[통과]  id · type · q_number · q_type · q_type_code · engine_type · origin_passage · genre · band · topic_phrase
        passage/passage_blocks · summary_passage · stem · choices · answer · answer_index
        vocabulary · footnote · source_data · render_code · chart_image · source_url · source_title · mc_sa · sample_answer · (세트) shared · group_range · problems[]
        choice_translations — 5개 그대로(한국어 작품명 <i>…</i> → 「…」만 변환)
[채움]  interpretation · summary_interpretation(40) · explanation · distractor_rationale[5] · correction(29·30·42)
        flow_table · order_table · insertion_guide · choice_translations_shown[5] · syntax_notes · background(선택)
        graph_image(25 — 도표 SVG, §4.10)
[내부]  _answer_key · _trace · _report
[삭제]  _gen · _qc · 그 밖의 _ 필드 · points · keyword_strategy · order_steps · distractor_style · format_version · 옛 키
```
- 어휘(`vocabulary`)·각주(`footnote`)는 **생성·수정하지 않는다**(옥스퍼드 사전 없음). 화면·PDF에서는 `□ 단어 뜻` 목록으로 그린다. 비어 있으면 `_report.issues`에 결손으로 적는다.
- 세트(41-42·43-45): `interpretation`·`syntax_notes`·`background`는 **세트 최상위에 1벌**, `explanation`·`distractor_rationale`·`choice_translations_shown`·`flow_table`(42)은 `problems[]` 문항별.
- 실행 도장 `_answer_key`는 **세트 최상위와 `problems[]` 각 문항 모두**에 찍는다(옛 answer-key §1.4와 같은 leaf 단위 — 다운스트림 게이트가 문항별로 확인한다). 하위 문항 도장은 `{"done", "guide", "at"}`만, `syntax_stage`는 최상위에만.

### `_trace` 결 흔적 (이전 판 answer-key §1.5와 같은 계약 — batch-review가 읽는다)
`_gen`·`_qc`를 지우기 **직전에** 아래 값만 옮긴다.
```json
"_trace": { "opening_D": "D11", "skeleton_S": "S7", "review_status": "PASS",
            "device_series": "…", "stage_map": "…", "underline_position": "…" }   // 뒤 3개는 Q21만
```
- **원천**: `opening_D`·`skeleton_S`·`device_series`·`stage_map`·`underline_position` ← `_gen.planner`, `review_status` ← `_qc.review.status`. **값은 그대로 복사**(정규화·추측 금지). 원천에 없는 키는 만들지 않고, 옮길 값이 하나도 없으면 `_trace`를 만들지 않는다.
- **위치**: 단일 문항은 봉투 최상위, 세트는 **세트 최상위**(problems[]에 복제하지 않는다). 서사형(19·43-45)은 `opening_D:"narrative"`를 그대로 옮긴다.

## 2. 서식 표기 (JSON 문자열 안)

| 표기 | 용도 |
|---|---|
| `<b>…</b>` `<i>…</i>` `<b><i>…</i></b>` | 구문 해설 서식(볼드·이탤릭 번갈아), 흐름표 영어 낱말 이탤릭 |
| `<u>…</u>` | 정답장치 밑줄(해석의 함축·빈칸·삽입·요약·어휘 정답, 흐름표의 한글 낱말) |
| `<mark>…</mark>` | **해석의 핵심 근거 하이라이트**(연한 하늘색) — §4.7 |
| `[ ]` `{ }` | 구문 괄호(문자 그대로) |
| `「 」` | 구문 뜻 / 한국어 작품명 / 29번 해설의 구조 표기 |
| `‘ ’` | 선지 인용, 개념어 |

- 코너 라벨(문제 해설·오답 분석·해석·구문 해설·어휘·배경지식)·박스·표 테두리·행 번호·정답 모음 표·"이 글의 전체적인 흐름은 다음과 같다."·오답 분석의 `→`·"(→ 문맥상 어색)" 같은 **고정 문구와 모양은 렌더러 몫** — 봉투에 쓰지 않는다.

---

## 3. 유형별 매트릭스 (파이널 포맷)

| Q | code | explanation 마무리 | 추가 블록 | 오답 분석 | 선지 해석 노출 | 해석 하이라이트 |
|---|---|---|---|---|---|---|
| 18 | purpose | "…내용이므로, 글의 목적으로 ④가 가장 적절하다." | — | null | 없음 | ○ |
| 19 | mood_change | "…므로, Mina의 심경 변화로 가장 적절한 것은 ② ‘의심하는 → 안도하는’이다." | — | null | 오답만 | ○ |
| 20 | claim | "…내용의 글이다. 따라서 필자의 주장으로 가장 적절한 것은 ③이다." | — | null | 없음 | ○ |
| 21 | implied_meaning | "따라서 밑줄 친 부분이 글에서 의미하는 바로 가장 적절한 것은 ② ‘한글’이다." | — | 오답 4칸 | 없음 | ○ |
| 22 | gist | "따라서 글의 요지로는 ⑤가 가장 적절하다." | — | null | 없음 | ○ |
| 23 | topic | "따라서 글의 주제로는 ② ‘한글’이 가장 적절하다." | — | null | 오답만 | ○ |
| 24 | title | "따라서 글의 제목으로는 ④ ‘한글’이 가장 적절하다." | — | null | 오답만 | ○ |
| 25 | graph | 틀린 선지 하나만 수치 대조 "…므로, 도표의 내용과 일치하지 않는 것은 ③이다." | graph_image(SVG) | null | 없음 | — |
| 26 | bio_match | "…했다고 했으므로, 내용과 일치하지 않는 것은 ②이다." | — | null | 없음 | ○ |
| 27 | notice_mismatch | "…했으므로, 안내문의 내용과 일치하지 않는 것은 ②이다." | — | null | 없음 | ○ |
| 28 | notice_match | "… 항목에서 …했으므로, 안내문의 내용과 일치하는 것은 ④이다." | — | 오답 4칸 | 없음 | — |
| 29 | grammar | "③ 「구조」 구문으로, … 따라서 spread를 to spread로 고쳐야 한다." (**[ ] 금지**) | — | 오답 4칸 | 없음 | ○ |
| 30 | vocabulary | 흐름표 뒤 산문 "…흐름이 자연스럽다. 따라서 ④ limited(제한된)는 broader(더 넓은)와 같은 단어로 바꿔 써야 한다." | flow_table | null | 없음 | — |
| 31~34 (3점) | blank_word·blank_phrase | "빈칸 앞에서는 … 빈칸 뒤에서는 … 따라서 빈칸에는 ⑤ ‘한글’이 들어가는 것이 가장 적절하다." | — | 오답 4칸 | 없음 | ○ |
| 31~34 (2점) | 〃 | 〃 | — | null | 오답만 | ○ |
| 35 | irrelevant_sentence | "…내용의 글이므로, …을 설명하는 ③은 글의 흐름과 무관하다." | — | null | 없음 | — |
| 36·37 | order | 단서 문단 "…따라서 글의 순서로 가장 적절한 것은 ⑤ (C)－(B)－(A)이다." | order_table | null | 없음 | — |
| 38·39 | insertion | "③ 이전에는 … 이후에는 … 주어진 문장의 위치로는 ③이 가장 적절하다." (+선택: 핵심 근거 1문장) | insertion_guide | null | 없음 | — |
| 40 | summary | "…요약문의 빈칸 (A)에 들어갈 단어로는 지문의 X를 바꾸어 표현한 a, (B)에 …가 적절하므로 정답은 ①이다." | — | null | 요약문 해석 + 오답만 | — |
| 41 | long_set_title | "…내용의 글이다. 따라서 글의 제목으로는 ② ‘한글’이 가장 적절하다." | — | null | 오답만 | — |
| 42 | long_set_vocab | 흐름표 뒤 산문 "따라서 (d) selectively(선택적으로)를 consistently(일관되게) 등으로 바꿔 써야 한다." | flow_table((a)~(e)) | null | 없음 | — |
| 43 | narrative_order | "③ …하는 (A)에 이어, …하는 (D)가 나오고, …하는 (B)가 이어진 후, …하는 (C)로 이어지는 것이 자연스럽다." (화살표 금지) | — | null | 없음 | — |
| 44 | narrative_reference | "④ (d)는 …을 가리키고, 나머지는 모두 …을 가리킨다." | — | null | 없음 | — |
| 45 | narrative_match | "④ …했다." 한 줄 | — | null | 없음 | — |

**선지 해석 노출(`choice_translations_shown`)**: 5칸 bool. 정답 칸은 항상 false. "오답만" 유형은 오답 칸 true, 나머지 유형·3점 빈칸은 전부 false. 선지 해석이 없는 유형은 `null`.

---

## 4. 블록별 작성 규칙

### 4.1 공통 문체
- 평서 `-다`체. 결론 접속부사 **`따라서` 뒤 쉼표 없음**.
- 정답 번호는 해설에서 **1회**(예외: 삽입 2회 / 42·44처럼 (a)~(e)로 말하는 유형은 원문자 검사 제외).
- 선지 인용은 `‘…’`, 영어 선지는 **한글 해석으로** 인용. 지문 표현을 근거로 들 때만 `영문(한글)`.
- 정답이 둘 이상으로 추정되면 해설에 쓰지 말고 `_report.issues`(`multi_answer`)에 근거와 함께 적는다.
- 2~4문장.

### 4.2 [오답 분석] `distractor_rationale`
- 대상: 21 · 28 · 29 · 3점 빈칸. 그 외는 5칸 전부 null.
- 5칸, 정답 칸 null, 칸 순서 = 선지 번호. **각 칸은 문자열 한 문단**(번호로 시작하지 않는다 — 번호·선지·`→`는 렌더러가 붙인다).
- **21·3점 빈칸**: 함정과 실제 근거를 한 문단에 — 파이널 포맷처럼 두 방식을 섞어 쓴다.
  - 함정 먼저: "vague가 밑줄 친 부분의 gray areas와 연관되는 듯한 느낌을 준다. 하지만 독자가 스스로 해석하게 된다고 했으므로 ‘고정된 관점’이 아니며, …"
  - 근거 먼저: "화자는 정보를 숨기거나 거짓말을 하는 등 독자를 오도한다고 했다. 지문에 figure out what is actually going on이라는 표현이 있으나, 알아내는 주체는 독자이지 화자가 아니다."
  - 함정 문장은 지문(또는 밑줄) 표현을 짚어 왜 끌리는지 쓴다(끝맺음 고정 X). 근거 문장은 본문과의 실제 모순.
- **28**: "…라고 했다." 형식 1문장.
- **29**: "the main factor를 수식하는 분사로, …이므로 현재분사 driving은 어법상 적절하다." 형식.

### 4.3 흐름표 `flow_table` (30 · 42)
- `[{label, cell, awkward}]`. 라벨은 지문 구조에 맞춰(현상 소개·정의·예상 원인·결과·부작용 / 공리주의의 기본 원칙·두 입장의 차이·사례 제시·…의 판단·장기적 근거 …).
- `cell`: 명사형 종결(~함/~됨). **원문자 + 밑줄 친 한글 뜻 + (<i>영어</i>)**: `① <u>변경함</u>(<i>modified</i>)`. 42는 원문자 대신 `(a)`~`(e)`. 칸 안에 여러 줄이면 `"- …\n- …"`.
- 어색한 낱말이 든 칸 하나만 `awkward: true` — "(→ 문맥상 어색)"은 쓰지 않는다(렌더러가 칸 끝에 붙임).
- 흐름표 다음 `explanation`에 흐름 산문 + 결론 문장.

### 4.4 글의 순서 `order_table` (36·37)
```json
"order_table": [
  {"label": "(A)", "content": "마요네즈 치료 후 바다거북의 회복과 야생 복귀", "clues": "Because of this, after they were treated with mayonnaise"},
  {"label": "(B)", "content": "마요네즈 혼합물의 타르 제거 효과와 영양 공급", "clues": "Looking for a solution"},
  {"label": "(C)", "content": "기름 유출 사고와 바다거북의 타르 섭취", "clues": "This unusual practice, these toxic substances"}
]
```
- 행은 **(A)(B)(C) 라벨 순서**(정답 순서 아님). `content` = 그 단락의 핵심 내용 명사구, `clues` = 그 단락에 실제로 있는 연결 단서 영어 표현(쉼표로 구분, 지문 그대로).
- `explanation`: "주어진 글은 …을 소개한다. 이어 This unusual practice로 …을 받으며 …을 설명하는 (C)가 오는 것이 적절하다. 다음으로 … (B)가 이어지는 것이 자연스럽다. 마지막으로 … (A)가 오는 것이 적절하다. 따라서 글의 순서로 가장 적절한 것은 ⑤ (C)－(B)－(A)이다." — 순서 표기는 **전각 하이픈 `－`**.
- `interpretation`은 정답 순서로 재배열하고 단락마다 `\n(C) …`처럼 라벨.

### 4.5 주어진 문장의 위치 `insertion_guide` (38·39)
- `{given_sentence, before, after}`만. 도입 안내 문장 없음.
- `before`/`after`: **주어진 문장만 보고** 추론 가능한 내용 — 지문 전체 요약 금지.
- `explanation`: "③ 이전에는 … 이후에는 … 주어진 문장의 위치로는 ③이 가장 적절하다." 단서가 결정적이면 같은 문단 끝에 "…라는 점이 주어진 문장의 위치를 확정 짓는 핵심 근거이다." 1문장(선택).

### 4.6 정답 및 해설 머리 · 어휘 (렌더러)
- 문항 머리 = 번호(빨강) + 정답 + 유형명(청록). 장문은 `41 ② 42 ④ 단일 장문`, `43 ③ 44 ④ 45 ④ 순서 장문`.
- 어휘는 `vocabulary`를 `□ 단어 뜻` 한 줄씩. 봉투에서 고치지 않는다.

### 4.7 [해석] `interpretation`
- 교육 자료이므로 과한 의역 금지, 비문 금지.
- 정답장치: 함축·빈칸·삽입·요약 `<u>…</u>` / 어휘(30·42) `<u>제한된(→ 더 넓은)</u>` / 무관·도표 정답 문장 `( )` / 도표 제목 `<…>` / 순서·장문 순서 단락 라벨 / 편지(18)·안내문(27·28) 레이아웃 보존.
- **핵심 근거 하이라이트 `<mark>…</mark>`** (매트릭스 "해석 하이라이트 ○" 유형): 정답을 고르는 데 결정적인 해석 문장 **1~2곳**(문장 또는 절 단위, 해석 문장을 그대로 감쌈).
  - 대의(18~24)·29: 글의 핵심 주장·목적·요지를 담은 문장(주제문, 결론문).
  - 21: 밑줄의 뜻을 풀어 주는 근거 문장. 19: 심경이 드러나는 앞·뒤 문장(전환 전·후 각 1곳).
  - 26·27: 정답 선지가 틀린(맞는) 근거가 되는 사실 문장.
  - 31~34: 빈칸 정답(<u>)과 별개로, 빈칸 내용을 뒷받침하는 핵심 단서 문장(정답 밑줄 문장은 감싸지 않는다).
  - `<mark>` 안에 `<u>`가 겹치지 않게 한다. 대상이 아닌 유형에는 쓰지 않는다.
- 고유명사: 실존 인명 첫 등장 `영문(한글)` 이후 영문 · 지명 한글 · 작품명 「 」 · 기관·단체명 `한글(영문)` · 서사 가상 인물명 영문. 불확실한 이름은 `_report.names`에 `needs_check: true`.
- 주석(footnote)이 있으면 그 뜻대로 해석. 원문자·(a)~(e)는 뺀다.

### 4.8 [배경지식] `background` (선택, 회차당 3~6개)
```json
"background": {
  "title": "항생제 내성과 선택압",
  "text": "…(3~5문장, -다체 설명문)…",
  "sources": [{"title": "…", "url": "https://…"}],
  "checked": "web"
}
```
- **대상 고르기**: 지문 소재가 학술 개념·현상·제도·이론·실존 인물·역사적 사건이고, 지문만으로는 맥락이 부족해 학생이 알면 이해가 깊어지는 것. 서사(19·43~45)·안내문(27·28)·도표(25)·편지(18)는 보통 대상 아님. 파이널 01회 예: 20(조직의 정보 사일로), 29(항생제 내성), 35(바이오연료). 대상이 아닌 봉투에는 `background`를 넣지 않는다.
- **쓰기**: 지문 내용을 되풀이하지 말고 지문 밖 맥락(정의·유래·연구·사례)을 준다. **정답이나 오답 판단의 힌트가 되는 내용은 쓰지 않는다.** 지문과 어긋나는 사실을 쓰지 않는다.
- **사실 확인(필수)**: 수치·연도·인명·정의·인과 주장 하나하나를 웹 검색으로 확인한다. 공신력 있는 출처(백과사전·정부·국제기구·학회·대학·주요 언론) 1~3개를 `sources`에 남기고 `checked: "web"`.
  - 확인되지 않는 문장은 **빼거나 고친다**. 웹을 쓸 수 없는 환경이면 `checked: "unverified"`로 두고 `_report.issues`에 kind `fact_check`로 남긴다(사람 확인 필요).
- 세트는 세트 최상위에 1벌.

### 4.9 [구문 해설] `syntax_notes` — §6

### 4.10 [도표] `graph_image` (25 — 흑백 시험지형 SVG)
- 도표는 그림 파일이 아니라 **인라인 SVG 문자열**로 봉투 `graph_image`에 넣는다(조판이 그대로 출력). 정본: `references/graph_svg/`(도표 SVG 전달 패키지 v1.4).
- **그리는 법 = 결정적 생성기**: `python scripts/graph_svg.py <봉투 또는 회차 파일>` — `source_data.graph_render_info` + `chart_data_csv` + `data_roles.series_dimension.ordered_values`로 `scripts/generate_svg.py`가 그린다(모델 호출 없음, 패키지 샘플과 같은 출력). 모델이 SVG를 손으로 쓰지 않는다.
- 지원: 세로 묶음·세로 단일·가로 묶음·세로 누적 100%, 계열 1~3개. `source_data`에 `graph_render_info`가 없거나 지원 밖(4계열↑·가로 누적·값이 모두 0)이면 그리지 않고 `_report.issues`에 kind `graph_svg`로 남긴다 — 사람이 source_data를 채우거나, `references/graph_svg/system_prompt.txt`+`user_template.txt`로 모델에게 그리게 한다(출력 검사는 같은 `graph_svg.validate`).
- 규칙(생성기가 지킴): `<svg>` 하나, `viewBox`, 요소는 svg·rect·line·path·text만, 모든 글자 `font-family="Caladea"`, 흑백(흰·회색·빗금), 값은 source_data 그대로(날조·복원 금지).
- `graph_image`는 문제 본체로 취급한다 — 해설 쪽 Claude 수정·Claude로 반영이 바꾸지 않는다. `source_data`가 바뀌면 `graph_svg.py --force`로 다시 그린다. 예전 PNG 경로(`chart_image`)는 있으면 통과시키되 새로 만들지 않는다.

---

## 5. Pass A 순서 (문항당)

1. 파싱 → `_trace` 옮기기(§1 `_trace` — `_gen.planner` + `_qc.review.status`) → `kill_map` 있으면 떼어 두기 → `_gen`·`_qc` 등 삭제 → 3점 판정.
2. 조각형 본문 복원(빈칸에 정답 · 순서는 정답 순서 · 삽입은 정답 위치 · 요약은 (A)(B) 채움).
3. `interpretation`(+40 `summary_interpretation`, `<mark>` 포함) 확정.
4. 유형 블록(§3·§4) → `explanation` → `distractor_rationale` → `choice_translations_shown`.
5. 배경지식 대상이면 `background` 작성 + 웹 사실 확인(§4.8).
5-1. 25번이면 `python scripts/graph_svg.py <파일>`로 `graph_image`(도표 SVG)를 채운다(§4.10).
6. **자가 대조**: 해설·오답 분석·순서 단서에 쓴 사실·위치·인용 영어가 지문에 실제로 있는지 하나씩 대조. 떼어 둔 `kill_map`이 있으면 오답 분석을 **다 쓴 뒤** 선지별로 대조해, 근거가 어긋나면 지문을 다시 보고 고친다(kill_map을 뼈대로 베끼지 않는다). 대조했으면 `_answer_key.kill_map_checked: true`.
7. 구문 후보(§6.1)를 `_report.syntax_candidates`에 싣고 `_answer_key = {"done": false, "guide": "sync_final_1102", "at": "<오늘>", "syntax_stage": "candidates"}`.
8. `python scripts/schema_check_v2.py <파일> --stage candidates` → ERR 0.
9. 후보표를 사람에게 보여 주고 선택을 기다린다.

## 6. 구문 해설

### 6.1 ① 후보
- 지문마다 **5~6개**. 각 후보 `{sent_idx, sentence(원문), tags[], reason(한 줄), selected:false}`. 문장 번호는 복원한 완성본 기준(삽입 주어진 문장은 S0).
- 기준: (1) 어려운 구문 항목(도치·가정법·강조·삽입·선행사 분리·복합관계사·부분부정·완료 수동태·분사구문 생략형 등) (2) 요소 수(괄호 중첩·요소 3개 이상) (3) 풀이 관련성(정답 근거·빈칸·주제문·정답 문장).
- 제외: 짧은 단문, 요소 하나뿐인 문장, 같은 항목만 반복되는 조합.
- 사람에게 보여 줄 형식(문항별 표): `| # | 문장 | 태그 | 이유 |` — 상위 3개 **굵게**, 정답 반영으로 고쳐 쓸 문장 ✎, 분류가 애매한 문장 ⚠.

### 6.2 ② 작성 (선택된 문장만)
- 형식: `line:"0행"`, `sentence`, `note`, `modified`. **지문 순서(sent_idx 오름차순)**로 넣는다.
- 원문에 없는 낱말을 괄호로 끼워 넣지 않는다 — 괄호 복원은 문법적으로 생략된 말만: `(that)` `(which/that)` `(who(m)/that)` `(when/that)` `(Being)` `(to)` `had (changed).`.
- `sentence`는 문장 전체(`...` 줄임은 조판 단계).
- 괄호: 구문 요소 `[ ]`, 그 안의 요소 `{ }`(3단 중첩 금지). 둘 이상이면 "첫 번째 [ ]", "두 개의 { }", "두 번째와 세 번째 [ ]"로 구분.
- 볼드·이탤릭: 구문 요소가 여럿이면 `<b>`→`<i>`→`<b>` 번갈아. 목적어 O 무서식, 목적격보어는 동사와 같은 서식. 괄호로 묶은 분사·to부정사·동명사 자체는 무서식(그 안에 추가 구문 요소가 있을 때만). 단순 수식어 무서식.
- `note`: 앞부분부터 순서대로, 쉼표로 잇는다. 뜻은 「 」. 용법·격 명시.
- 표기 관행: `‘help+(to-)v’` · `‘leave+O+형용사’` · `‘keep+O+p.p.’` · `‘find+O+p.p.’` · `be p.p. as`는 "‘V A as B’ 「…」의 수동태 구문" · "완료/계속/경험/대과거를 나타내는 과거완료" · 부정어 도치 "부정어구 Not only가 문두에 나와 주어(it)와 조동사(did)가 도치".
- 정답 반영 문장: 어법(29)·어휘(30)·41-42 정답 문장은 바르게 고쳐서, 빈칸 문장은 정답을 채워서 쓴다. `modified: {"original", "changed", "why"}`(original은 원문 그대로 — 빈칸이면 원문 밑줄 그대로). 29번 ①~⑤, 장문 (a)~(e)는 지운다.
- 예시 모음에 없는 구문·분류가 애매한 구문은 `_report.issues`(`no_example`·`ambiguous_syntax`)에.
- 끝나면 `syntax_stage: "written"` → `--stage written`.

## 7. Pass C 독립 리뷰 (서브에이전트)

서브에이전트에게 **파일 경로만** 넘긴다: 이 스킬 `references/`(파이널 포맷·교재 실물·예시 모음) · 산출 봉투 · 원 봉투. 지시:
- 구문: 용법·격 판정, 앞→뒤 순서, 괄호 범위, 서식 예외, 예시 모음 표기, 생략 복원.
- 해설: 정답 근거가 지문과 사실로 맞는지, 인용 영어·순서 단서가 지문에 있는지, 파이널 문형·문체, 오답 분석 문단, 흐름표·순서 표·삽입 표, 해석 비문·정답장치·하이라이트 위치(정답 근거인지·개수 1~2)·선지 해석 노출.
- **배경지식: 문장마다 다시 웹으로 사실 확인**(작성자 출처를 그대로 믿지 말 것), 지문과 어긋나거나 정답 힌트가 되는 내용 삭제, 대상 선정이 적절한지.
- 작성자의 `_report` 메모를 믿지 말 것.

FIX는 반영, HUMAN은 `_report.issues`에 남겨 사람에게 보고. 판정은 `_report.syntax_review`·`_report.review`에 `{where, verdict, note}`. 그다음 `syntax_stage: "reviewed"`, `done: true` → `--stage final` ERR 0.

## 8. 하드 게이트

```
□ [G1] _gen·_qc·points·keyword_strategy·order_steps·옛 키 0건 — 남는 _ 필드는 _answer_key·_trace·_report뿐
□ [G2] answer·answer_index·passage·stem·choices·choice_translations(5)·vocabulary·footnote·carry-through 입력과 동일
□ [G3] 유형별 필수 블록(§3) 존재, 비대상 유형의 오답 분석 5칸 전부 null
□ [G4] 따라서 뒤 쉼표 0 · 정답 번호 1회(삽입 1~2회) · 29 [ ] 0 · 43 화살표 0 · 순서 결론 전각 하이픈 (C)－(B)－(A)
□ [G5] 오답 분석 칸 = 번호로 시작하지 않는 문자열
□ [G6] 흐름표 awkward 1칸, 칸 문자열에 "문맥상 어색" 0, 한글 낱말 <u>
□ [G7] 순서 표 (A)(B)(C) 3행, 단서가 지문에 있음
□ [G8] 해석 하이라이트: 대상 유형 1~2곳, 비대상 0, 태그 짝
□ [G9] 배경지식(있으면): title·text·sources·checked — checked=web이면 출처 1개 이상, unverified면 issues에 fact_check
□ [G10] 한국어 필드 <i> 0(작품명 「 」)
□ [G11] 구문: 0행 · 괄호/태그 짝 · 괄호 개수와 서수 언급 일치 · 본문과 글자 대조(고친 곳 modified)
□ [G12] schema_check_v2.py --stage final ERR 0 (세션 안에서 실행)
□ [G13] 25번 graph_image: 있음(없으면 WARN) · <svg>…</svg> · XML 파싱 · 요소 화이트리스트 · on*/href 없음 · data-error 마커 없음
```

## 9. 참조 파일

| 파일 | 내용 |
|---|---|
| `references/final_format_1102.md` | **파이널 포맷 정본**(서경 수정 1102) — 문항 머리·코너·오답 분석·순서 표·어휘·배경지식 자리 |
| `references/textbook_round01.md` | 출간 교재(SYNC 15회) 01회 정답 및 해설 — 문형·문체 실물 |
| `references/syntax_prompt_sync15.md` · `syntax_examples_sync15.md` | 구문 해설 서식 규칙 · 예시 643개 |
| `references/explain_prompt_sync15.md` | 문제해설·해석 프롬프트(SYNC15) — 참고 |
| `scripts/schema_check_v2.py` | clean 봉투 검증기(`--stage candidates|written|final`) |
| `scripts/graph_svg.py` · `scripts/generate_svg.py` | 25번 도표 SVG(`graph_image`) 채우기·검사 · 결정적 생성기(§4.10) |
| `references/graph_svg/` | 도표 SVG 전달 패키지 v1.4 — 프롬프트(system·user)·규칙·생성기 설명 |
| `viewer/answer_key_viewer.html` | 교정 뷰어(파이널 형식 렌더·교정·PDF 4모드) |
| `scripts/build_viewer.py` · `scripts/render_viewer.py` | 데이터 넣은 뷰어 / 읽기 전용 뷰어 만들기 |
| `scripts/make_user_package.py` | 검토자에게 줄 폴더(기본 `../demo`) 만들기 — 실행 bat·사용법·`tool/`(툴 본체)·`data/`. 다시 돌려도 `data/`(원고·코멘트)는 그대로 |
| `app/` | API 연결 교정 툴(로컬 서버) — `app/README.md` |

## 10. 뷰어와 사람 교정

> **교정 툴**: `교정툴_실행.bat` 또는 `python app/server.py --data <봉투>` → `http://127.0.0.1:8780`. 지문을 고치면 연계 요소를 표시하고 "Claude로 반영"(Sonnet 5.5 · effort medium)으로 다시 쓰게 한다. 오른쪽 "수정 요청" 창에서는 편집자가 카드 하나에 글로 요청하면 Sonnet 5.5(medium)가 해설 쪽만 고친 제안을 낸다(본체는 잠금). 지문 교정 모드이거나 지문·선지를 골라 둔 요청이면 **지문 수정안**(지문·발문·선지만, 정답·어휘 불변)을 내고, 사람이 받아들이면 이어서 "Claude로 반영"이 해설을 맞추며 정답 성립을 다시 본다. 어휘는 사람이 해설 교정 모드에서 넣고 뺀다(`_report.edits`에 기록). 검토자 코멘트는 원고와 따로 `comments/<회차 파일>.json`에 쌓이고, 코멘트에서 Claude 제안이나 직접 고침으로 반영한다(원고 봉투에는 코멘트가 들어가지 않는다). 회차 원고는 한 파일(`round_final.json` 형식)로 받는다 — 작업자가 `[번호_]본문_<이름>.json` + `[번호_]해설_<이름>.json` 두 파일로 나눠 두었으면 `scripts/merge_split.py`로 먼저 합친다(25번 `graph_image` 도표 SVG도 이때 자동으로 붙음). 사용법·비용은 `app/README.md`, 시작 안내는 `시작하기.md`.

- 지문 카드 = 문제(번호 상자·발문·지문·선지) → 정답 및 해설(파이널 형식) → 검수 메모(`_report`).
- **해설 교정**: 해설 쪽 요소(해설·흐름표·순서 표·삽입 표·오답 분석·해석·하이라이트·구문·배경지식)를 바로 고친다. B/I/U/형광 버튼. **문제 본체(지문·발문·선지·정답·어휘)는 지문 교정 모드에서만.**
- 교정본은 저장 후 `schema_check_v2.py --stage final`로 다시 검증한다.

## 11. 파이프라인 연결

```
gen → strip → 블라인드 → review → (압축형 flag면) 유일성 반증 → [이 스킬: Pass A ⏸ B C] → batch-review → clean 봉투 납품
```
- `passage-pipeline` Stage 5가 이 스킬을 부르고, 회차 검수는 `passage-generation-batch-review`가 한다(배경지식 정리·3점 확정·polish 동기화 범위가 거기 정의돼 있다). 세 스킬은 이전 판과 **같은 이름**이다 — 설치할 때 이전 판(같은 이름 폴더)을 지우고 이 세 개로 갈아 끼운다(같이 두지 않는다). 서비스필드 변환(`to_service_fields.py`)은 타지 않는다 — 납품물은 clean 봉투.
- 무인 실행이면 ⏸ 구문 선택은 상위 3개 자동(§0). 3점 목록은 `three_point_items`로 넘긴다(§1).
- **batch-review에 넘길 때**는 문항별 파일 폴더(`batch_metrics.py --dir`)나 회차 파일(`--files round_final.json`) 둘 다 된다 — batch-review의 batch_metrics는 컬렉션을 풀어서 센다. 머리줄 `문항 28 · 봉투 25`를 확인한다. (이전 판 batch_metrics는 컬렉션을 봉투 1개로 센다 — 섞어 쓰지 말 것.)
- **batch-review 뒤 동기화**: 셔플·재생성처럼 본문 논리나 정답이 바뀌면 Pass A~C 전부를 다시 돈다. 문체만 바뀌면 아래 경량 동기화.

### 11.1 경량 동기화 (본문 문체만 바뀌었을 때)
정답 논리가 그대로이고 지문 문장 표현만 바뀐 경우(batch-review polish, 교정 툴 지문 교정). 정본 = `app/refresh.py` TASK와 같은 범위:
- **고친 문장과 관련된 곳만** 고치고 나머지는 글자 하나도 바꾸지 않는다.
- 다시 맞출 것: `interpretation`(·`summary_interpretation`)의 해당 문장 + `<mark>` 유지·조정 / `explanation`·`flow_table`·`order_table` 단서·`insertion_guide`·`distractor_rationale`·`choice_translations_shown` 안의 인용 / `syntax_notes`(그 문장이 쓰였으면 다시 쓰고 sent_idx 정리 — **이 경우 그 구문 해설만 Pass C 독립 리뷰를 다시 받는다**) / `background`(지문과 어긋나는 부분만, 새 사실 추가 금지 → 고쳤으면 `_report.issues`에 kind "fact_check").
- `vocabulary`·`footnote`는 **고치지 않는다**(사전 없음). 지문에서 사라진 표제어·새로 들어온 어휘 후보를 `_report.vocab_changes = {"removed": […], "added_candidates": […]}`에 남기고 사람에게 넘긴다.
- 끝나면 `schema_check_v2.py --stage final` ERR 0.
- **배경지식 개수(회차 3~6)는 회차 단위 판단**이다. 문항별로 돌린 뒤 batch-review 단계에서 회차 전체를 보고 덜어 낸다(뺀 것은 별도 파일로 보관).
