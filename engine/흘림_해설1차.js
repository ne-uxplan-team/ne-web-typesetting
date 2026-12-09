/* 흘리기 · 해설 1차 마스터 (master_v1_ans, 2026-11-20) — 디자인틀 › 해설 › 컴포넌트/해설_세트 가 있을 때만 (없으면 흘림_해설.js 옛 흘리기).
   값은 모두 디자인틀에서 (해설_세트 › 엔진값 · 스타일.json · 색.json) — 이 파일에 서체 · 크기 · 색 · 칩 이름 없음.
   한 회 = 글 하나 (문항 세트 → 머리 · 라벨 · 부품) 를 2단으로 이어 흘림. 머리 · 라벨은 다음 글 첫 줄과 붙임 (frame.js '붙임'), 표 · 상자는 한 줄 (안 나뉨).
   간격 = 해설_세트 › 간격 (글자 기준 — readme 6-1 J1~J11), 잣대는 흘림_공통 (문제지 간격과 같은 셈). 읽는 순서: 흘림_공통 → 문항 → 문제지 → 해설 → 해설1차 */
(function(){
const NB = window.NB, 흘림 = NB.흘림, MM = 25.4 / 72;
const {P: P0, CIRC, 잣대} = 흘림;
/* 수능 파이널: 나눔이 붙이는 본문 문자 스타일 (answer_본문_한글 · 원문자 — 행간 13) 은 단락 행간을 따름. 디자이너 IDML 은 본문 밖 (오답 분석 표 · 선지 해석) 원문자에 문자 스타일이 없어 단락 행간 그대로 —
   전엔 오답 표 ① 줄만 13 pt 로 첫 줄이 0.71 mm 넓었음 (인쇄 PDF 21번 3.88 ↔ 엔진 4.59, 2026-11-23) */
const P = (스타일, 글조각, 덮어씀) => {
  const 단 = (덮어씀 && 덮어씀.행간) || (NB.T.단락스타일[스타일] || {}).행간, 문행 = g => ((NB.T.문자스타일[g.문자스타일] || {}).행간);
  if(단 && 단 !== "Auto") 글조각 = 글조각.map(g => g && g.문자스타일 && 문행(g) != null && 문행(g) !== 단 && !(g.덮어씀 && g.덮어씀.행간) ? {...g, 덮어씀: {...(g.덮어씀 || {}), 행간: 단}} : g);
  return P0(스타일, 글조각, 덮어씀);
};
const 옛 = NB.흘리기_해설;
NB.흘리기_해설 = function(BB, J, opt){
  const K = (((opt.컴포넌트 || {}).해설_세트) || {}).엔진값;
  if(!K) return 옛(BB, J, opt);
  return 새(BB, J, opt, K);
};

function 새(BB, J, opt, K){
  NB.컴포넌트 = opt.컴포넌트;
  const H = J.해설, R = K.스타일, GR = K.글역할, warns = [], colW = H.단.폭, gap = H.단.간격;
  const G = K.간격;
  흘림.s.단폭 = colW;
  const 색 = r => `해설:${r}`, pt = v => v * MM;
  const 문자 = n => NB.T.문자스타일[n] || {};

  /* ---- 글 조각 → 한글 · 영어/숫자 · 원문자 나눔 (readme 7-1 영문 혼용 — 한글 8 · 영어 8.5 Inter, 따옴표 ‘ ’ “ ” 는 한글) ---- */
  const ENG = /([A-Za-z0-9À-ÖØ-öø-ɏ](?:[A-Za-z0-9À-ÖØ-öø-ɏ'.,:;!?%&$\/\-–()\[\]{}+=* ]*[A-Za-z0-9À-ÖØ-öø-ɏ'.)\]}%!?])?)/;   // À–ɏ (악센트 라틴 — José Limón 의 ó · é) 도 영어 (1차 수정 피드백 H4-13, 12/8 — 전엔 그 글자만 한글 서체라 깨져 보임)
  function 나눔(text, k){                                              // k = {굵게, 기울임, 형광, 밑줄, 한글역할}
    const out = [];
    const 한 = k.한글역할 || GR.한글;
    const hrole = k.형광 ? (k.굵게 ? GR.한글_굵게_형광 : GR.한글_형광) : k.굵게 ? GR.한글_굵게 : k.밑줄 ? GR.한글_밑줄 : 한;
    const erole = k.형광 ? GR.영어_형광 : k.굵게 ? GR.영어_굵게 : k.기울임 ? GR.영어_기울임 : GR.영어;
    const 밑 = k.밑줄 && !k.형광 ? (({밑줄, 밑줄굵기, 밑줄위치, 밑줄색}) => ({밑줄, 밑줄굵기, 밑줄위치, ...(밑줄색 ? {밑줄색} : {})}))(문자(GR.한글_밑줄)) : null;
    for(const [i, part] of text.split(ENG).entries()){
      if(!part) continue;
      if(i % 2){ out.push({글: part, 문자스타일: erole, ...(밑 ? {덮어씀: 밑} : {})}); continue; }
      const 점 = K.글머리바꿈 || {}, 점들 = Object.keys(점).filter(k => !k.startsWith("_")).join("");
      for(const [j, p2] of part.split(/([①-⑳])/).entries()){
        if(!p2) continue;
        if(j % 2){ out.push({글: p2, 문자스타일: GR.원문자, ...(밑 ? {덮어씀: 밑} : {})}); continue; }
        for(const p3 of 점들 ? p2.split(new RegExp(`([${점들}])`)) : [p2]) if(p3) out.push(점[p3] ? {글: 점[p3], 문자스타일: GR.점문자} : {글: p3, 문자스타일: hrole});   // 글머리 = 디자인 점문자 (해설_세트 › 글머리바꿈)
      }
    }
    return out;
  }
  const 줄끝 = K.원고줄바꿈 === "문단끝" ? t => t.replace(/\n/g, "\u2029") : t => t;   // 원고 줄바꿈 (\n) = 문단 끝처럼 (앞 줄 양끝 맞춤 안 함) — 디자인틀 › 해설_세트 › 원고줄바꿈 (1차 피드백 H3-10 · H3-18: 제목 · (B)(C) 줄 자간이 크게 벌어짐)
  const 조각 = (rs, k = {}) => (rs || []).flatMap(r => r.text != null ? 나눔(줄끝(r.text), {...k, 굵게: k.굵게 || r.b, 기울임: r.i && !k.기울임뺌, 형광: r.mark, 밑줄: r.u}) : []);

  /* ---- 부품 개체 ---- */
  const 태그 = (o, k, v) => Object.assign(o, {부품: k}, v ? {부품변형: v} : {});   /* 수능 파이널: 디자인 요소 표시 (교재 시스템 견본) */
  const 라벨 = (t, 면, 글색) => ({부품: "해설.라벨", 부품변형: 면 || "기본", 종류: "TextFrame", 고정: "InlinePosition", w: null, h: K.라벨.높이, 안여백: K.라벨.안여백, 채움: 색(면 || K.라벨.면), 세로맞춤: "CenterAlign",
    문단: [P(R.라벨_단락, [{글: t, 문자스타일: R.라벨_문자, ...(글색 ? {덮어씀: {색: 색(글색)}} : {})}])]});   // 글색 = 코너 › 라벨글 (오답 분석 = 메인 — 1차 피드백 H3-06, 피그마 코멘트 11/30)
  function 표(칸너비, 행들, o = {}){                                   // 행들 = [[{문단, 채움, 정렬?, 안여백?}...]], o = {선, 굵기들, 최소, 첫위, 끝아래, 합침행}
    const 선 = {색: 색(o.선 || K.표.선), 굵기: pt(o.선pt || K.표.선pt)}, ins = K.표.안여백;
    const 칸들 = [], 줄높이 = [];
    행들.forEach((row, ri) => {
      let h = o.높이 && o.높이[ri] != null ? o.높이[ri] : 0;
      row.forEach((c, ci) => {
        if(!c) return;
        const span = c.합침 ? c.합침[1] : 1, w = 칸너비.slice(ci, ci + span).reduce((a, b) => a + b, 0);
        const ii = c.안여백 || [ri === 0 && o.첫위 != null ? o.첫위 : ins, ins, ri === 행들.length - 1 && o.끝아래 != null ? o.끝아래 : ins, ins];
        if(!(o.높이 && o.높이[ri] != null)) h = Math.max(h, ii[0] + ii[2] + (c.문단 && c.문단.length ? 흘림.measure(c.문단, w - ii[1] - ii[3]) : 0));
        칸들.push({칸: ci, 줄: ri, 합침: c.합침, 채움: c.채움, 문단: c.문단 || [], 안여백: ii, 세로맞춤: c.세로맞춤 || "CenterAlign", 선: c.선 || {위: 선, 아래: 선, 왼: 선, 오른: 선}});
      });
      줄높이.push(Math.max(h, (o.최소 || 0)));
    });
    return {종류: "표", 고정: "InlinePosition", 칸너비, 줄높이, 칸들, w: 칸너비.reduce((a, b) => a + b, 0), h: 줄높이.reduce((a, b) => a + b, 0)};
  }
  const 상자줄 = (obj, 갈래, 덮) => Object.assign(P(R.문제해설, [{개체: obj}], {행간: "Auto", 앞: 0, 뒤: 0, 정렬: "LeftAlign", 첫줄: 0, 왼쪽: 0, ...(덮 || {})}), {_칸: "상자", _갈래: 갈래});
  const 글줄 = (스타일, 글조각, 덮) => Object.assign(P(스타일, 글조각, 덮), {_칸: "글", _갈래: "글"});
  /* 표 줄 나눔 — 단 · 쪽 끝에서 표가 줄(덩어리) 사이로 나뉘어 흐름 (12/1 연구원 인터뷰 '표는 덩어리째 다음 쪽으로'). 켜기 = 디자인틀 › 해설_세트 › 표 › 줄나눔 › 표 이름.
     통째 표 하나를 줄 묶음마다 따로 표로 자름 — 칸 · 높이 · 안여백은 통째로 짠 값 그대로, 위아래 줄 합침 칸은 한 묶음, 머리줄 수만큼 첫 묶음에 붙임. 첫 묶음 갈래 '표', 다음부터 '흐름줄' (사이 간격 0 — 선이 겹침) */
  function 표들(이름, t, 머리줄 = 0){
    const N = (K.표.줄나눔 || {})[이름], n = t.줄높이.length;
    if(!N || n < 2) return [상자줄(t, "표")];
    const 묶 = []; let s = 0;
    while(s < n){
      let e = s === 0 ? Math.min(n - 1, 머리줄) : s, 늘 = true;
      while(늘){ 늘 = false; for(const c of t.칸들){ const r = (c.합침 || [1])[0]; if(c.줄 >= s && c.줄 <= e && c.줄 + r - 1 > e){ e = c.줄 + r - 1; 늘 = true; } } }
      묶.push([s, e]); s = e + 1;
    }
    if(묶.length < 2) return [상자줄(t, "표")];
    return 묶.map(([a, b], i) => 상자줄({...t, 줄높이: t.줄높이.slice(a, b + 1), 칸들: t.칸들.filter(c => c.줄 >= a && c.줄 <= b).map(c => ({...c, 줄: c.줄 - a})), h: t.줄높이.slice(a, b + 1).reduce((x, y) => x + y, 0)}, i ? "흐름줄" : "표"));
  }

  /* ---- 문항 머리 (표: 번호 · 정답 칸 셋 + 유형 칸) ---- */
  function 머리(qs, 유형){
    const M = K.머리, 선 = {색: 색(M.선.색), 굵기: pt(M.선.굵기pt)}, 없음 = null;
    const cell = (문단, 덧) => ({문단, 채움: null, 안여백: [0, 0, 0, 0], 세로맞춤: "TopAlign", 선: {아래: 선, 위: 없음, 왼: 없음, 오른: 없음}, ...(덧 || {})});
    const row = M.칸너비.map((w, i) => {
      if(i === M.칸너비.length - 1) return cell([P(R.머리_유형, [{글: 유형 || "", 문자스타일: R.머리_유형_문자}])], {안여백: [M.유형칸_위여백, 0, 0, 0], 세로맞춤: "CenterAlign"});
      const q = qs[i];
      return cell(q ? [P(R.머리_단락, [{글: String(q.q_number), 문자스타일: R.머리_번호, 덮어씀: {문항: q.q_number}}, {글: "\t"}, {글: CIRC[(q.해설정답 || q.answer || 1) - 1] || "", 문자스타일: R.머리_답}])] : []);
    });
    const t = 표(M.칸너비, [row], {높이: [M.줄높이 - pt(M.선.굵기pt) / 2]});   // 선 바깥 끝 = 프레임 아래 끝 (readme 4-5) — 선 가운데를 굵기 반만큼 위로
    const p = 상자줄(태그(t, "해설.문항_머리"), "머리", {붙임: true});
    const key = NB.fontKey(문자(R.머리_번호).서체, 문자(R.머리_번호).굵기), sz = (문자(R.머리_번호).크기 || 18) * MM;
    p._윗선 = NB.emTop(key) * sz - ((NB.F[key] || {}).캡높이 || 0.69) * sz;   // 표 위 → 번호 대문자 윗선 (셀 위 여백 0 · 첫 줄 전각 위 = 셀 위)
    p._아래덤 = pt(M.선.굵기pt) / 2;                                   // 선 가운데 = 표 아래 끝 → 선 바깥 끝은 굵기 반만큼 아래 (간격은 바깥 끝부터)
    return p;
  }
  const 라벨줄 = (t, 면, 글색) => Object.assign(상자줄(라벨(t, 면, 글색), "라벨", {붙임: true}), {});

  /* ---- 부품 → 문단들 ---- */
  function 선지풀이(선지, 여러){                                       // readme 6-3: 기본 2열 (간격 기본 10 · 최소 7) / 1열 / 1행 4열 (사이 3)
    const S1 = 여러 ? R.여러문항_선지풀이 : R.선지풀이_1행, S2 = 여러 ? R.여러문항_선지풀이 : R.선지풀이_234행, Z = K.선지풀이;
    const 글들 = 선지.map(rs => 조각(rs)), w = 글들.map(g => 넓이(S2, g));
    const out = [];
    const 한줄 = w.reduce((a, b) => a + b, 0) + Z.한줄간격 * (w.length - 1);
    if(여러) return [글줄(S1, 글들.flatMap((g, i) => i ? [{글: "\n"}, ...g] : g))];   // 여러 문항 — 한 단락 · 강제 줄바꿈 (앞 번호 + 여기까지 들여쓰기는 회 흐름에서)
    if(한줄 <= colW && 선지.length <= 4){
      const tabs = []; let x = 0; w.forEach((v, i) => { if(i){ tabs.push({자리: +x.toFixed(2), 정렬: "LeftAlign"}); } x += v + Z.한줄간격; });
      out.push(글줄(S1, 글들.flatMap((g, i) => i ? [{글: "\t"}, ...g] : g), {탭: tabs})); return out;
    }
    const L = 글들.filter((_, i) => i % 2 === 0), Rr = 글들.filter((_, i) => i % 2 === 1);
    const wl = Math.max(...w.filter((_, i) => i % 2 === 0)), wr = Math.max(0, ...w.filter((_, i) => i % 2 === 1));
    let g2 = Z.기본; if(wl + g2 + wr > colW) g2 = Math.max(Z.최소, colW - wl - wr);
    if(wl + g2 + wr > colW + 0.01) return 글들.map((g, i) => 글줄(i ? S2 : S1, g));   // 1열
    const tab = [{자리: +(wl + g2).toFixed(2), 정렬: "LeftAlign"}];
    return L.map((g, i) => 글줄(i ? S2 : S1, Rr[i] ? [...g, {글: "\t"}, ...Rr[i]] : g, {탭: tab}));
  }
  function 넓이(스타일, 글조각){                                       // 한 줄로 놓았을 때 글 폭 (mm)
    const {lines} = NB.compose({스타일, 덮어씀: {정렬: "LeftAlign", 첫줄: 0, 왼쪽: 0, 탭: []}, 글조각}, 1e5);
    let m = 0; for(const L of lines) for(const q of L.items) if(q.k !== "s" && q.k !== "n" && q.k !== "p") m = Math.max(m, (q.x || 0) + (q.w || 0));
    return m * MM;
  }
  function 요약(글, 선지){                                             // 요약문 상자 (1칸 표) + (A)(B) 머리 줄 + 선지 줄 — readme 6-3 (메모 u4cf)
    const cell = [P(R.요약문, 조각(글))], 뒤 = [];                     // 상자 = 요약문만 · (A)(B) 머리 줄 · 선지 줄은 상자 아래 (인쇄 PDF 2쪽)
    if(선지 && 선지.length){
      const Z = K.요약선지, rows = 선지.map(rs => { const t = rs.map(r => r.text).join(""); const m = t.match(/^\s*([①-⑳])\s*(.*?)\s*…+\s*(.*)$/); return m ? m.slice(1) : [t, "", ""]; });
      const W = s => 넓이(R.요약문_선지, 나눔(s, {}));
      const a0 = W(rows[0][0] + " "), aW = Math.max(...rows.map(r => W(r[1]))), bW = Math.max(...rows.map(r => W(r[2]))), dots = W("……");
      const 점 = a0 + aW + Z.점앞, B = 점 + dots + Z.점뒤;
      const hA = 넓이(R.요약문_선지머리, 나눔("(A)", {})), hB = 넓이(R.요약문_선지머리, 나눔("(B)", {}));   // 엔진에 가운데 탭이 없어 글 폭 반만큼 앞 왼쪽 탭 (1차 피드백 H3-20 — 전엔 가운데 탭이 왼쪽 탭처럼 돌아 오른쪽으로 치우침)
      뒤.push(Object.assign(글줄(R.요약문_선지머리, [{글: "\t"}, ...나눔("(A)", {}), {글: "\t"}, ...나눔("(B)", {})], {정렬: "LeftAlign", 탭: [{자리: +(a0 + aW / 2 - hA / 2).toFixed(2), 정렬: "LeftAlign"}, {자리: +(B + bW / 2 - hB / 2).toFixed(2), 정렬: "LeftAlign"}]}), {_갈래: "요약머리", _스타일앞: true}));
      뒤.push(Object.assign(글줄(R.요약문_선지, rows.flatMap((r, i) => [...(i ? [{글: "\n"}] : []), ...나눔(r[0] + " " + r[1], {}), {글: "\t"}, ...나눔("……", {}), {글: "\t"}, ...나눔(r[2], {})]),
        {정렬: "LeftAlign", 탭: [{자리: +점.toFixed(2), 정렬: "LeftAlign"}, {자리: +B.toFixed(2), 정렬: "LeftAlign"}]}), {_갈래: "선지"}));
    }
    const t = 표([K.표.요약상자.폭], [[{문단: cell, 안여백: Array(4).fill(K.표.요약상자.안여백)}]]);
    const A = K.화살표, 겹 = A.겹침 || 0, 삼위 = A.막대[1] - 겹, 화 = {종류: "Group", 고정: "InlinePosition", w: A.삼각[0], h: 삼위 + A.삼각[1], 항목: [
      {종류: "Polygon", 채움: 색(A.면), 경로: `M${(A.삼각[0] - A.막대[0]) / 2} 0 L${(A.삼각[0] + A.막대[0]) / 2} 0 L${(A.삼각[0] + A.막대[0]) / 2} ${A.막대[1]} L${(A.삼각[0] - A.막대[0]) / 2} ${A.막대[1]} Z`},
      {종류: "Polygon", 채움: 색(A.면), 경로: `M0 ${삼위} L${A.삼각[0]} ${삼위} L${A.삼각[0] / 2} ${삼위 + A.삼각[1]} Z`}]};   // 삼각형이 막대 아래 끝과 겹침 (인쇄 PDF 2쪽)
    return [상자줄(태그(화, "해설.요약문"), "화살표", {정렬: "CenterAlign"}), 상자줄(태그(t, "해설.요약문"), "표"), ...뒤];
  }
  function 흐름표(f){
    const T = K.표.흐름표, out = [];
    // 흐름표 구분 (원고 칸) — 표 꼴 구분 값이라 지면에 안 씀
    const rows = [], high = [];
    f.행.forEach((r, i) => {
      if(i){ const u = -(T.삼각올림 || 0), 삼 = {종류: "Polygon", 고정: "InlinePosition", w: T.삼각[0], h: T.삼각[1], 채움: 색(T.삼각면), 경로: `M0 ${u} L${T.삼각[0]} ${u} L${T.삼각[0] / 2} ${T.삼각[1] + u} Z`};   // 삼각올림 = 줄 가운데로 (1차 피드백 H3-15)
        const 선 = {색: 색(K.표.선), 굵기: pt(K.표.선pt)};
        rows.push([{문단: [P(R.흐름표_삼각형, [{개체: 삼}], {행간: "Auto"})], 합침: [1, 2], 안여백: [0, 0, 0, 0], 선: {위: null, 아래: 선}}, null]); high.push(T.삼각줄높이); }   // 삼각 줄 위 선 없음 — 위 칸 아래 선과 겹치던 선이라, 표가 단 · 쪽에서 나뉘면 단 맨 위에 가로선만 남았음 (1차 수정 피드백 H4-19, 12/8)
      rows.push([{문단: [P(R.흐름표_1열, 조각(r.단계))], 채움: 색(T["1열면"])}, {문단: r.내용.map(rs => P(R.흐름표_2열, 조각(rs, {기울임뺌: T.기울임뺌})))}]); high.push(null);   // 기울임뺌 = 괄호 안 영문도 문제 해설 영문 (Inter 보통) 과 같게 (1차 피드백 H3-16)
    });
    if(T.줄마다){                                                        // 줄마다 따로 표 → 단 끝에서 줄 사이로 나뉘어 흐름 (디자인틀 › 표 › 흐름표 › 줄마다 — 1차 피드백 H3-14). 삼각 줄은 다음 줄과 한 덩이
      for(let i = 0; i < rows.length; i++){
        const 둘 = i + 1 < rows.length && high[i] != null;                   // 삼각 줄 + 다음 내용 줄
        const rs = 둘 ? rows.slice(i, i + 2) : [rows[i]], hs = 둘 ? high.slice(i, i + 2) : [high[i]];
        out.push(Object.assign(상자줄(태그(표(T.칸너비, rs, {높이: hs}), "해설.흐름표"), out.length ? "흐름줄" : "표"), {}));
        if(둘) i++;
      }
      return out;
    }
    out.push(상자줄(태그(표(T.칸너비, rows, {높이: high}), "해설.흐름표"), "표"));
    return out;
  }
  function 단서표(t){
    const T = K.표.단서표;
    if(t.머리글){
      const w2 = (colW - T.첫열) / 2, cw = [T.첫열, w2, w2], last = t.머리글.length - 1;
      const 가 = {정렬: "CenterAlign"};
      const rows = [t.머리글.map(h => ({문단: [P(R.단서표, 조각(h), 가)], 채움: 색(T.머리면)}))];
      for(const r of t.행) rows.push(r.map((c, ci) => ({문단: c.map(rs => ci === 0 ? P(R.단서표, 조각(rs), 가) : ci === last ? P(R.단서표_영문, 조각(rs)) : P(R.단서표, 조각(rs))), 채움: ci === 0 ? 색(T.첫열면) : null})));
      return 표들("단서표", 태그(표(cw, rows), "해설.단서표", "두열"), 1);
    }
    const F = K.표.두열;                                                // 머리글 없는 2열 표 (38 · 39 '주어진 문장 / 앞뒤 내용') — 해설_세트 › 표 › 두열 (2026-11-20 확인)
    let cw = F.칸너비;
    const A = F.첫열자동;                                                // 첫 열 폭 = 첫 열 글이 모두 목표줄 (2) 안에 드는 가장 좁은 폭 · 최대 폭에서도 안 되면 최대 폭 (최대줄 3 까지) — 판짜기 규칙 (1차 피드백 H3-19, 11/30 명진)
    if(A){
      const ins = K.표.안여백, 첫 = t.행.map(r => (r[0] || []).map(rs => P(R[F.첫열스타일], 조각(rs))));
      const 줄 = w => Math.max(...첫.map(ps => ps.reduce((a, p) => a + NB.compose(JSON.parse(JSON.stringify(p)), (w - 2 * ins) / NB.MM).lines.length, 0)));
      let w = A.최소; while(w < A.최대 && 줄(w) > A.목표줄) w += 0.5;
      if(줄(w) > A.최대줄) warns.push(`두열 표 첫 열 글이 ${A.최대줄} 줄을 넘음 (폭 ${w} mm)`);
      const 합 = F.칸너비.reduce((a, b) => a + b, 0); cw = [w, 합 - w];
    }
    return 표들("두열", 태그(표(cw, t.행.map(r => r.map((c, ci) => ({문단: c.map(rs => P(ci ? R[F.본문스타일] : R[F.첫열스타일], 조각(rs))), 채움: ci ? null : 색(F.첫열면)})))), "해설.단서표"));
  }
  function 오답(항목0){
    const 뺌 = (K.오답꼴 || {}).화살표뺌;                                   // 분석 앞 「→」 빼기 = 디자인틀 › 해설_세트 › 오답꼴 › 화살표뺌 (1차 피드백 H3-13 · H3-08 — 원고는 그대로)
    const 항목 = !뺌 ? 항목0 : 항목0.map(x => ({...x, 분석: x.분석.map(rs => { let 됨 = false; return rs.map(r => !됨 && typeof r.text === "string" && r.text.trim() ? (됨 = true, {...r, text: r.text.replace(/^\s*→\s*/, "")}) : r); })}));
    const 꼴 = 항목.every(x => x.선지.length > 1) ? "표" : 항목.every(x => /^\s*[①-⑳]\s*$/.test(x.선지[0].map(r => r.text).join(""))) ? "번호" : "목록";
    if(꼴 === "표"){
      const T = K.표.오답표, 선 = {색: 색(K.표.선), 굵기: pt(K.표.선pt)}, 굵 = {색: 색(T.가운데선색 || K.표.선), 굵기: pt(T.가운데선pt), ...(T.가운데선점간격pt ? {파선: [0, pt(T.가운데선점간격pt)], 선끝: "둥글게"} : {})}, n = 항목.length;
      const rows = 항목.map((x, i) => {
        const 위 = i === 0 ? T.첫위 : K.표.안여백, 아래 = i === n - 1 ? T.끝아래 : K.표.안여백;
        const 면 = k => (T.칸면 || [])[k] ? 색(T.칸면[k]) : null;              // 칸마다 면 = 해설_세트 › 표 › 오답표 › 칸면 (1 · 2칸 메인 15 — 1차 피드백 H3-07, 피그마 코멘트 11/30)
        return [{문단: [], 안여백: [0, 0, 0, 0], 채움: 면(0), 선: {위: 선, 아래: 선, 왼: 선}},
          {채움: 면(1), 문단: [P(R.오답_영문, 조각(x.선지[0]).map(g => g.문자스타일 === GR.영어 ? {...g, 문자스타일: R.오답_영문_문자} : g)), P(R.오답_한글풀이, 조각(x.선지[1], {한글역할: R.오답_한글_문자}))], 안여백: [위, T["2열여백"][1], 아래, T["2열여백"][3]], 세로맞춤: "TopAlign", 선: {위: 선, 아래: 선, 오른: 굵}},
          {문단: x.분석.map(rs => P(R.오답_풀이, 조각(rs, {한글역할: R.오답_한글_문자}), 뺌 ? {첫줄: 0} : {})),   /* 화살표를 뺐으면 첫 줄도 둘째 줄 자리 (내어쓰기는 → 자리였음 — 디자이너 주석 12/3) */ 안여백: [위, T["3열여백"][1], 아래, T["3열여백"][3]], 세로맞춤: "TopAlign", 선: {위: 선, 아래: 선, 왼: 굵}},
          {문단: [], 안여백: [0, 0, 0, 0], 선: {위: 선, 아래: 선, 오른: 선}}];
      });
      return {꼴, 문단: 표들("오답표", 태그(표(T.칸너비, rows, {최소: T.최소줄높이}), "해설.오답표"))};
    }
    if(꼴 === "번호") return {꼴, 문단: 항목.map(x => 글줄(R.오답_목록선지, 조각([...x.선지[0], {text: " "}, ...x.분석.flat()])))};
    return {꼴, 문단: 항목.flatMap(x => [글줄(R.오답_목록선지, 조각(x.선지[0])), ...x.분석.map(rs => 글줄(R.오답_목록분석, 조각(rs)))])};
  }
  function N행(t){                                                      // 구문 해설 N행 라벨 (둥근 상자 + 「N」 「행」)
    const Z = K.N행, m = String(t || "").match(/^(\d+)\s*행?$/), n = m ? m[1] : String(t || "");
    return {부품: "해설.N행", 종류: "TextFrame", 고정: "InlinePosition", w: Z.w, h: Z.h, 선: 색(Z.선), 선굵기: pt(Z.선pt), 모서리: Z.h / 2, 안여백: [0, 0, 0, 0], 세로맞춤: "CenterAlign",
      문단: [P(R.구문, [{글: n, 문자스타일: R.N행_숫자}, {글: "행", 문자스타일: R.N행_행}], {정렬: "CenterAlign", 행간: "Auto", 첫줄: 0, 왼쪽: 0})]};
  }
  const 낱말칸 = () => ({부품: "해설.낱말칸", 종류: "TextFrame", 고정: "InlinePosition", w: K.낱말칸.w, h: K.낱말칸.h, 선: 색(K.낱말칸.선), 선굵기: pt(K.낱말칸.선pt), 안여백: [0, 0, 0, 0], 문단: []});
  function 안내표(t, W){                                                // 안내문 해석 표 — 지문 표와 같은 짜임 (첫 행 = 머리행). 값 = 해설_세트 › 안내문 › 표 (디자이너 값 받기 전 임시: 단서표 값)
    const Z = (K.안내문 || {}).표 || {}, 머리면 = Z.머리면 || (K.표.단서표 || {}).머리면, ins = K.표.안여백, st = R[Z.글역할 || "단서표"] || R.단서표;
    const rows = t.행 || [], n = Math.max(0, ...rows.map(r => r.length));
    const 자연 = [...Array(n).keys()].map(c => Math.max(Z.최소칸 ?? 8, ...rows.map(r => r[c] ? 넓이(st, 조각(r[c])) + 2 * ins + 2 : 0)));   // + 2 mm 글자 끝 여유 (12/3 샘플)
    const cw = 흘림.칸나눔(자연, W);
    const 행들 = rows.map((r, ri) => [...Array(n).keys()].map(ci => ({문단: [P(st, 조각(r[ci] || []), {정렬: "CenterAlign"})], 채움: t.머리 && ri === 0 ? 색(머리면) : null})));
    return Object.assign(P(R.문제해설, [{개체: 태그(표(cw, 행들), "해설.안내문표")}], {행간: "Auto", 앞: Z.앞 ?? 1, 뒤: Z.뒤 ?? 1, 정렬: "LeftAlign", 첫줄: 0, 왼쪽: 0}), {});
  }
  function 안내문(문단들){                                              // 안내문 상자 (선 K70 0.25 · 안쪽 여백 2.5) — 해설_세트 › 안내문 · 코너 › 안내문유형 (27 · 28 해석)
    const Z = K.안내문, D = Z.단락 || {}, ps = [];
    문단들.forEach((rs, k) => {
      if(!Array.isArray(rs)){ if(rs && rs.표) ps.push(안내표(rs.표, colW - 2 * Z.안여백)); return; }   // 안내문 해석 속 표 (원고 <table>, 11/30)
      const t = rs.map(r => r.text).join("").trim(), 굵게만 = rs.length && rs.every(r => r.b || !r.text.trim());
      const 점들 = Object.keys(K.글머리바꿈 || {}).filter(x => !x.startsWith("_")).join("");
      const 줄 = (점들 && new RegExp(`^[${점들}]`).test(t)) || / \/ /.test(t) || 굵게만;
      const st = k === 0 && 굵게만 ? R[D.제목] : 줄 ? R[D.본문] : R[D.소개];
      ps.push(P(st, 조각(rs, k === 0 && 굵게만 ? {} : {})));
    });
    const box = {부품: "해설.안내문", 종류: "TextFrame", 고정: "InlinePosition", w: colW, h: null, 선: 색(Z.선), 선굵기: pt(Z.선pt), 안여백: Array(4).fill(Z.안여백), 문단: ps};
    return 상자줄(box, "상자");
  }
  function 배경(이름, 제목, 본문){                                           // 배경지식 상자 (면 메인 8%) — 첫 줄 = 테 라벨 「배경지식」 + 제목, 다음 본문
    const Z = K.배경지식, L = Z.라벨;
    const lab = {종류: "TextFrame", 고정: "InlinePosition", w: L.w, h: L.h, 선: 색(L.선), 선굵기: pt(L.선pt), 안여백: [0, 0.8, 0, 0.8], 세로맞춤: "CenterAlign",
      문단: [P(R.라벨_단락, [{글: 이름, 문자스타일: R.배경_라벨문자}])]};
    const ps = [P(R.배경_제목, [{개체: lab}, {글: "  "}, ...조각(제목, {굵게: false}).map(g => ({...g, 문자스타일: undefined}))])];
    for(const rs of 본문) ps.push(P(R.배경_본문, 조각(rs)));
    const box = {부품: "해설.배경지식", 종류: "TextFrame", 고정: "InlinePosition", w: colW, h: null, 채움: 색(Z.면), 안여백: Array(4).fill(Z.안여백), 문단: ps};
    return 상자줄(box, "상자");
  }

  function 총평(문단들){                                                 // 총평 상자 (해설 1쪽 정답표 바로 아래) — 테 라벨 「총평」 한 줄 + 본문. 값 = 해설_세트 › 총평 (1차 피드백 H3-03 · 디자이너 master_v2_ans 12/2)
    const Z = K.총평, L = Z.라벨;
    const lab = {부품: "해설.총평", 종류: "TextFrame", 고정: "InlinePosition", w: null, h: L.h, 선: 색(L.선), 선굵기: pt(L.선pt), 안여백: [0, L.안여백, 0, L.안여백], 세로맞춤: "CenterAlign",
      문단: [P(R.라벨_단락, [{글: Z.라벨글, 문자스타일: R.총평_라벨문자}])]};
    const ps = [P(R.총평_라벨줄, [{개체: lab}])];
    for(const rs of 문단들) ps.push(P(R.총평_본문, 조각(typeof rs === "string" ? [{text: rs}] : rs)));
    const box = {부품: "해설.총평", 종류: "TextFrame", 고정: "InlinePosition", w: colW, h: null, 선: 색(Z.선), 선굵기: pt(Z.선pt), 안여백: Array(4).fill(Z.안여백), 문단: ps};
    return Object.assign(상자줄(box, "총평"), {});
  }

  /* ---- 코너 (라벨 + 부품) ---- */
  function 코너(c, o, 여러){
    const out = [], lab = c.라벨, 부 = c.부품 || [], 코 = (K.코너 || {})[lab] || (K.코너 || {})._기본 || {};   // 코너 이름 → 그리는 법 = 디자인틀 해설_세트 › 코너
    if(코.상자 === "배경"){
      const 제 = (부.find(x => x.꼴 === "제목") || {}).글 || [], 글 = 부.filter(x => x.꼴 === "글").flatMap(x => x.문단);
      out.push(배경(lab, 제, 글)); return out;
    }
    out.push(라벨줄(lab, 코.라벨면 ? K.라벨[코.라벨면] : null, 코.라벨글 ? K.라벨[코.라벨글] : null));
    const 본스 = R[코.본문] || R.문제해설, 한역 = 코.한글 ? GR[코.한글] : null, PZ = K.편지줄 || {};
    for(let i = 0; i < 부.length; i++){
      const p = 부[i];
      if(p.꼴 === "글" && (코.안내문유형 || []).includes(o.유형코드)){
        out.push(안내문(p.문단));
      } else if(p.꼴 === "글" || p.꼴 === "안내"){
        p.문단.forEach((rs, k) => {
          if(!Array.isArray(rs)){ if(rs && rs.표) out.push(...표들("안내표", 태그(안내표(rs.표, colW).글조각[0].개체, "해설.안내문표"), rs.표.머리 ? 1 : 0)); return; }   // 안내문 유형이 아닌데 표가 온 때 — 단 폭 표
          const 도제 = K.도표제목 && k === 0 && rs.length && typeof rs[0].text === "string" && rs[0].text.match(new RegExp(K.도표제목.꼴));   // 해석 첫 줄 〈도표 제목〉 = 가운데 따로 한 줄 (디자인틀 › 해설_세트 › 도표제목 — 1차 수정 피드백 H4-10, 12/8)
          if(도제){ out.push(글줄(본스, 조각([{...rs[0], text: 도제[1]}], {한글역할: 한역}), {정렬: "CenterAlign", 첫줄: 0, 왼쪽: 0, 뒤: K.도표제목.뒤 ?? 0})); rs = [{...rs[0], text: rs[0].text.slice(도제[0].length)}, ...rs.slice(1)]; }
          const t = rs.map(r => r.text).join("").trim(), 짧 = t.length < (PZ.짧음 || 30) && !/[.?!]$/.test(t);
          const 편지 = 코.편지줄 && PZ.첫 && p.문단.length > 2 && ((k === 0 && new RegExp(PZ.첫).test(t)) || (k >= p.문단.length - 2 && 짧 && new RegExp(PZ.끝).test(t)));   // 편지 수신 · 서명 줄 = 들여쓰기 없음 (readme 4-6 — 원고 표시 없음, 꼴로 짐작 · 디자인틀 해설_세트 › 편지줄)
          out.push(글줄(편지 ? R.풀이글_들여쓰기없음 : 본스, 조각(rs, {한글역할: 한역})));
        });
      } else if(p.꼴 === "선지풀이" && !p.요약){
        out.push(...선지풀이(p.선지, 여러));
      } else if(p.꼴 === "요약문"){
        const 다음 = 부[i + 1] && 부[i + 1].꼴 === "선지풀이" && 부[i + 1].요약 ? 부[++i].선지 : null;
        out.push(...요약(p.글, 다음));
      } else if(p.꼴 === "선지풀이"){
        out.push(...선지풀이(p.선지, 여러));
      } else if(p.꼴 === "흐름표"){
        out.push(...흐름표(p));
      } else if(p.꼴 === "표"){
        out.push(...단서표(p));
      } else if(p.꼴 === "오답"){
        out.push(...오답(p.항목).문단);
      } else if(p.꼴 === "구문"){
        const 설 = K.구문설명 || {};                                       // 구문 해설 설명 = 문장 다음 줄 '▶ …' (디자인틀 › 해설_세트 › 구문설명 — 1차 수정 피드백 H4-05, 12/8 · 기본 독해 10+1회 꼴)
        for(const x of p.항목){
          const 설명 = x.설명.flatMap((rs, j) => [...(j ? [{글: " "}] : []), ...조각(rs, {한글역할: GR.구문_한글})]);
          if(설.줄바꿈 && 설명.length){
            out.push(글줄(R.구문, [{개체: N행(x.행)}, {글: " "}, ...조각(x.문장)], {뒤: 0}));
            out.push(글줄(R.구문, [...(설.머리 ? 나눔(설.머리, {한글역할: GR.구문_한글}) : []), ...설명], {앞: 설.앞 ?? 0, 첫줄: 0, 왼쪽: 0}));
          } else out.push(글줄(R.구문, [{개체: N행(x.행)}, {글: " "}, ...조각(x.문장), ...(설명.length ? [{글: " "}] : []), ...설명]));
        }
      } else if(p.꼴 === "낱말목록" && (K.낱말흐름 || {}).꼴 === "흐름"){      // 낱말 목록 = 체크칸 없이 흐르는 글 (SYNC 실전 꼴) — 영단어 1칸 뜻 · 항목 사이 K.낱말흐름.사이 · [문제] = 굵게 별색 · 항목 안에서도 줄바꿈 (1차 피드백 H3-05, 피그마 코멘트 11/30)
        const A = K.낱말흐름, 머 = new RegExp("^\\s*" + K.낱말칸.글머리 + "\\s*"), 문 = A.문제글 || "[문제]";
        const 묶 = p.항목.map(rs => {
          const t = rs.map(r => r.text).join("").replace(머, "").replace(/\s+/g, " ").trim(), k = t.indexOf(문);
          if(k < 0) return 나눔(t, {한글역할: GR.구문_한글});
          const 앞 = t.slice(0, k).trim(), 뒤 = t.slice(k + 문.length).trim();
          return [...(앞 ? [...나눔(앞, {한글역할: GR.구문_한글}), {글: " "}] : []), {글: 문, 문자스타일: R.낱말_문제, 덮어씀: {색: 색(A.문제색 || "메인")}}, ...(뒤 ? [{글: " "}, ...나눔(뒤, {한글역할: GR.구문_한글})] : [])];
        });
        out.push(글줄(R.낱말, 묶.flatMap((g, j) => j ? [{글: A.사이 ?? "   "}, ...g] : g)));
      } else if(p.꼴 === "낱말목록"){
        const 묶 = p.항목.map(rs => { const t = rs.map(r => r.text).join("").replace(new RegExp("^\\s*" + K.낱말칸.글머리 + "\\s*"), ""); return [{개체: 낱말칸()}, {글: " "}, ...나눔(t, {한글역할: GR.구문_한글})].map(g => g.개체 ? g : {...g, 덮어씀: {...(g.덮어씀 || {}), 줄바꿈안함: true}}); });
        out.push(글줄(R.낱말, 묶.flatMap((g, j) => j ? [{글: "   "}, ...g] : g)));
      } else if(p.꼴 === "문항"){                                        // 여러 문항 묶음 (41~42) — 문항마다 번호 + 여기까지 들여쓰기 (readme 7-2 9)
        let 첫 = true;                                                   // 문항 번호 + 탭 (단락 탭 4.5) + 여기까지 들여쓰기 — 그 문항 첫 단락에만 (인쇄 PDF 5쪽 「41 ⇥ AI 챗봇…」 「42 ⇥ 이 글의…」)
        const 번 = rs => { const h = 첫 ? [{글: String(p.번호), 문자스타일: R.여러문항_번호}, {글: "\t\u0007"}] : []; 첫 = false; return [...h, ...조각(rs)]; };
        for(const x of p.부품){
          if(x.꼴 === "글" || x.꼴 === "안내") x.문단.forEach(rs => out.push(글줄(R.여러문항_본문, 번(rs))));
          else if(x.꼴 === "흐름표") out.push(...흐름표(x));
          else if(x.꼴 === "표") out.push(...단서표(x));
        }
      } else if(p.꼴 === "제목"){
        out.push(글줄(R.배경_제목, 조각(p.글)));
      }
    }
    return out;
  }

  /* ---- 회 → 글 하나 ---- */
  const paras = [], 분량 = [];
  const 총평글 = BB.총평 || BB.review;                                   // 원고 총평 (원고팀 칸 이름 미정 — 지금은 '총평' · 'review', 2026-12-02) — 문단 배열 (글 또는 글조각)
  if(K.총평 && 총평글 && 총평글.length) paras.push(총평(Array.isArray(총평글) ? 총평글 : [총평글]));
  for(const o of BB.items){
    const ex = o.explanation_parts;
    if(!ex){ if(o.explanation && !o.explanation._같이) warns.push(`${o.q_number}번 해설 부품 없음 (원고를 다시 넣어야 함 — explanation_parts)`); continue; }
    const qs = BB.items.filter(x => x === o || (x.explanation && x.explanation._같이 === o.q_number));
    const 여러 = qs.length > 1, 머리0 = paras.length;
    paras.push(머리(qs, o.type_tag));
    for(const c of ex){
      let ps = 코너(c, o, 여러);
      if(여러 && ((K.코너 || {})[c.라벨] || {}).선지번호){                                   // 여러 문항 선지 해석 — 문항 번호를 앞에 (원고 선지 해석 › 번호)
        const 부 = c.부품.filter(p => p.꼴 === "선지풀이");
        let k = 0; ps = ps.map(q => { if(q.스타일 !== R.여러문항_선지풀이) return q; const p0 = 부[k] && 부[k].번호; const first = q === ps.find(z => z.스타일 === R.여러문항_선지풀이);
          return first && p0 ? {...q, 글조각: [{글: String(p0), 문자스타일: R.여러문항_번호}, {글: "\t\u0007"}, ...q.글조각]} : q; });
      }
      paras.push(...ps);
    }
    for(let i = 머리0; i < paras.length; i++) paras[i]._문항 = o.q_number;   // 간격 기록용
    분량.push({문항: qs.map(q => q.q_number), 머리: [머리0, 머리0 + 1]});
  }
  간격(paras);

  /* ---- 쪽 ---- */
  const start = opt.해설시작쪽 || 2, N = opt.해설쪽수 || 40, pages = [], 회 = String(BB.set).padStart(2, "0");
  const 머리판 = (L) => {                                              // 회차 머리 (열린 경로 상자 · 사선 · 「01회」 · 「파이널 모의고사」 · 「본문 p.N」) + 회차 정답표
    const Z = K.회머리, y0 = H.여백.위, fr = [];
    fr.push({부품: "해설.회_머리", 종류: "GraphicLine", 경로: Z.상자경로.map(([x, y], i) => `${i ? "L" : "M"}${(L + x).toFixed(3)} ${(y0 + y).toFixed(3)}`).join(" "), 선: 색("메인"), 선굵기: pt(Z.상자선pt), 순서: 1});
    fr.push({부품: "해설.회_머리", 종류: "GraphicLine", 경로: `M${L + Z.사선[0][0]} ${y0 + Z.사선[0][1]} L${L + Z.사선[1][0]} ${y0 + Z.사선[1][1]}`, 선: 색("메인"), 선굵기: pt(Z.사선pt), 순서: 1});
    const tf = (b, 문단, 세로) => ({부품: "해설.회_머리", 종류: "TextFrame", x: L + b.x, y: y0 + b.y, w: b.w, h: b.h, 안여백: b.안여백, 세로맞춤: 세로, 순서: 2, 문단});
    fr.push(tf(Z.회, [P("[No paragraph style]", [{글: 회, 문자스타일: R.회_숫자}, {글: "회", 문자스타일: R.회_한글}], {정렬: "LeftAlign", 행간: "Auto"})], "CenterAlign"));
    if((Z.제목글 || []).length) fr.push(tf(Z.제목, [P(R.회_제목단락, Z.제목글.map(g => ({글: g.글, 문자스타일: R[g.역할]})))], "CenterAlign"));
    if(opt.본문쪽) fr.push(tf(Z.본문쪽, [P(R.본문쪽_단락, Z.본문쪽글.split(/(\{쪽\}|p\.)/).filter(Boolean).map(s => s === "{쪽}" ? {글: String(opt.본문쪽), 문자스타일: R.본문쪽_숫자} : s === "p." ? {글: s, 문자스타일: R.본문쪽_숫자} : {글: s, 문자스타일: R.본문쪽_한글}))], "BottomAlign"));
    else warns.push("회 머리 「본문 p.N」 — 본문 쪽을 몰라 뺌 (조판 ?bodyPages=)");
    const A = K.정답표, key = Object.entries(BB.answer_key), rows = [];
    for(let r = 0; r < key.length; r += A.한줄) rows.push(P(R.정답표, key.slice(r, r + A.한줄).flatMap(([q, a], i) => [...(i ? [{글: "\t"}] : []), {글: q, 문자스타일: R.정답표_번호}, {글: "\t" + (CIRC[a - 1] || "")}])));   // 「18 ⇥④ ⇥19 ⇥② …」 — 번호 · 정답 = 단락 탭 자리 (번호 0 · 정답 5.5 · 다음 번호 14.5 …, readme 4-2 · 인쇄 PDF 1쪽 실측)
    fr.push({부품: "해설.정답표", 종류: "TextFrame", x: L, y: y0 + A.y, w: colW, h: A.높이, 안여백: A.안여백, 채움: 색(A.면), 순서: 2, 문단: rows});
    return {fr, 아래: y0 + A.y + A.높이};
  };
  let 첫위 = null;
  for(let k = 0; k < N; k++){
    const no = start + k, left = no % 2 === 0, L = left ? H.여백.바깥 : H.여백.안쪽;
    const top = H.본문_글상자_높이.위, bot = (K.단 && K.단.판면아래) || H.본문_글상자_높이.아래, fr = [];
    let top0 = top;
    if(k === 0){
      const m = 머리판(L); fr.push(...m.fr);
      top0 = m.아래 + (G[`정답표>${paras[0] && paras[0]._갈래}`] ?? G["정답표>머리"]) - (paras[0] && paras[0]._윗선 || 0);   // 총평이 있으면 정답표 → 총평 (해설_세트 › 간격)   // J1 정답표 면 → 첫 머리 번호 대문자 윗선 7
      첫위 = top0;
    }
    for(let c = 0; c < 2; c++){
      const y = c === 0 ? top0 : top;
      const f = {종류: "TextFrame", story: "해설", x: L + c * (colW + gap), y, w: colW, h: bot - y, 안여백: [0, 0, 0, 0], 세로맞춤: "TopAlign", 순서: 3 + c, 문단: []};
      if(k === 0 && c === 0) f.문단 = paras; else f.이어짐 = true;
      fr.push(f);
    }
    pages.push({쪽: no, 마스터: "해설", 글상자: fr});
  }
  if(K.빠른정답 && opt.빠른정답) pages.push(빠른정답쪽(start + N));       // 빠른 정답 쪽 — 조판.html 이 빈 쪽을 지운 뒤 맨 끝으로 옮김 (뒤붙임)
  const mm = r => +흘림.measure(paras.slice(r[0], r[1]), colW).toFixed(1);
  return {pages, warns, 해설분량: 분량.map(x => ({문항: x.문항, 머리: mm(x.머리), 칸: {}})), 단높이: +(((K.단 && K.단.판면아래) || H.본문_글상자_높이.아래) - H.본문_글상자_높이.위).toFixed(1), 첫쪽높이: 첫위 ? +(((K.단 && K.단.판면아래) || 277) - 첫위).toFixed(1) : null};

  /* 빠른 정답 쪽 (해설 마지막 쪽) — 1차 피드백 H3-01 · 디자이너 master_v1_ans_sp (12/2). 값 = 해설_세트 › 빠른정답. 회 = opt.빠른정답회 (권 설정 › 회 › 정답) 없으면 이 회만 */
  function 빠른정답쪽(no){
    const Q = K.빠른정답, B = Q.블록, Lz = Q.줄, A = Q.답, fr = [];
    const 회들 = (opt.빠른정답회 || []).length ? opt.빠른정답회 : [{회: BB.set, 답: BB.answer_key}];
    const 기준글 = (스타일, x, 기준선, w, 글조각, 정렬, 잣대) => {              // 기준선 자리에 글 한 줄 (글상자 위 = 기준선 − 전각 위). 잣대 = 줄을 정하는 문자 스타일 (단락보다 클 때)
      const S0 = NB.paraStyle(스타일), C = 잣대 ? NB.charStyle(잣대) || {} : {}, S = {...S0, ...(C.서체 ? {서체: C.서체} : {}), ...(C.굵기 ? {굵기: C.굵기} : {}), ...(C.크기 ? {크기: C.크기} : {})}, et = NB.emTop(NB.fontKey(S.서체, S.굵기));
      return {종류: "TextFrame", x, y: 기준선 - et * S.크기 * MM, w, h: S.크기 * MM * 1.6, 안여백: [0, 0, 0, 0], 세로맞춤: "TopAlign", 순서: 3, 문단: [P(스타일, 글조각, {정렬: 정렬 || "LeftAlign", 앞: 0, 뒤: 0, 행간: "Auto"})]};
    };
    const H = Q.위 + Q.제목높이 + Q.제목뒤 + 회들.length * Lz.높이 + Math.max(0, 회들.length - 1) * Lz.사이 + Q.아래;
    fr.push({종류: "Rectangle", x: -3, y: -3, w: 231, h: 306, 채움: 색(Q.면), 순서: 1});                                    // 쪽 면 (도련까지)
    const k = pt(Q.꺾쇠.pt), x0 = B.x + k / 2, y0 = B.y + k / 2, x1 = B.x + B.w - k / 2, y1 = B.y + H - k / 2;          // 꺾쇠 = 선 가운데 (테두리 바깥 기준 블록)
    fr.push({종류: "GraphicLine", 경로: `M${x0 + Q.꺾쇠.아래긋기} ${y1} L${x0} ${y1} L${x0} ${y0} L${x1} ${y0} L${x1} ${y0 + Q.꺾쇠.오른쪽내림}`, 선: 색(Q.꺾쇠.색), 선굵기: k, 순서: 2});
    fr.push(기준글(R.빠른정답_제목, B.x, B.y + Q.제목기준선, B.w, [{글: Q.글}], "CenterAlign"));
    회들.forEach((h, i) => {
      const top = B.y + Q.위 + Q.제목높이 + Q.제목뒤 + i * (Lz.높이 + Lz.사이), L0 = B.x + Lz.왼;
      const 숫 = String(h.회).padStart(2, "0"), 숫S = NB.paraStyle(R.빠른정답_회차숫자), 숫폭 = NB.width(숫, NB.attrs(숫S, null, null, {})) * MM;
      fr.push(기준글(R.빠른정답_회차숫자, L0 + Q.회칸.안여백, top + Q.회칸.숫자기준선, 20, [{글: 숫}]));
      fr.push(기준글(R.빠른정답_회차숫자, L0 + Q.회칸.안여백 + 숫폭, top + Q.회칸.숫자기준선 + Q.회칸.한글기준선덤, 10, [{글: "회", 문자스타일: R.빠른정답_회차한글}], null, R.빠른정답_회차한글));
      fr.push({종류: "GraphicLine", 경로: `M${L0 + Q.빗금.오른} ${top + Q.빗금.위} L${L0 + Q.빗금.왼} ${top + Q.빗금.아래}`, 선: 색(Q.빗금.색), 선굵기: pt(Q.빗금.pt), 순서: 2});
      const 답 = Object.entries(h.답 || {}).sort((a, b) => +a[0] - +b[0]);
      답.forEach(([q, a], j) => {
        const r = Math.floor(j / A.한줄), c = j % A.한줄, x = L0 + A.왼 + c * A.칸, y = top + A.번호기준선 + r * A.줄높이;
        fr.push(기준글(R.빠른정답_원문자_답, x, y, A.칸, [{글: q, 문자스타일: R.정답표_번호}], null, R.정답표_번호));
        fr.push(기준글(R.빠른정답_원문자_답, x + A.원문자, y + A.원문자기준선덤, A.칸 - A.원문자, [{글: CIRC[a - 1] || ""}]));
      });
    });
    return {쪽: no, 마스터: "빈", 뒤붙임: true, 부품: "해설.빠른정답", 글상자: fr};
  }

  /* 간격 — 해설_세트 › 간격 (위 갈래 > 아래 갈래, 글자 기준). 머리 = 번호 대문자 윗선 (_윗선), 머리 선 아래 덤 (_아래덤) */
  function 간격(ps){
    for(let i = 1; i < ps.length; i++){
      const a = ps[i - 1], b = ps[i], g = G[`${a._갈래}>${b._갈래}`] ?? (a._갈래 === "흐름줄" ? G[`표>${b._갈래}`] : undefined);   // 흐름줄 (나뉜 흐름표 줄) 뒤 = 표 뒤와 같게
      if(g == null) continue;
      (NB.해설간격기록 = NB.해설간격기록 || []).push({짝: `${a._갈래}>${b._갈래}`, 값: g, 위문항: a._문항, 아래문항: b._문항});   // 어느 짝이 어느 문항에 쓰였나 (확인 시트)
      a.덮어씀 = {...a.덮어씀, 뒤: 0};
      b.덮어씀 = {...b.덮어씀, 앞: +(g - 잣대(a, true) + (a._아래덤 || 0) - 잣대(b, false) - (b._윗선 || 0)).toFixed(2)};
    }
  }
}
})();
