/* 흘리기 · 문항 블록 — 지문 · 상자 · 화살표 · 장문 · 줄이기 · 짝 선지 · 선지 · 각주 · 문항 머리 · 묶음 — heullim.js 를 넷으로 나눔 (2026-11-20 정리 · 내용 그대로). 읽는 순서: 흘림_공통 → 흘림_문항 → 흘림_문제지 → 흘림_해설 (typeset.html) */
(function(){
const NB = window.NB, 흘림 = NB.흘림 = NB.흘림 || {s: {BOX: null, CHECK: null, 지금문항: null, 단폭: 0}}, 상태 = 흘림.s;   // S = 파일끼리 같이 쓰는 값 (상자 값 · 체크 모양 · 지금 문항 · 단 폭)
const {CIRC, HANGUL, P, PT, blank, check, measure, plain, runs, 간격맞추기, 글, 글꼴, 잣대, 정답자리, 한줄} = 흘림;
/* ---------- 문제지 블록 ---------- */
/* BOX = 흘림.s 에 (파일끼리 같이 씀) */                                                       // 컴포넌트/지문_상자.json › 엔진값 (엔진 시험용 임시 — SYNC 실측)
const 안내문차례 = 열쇠 => { const M = 상태.안내문차례 = 상태.안내문차례 || new Map(); if(!M.has(열쇠)) M.set(열쇠, M.size); return M.get(열쇠); };   // 안내문 → 회 안 차례 (같은 안내문을 다시 짜도 같은 차례 — 맞춤 사다리가 여러 번 짬)
function boxStyle(kind, 열쇠){
  const E = 상태.BOX || {}, PTMM = 25.4 / 72;
  if(kind === "편지" && E.편지){ const b = E.편지, i = b.안여백;
    const 꼴 = (b.꼴들 || []).length ? b.꼴들[((상태.회 || 1) - 1) % b.꼴들.length] : null;   // 꼴들 = 회마다 차례로 돌려 씀 (1회 = 첫 꼴 · 2회 = 둘째 … — 1차 피드백 T3-12: 01~06회 같은 꼴 안 되게). 없으면 꾸밈 하나
    return {w: b.테폭, dx: b.단왼쪽에서, 안여백: [꼴 && 꼴.안여백위 != null ? 꼴.안여백위 : i.위, i.왼, i.아래, i.오른], 선: `문제지:${b.색역할}`, 선굵기: b.선굵기_pt * PTMM, 모서리: b.모서리, 감싸기: "상자 앞뒤 (이메일 틀)", 꾸밈: 꾸밈풀기(꼴 ? 꼴.꾸밈 : b.꾸밈, b.테폭), 꼴이름: 꼴 && 꼴.이름}; }
  if(kind === "안내문" && E.안내문){ const b = E.안내문, i = b.안여백;      // 안내문 상자 — 테는 꾸밈 (접힌 모서리 다각형) · 제목 뒤 간격 (디자인틀 1차)
    const 꼴 = (b.꼴들 || []).length ? b.꼴들[(열쇠 == null ? 0 : 안내문차례(열쇠)) % b.꼴들.length] : null;   // 꼴들 = 회 안 안내문 차례대로 돌려 씀 (1차 피드백 T3-23 — 27 접힌 모서리 · 28 클립, 디자이너 master_v2 12/2)
    return {w: null, 안여백: [i.위, i.왼, i.아래, i.오른], 선: null, 선굵기: 0, 감싸기: "상자 앞뒤 (먹선 상자)", 꾸밈: 꾸밈풀기(꼴 ? 꼴.꾸밈 : b.꾸밈), 꼴이름: 꼴 && 꼴.이름, 제목뒤: b.제목뒤}; }
  const b = E.먹선;
  if(!b){ NB.warn(`지문 상자 값 없음 (컴포넌트 지문_상자 › 엔진값 › ${kind === "편지" ? "편지" : "먹선"}) — 테 없는 상자로`); return {w: null, 안여백: [0, 0, 0, 0], 선: null, 선굵기: 0, 감싸기: "상자 앞뒤 (먹선 상자)"}; }
  const i = b.안여백;
  return {w: null, 안여백: [i.위, i.왼, i.아래, i.오른], 선: `문제지:${b.색역할}`, 선굵기: (b.선굵기_pt[kind] || 0.3) * PTMM, 감싸기: "상자 앞뒤 (먹선 상자)"};
}
function 꾸밈풀기(list, w){                                             // 디자인틀 꾸밈 → 도형. 종류 '띠' = 가로 그라데이션 (멈춤 [위치 %, 먹 농도]) — 먹 농도 토큰 사이를 부드럽게 (1도: 인쇄 PDF 에서 먹 한 판, 만들기/pdf_chulgo.py)
  return (list || []).map(c => {
    if(c.종류 !== "띠") return c;
    const 그 = {그라디언트방향: c.방향, 그라디언트: c.멈춤.map(([at, k]) => [at, `문제지:회색_${k}`])}, y = c.y || 0, h = c.h, r = Math.min(c.모서리 || 0, h / 2, w / 2);
    if(c.아래모서리 === 0 && r)                                          // 위 두 모서리만 둥글게 (디자이너 주석 12/3 — 편지 상단 바 아래 모서리 직각)
      return {종류: "Polygon", 경로: `M0 ${y + h} L0 ${y + r} A${r} ${r} 0 0 1 ${r} ${y} L${w - r} ${y} A${r} ${r} 0 0 1 ${w} ${y + r} L${w} ${y + h} Z`, ...그};
    return {종류: "Rectangle", x: 0, y, w, h, 모서리: c.모서리, ...그};
  });   /* 수능 파이널: 방향 (세로 = 위 → 아래, IDML GradientFillAngle −90) · 모서리 (2026-11-23) */
}
function 화살표칸(colW){ const p = 화살표칸0(colW); if(p) p._칸 = "화살표"; return p; }
function 화살표칸0(colW){                                                 // 요약문 상자 앞 화살표 칸 (디자인틀 1차 40번 — 칸 높이 · 화살표 경로)
  const A = (상태.BOX || {}).화살표; if(!A) return null;
  return P("상자 앞뒤 (먹선 상자)", [{개체: {부품: "지문_상자.요약문", 종류: "Group", 고정: "InlinePosition", w: colW, h: A.칸높이, 항목: [{종류: "Polygon", 경로: A.경로, 채움: "문제지:먹",
    x: 0, y: 0, _옮김: [(colW - A.w) / 2, (A.칸높이 - A.h) / 2]}].map(c => ({...c, 경로: c.경로.replace(/(-?[\d.]+) (-?[\d.]+)/g, (m, x, y) => `${(+x + c._옮김[0]).toFixed(3)} ${(+y + c._옮김[1]).toFixed(3)}`)}))}}], {앞: 0, 뒤: 0}); 
}
function 안내표(p, W){                                                  // 안내문 표 — 원고 <table> (첫 행 <th> = 머리행). 값 = 디자인틀 › 지문_상자 › 안내문 › 표 (디자이너 값 받기 전 임시)
  const T = ((상태.BOX || {}).안내문 || {}).표 || {}, ins = T.칸여백 ?? 1, insV = T.칸여백세로 ?? ins, st = T.글역할 || "안내문 본문";
  const 선 = {색: T.선 || "문제지:먹", 굵기: (T.선굵기_pt ?? 0.4) * PT}, rows = p.rows || [], n = Math.max(0, ...rows.map(r => r.length));
  if(!n) return Object.assign(P(st, runs(p.runs || [], "문제지")), {_칸: "지문"});
  const a = NB.attrs(NB.paraStyle(st), null, null, {});
  const 자연 = [...Array(n).keys()].map(c => Math.max(T.최소칸 ?? 8, ...rows.map(r => r[c] ? NB.width(plain(r[c]), a) * PT + 2 * ins + 2 : 0)));   // + 2 mm = 글 폭 잼 어긋남 · 글자 끝 여유 (12/3 샘플 — 칸 선에 글이 붙음)
  const 합 = 자연.reduce((x, y) => x + y, 0);
  const 칸너비 = 흘림.칸나눔(자연, W);   // 남으면 글 폭 비율로 늘림 · 모자라면 짧은 칸은 글 폭 그대로, 긴 칸만 줄여 줄바꿈
  const 칸들 = [], 줄높이 = [];
  rows.forEach((r, ri) => {
    const 머리 = p.머리 && ri === 0; let h = T.최소줄높이 || 0;
    for(let ci = 0; ci < n; ci++){
      const 문단 = [P(st, runs(r[ci] || [], "문제지"), {정렬: "CenterAlign", 첫줄: 0, 왼쪽: 0, 앞: 0, 뒤: 0, ...(머리 && T.머리굵기 ? {굵기: T.머리굵기} : {})})];
      h = Math.max(h, 2 * insV + measure(문단, 칸너비[ci] - 2 * ins));   // 위아래 = 칸여백세로 (평가원 줄 높이 비율 — 12/2) · 좌우 = 칸여백
      칸들.push({칸: ci, 줄: ri, 채움: 머리 ? T.머리면 || null : null, 문단, 안여백: [insV, ins, insV, ins], 세로맞춤: "CenterAlign", 선: {위: 선, 아래: 선, 왼: 선, 오른: 선}});
    }
    줄높이.push(h);
  });
  const t = {부품: "지문_상자.안내문표", 종류: "표", 고정: "InlinePosition", 칸너비, 줄높이, 칸들, w: W, h: 줄높이.reduce((x, y) => x + y, 0)};
  return Object.assign(P(st, [{개체: t}], {행간: "Auto", 첫줄: 0, 왼쪽: 0, 정렬: "LeftAlign", 앞: T.앞 ?? 1.5, 뒤: T.뒤 ?? 1.5}), {_칸: "상자"});
}
function passageParas(list, colW, 표){
  const out = [];
  let i = 0;
  if(list.length && list[0].kind === "제목" && (상태.BOX || {}).안내문 && !list.some(p => p.box)){   // 안내문 (제목 + 글) — 디자인틀에 안내문 상자가 있으면 통째로 상자 안
    const S = boxStyle("안내문", plain(list[0].runs));                    // 열쇠 = 안내문 제목
    const A = 상태.BOX.안내문, 글머리 = new RegExp(`^([${A.글머리 || "∙•"}]\\s*)`);
    const 안W = colW - (Array.isArray(S.안여백) ? S.안여백[1] + S.안여백[3] : 0);   // 상자 안 글 폭
    const paras = list.map((p, k) => {
      if(p.kind === "표") return 안내표(p, 안W);                           // 안내문 표 (원고 <table>, 11/30)
      let rs = p.runs;
      const m = p.kind !== "제목" && A.글머리 && plain(rs).match(글머리);
      if(m){ rs = JSON.parse(JSON.stringify(rs)); rs[0].text = rs[0].text.slice(m[1].length); const 점 = [...m[1]].map(ch => (A.글머리바꿈 || {})[ch] || ch).join(""); rs = [{text: 점}, {here: true}, ...rs]; }   /* 수능 파이널: 글머리바꿈 (디자인틀 — 원고 ∙ → 마스터 •, 2026-11-23 동료 검수) */   // 글머리 뒤 여기까지 들여쓰기 (readme 4-4)
      const q = P(p.kind === "제목" ? "영어 제목" : (A.글역할 || "영어 본문"), runs(rs, "문제지", {체크: 표, 굵게: true}));   // 소제목 (원고 <b>) 굵게 — IDML 안내문 소제목 FontStyle Bold
      if(!k) q.덮어씀.뒤 = S.제목뒤;
      if(k === 1 && A.첫단락뒤 != null) q.덮어씀.뒤 = A.첫단락뒤;          // 안내글 뒤 정보글 앞 2 mm (메모 u14c9)
      if(k > 1 && A.소제목앞 != null && p.runs.some(r => (r.text || '').trim()) && p.runs.every(r => !(r.text || '').trim() || r.b)) q.덮어씀.앞 = Math.max(q.덮어씀.앞 || 0, A.소제목앞 - (list[k - 1].kind === "표" ? ((A.표 || {}).뒤 ?? 1.5) : k - 1 === 1 ? (A.첫단락뒤 || 0) : 0));   // 소제목 (원고 <b> 만 있는 단락 — Event Details · Courses …) 앞 간격 — 앞 항목 글과 띄움 (1차 수정 피드백 T4-07, 12/8). 앞 단락에 이미 뒤 간격 (표 뒤 · 첫단락뒤) 이 있으면 그만큼 덜
      return q; });
    return [Object.assign(P(S.감싸기, [{개체: {부품: "지문_상자.안내문", 종류: "TextFrame", 고정: "InlinePosition", w: colW, h: null, 안여백: S.안여백, 꾸밈: S.꾸밈, 문단: paras}}]), {_칸: "상자"})];   /* 수능 파이널: 부품 표시 */
  }
  const one = p => {
    const k = p.kind;
    const st = k === "제목" ? "영어 제목" : k === "들여쓰기" ? "영어 들여쓰기 뒤0" : "영어 본문";
    const rs = p.runs || [], 순 = rs.length > 1 && rs[1].here && /^\([A-E]\)\s+$/.test(rs[0].text || "") && (NB.paraStyle(st).탭 || []).length;
    if(순){                                                            // 순서 문항 (A)~(C) 단락 — '(A)' 탭 + 여기까지 들여쓰기 (탭 자리 = 스타일 탭, 디자인틀 1차 7.5 mm)
      const q = runs([{text: rs[0].text.trim()}, {tab: true}, ...rs.slice(1)], "문제지", {체크: 표});
      return Object.assign(P(st, q), {_칸: "순서"});
    }
    return Object.assign(P(st, runs(rs, "문제지", {체크: 표}), k === "가운데" || k === "표지" ? {정렬: "CenterAlign"} : {}), {_칸: "지문"});   // _칸 = 간격 규칙용 문단 갈래
  };
  if((((상태.BOX || {}).먹선) || {}).요약문_지문상자 && list.some(p => p.box === "요약문") && list.some(p => !p.box))   // 요약문 문항 지문 = 상자 (IDML 40번)
    list = list.map(p => p.box ? p : {...p, box: "지문", box_id: "요약문앞"});
  while(i < list.length){
    const p = list[i];
    if(p.box && p.box_id != null){
      const grp = [];
      while(i < list.length && list[i].box === p.box && list[i].box_id === p.box_id) grp.push(list[i++]);
      const S = boxStyle(p.box);
      if(p.box === "요약문"){ const a = 화살표칸(colW); if(a) out.push(a); }
      const fr = {부품: p.box === "요약문" ? "지문_상자.요약문" : "지문_상자", 부품변형: p.box === "편지" ? "편지" : p.box === "요약문" ? null : "먹선", 종류: "TextFrame", 고정: "InlinePosition", w: S.w || colW, h: null, 안여백: S.안여백, 선: S.선, 선굵기: S.선굵기, 문단: grp.map(one).map(q => ((((상태.BOX || {}).먹선) || {}).첫줄없음 || []).includes(p.box) ? {...q, 덮어씀: {...q.덮어씀, 첫줄: 0}} : q)};   // 상자 안 첫 줄 들여쓰기 없음 = 디자인틀 › 지문_상자 › 먹선 › 첫줄없음 (1차 피드백 T3-32 · T3-34 — 평가원 38 · 39 · 40 상자 꼴)
      const 띄 = (((상태.BOX || {})[p.box] || {}).단락띄움);                   // 편지: 첫 문단 뒤 · 맺음말 앞 띄움 (디자인틀 › 지문_상자 › 편지 › 단락띄움 — IDML readme 6-2)
      if(띄 && fr.문단.length > 2){
        fr.문단[0].덮어씀 = {...fr.문단[0].덮어씀, 뒤: 띄.첫문단뒤};
        const t = grp.map(q => plain(q.runs).trim()), m = t.map((x, k) => k > 1 && x.length < 40 && /,$/.test(x) ? k : -1).filter(k => k > 0).pop();
        if(m) fr.문단[m].덮어씀 = {...fr.문단[m].덮어씀, 앞: 띄.맺음말앞};
      }
      if(S.꾸밈 && S.꾸밈.length) fr.꾸밈 = S.꾸밈;   // 상자 속 지문도 같은 표 (one 이 runs 에 넘김)
      if(S.모서리) fr.모서리 = S.모서리;
      out.push(Object.assign(P(S.감싸기, S.dx ? [{글: "\u2009", 덮어씀: {자간: 0}}, {개체: fr}] : [{개체: fr}]), {_칸: "상자"}));
    } else { out.push(one(p)); i++; }
  }
  return out;
}
/* 간격 규칙 (디자인틀 › 간격 › 엔진값 — IDML readme 6장 G1~G14). 글자 기준: 위가 글이면 마지막 줄 기준선, 아래가 글이면 첫 줄 대문자 윗선, 상자는 선.
   다음 문단 위 = 앞 줄 위 + 행간 이라 → 앞(아래) = 규칙 − (행간 − 기준선) − (기준선 − 대문자 윗선). 대문자 윗선 = 서체 파일 OS/2 (만들기/template_build.py 캡높이) */
function longParas(list, colW){                                       // 장문 지문 (묶음 41~42 · 43~45) — 디자인틀 › 지문_상자 › 엔진값 › 장문 이 있으면 상자 안 · (A)~(D) 는 가운데 표기 + 따로 상자 (디자인틀 1차)
  const L = ((((NB.컴포넌트 || {}).지문_상자 || {}).엔진값) || {}).장문;
  if(!L || !L.상자 || !(list || []).length) return passageParas(list || [], colW);
  const S = boxStyle("지문"), 표기 = /^\s*\(([A-E])\)\s*/;
  const 틀 = paras => ({종류: "TextFrame", 고정: "InlinePosition", w: colW, h: null, 안여백: S.안여백, 선: S.선, 선굵기: S.선굵기, 문단: paras});
  const box = paras => Object.assign(P(S.감싸기, [{개체: 틀(paras)}], L.상자간격 || {}), {_칸: "상자"});
  const para = rs => P(L.글역할 || "영어 들여쓰기 뒤0", runs(rs, "문제지"));
  if(L.표기나눔 !== false && list.length > 1 && list.every(p => 표기.test(plain(p.runs)))) return list.flatMap(p => {   // 표기나눔 false = 상자 하나 · 표기는 글 앞
    const rs = JSON.parse(JSON.stringify(p.runs)), m = plain(rs).match(표기);
    rs[0].text = (rs[0].text || "").replace(표기, "");
    while(rs.length > 1 && !rs[0].text && !rs[0].here && !rs[0].tab) rs.shift();
    if(rs[0] && rs[0].here) rs.shift();                                 // '(A) ' 뒤 여기까지 들여쓰기 표시 — 표기를 따로 뺐으니 필요 없음 (상자 글은 첫 줄 들여쓰기, IDML body_지문_첫줄들여쓰기)
    const 표 = Object.assign(P(L.표기역할 || "요약문 (A)(B)", [{글: `(${m[1]})`}], {정렬: "CenterAlign", ...(L.표기간격 || {})}), {_칸: "표기"});
    const 안 = 간격맞추기([표, Object.assign(P("영어 본문", [{개체: 틀([para(rs)])}], {앞: 0, 뒤: 0, 첫줄: 0}), {_칸: "상자"})]);
    return [Object.assign(P(S.감싸기, [{개체: {부품: "지문_상자", 부품변형: "장문 표기", 종류: "TextFrame", 고정: "InlinePosition", w: colW, h: null, 안여백: [0, 0, 0, 0], 문단: 안}}], L.상자간격 || {}), {_칸: "표기상자", _표기: 표})];   // 표기 + 상자를 한 덩이로 (단 끝에 표기만 남지 않게)
  });
  return [box(list.map(p => para(p.runs)))];
}
function 줄이기(p, colW, 역할){                                         // 한 줄에 조금 넘치면 단계마다 줄여 한 줄로 (디자인틀 › 줄이기 — IDML 메모 u251e 선지 · u1288 발문). 다 안 되면 그대로 두 줄
  const steps = ((((NB.컴포넌트 || {}).줄이기) || {}).엔진값 || {})[역할]; if(!steps) return p;
  const lead = (+NB.paraStyle(p.스타일).행간 || 17) * 25.4 / 72, n = q => Math.round(measure([{...q, 덮어씀: {...q.덮어씀, 앞: 0, 뒤: 0}}], colW) / lead);
  if(n(p) !== 2) return p;
  const 한도 = ((((NB.컴포넌트 || {}).줄이기) || {}).엔진값 || {}).넘침글자 || {};   // 넘친 글자가 많으면 두 줄 그대로 (IDML 메모 u1288 — 발문 3글자 이상)
  if(한도[역할] != null){
    const L = NB.compose(p, colW / NB.MM).lines, 끝 = L[L.length - 1].items.map(b => b.segs ? b.segs.map(s => s.t).join("") : "").join("").replace(/[\s\p{P}]/gu, "");   // 글자만 셈 — 빈칸 · 문장부호 (? . , [ ]) 는 빼고 (2026-11-19)
    if([...끝].length > 한도[역할]) return p;
  }
  for(const st of steps){ const q = {...p, 덮어씀: {...p.덮어씀, ...st}}; if(n(q) === 1) return q; }
  return p;
}
function 짝선지(ch, items, st, a, colW, C, 원고머리){                            // 선지가 모두 'A …… B' 이고 1열일 때 — A ⇥ …… ⇥ B (탭으로 B 열 맞춤) + 머리 (A) (B) 를 각 열 가운데 (2026-11-19)
  const Z = C.짝, 이음 = Z.이음 || "……", 짝들 = ch.map(c => plain(c.runs).split(이음).map(x => x.trim()));
  if(짝들.some(x => x.length !== 2 || !x[0] || !x[1])) return null;
  const 둘 = C["2열"], wmax = Math.max(...ch.map(c => NB.width(CIRC[0] + " " + plain(c.runs), a))) * PT;
  if(둘 && 2 * wmax + (둘.최소단간격 ?? 둘.단간격) <= colW && (둘.비율 == null || wmax <= 둘.비율 * colW)) return null;   // 2열에 들면 예전대로 (메모 u23f4)
  const 번폭 = it => { const k = it.findIndex(x => typeof x.글 === "string" && / $/.test(x.글)); return it.slice(0, k + 1).filter(x => typeof x.글 === "string").reduce((w, x) => w + NB.width(x.글, NB.attrs(NB.paraStyle(st), null, null, x.덮어씀 || {})), 0) * PT; };
  const 번끝 = Math.max(...items.map(번폭)), A끝 = 번끝 + Math.max(...짝들.map(x => NB.width(x[0], a))) * PT;
  const 탭1 = Math.max(Z.이음탭최소 ?? 24, A끝 + (Z.이음앞여유 ?? 2)), 탭2 = 탭1 + (Z.뒤탭거리 ?? 9), B폭 = Math.max(...짝들.map(x => NB.width(x[1], a))) * PT;
  if(탭2 + B폭 > colW) return null;
  const 탭 = xs => ({탭: xs.map(x => ({자리: +x.toFixed(2), 정렬: "LeftAlign"}))}), out = [];
  const 머리 = 원고머리 ? plain(원고머리).trim().split(/\s+/).filter(Boolean) : Z.머리;   // 원고 머리 '(A)  (B)' → 두 낱말 (2026-11-19 — 전엔 원고 머리가 있으면 왼쪽 8.6 mm 에 그대로)
  if(원고머리 && (!머리 || 머리.length !== 2)) return null;
  if(머리){                                                              // 머리 (A) (B) — 열 가운데 (가운데 탭이 없어 글 폭 반만큼 앞 왼쪽 탭)
    const [hA, hB] = 머리, wA = NB.width(hA, a) * PT, wB = NB.width(hB, a) * PT;
    const xA = (번끝 + A끝) / 2 - wA / 2, xB = 탭2 + B폭 / 2 - wB / 2;
    out.push(Object.assign(P(st, [{글: "\t" + hA + "\t" + hB}], {...탭([xA, xB]), 뒤: Z.머리뒤 || 0}), {_머리: true}));
  }
  items.forEach((it, k) => {
    const n = it.findIndex(x => typeof x.글 === "string" && / $/.test(x.글));
    const 보임 = Z.보임 ? {글: Z.보임, 덮어씀: 글꼴(Z.보임역할 || st, ["서체", "굵기"])} : {글: 이음};   // 보이는 이음 = 디자인틀 › 선지_칸 › 짝 › 보임 (1차 피드백 T3-36: 「⋯⋯」 가운데 높이 — 평가원 꼴, 원고는 「……」 그대로)
    out.push(P(st, [...it.slice(0, n + 1), {글: 짝들[k][0] + "\t"}, 보임, {글: "\t" + 짝들[k][1]}], 탭([탭1, 탭2])));
  });
  return out;
}
function choiceParas(o, colW){ const out = choiceParas0(o, colW); out.forEach(p => p._칸 = "선지"); return out; }
const 순서대시 = s => s.replace(/(\([A-E]\))\s*-\s*(?=\()/g, "$1 \u2013 ");   // 순서 선지 「(A) - (C) - (B)」 하이픈 → 엔 대시 (평가원 꼴 · 1차 피드백 T3-31 · T3-38) — 원고는 그대로
function choiceParas0(o, colW){
  const ch = (o.choices || []).map(c => ({...c, runs: (c.runs || []).map(r => typeof r.text === "string" ? {...r, text: 순서대시(r.text)} : r)}));
  if(!ch.length) return [];
  const out = [];
  const kor = ch.some(c => HANGUL.test(plain(c.runs)));
  const st = kor ? "선택지 한글" : "선택지 영어";
  const 번 = ((((NB.컴포넌트 || {}).선지_칸 || {}).엔진값) || {}).번호역할;   // 선지 번호 서식 (디자인틀 › 선지_칸 › 번호역할 — 1차: '원문자' = 나눔명조)
  const items = ch.map(c => [...(c.label === o.answer ? [{개체: check()}] : []), ...(번 ? [{글: CIRC[c.label - 1], 덮어씀: 글꼴(번, ["서체", "굵기", "크기", "장평", "자간"])}, {글: " "}] : [{글: CIRC[c.label - 1] + " "}]), ...runs(c.runs, "문제지")]);
  const a = NB.attrs(NB.paraStyle(st), null, null, {});
  const wmax = Math.max(...ch.map(c => NB.width(CIRC[0] + " " + plain(c.runs), a))) * PT;   // mm
  const C = (((NB.컴포넌트 || {}).선지_칸 || {}).엔진값);
  const 짝 = C && C.짝 ? 짝선지(ch, items, st, a, colW, C, o.choice_head) : null;   // (A)(B) 짝 선지 — 머리 + B 열 맞춤 (IDML 40번 · 메모 u2411) — 원고에 머리가 있으면 그 글로
  if(짝) return [...out, ...짝];
  if(o.choice_head) out.push(P("선택지 영어", runs(o.choice_head, "문제지"), {왼쪽: 8.6, 첫줄: 0}));   // 짝 선지가 아닌 머리 — 예전대로
  if(C){                                                              // 선지 칸 나누기 (디자인틀 › 선지_칸): 가장 긴 선지가 칸 하나에 들면 그 열 — 5열 → 2열 → 1열
    const 다섯 = C["5열"], 둘 = C["2열"], 탭 = xs => ({탭: xs.map(x => ({자리: +x.toFixed(2), 정렬: "LeftAlign"}))});
    const w5 = 다섯 ? (colW - 4 * 다섯.단간격) / 5 : 0;
    const 비 = (k, w) => k.비율 == null || w <= k.비율 * colW;            // 열 기준 (단 폭에 견준 비율 — 디자인틀, 1차 = 쎄듀 실측)
    if(다섯 && !o.choice_head && wmax <= w5 && 비(다섯, wmax)){
      const r = []; items.forEach((it, k) => { if(k) r.push({글: "\t"}); r.push(...it); });
      out.push(P(st, r, 탭([1, 2, 3, 4].map(k => k * (w5 + 다섯.단간격)))));
    } else if(둘 && !o.choice_head && 2 * wmax + (둘.최소단간격 ?? 둘.단간격) <= colW && 비(둘, wmax)){
      const g = Math.min(둘.단간격, colW - 2 * wmax);
      for(let k = 0; k < items.length; k += 2) out.push(P(st, items[k + 1] ? [...items[k], {글: "\t"}, ...items[k + 1]] : items[k], 탭([(colW + g) / 2])));
    } else for(const it of items){                                      // 1열 — 두 줄이 되면 둘째 줄은 번호 뒤에 맞춤 (IDML 21번 선지 '여기까지 들여쓰기')
      const k = it.findIndex(x => typeof x.글 === "string" && / $/.test(x.글));
      out.push(줄이기(P(st, k >= 0 ? [...it.slice(0, k + 1), {글: "\u0007"}, ...it.slice(k + 1)] : it), colW, st));
    }
    return out;
  }
  if(wmax < colW / 5 - 1){                                            // 아주 짧으면 한 줄에 다섯 — (a)~(e)
    const r = []; items.forEach((it, k) => { if(k) r.push({글: "  "}); r.push(...it); });
    out.push(P(st, r));
  } else if(!o.choice_head && wmax < 둘째탭(st) - 4.3 - 1){             // 반 단에 들어가면 두 개씩 — 둘째 칸 = 선택지 스타일 탭 (SYNC 44.75 · 디자인틀 1차 46.75)
    for(let k = 0; k < items.length; k += 2) out.push(P(st, items[k + 1] ? [...items[k], {글: "\t"}, ...items[k + 1]] : items[k]));
  } else for(const it of items) out.push(줄이기(P(st, it), colW, st));
  return out;
}
const 둘째탭 = st => ((NB.paraStyle(st).탭 || []).map(t => t.자리).find(x => x > 20)) ?? 44.75;
function footParas(fs0){
  const fs = (fs0 || []).map((f, k) => { let 됨 = false; return (f || []).map(r => !됨 && typeof r.text === "string" && /^\s*\*+/.test(r.text) ? (됨 = true, {...r, text: r.text.replace(/^(\s*)\*+/, "$1" + "*".repeat(k + 1))}) : r); });   // 주석 기호 차례대로 * · ** · *** (평가원 꼴 · 1차 피드백 T3-27) — 원고는 * 하나
  const one = f => runs(f, "문제지", {한글덮어씀: 글꼴("주석 한글", ["서체", "굵기", "크기", "장평", "자간"])});
  const Z = (((NB.컴포넌트 || {}).주석 || {}).엔진값) || {};
  if(Z.여럿 === "한 줄" && (fs || []).length > 1){                       // 여러 주석 = 한 줄에 나란히 (디자인틀 › 주석 — 1차: 평가원 꼴) · 주석 하나는 통째로
    const r = [];
    const a = NB.attrs(NB.paraStyle("주석 영어"), null, null, {});
    fs.forEach((f, k) => {
      if(k) r.push({글: Z.사이 || " ", 덮어씀: {끝비움: true}});
      const q = one(f), 긴 = 상태.단폭 > 0 && NB.width(q.map(x => x.글 || "").join(""), a) * PT > 상태.단폭;   // 한 줄보다 긴 주석은 제 안에서 나눔
      r.push(...q.map(x => x.글 != null && !긴 ? {...x, 덮어씀: {...(x.덮어씀 || {}), 줄바꿈안함: true}} : x));   // 주석 하나 = 통째로 (줄바꿈 안 함)
    });
    return [Object.assign(P("주석 영어", r, {덩이: "이어"}), {_칸: "주석"})];
  }
  return (fs || []).map(f => Object.assign(P("주석 영어", one(f)), {_칸: "주석"}));
}
const 배점 = () => [{글: " ", 덮어씀: 글꼴("배점", ["크기"])}, {글: "[3점]", 덮어씀: {...글꼴("배점", ["크기"]), 줄바꿈안함: true}}];   // '[3점]' 은 한 덩이 (줄 끝에서 안 나눔)
function headPara(o, colW){
  const num = {글: String(o.q_number) + ((((NB.컴포넌트 || {}).문항_번호 || {}).엔진값 || {}).뒤글 || ""), 덮어씀: {...글꼴("문항 번호", ["서체", "굵기", "크기", "색", "장평", "자간"]), 문항: o.q_number, ...(((((NB.컴포넌트 || {}).문항_번호 || {}).엔진값 || {}).줄높이빼기 && plain(o.stem).trim()) ? {줄높이빼기: true} : {})}};   /* 수능 파이널: 줄높이빼기 = 디자인틀 › 문항_번호 (발문 줄 사이 = 행간, 2026-11-23) */   // 문항 = 번호 글에 data-q (권 편집기가 문항 자리를 찾음)   // 뒤글 = 디자인틀 (1차 '18.')
  const pts = o.points === 3 ? 배점() : [];
  if(!plain(o.stem).trim()) return Object.assign(P("문항 번호", [num]), {_칸: "번호만"});
  const 영 = 글꼴("지시문 영어", ["서체", "굵기", "크기", "자간", "장평"]);
  return Object.assign(줄이기(P("지시문", [num, {글: "\t\u0007"}, ...runs(o.stem, "문제지", Object.keys(영).length ? {영어덮어씀: 영} : {}), ...pts]), colW, "지시문"), {_칸: "발문"});
}
function groupHead(g){
  return Object.assign(P("묶음 지시문", [{글: `[${g.from}~${g.to}] `, 덮어씀: 글꼴("묶음 번호")}, ...runs(g.stem, "문제지")]), {_칸: "묶음"});
}
function itemBlock(o, colW, BB){
  상태.지금문항 = o.q_number;
  const paras = [headPara(o, colW)];
  if(o.figure && o.figure.src) paras.push(P("영어 본문", [{개체: {종류: "Rectangle", 고정: "InlinePosition", w: o.figure.w, h: o.figure.h, 그림: "../_work/원고/" + o.figure.src}}], {뒤: 2}));
  else if(o.figure && (((NB.컴포넌트.도표_자리 || {}).엔진값) || {}).가안){   // 그림 파일 없음 + 디자인틀 가안 도표 (2026-11-19 — 1차 시연: 동료 IDML 도표, 원고 도표 아님)
    const G = NB.컴포넌트.도표_자리.엔진값.가안, w = Math.min(colW, G.폭), h = G.높이 * w / G.폭;
    NB.경고.push(`${o.q_number}번 도표 = 가안 (디자인틀 동료 시안 도표 — 원고 도표 아님, ${o.figure.원고_이미지 || "그림"} 기다림)`);
    paras.push(P("영어 본문", [{개체: {부품: "도표_자리", 종류: "Rectangle", 고정: "InlinePosition", w, h, 그림: "../_work/원고/" + G.그림}}], {뒤: 2}));
  }
  else if(o.figure){                                                   // 그림 파일 없음 (샘플 원고 25번) — 그림 자리만: 테 + '도표 자리' (컴포넌트 도표_자리 받을 자리)
    const Z = ((NB.컴포넌트.도표_자리 || {}).엔진값) || {}, f = {...o.figure, ...(Z.높이 ? {w: Z.폭 === "단" || Z.폭 == null ? colW : Z.폭, h: Z.높이} : {})};   // 그림 자리 크기 = 디자인틀 (1차: IDML 도표 틀 88.5 × 87)
    NB.경고.push(`${o.q_number}번 도표 그림 없음 (${f.원고_이미지 || "파일 이름 없음"}) — 그림 자리만`);
    paras.push(P("영어 본문", [{개체: {부품: "도표_자리", 종류: "Group", 고정: "InlinePosition", w: f.w, h: f.h, 항목: [
      {종류: "Rectangle", x: 0, y: 0, w: f.w, h: f.h, 선: "문제지:회색_60", 선굵기: 0.25 * PT},
      {종류: "TextFrame", x: 0, y: f.h / 2 - 3, w: f.w, h: 6, 안여백: [0,0,0,0], 문단: [P("하시라 글", [{글: (NB.컴포넌트.도표_자리 || {}).빈자리글 || ""}], {정렬: "CenterAlign", 색: "문제지:회색_60"})]}]}}], {뒤: 2}));
  }
  if(o.figure) paras[paras.length - 1]._칸 = "상자";                    // 도표 (그림 · 자리) = 간격 규칙에서 선
  const 표 = !(o.choices || []).length && o.answer >= 1 && o.answer <= 5 ? {글자: CIRC[o.answer - 1], 됨: false} : null;
  const BZ = ((((NB.컴포넌트 || {}).빈칸_밑줄 || {}).엔진값) || {}).긴빈칸;   // 긴 빈칸 (32~34 꼴) 길이 = 디자인틀 › 빈칸_밑줄 › 긴빈칸 (1차 피드백 T3-29 — 27학년도 수능 8 · 9 cm ÷ 단 폭)
  if(BZ){ const a = NB.attrs(NB.paraStyle("선택지 영어"), null, null, {}), 선지폭 = Math.max(0, ...(o.choices || []).map(c => NB.width(plain(c.runs), a) * PT)); 상태.빈칸늘림 = mm => mm < BZ.기준 ? mm : Math.max(mm, colW * BZ.최소비율, Math.min(선지폭 + BZ.선지여유, colW * BZ.최대비율)); }
  const 지문들 = passageParas(o.passage, colW, 표);
  상태.빈칸늘림 = null;
  if(o.points === 3 && !plain(o.stem).trim()){                       /* 수능 파이널: 발문 없는 묶음 문항 (33 · 34) — [3점] 은 지문 끝 (발문이 있으면 발문 끝 — headPara). 2026-11-23 동료 검수 PDF 5쪽 · 평가원 꼴. 전엔 선지 끝 */
    let 끝 = 지문들[지문들.length - 1];
    while(끝){ const 상자 = (끝.글조각 || []).map(g => g.개체).find(x => x && x.문단 && x.문단.length); if(!상자) break; 끝 = 상자.문단[상자.문단.length - 1]; }   // 상자 지문이면 상자 안 마지막 단락
    if(끝) 끝.글조각.push(...배점()); else NB.경고.push(`${o.q_number}번 [3점] 자리 없음 — 지문 없음`);
  }
  const 화 = (((상태.BOX || {}).먹선) || {}).요약문_주석앞 ? 지문들.findIndex(q => q._칸 === "화살표") : -1;   // 요약문 문항 주석 = 지문 상자 오른쪽 아래 (화살표 앞) — 디자인틀 › 지문_상자 › 먹선 › 요약문_주석앞 (1차 피드백 T3-33 · 평가원 40번)
  if(화 > 0) paras.push(...지문들.slice(0, 화), ...footParas(o.footnotes), ...지문들.slice(화), ...choiceParas(o, colW));
  else paras.push(...지문들, ...footParas(o.footnotes), ...choiceParas(o, colW));
  if(표 && !표.됨) NB.경고.push(`${o.q_number}번 교사용 체크 자리 없음 — 지문에 정답 원문자 ${표.글자} 없음`);
  return paras;
}

Object.assign(흘림, {boxStyle, choiceParas, choiceParas0, footParas, groupHead, headPara, itemBlock, longParas, passageParas, 꾸밈풀기, 둘째탭, 배점, 줄이기, 짝선지, 화살표칸, 화살표칸0});
})();
