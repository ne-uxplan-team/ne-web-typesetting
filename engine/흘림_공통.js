/* 흘리기 — BB 꼴 원고(만들기/pdf_bb.py) + 기본 세팅(포맷/기본_SYNC) → 쪽 JSON (내신백신 엔진 NB.pageSVG 가 그림)   (수능 파이널 2026-11-12, 새로 씀)
   문제지: 쪽 틀(지면.json › 1회_쪽틀 — 임시 표지 1 + 13쪽)대로 쪽 · 단에 문항을 놓는다. 문항은 단을 넘지 않는다.
           한 단에 문항이 둘 이상이면 사이 빈 간격 = 남는 높이를 나눔 (최소 · 최대 · 잣대 = 디자인틀 › 간격 › 문항사이)
   해설:   한 회를 글 하나(story)로 2단 · 쪽을 이어 흘림 (정답 IDML 처럼). 회 첫 쪽은 회 머리 + 정답표 아래부터 (y 70 — 정답 PDF 2쪽 첫 문항 머리 73.3 mm)
   값(크기 · 여백)은 엔진에 적지 않고 지면.json · template.json 에서 읽는다. 여기 숫자는 위 두 규칙의 어림값뿐. */
/* 흘리기 · 글조각 · 빈칸 · 간격 셈 (잣대 · 간격맞추기) · 교사용 체크 · 재기 · 글꼴 — heullim.js 를 넷으로 나눔 (2026-11-20 정리 · 내용 그대로). 읽는 순서: 흘림_공통 → 흘림_문항 → 흘림_문제지 → 흘림_해설 (typeset.html) */
(function(){
const NB = window.NB, 흘림 = NB.흘림 = NB.흘림 || {s: {BOX: null, CHECK: null, 지금문항: null, 단폭: 0}}, 상태 = 흘림.s;   // S = 파일끼리 같이 쓰는 값 (상자 값 · 체크 모양 · 지금 문항 · 단 폭)
const CIRC = "①②③④⑤";
const PT = 25.4 / 72;
const HANGUL = /[가-힣]/;

/* ---------- 글조각 ---------- */
function runs(rs, pan, opt){
  opt = opt || {};
  const out = [];
  rs = 정답자리(rs, opt.체크);
  for(const r of rs || []){
    if(r.체크){ out.push(r.nb ? {개체: check("지문 안"), 덮어씀: {줄바꿈안함: true}} : {개체: check("지문 안")}); continue; }
    if(r.tab){ if(!(out.length && out[out.length-1].글 === "\t")) out.push({글: "\t"}); continue; }
    if(r.here){ out.push({글: "\u0007"}); continue; }                  // 여기까지 들여쓰기
    if(r.blank != null){ out.push({개체: blank(r.blank, r.label, pan)}); continue; }
    const ov = r.nb ? {줄바꿈안함: true} : {};
    if(r.i && r.b) ov.굵기 = "굵은기울임"; else if(r.i) ov.굵기 = "기울임"; else if(r.b && opt.굵게) ov.굵기 = "굵게";
    if(r.u && opt.원문자뒤 !== false && out.length && typeof out[out.length - 1].글 === "string" && /[①-⑤]$/.test(out[out.length - 1].글)){ const Z = (((NB.컴포넌트 || {}).밑줄 || {}).엔진값 || {}); if(Z.원문자뒤) out.push({글: Z.원문자뒤}); }   // 지문 원문자 ↔ 밑줄 낱말 띄움 (디자인틀 › 밑줄 › 원문자뒤 — 1차 피드백 T3-26)
    if(r.u){ const U = (((NB.컴포넌트 || {}).밑줄 || {}).엔진값 || {})[HANGUL.test(r.text) ? "한글" : "영어"] || {}; Object.assign(ov, {밑줄: true, 밑줄굵기: U.굵기, 밑줄위치: U.위치}); }   // 밑줄 위치 · 굵기 = 디자인틀 › 밑줄
    if(r.mark) Object.assign(ov, {밑줄: true, 밑줄색: "해설:별색_20", 밑줄굵기: 7.6, 밑줄위치: -2.5});   // 해석 하이라이트 (원고 <mark>) — 굵은 밑줄 = 형광펜, 해설 별색 20% (원고 '연한 하늘색'은 2도에서 못 씀)
    let t = r.text.replace(/`/g, "·");                                  // 서체.json 글자_바꿈: 원고 백틱 → 가운뎃점
    if(opt.한글덮어씀 && HANGUL.test(t)){                                 // 주석: 한글 부분만 주석 한글 서식
      for(const part of t.split(/([가-힣][가-힣\s·,()]*[가-힣)]|[가-힣])/)) if(part) out.push(HANGUL.test(part) ? {글: part, 덮어씀: {...ov, ...opt.한글덮어씀}} : {글: part, 덮어씀: ov});
      continue;
    }
    if(opt.영어덮어씀 && /[A-Za-zÀ-ɏ]/.test(t)){                          // 발문: 영어 낱말만 발문 영어 서식 (디자인틀 스타일 '지시문 영어' 가 있을 때). 한 글자 · 괄호 붙은 '(A)' 도 (디자인틀 1차 PDF 「(A), (B)」 = Tinos, 11/20)
      for(const [k, part] of t.split(/(\(?[A-Za-zÀ-ɏ](?:[A-Za-zÀ-ɏ0-9'’&.,:\-–\s]*[A-Za-zÀ-ɏ0-9.’'])?\)?)/).entries()) if(part) out.push(k % 2 ? {글: part, 덮어씀: {...ov, ...opt.영어덮어씀}} : (Object.keys(ov).length ? {글: part, 덮어씀: ov} : {글: part}));
      continue;
    }
    const 번 = pan === "문제지" && opt.원문자 !== false && /[①-⑤]/.test(t) && (((NB.컴포넌트 || {}).선지_칸 || {}).엔진값 || {}).번호역할;   // 지문 속 원문자 = 선지 번호와 같은 서식 (평가원 9월: 지문 · 선지 원문자 모두 11.2 pt — 12/3 편집자 '24 선지 ① 와 25 지문 ① 이 같아?')
    if(번){ const 지기 = (((NB.컴포넌트 || {}).선지_칸 || {}).엔진값 || {}).지문원문자_기준선;   // 지문 속 원문자만 기준선 이동 (pt, − = 아래) — 원문자 (나눔명조) 잉크 가운데가 괄호 · 영어 본문보다 높음 (1차 수정 피드백 T4-09 · T4-15, 12/8)
      const W = {...글꼴(번, ["서체", "굵기", "크기", "장평", "자간"]), ...(지기 != null ? {기준선: 지기} : {})}; for(const part of t.split(/([①-⑤])/)) if(part) out.push(/^[①-⑤]$/.test(part) ? {글: part, 덮어씀: {...ov, ...W}} : (Object.keys(ov).length ? {글: part, 덮어씀: ov} : {글: part})); continue; }
    out.push(Object.keys(ov).length ? {글: t, 덮어씀: ov} : {글: t});
  }
  return out;
}
function 정답자리(rs, 표){                                             // 선택지 줄이 없는 문항 (도표 · 어법 · 어휘 · 무관한 문장 · 문장 위치 …) — 지문 속 정답 원문자 바로 앞에 교사용 체크 (2026-11-17)
  if(!표 || 표.됨 || !rs) return rs;
  const out = [];
  for(const r of rs){
    const t = r.text, i = (!표.됨 && typeof t === "string") ? t.indexOf(표.글자) : -1;
    if(i < 0){ out.push(r); continue; }
    const m1 = t.slice(0, i).match(/\(\s*$/), a = m1 ? i - m1[0].length : i, m2 = t.slice(i).match(/^.\s*\)/), b = i + (m2 ? m2[0].length : 1);   // '( ② )' — 여는 괄호 · 체크 · 원문자 · 닫는 괄호를 한 덩이 (줄바꿈 안 함): 줄 끝에 '( ✓' 만 남고 '② )' 가 다음 줄로 가던 것 (12/3 편집자)
    if(a > 0) out.push({...r, text: t.slice(0, a)});
    if(a < i) out.push({...r, text: t.slice(a, i), nb: true});
    out.push({체크: true, nb: true}); 표.됨 = true;
    out.push({...r, text: t.slice(i, b), nb: true});
    if(b < t.length) out.push({...r, text: t.slice(b)});
  }
  return out;
}
function blank(mm, label, pan){                                        // 빈칸 밑줄 — 높이 · 굵기 · 선 자리 = 디자인틀 › 빈칸_밑줄
  if(상태.빈칸늘림) mm = 상태.빈칸늘림(mm);                                // 긴 빈칸 늘림 (흘림_문항 — 문항마다)
  const Z = (((NB.컴포넌트 || {}).빈칸_밑줄 || {}).엔진값) || {}, h = Z.높이 || 4.2, ly = h + ((label ? Z.표기더내림 : Z.더내림) || 0);
  const items = [{종류: "GraphicLine", 경로: `M0 ${ly} L${mm} ${ly}`, 선: `${pan}:먹`, 선굵기: (Z.굵기_pt || 0.25) * PT}];
  if(label) items.push({종류: "TextFrame", x: 0, y: Z.표기y ?? -1.2, w: mm, h: 4, 안여백: [0,0,0,0], 문단: [{스타일: "요약문 (A)(B)", 덮어씀: {정렬: "CenterAlign", 앞: 0, 뒤: 0}, 글조각: [{글: `(${label})`}]}]});
  return {종류: "Group", 고정: "InlinePosition", w: mm, h, 항목: items};
}
const P = (스타일, 글조각, 덮어씀) => ({스타일, 덮어씀: 덮어씀 || {}, 글조각: 글조각.length ? 글조각 : [{글: ""}]});
const plain = rs => (rs || []).map(r => r.text || (r.tab ? "\t" : "")).join("");
function 잣대(p, 위쪽){
  if(위쪽 && (p._칸 === "상자" || p._칸 === "표기상자")){                // 위가 상자 — 글 속 상자 줄 높이 = 상자 + (행간 − 글자 크기) (frame.js lineMetrics) → 상자 선 아래 그 덤을 뺌 (2026-11-19 간격 표시: 상자 뒤가 규칙보다 1 ~ 2 mm 넓던 것)
    const S = NB.paraStyle(p.스타일), d = p.덮어씀 || {}, size = (d.크기 || S.크기) * 25.4 / 72, 행간 = d.행간 || S.행간;
    return Math.max(0, (행간 === "Auto" || 행간 == null ? size * 1.2 : 행간 * 25.4 / 72) - size);
  }
  if(p._칸 === "상자" || p._칸 === "화살표") return 0;
  const q = p._칸 === "표기상자" ? p._표기 : p, S = NB.paraStyle(q.스타일), d = q.덮어씀 || {};
  let size = (d.크기 || S.크기) * 25.4 / 72, key = NB.fontKey(d.서체 || S.서체, d.굵기 || S.굵기);
  const c0 = (q.글조각 || [])[0], o0 = (c0 && c0.덮어씀) || {};               // 첫 줄 맨 앞 큰 글 (문항 번호 14 pt) — 그 줄 기준선 · 대문자 윗선은 이 글이 정함 (엔진 줄 높이 = 가장 큰 글, frame.js lineMetrics)
  const 큰 = !o0.줄높이빼기 && o0.크기 && o0.크기 * 25.4 / 72 > size && (위쪽 ? 한줄(q) : true);   // 줄높이빼기 번호는 줄을 정하지 않음 (2026-11-23)   // 위쪽 = 마지막 줄 — 한 줄짜리일 때만 그 줄이 첫 줄
  if(큰){ size = o0.크기 * 25.4 / 72; key = NB.fontKey(o0.서체 || S.서체, o0.굵기 || S.굵기); }
  const et = NB.emTop(key), cap = (NB.F[key] || {}).캡높이 || 0.7;
  if(위쪽){ const 행간 = d.행간 || S.행간; return (행간 === "Auto" || 행간 == null ? size * 1.2 : 행간 * 25.4 / 72) - et * size; }
  return (et - cap) * size;
}
/* 단폭 = 흘림.s 에 (파일끼리 같이 씀) */                                                           // 지금 짜는 단 폭 (mm) — 한줄() 이 잼
const 한줄 = q => 상태.단폭 > 0 && measure([{...q, 덮어씀: {...q.덮어씀, 앞: 0, 뒤: 0}}], 상태.단폭) <= (+(q.덮어씀 || {}).행간 || +NB.paraStyle(q.스타일).행간 || 17) * 25.4 / 72 * 1.5;
function 간격맞추기(paras){
  const G = (((NB.컴포넌트 || {}).간격 || {}).엔진값 || {}).규칙;
  if(!G) return paras;
  for(let i = 1; i < paras.length; i++){
    const a = paras[i - 1], b = paras[i], g = G[`${a._칸}>${b._칸}`];
    if(g == null) continue;
    if(g === "행간"){ a.덮어씀 = {...a.덮어씀, 뒤: 0}; b.덮어씀 = {...b.덮어씀, 앞: 0}; continue; }   // 단락 간격 없이 행간만 (여러 주석 — SYNC 실측)
    if(g.단락뒤 != null){ a.덮어씀 = {...a.덮어씀, 뒤: g.단락뒤}; b.덮어씀 = {...b.덮어씀, 앞: 0}; continue; }   // 단락 간격 그대로 (IDML SpaceAfter — 36번 (A)·(B) 뒤)
    a.덮어씀 = {...a.덮어씀, 뒤: 0}; b.덮어씀 = {...b.덮어씀, 앞: +(g - 잣대(a, true) - 잣대(b, false)).toFixed(2)};
  }
  return paras;
}
/* CHECK = 흘림.s 에 (파일끼리 같이 씀) */                                                     // 컴포넌트/교사용_체크.json › 엔진값 (피그마에서 받은 모양 — 없으면 임시 꼴)
/* 지금문항 = 흘림.s 에 (파일끼리 같이 씀) */                                                     // 교사용 체크 기록 (검사: 체크 수 = 문항 수) — NB.체크기록 = [{문항, 자리}]
function check(자리){
  (NB.체크기록 = NB.체크기록 || []).push({문항: 상태.지금문항, 자리: 자리 || "선택지"});                                                    // 교사용 정답 체크 — 폭 0 글 속 개체라 배치는 학생용과 같음. 학생용에서는 숨김 (NB.isTeacher). 모양 = 엔진 시험용 임시 (SYNC 2.9 × 2.6 mm)
  const w = 2.9, h = 2.6;
  let d = `M-0.1 ${-1.5} L${w * 0.38 - 0.1} ${-0.2} L${w - 0.1} ${-h}`;
  if(상태.CHECK && 상태.CHECK.경로_pt){                                         // pt 경로 → mm, 아래가 줄 바닥에 오게
    const k = 25.4 / 72, H = 상태.CHECK.h_mm, Z = 상태.CHECK.자리 || {}, dx = Z.x_pt != null ? Z.x_pt * k : -0.1, dy = (Z.줄바닥위_pt || 0) * k;
    d = 상태.CHECK.경로_pt.replace(/(-?[\d.]+)[ ,]+(-?[\d.]+)/g, (m, x, y) => `${(+x * k + dx).toFixed(3)} ${(+y * k - H - dy).toFixed(3)}`);
    if(상태.CHECK.채움) return {종류: "Group", 고정: "InlinePosition", w: 0, h: 0, 항목: [{종류: "Polygon", 경로: d, 채움: 상태.CHECK.채움, 채움농도: 상태.CHECK.채움농도}]};   // 채운 체크 (디자인틀 — SYNC IDML 부품 u2ccea)
  }
  return {종류: "Group", 고정: "InlinePosition", w: 0, h: 0, 항목: [{종류: "GraphicLine", 경로: d, 선: "교사용-별색", 선굵기: 0.42}]};
}
function measure(paras, colW){
  const r = NB.layFrame({w: colW, h: 2000, 안여백: [0,0,0,0], 문단: JSON.parse(JSON.stringify(paras))}, 0, 0, {학생: true});
  return r.bottom;
}

const 글꼴 = (역할, 칸 = ["서체", "굵기", "크기", "색"]) => {           // 스타일 값을 읽어 씀 — 엔진에 서체 · 글자 크기를 박지 않음 (2026-11-17)
  const s = NB.T.단락스타일[역할] || NB.T.문자스타일[역할] || {};
  return Object.fromEntries(칸.filter(k => s[k] != null).map(k => [k, s[k]]));
};
const 글 = (부품, 칸) => { const v = 칸 ? ((부품 || {}).글 || {})[칸] : (부품 || {}).글; if(v == null) NB.경고.push(`디자인틀 글 없음: ${(부품 || {}).이름 || "?"} ${칸 || ""}`); return v ?? ""; };   // 머리 글 · 표지 글 = 디자인틀 (컴포넌트 › 글)
function 칸나눔(자연, W){                                                 // 표 칸 너비 (안내문 표 — 11/30): 다 들어가면 남는 폭을 글 폭 비율로 · 넘치면 고르게 나눈 몫보다 짧은 칸은 글 폭 그대로 두고 남은 폭을 긴 칸끼리 글 폭 비율로
  const 합 = 자연.reduce((x, y) => x + y, 0);
  if(합 <= W) return 자연.map(x => x + (W - 합) * x / 합);
  let 고정 = new Set(), 바뀜 = true;
  while(바뀜){ 바뀜 = false; const 남 = W - [...고정].reduce((a, i) => a + 자연[i], 0), 긴 = 자연.map((x, i) => i).filter(i => !고정.has(i)), 긴합 = 긴.reduce((a, i) => a + 자연[i], 0);
    for(const i of 긴) if(자연[i] <= 남 * 자연[i] / 긴합 + 0.01 || 자연[i] <= 남 / 긴.length){ if(!고정.has(i) && 자연[i] < 남 / 긴.length){ 고정.add(i); 바뀜 = true; } } }
  const 남 = W - [...고정].reduce((a, i) => a + 자연[i], 0), 긴합 = 자연.reduce((a, x, i) => 고정.has(i) ? a : a + x, 0);
  return 자연.map((x, i) => 고정.has(i) ? x : x * 남 / 긴합);
}
Object.assign(흘림, {칸나눔, CIRC, HANGUL, P, PT, blank, check, measure, plain, runs, 간격맞추기, 글, 글꼴, 잣대, 정답자리, 한줄});
})();
