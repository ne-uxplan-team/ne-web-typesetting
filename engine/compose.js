/* 복사: ~/Desktop/내신백신_웹조판_v2/편집기/엔진/compose.js (2026-11-12, 읽기만 해서 복사 — 원본은 고치지 않음). 이 폴더에서 고친 곳은 '수능 파이널:' 표시 */
/* 줄 나눔 — 단락 하나를 글상자 폭에 맞춰 줄로 (가로 자리만). 인디자인 'Adobe 일본어 단락 컴포저'(HL Composer J) 흉내   (2026-10-22 B, 새로 씀)
   · 한글 · 한자 · 원문자는 글자마다 끊을 수 있고, 영어는 낱말(빈칸) 사이에서만. 하이픈 없음 (이 책 단락 언어 = 한국어 → 인디자인도 영어를 하이픈으로 끊지 않음, 최종 52쪽 줄 끝 하이픈 0)
   · 금칙: 줄 머리에 못 오는 글자(닫는 괄호 · 마침표 …) · 줄 끝에 못 오는 글자(여는 괄호 …)는 앞뒤 글자와 붙여 둔다
   · 낱말 간격 최소 · 보통 · 최대(견본 '짜기'), 넘치면 글자 사이로 나눈다 (J 컴포저)
   · 탭 자리는 글상자 안쪽 왼끝 기준, 여기까지 들여쓰기(\u0007) 는 다음 줄부터 그 자리에서 시작
   단위: pt (글상자 안쪽 왼끝 = 0) */
(function(){
const NB = window.NB;
const ctx = document.createElement("canvas").getContext("2d");
ctx.fontKerning = "normal"; ctx.textRendering = "optimizeLegibility";      // 커닝 켬 — 화면 없는 크롬(PDF)은 기본이 꺼져 있었다 (89쪽 Y–e 0.54mm)
const cache = new Map();
NB.폭비우기 = () => cache.clear();   /* 수능 파이널: 서체를 더 불러와 다시 잴 때 (typeset.html, 2026-11-19) */
NB.width = function(text, a){
  const k = a.font + "|" + a.size + "|" + text;
  let w = cache.get(k);
  if(w === undefined){ ctx.font = `${a.size}px "${a.font}"`; w = ctx.measureText(text).width; cache.set(k, w); }
  return (w + a.track/1000*a.size*[...text].length) * a.scale;
};

const CJK = /[ᄀ-ᇿ①-⓿⺀-⿿　-鿿가-힯豈-﫿＀-￯]/u;
const NO_START = new Set([..."!%),.:;?]}¢°’”‰′″℃〉》」』】〕）］｝、。，．・：；？！…‥"]);
const NO_END = new Set([..."([{£¥‘“〈《「『【〔（［｛"]);
const FIXED_SP = /[ - 　]/u;

/* 단락 → 글자 목록 (서식 붙임) */
NB.chars = function(para){
  const P = Object.assign({}, NB.paraStyle(para.스타일)); Object.assign(P, para.덮어씀 || {});
  const list = [];
  const runs = para.글조각;
  for(let i = 0; i < runs.length; i++){
    const r = runs[i];
    if(r.개체){                                                       // 개체를 감싼 글자 서식 (있으면 — 글 속 쓰기 줄의 행간, 2026-11-10)
      let cs = r.문자스타일 || null, ov = r.덮어씀 || {};
      if(!("문자스타일" in r) && !r.덮어씀 && r.개체.종류 !== "표"){   // IDML 읽기가 감싼 서식을 안 남긴 개체 (글 속 도형): 인디자인에서는 개체도 글자 덩이 안 — 이웃 글 조각 서식 (59쪽 낱말 □ 행간 14pt: 낱말 → 뜻 4.4mm, 문단 19pt 로 6.2mm 이던 것)
        const nb = runs.slice(i + 1).find(x => typeof x.글 === "string") || runs.slice(0, i).reverse().find(x => typeof x.글 === "string");
        if(nb){ cs = nb.문자스타일 || null; ov = nb.덮어씀 || {}; }
      }
      list.push({ch:"￼", obj:r.개체, cs, ov}); continue; }
    for(const ch of r.글) list.push({ch, cs:r.문자스타일, ov:r.덮어씀 || {}});
  }
  const text = list.map(c=>c.ch).join(""), at = [];                 // UTF-16 자리 → 글자 번호
  list.forEach((c,i)=>{ for(let k=0;k<c.ch.length;k++) at.push(i); });
  const grep = new Array(list.length).fill(null);
  for(const g of (P.GREP || [])){
    const re = NB.grepRE(g.식); if(!re) continue;
    for(const m of text.matchAll(re)){ if(!m[0].length) continue; for(let u=m.index; u<m.index+m[0].length; u++) grep[at[u]] = g.문자스타일; }
  }
  const memo = new Map();                                            // 같은 서식은 같은 묶음 — 그래야 한 낱말을 한 번에 재고 그려 커닝이 든다
  list.forEach((c,i)=>{ const k = `${grep[i]}|${c.cs}|${JSON.stringify(c.ov)}`; if(!memo.has(k)) memo.set(k, NB.attrs(P, grep[i], c.cs, c.ov)); c.a = memo.get(k); });
  return {P, list};
};

/* 글자 목록 → 상자 (끊을 수 있는 단위) */
function boxes(list){
  const B = []; let word = null;
  const flush = () => { if(word){ B.push(word); word = null; } };
  const segAdd = (b, c) => { const s = b.segs[b.segs.length-1]; if(s && s.a === c.a) s.t += c.ch; else b.segs.push({t:c.ch, a:c.a}); b.n++; };
  for(const c of list){
    const ch = c.ch;
    if(ch === " "){ flush(); B.push({k:"s", a:c.a, w:NB.width(" ", c.a), n:1}); continue; }
    if(ch === "\t"){ flush(); B.push({k:"t", a:c.a, n:0}); continue; }
    if(ch === "\u0007"){ flush(); B.push({k:"i", a:c.a, n:0}); continue; }
    if(ch === "\u0008"){ flush(); B.push({k:"r", a:c.a, n:0}); continue; }
    if(ch === "\n" || ch === " "){ flush(); B.push({k:"n", a:c.a, n:0}); continue; }
    if(ch === " "){ flush(); B.push({k:"p", a:c.a, n:0}); continue; }
    if(ch === "￼"){ flush(); const o = c.obj; const inl = o.고정 === "InlinePosition";
      B.push({k:"o", a:c.a, obj:o, w: inl ? (o.w||0)/NB.MM : 0, n:0, inline:inl}); continue; }
    if(FIXED_SP.test(ch)){ flush(); B.push({k:"f", a:c.a, segs:[{t:ch, a:c.a}], n:1, w:NB.width(ch, c.a)}); continue; }
    if(CJK.test(ch)){ flush(); B.push({k:"c", a:c.a, segs:[{t:ch, a:c.a}], n:1, w:NB.width(ch, c.a)}); continue; }
    if(!word) word = {k:"g", a:c.a, segs:[], n:0, w:0};
    segAdd(word, c);
    if(NB.하이픈뒤끊기 && ch === "-" && word.n > 1){ word.hy = true; flush(); }   // 수능 파이널: 글자 하이픈 뒤에서 끊을 수 있음 (인디자인은 하이픈 넣기를 꺼도 '-' 뒤에서 끊음 — SYNC 15쪽 'left- or right-|handed')
  }
  flush();
  for(const b of B) if(b.k === "g") b.w = b.segs.reduce((s,x)=>s+NB.width(x.t, x.a), 0);
  return B;
}
const first = b => b.segs ? b.segs[0].t[0] : "";
const last = b => b.segs ? [...b.segs[b.segs.length-1].t].pop() : "";

let 어절만 = false;                          /* 수능 파이널: 단락 '어절만' (하이픈 넣기 끔 — 해설 디자인틀 1차) = 한글도 어절(빈칸) 사이에서만 줄을 나눔 (인디자인 실측, readme 4-7) */
function canBreak(B, j){                    // B[j-1] 과 B[j] 사이에서 줄을 나눌 수 있나
  const p = B[j-1], c = B[j];
  if(!p || !c) return false;
  if(어절만 && (p.k === "c" || p.k === "g") && (c.k === "c" || c.k === "g")) return false;   /* 수능 파이널: 어절 안 */
  if(p.a && c.a && p.a.줄바꿈안함 && c.a.줄바꿈안함) return false;   // 문자 '줄바꿈 안 함' (인디자인 No Break) 안에서는 끊지 않는다 — 60쪽 B '(우리말 해석)' 을 통째로 다음 줄로
  if(c.k === "s" || c.k === "t" || c.k === "i" || c.k === "r" || c.k === "n" || c.k === "p") return false;
  if(c.k === "f" || (p.k === "f" && /[\u2009\u200a\u2006\u2005]/.test(first(p)))) return false;   // 가는 빈칸 앞뒤로는 끊지 않음 — '① since' · '④ helping' 을 붙여 둔다 (95 · 99쪽)
  if(c.k === "o"){                                    // 답 칸 머리 '⑴ ' 바로 뒤 빈칸 그룹 앞에서는 끊지 않음 — 원본 IDML 은 ⑴ 이 빈칸 그룹 안 글상자 (2과 106 · 107쪽 서술형실전 03 · 06, 2026-11-12 검수 6차)
    let k = j-1; if(B[k] && B[k].k === "s") k--;
    if(B[k] && B[k].segs && /[\u2474-\u247c]$/.test(last(B[k]))) return false; }
  if(p.k === "s" || p.k === "f"){                    // 빈칸 뒤: 여는 괄호 다음 · 닫는 괄호 앞이면 안 됨 ('( C )' 를 한 덩이로 — 93쪽)
    let k = j-2; while(k >= 0 && B[k].k === "s") k--;
    if(k >= 0 && B[k].segs && NO_END.has(last(B[k]))) return false;
    if(c.segs && ")]}）］｝〉》」』】〕".includes(first(c))) return false;
    return true;
  }
  if(p.k === "t") return false;                       // 탭 바로 뒤에서는 끊지 않는다 ('B⇥ / : I’m …' 같은 줄이 생겼다)
  if(p.k === "i" || p.k === "r") return false;
  if((c.k === "o" && p.k === "g") || (p.k === "o" && c.k === "g" && NO_START.has(first(c)))) return false;   // 낱말 바로 뒤 글 속 개체(빈칸 그룹) 앞 · 개체 바로 뒤 문장부호 앞에서는 끊지 않음 — 'v____' · '____.' (원본 2과 61쪽 D 01 · 02). 개체 바로 뒤 낱말 앞은 끊음 (원본 1과 34쪽 '____ / a friend like him.' — IDML 도 빈칸 없이 붙음, 2026-11-12 검수 6차)
  if(p.k === "o" || c.k === "o") return p.inline !== false && c.inline !== false;
  if(p.k === "g" && c.k === "g") return !!p.hy;                      // 수능 파이널: 하이픈 뒤
  if(p.k === "c" || c.k === "c"){
    if(NO_START.has(first(c))) return false;
    if(NO_END.has(last(p))) return false;
    return true;
  }
  return false;
}

/* 탭 자리 (mm 목록 → pt) — 없으면 인디자인 기본 36pt 마다 */
function nextTab(x, tabs){
  for(const t of tabs){ const tx = t.자리/NB.MM; if(tx > x + 0.01) return {x:tx, al:t.정렬}; }
  return {x:(Math.floor(x/36)+1)*36, al:"LeftAlign"};
}

/* 줄 나누는 방식 (2026-10-22 C — 문서/결정.md · 인계.md 'C-1 줄 나눔 일반화'):
   '단락'(기본): 문단 전체 최적 (아래 paragraphBreaks). 비용 값은 88~108쪽 원본과 줄 대조(도구/juldaejo.py)로 찾은 것:
     글자늘림 0.05em (늘릴 때 글자 사이 여유) · 좁힘배수 100 (좁히기는 늘리기보다 100배 나쁨) · 좁힐 수 있는 빈칸 = 영문 낱말 사이만
     → 88~108쪽 같은 줄 1,013 → 1,174 / 1,356 (74.7 → 86.6%)
   '한줄': 한 줄씩 채움 (B 단계 방식, 간격 최소까지 좁혀 채움) — 비교용 */
NB.짜기방식 = "단락";
NB.하이픈뒤끊기 = true;                                               // 수능 파이널: 끄면 내신백신과 같음
NB.짜기값 = {글자늘림: 0.05, 좁힘배수: 100, 한글옆좁힘: 0, 넘침허용: 0.35};   // 넘침허용(pt): 원본과 글자 짝 간격(커닝) 차이만큼 넘쳐도 한 줄로 (62쪽 말풍선 'No problem. 그러죠.' 원본은 틀 끝에 딱 맞음 · 우리 0.11mm 넘침, 2026-10-27)
NB.채움간격 = (rMin) => rMin;

/* 단락 → 줄 목록. W = 글상자 안쪽 폭 (pt) */
/* 자간 줄여 줄 당기기 (2026-10-23, 흘리기 엔진이 문단에 덮어씀 '자간줄이기' 한도를 줄 때만):
   두 줄 이상이고 마지막 줄이 12자 이하면 자간을 −10 씩 줄여 다시 짜 보고, 줄이 하나 줄어드는 첫 값을 쓴다 — 원본 디자이너가 상자 글에 손으로 준 자간 (−10 9곳 · −20 4곳 · 한글 −60) */
/* 수능 파이널: 줄 나눔 기억 (2026-11-23) — 쪽마다 이어진 글 전체를 다시 흘려서 (해설 40쪽 × 0.8 초) 같은 단락 · 같은 폭이면 짠 줄을 다시 씀.
   열쇠 = 단락 내용 그대로 (JSON) + 폭 — 맞춤 사다리 등이 서식을 바꾸면 열쇠도 바뀜. 서체를 더 불러오면 NB.폭비우기 가 함께 비움. 비킴 (minX) 은 기억 안 함 */
let 줄기억 = new Map();
const 폭비우기0 = NB.폭비우기; NB.폭비우기 = () => { 줄기억 = new Map(); 폭비우기0(); };
NB.compose = function(para, W, minX){
  if(minX) return compose0(para, W, minX);                         /* 수능 파이널: 줄 나눔 기억 */
  let k; try { k = W + "|" + JSON.stringify(para); } catch(e){ return compose0(para, W, minX); }
  const 있음 = 줄기억.get(k); if(있음) return 있음;
  const r = compose0(para, W, minX); 줄기억.set(k, r); return r;
};
function compose0(para, W, minX){
  const lim = (para.덮어씀 || {}).자간줄이기, r = compose1(para, W, minX);
  if(!lim || r.lines.length < 2) return r;
  const last = r.lines[r.lines.length-1].items.map(b => b.segs ? b.segs.map(s => s.t).join("") : (b.k === "s" ? " " : "")).join("").trim();
  if([...last].length > 12) return r;                 // 마지막 줄이 짧을 때만 (원본: 'homework.' 9자 · '다.' 2자 — 길게 넘친 줄은 디자이너도 그대로 둠)
  const base = NB.paraStyle(para.스타일).자간 || 0;
  for(let t = -10; t >= lim; t -= 10){
    const p2 = {...para, 덮어씀: {...para.덮어씀, 자간줄이기: undefined},
                글조각: para.글조각.map(g => typeof g.글 === "string" && g.글 !== "\u2029" ? {...g, 덮어씀: {...(g.덮어씀 || {}), 자간: ((g.덮어씀 || {}).자간 ?? base) + t}} : g)};
    const r2 = compose1(p2, W, minX);
    if(r2.lines.length < r.lines.length){ r2.자간줄임 = t; return r2; }
  }
  return r;
}   /* 수능 파이널: compose0 = 예전 NB.compose 그대로 (줄 나눔 기억 밖) */
/* minX(줄 번호) → 그 줄 글 시작이 이보다 왼쪽이면 안 됨 (pt, 글상자 안쪽 왼쪽부터) — 비킴: 교사용 풀이 줄이 영역 머리 띠 옆을 지날 때 (원본 93쪽).
   줄마다 폭이 달라 한 줄씩 정하는 방식으로 짠다 */
function compose1(para, W, minX){
  const {P, list} = NB.chars(para);
  어절만 = !!P.어절만;                        /* 수능 파이널: 어절만 */
  const B = boxes(list);
  const Z = P.짜기 || {};
  const ws = Z.낱말간격 || [80,100,133];
  const rMin = ws[0]/ws[1], rMax = ws[2]/ws[1];
  const L = (P.왼쪽||0)/NB.MM, F = (P.첫줄||0)/NB.MM, R = (P.오른쪽||0)/NB.MM, tabs = Array.isArray(P.탭) ? P.탭 : [];
  const right = W - R;
  const align = P.정렬 || "LeftAlign";
  const lines = [];
  if(NB.짜기방식 !== "한줄" && !minX){
    const 손 = P.덩이 !== "이어";                                      // 수능 파이널: 덩이 '이어' = '줄바꿈 안 함' 덩이를 통째로 두되 덩이 앞을 손 줄바꿈 자리로 보지 않음 (여러 주석 한 줄 — 2026-11-17)
    for(const [i, j, forced, x0] of paragraphBreaks(B, {L, F, right, tabs, rMin, rMax, align, 손})){
      const nb = 손 && j < B.length && B[j].a && B[j].a.줄바꿈안함 && !(B[j-1] && B[j-1].a && B[j-1].a.줄바꿈안함) && !(B[j-1] && B[j-1].k === "s" && B[j-2] && B[j-2].a && B[j-2].a.줄바꿈안함);
      lines.push(place(B.slice(i, j), x0, right, align, !!forced, tabs, rMin, rMax, forced === "p" || j >= B.length || nb));   // '줄바꿈 안 함' 덩이가 통째로 다음 줄로 가면 앞 줄은 손 줄바꿈처럼 늘이지 않음 (60쪽 B 02)
    }
    return {P, lines};
  }
  let i = 0, hang = null;                    // hang: 여기까지 들여쓰기 자리
  while(i < B.length){
    const x0 = Math.max(lines.length === 0 ? L + F : (hang !== null ? hang : L), minX ? minX(lines.length) : 0);
    let x = x0, brk = -1, j = i, forced = null, hangNew = null;
    for(; j < B.length; j++){
      const b = B[j];
      if(j > i && canBreak(B, j)) brk = j;
      if(b.k === "n" || b.k === "p"){ forced = b.k; j++; break; }
      if(b.k === "t"){ const tx = nextTab(x, tabs).x; if(tx > right + 0.01 && j > i){ j++; break; } x = tx; continue; }   // 오른끝 너머 탭 = 줄을 나눔
      if(b.k === "i"){ hangNew = x; continue; }
      if(b.k === "r") continue;
      if(b.k === "s"){ x += b.w * NB.채움간격(rMin); continue; }
      if(x + b.w > right + 0.01 && j > i && B.slice(i, j).some(q => q.w > 0 && q.k !== "s")){
        if(brk > i){ j = brk; break; }
      }
      x += b.w;
    }
    const lineB = B.slice(i, j);
    if(hangNew !== null) hang = hangNew;
    lines.push(place(lineB, x0, right, align, forced === null ? false : true, tabs, rMin, rMax, forced === "p" || j >= B.length));
    if(j === i) j++;                          // 안전
    i = j;
  }
  return {P, lines};
};

/* 단락 컴포저 — 문단 전체를 보고 끊을 자리를 고른다 (Knuth–Plass 식: 줄마다 '어색함' = 낱말 간격을 얼마나 좁히고 늘렸나, 합이 가장 작게)
   89쪽 'these' 줄: 간격을 좁혀 한 낱말 더 넣음 ↔ 92쪽 '시작 / 하여': 좁혀 한 글자 더 넣지 않음 — 한 줄씩 정하는 방식으로는 둘 다 맞출 수 없었다.
   어색함: 좁힘 r = 모자란 폭 / (빈칸 × (1 − 최소)), 늘림 r = 남는 폭 / (빈칸 × (최대 − 1)) → 100·r³ (Knuth–Plass 는 1만에서 자르지만 여기서는 자르지 않음). 줄마다 (10 + 어색함)² */
function paragraphBreaks(B, o){
  const {L, F, right, tabs, rMin, rMax, align} = o, n = B.length;
  const justified = /Justified/.test(align);
  // 여기까지 들여쓰기: 그 표시가 든 줄 다음 줄부터 그 자리 (표시는 첫 줄 앞쪽에 있다 — 그 x 는 끊는 자리와 상관없음)
  // 강제 줄바꿈으로 나뉜 토막마다 따로 — 토막 안 첫 '여기까지 들여쓰기' 뒤 줄은 그 자리에서 (82쪽 '⇥ 우리말 ↵ ⇥ 여기까지 [ 보기 말 … ]', 2026-10-23)
  const hangs = [];                          // [{at, x, end}] — at 뒤 · end 앞의 줄 시작
  { let x = L + F, segEnd = -1, found = false;
    for(let k = 0; k < n; k++){ const b = B[k];
      if(b.k === "n" || b.k === "p"){ x = L; found = false; continue; }
      if(b.k === "i" && !found){ let e = k; while(e < n && B[e].k !== "n" && B[e].k !== "p") e++; hangs.push({at: k, x, end: e}); found = true; continue; }
      if(b.k === "t") x = nextTab(x, tabs).x; else if(b.w) x += b.w; } }
  const hangAt = hangs.length ? hangs[0].at : -1, hangX = hangs.length ? hangs[0].x : null;
  const x0Of = i => { if(i === 0) return L + F; for(const h of hangs) if(i > h.at && i <= h.end) return h.x;
    let c = null; for(const h of hangs) if(h.at < i) c = h;                  // 강제 줄바꿈 뒤 토막에 제 표시가 없으면 앞 토막의 '여기까지 들여쓰기' 를 이어 씀 (인디자인과 같게 — 문단 끝까지. 1과 46쪽 18 '① … ↵ → whom')
    return c ? c.x : L; };
  function measure(i, j){                    // 상자 i..j-1 을 보통 간격으로 놓았을 때
    let e = j; while(e > i && (B[e-1].k === "n" || B[e-1].k === "p")) e--; while(e > i && B[e-1].k === "s") e--;
    let x = x0Of(i), region = i;
    for(let k = i; k < e; k++) if(B[k].k === "t" || B[k].k === "i") region = k+1;
    let S = 0, Sh = 0, chars = 0, em = 0, tabOver = false, tabEnd = false;
    for(let k = i; k < e; k++){ const b = B[k];
      if(b.k === "t"){ const tx = nextTab(x, tabs).x;
        if(tx > right + 0.01){ if(k === e - 1 && k > i){ tabEnd = true; break; } tabOver = true; }   // 글상자 오른끝 너머 탭 자리 = 줄을 나눔 (인디자인 — 앞부속 2쪽 '· Grammar in Sentences ⇥⇥⇥ · Check-Up')
        x = tx; continue; }
      if(b.k === "s"){ x += b.w; if(k >= region){ S += b.w; if(NB.짜기값.한글옆좁힘 || !(B[k-1] && B[k-1].k === "c" || B[k+1] && B[k+1].k === "c")) Sh += b.w; } continue; }
      if(b.w){ x += b.w; if(k >= region && b.segs){ chars += b.n || 0; em += b.segs.reduce((t, s) => t + [...s.t].length * s.a.size, 0); } } }
    return {nat: x, S, Sh, chars, em, tabOver, tabEnd};
  }
  const out = [];
  let s0 = 0;
  while(s0 < n){                              // 강제 줄바꿈 · 문단 끝마다 따로
    let s1 = s0; while(s1 < n && B[s1].k !== "n" && B[s1].k !== "p") s1++;
    const forced = s1 < n ? B[s1].k : null, end = s1 < n ? s1 + 1 : n;
    const lastJust = forced === "n";          // 강제 줄바꿈으로 끝난 줄은 양끝 맞춤
    const cand = [];
    for(let k = s0 + 1; k < end; k++) if(canBreak(B, k) || B[k-1].k === "t" && B[k].k !== "t") cand.push(k);   // 탭 뒤 = 그 탭이 오른끝을 넘을 때만 (아래 tabEnd)
    cand.push(end);
    const best = new Map([[s0, {d:0, prev:null}]]);
    const starts = [s0, ...cand.filter(k => k < end)];
    for(const i of starts){
      const bi = best.get(i); if(!bi) continue;
      for(const j of cand){
        if(j <= i) continue;
        const m = measure(i, j), isLast = j === end;
        if(B[j-1].k === "t" && !canBreak(B, j) && !m.tabEnd) continue;       // 탭 뒤에서 끊는 것은 탭이 오른끝을 넘을 때만
        if(m.tabOver && !isLast) continue;                                  // 줄 안에 오른끝 너머 탭 — 그 탭 뒤에서 끊어야 함
        let diff = right - m.nat; if(diff < 0 && diff >= -NB.짜기값.넘침허용) diff = 0;
        let bad;
        const nbAt = o.손 !== false && !isLast && B[j] && B[j].a && B[j].a.줄바꿈안함 && !(B[j-1] && B[j-1].a && B[j-1].a.줄바꿈안함);   // 이 뒤가 '줄바꿈 안 함' 덩이 머리 (통째로 다음 줄 — 디자이너 손 줄바꿈 자리)   /* 수능 파이널: 덩이 '이어' 면 끔 */
        if(m.tabEnd) bad = 0;                                               // 탭으로 나뉜 줄 = 손 줄바꿈처럼 (남는 폭 비용 없음)
        else if(nbAt && diff >= -0.01 && !justified) bad = 0;               // 덩이 앞 줄 = 손 줄바꿈처럼 남는 폭 비용 없음 (원본 '… ⇥↵ (해석)' — 1과 9쪽 F 02 · 03: 예전엔 앞 줄들을 고르게 하려 첫 줄을 일찍 끊음)
        else if(diff < -0.01){
          const shrink = m.Sh * (1 - rMin);                  // 좁힐 수 있는 빈칸 = 영문 낱말 사이 빈칸만 (한글 옆 빈칸은 좁히지 않음 — 102쪽 '알맞은 것 / 을')
          if(diff < -shrink - 0.01){
            if(j !== cand.find(c => c > i)) break;          // 더 길게는 안 됨
            bad = 1e4;                                       // 첫 끊을 자리부터 넘침 (긴 낱말 하나) — 넘치게 두되 크게 벌점
          } else { const r = -diff / shrink; bad = NB.짜기값.좁힘배수 * 100*r*r*r; }
        } else if(!isLast || (justified && lastJust)){        // 왼쪽 맞춤 줄도 남는 폭에 비용 (0 이면 'Fred and / Ted …' 처럼 아무 데서나 끊는다 — 98쪽)
          const st = m.S * (rMax - 1) + NB.짜기값.글자늘림 * m.em;     // J 컴포저는 글자 사이로도 늘린다 (89쪽 'O k a y') — 글자마다 크기 × 글자늘림(em)
          const r = st > 0 ? diff / st : (diff > 0.5 ? 99 : 0);   // 빈칸 없는 줄을 늘리면 글자 사이로만 — 가장 나쁨
          bad = 100*r*r*r;                                  // 상한 없음 — 상한(1만)이면 큰 빈칸 상자가 든 줄들이 동점이 되어 짧은 줄을 골랐다 (107쪽)
        } else bad = 0;
        const d = bi.d + (10 + bad) * (10 + bad);
        const cur = best.get(j);
        if(!cur || d < cur.d) best.set(j, {d, prev:i});
      }
    }
    const seg = []; let k = end;
    if(!best.has(end)){ k = Math.max(...best.keys()); if(k <= s0){ seg.push([s0, end]); k = s0; } else seg.push([k, end]); }
    while(k > s0){ const p = best.get(k).prev; seg.push([p, k]); k = p; }
    seg.reverse().forEach(([i, j]) => out.push([i, j, j === end ? forced : null, x0Of(i)]));
    s0 = end;
  }
  return out;
}

/* 줄 하나 자리 잡기 — 정렬 · 양끝 맞춤 */
function place(lineB, x0, right, align, forcedEnd, tabs, rMin, rMax, paraEnd){
  let e = lineB.length;
  while(e > 0 && (lineB[e-1].k === "n" || lineB[e-1].k === "p")) e--;
  let tabEnd = false; if(!forcedEnd) while(e > 0 && lineB[e-1].k === "t"){ e--; tabEnd = true; }   // 줄 끝 탭 (오른끝을 넘어 줄을 나눈 탭) = 폭 0 — 강제 줄바꿈 앞 탭은 예전 그대로
  while(e > 0 && (lineB[e-1].k === "s" || (lineB[e-1].k === "f" && lineB[e-1].a && lineB[e-1].a.끝비움))) e--;   // 수능 파이널: 끝비움 고정 빈칸 (여러 주석 사이 전각) 도 줄 끝이면 폭 0
  // 줄 끝 빈칸은 폭 0 (글상자 밖으로 내건다) — 강제 줄바꿈 앞 빈칸도 (89쪽 07번: 원본 '에서' 끝 = 110, 빈칸은 111.16 까지)
  const items = lineB.map(b=>({...b, x:0}));
  let x = x0, region = 0;
  items.forEach((b, k) => { if(b.k === "t" || b.k === "i") region = k+1; });   // 늘이고 줄이는 곳 = 마지막 탭 · 들여쓰기 뒤
  const lay = (sp, ls) => {
    x = x0;
    items.forEach((b, k) => {
      b.x = x; b.ls = 0;
      if(b.k === "t"){ b.w = 0; if(k < e) x = nextTab(x, tabs).x; return; }
      if(b.k === "i") return;
      if(b.k === "s"){ b.ww = k >= e ? 0 : b.w * (k >= region ? sp : 1); x += b.ww + (k >= region && k < e ? ls : 0); return; }
      if(b.w == null) return;
      if(k >= e && b.k === "f") return;                                  // 줄 끝 끝비움 고정 빈칸 = 폭 0   /* 수능 파이널 */
      if(k >= region && ls){ b.ls = ls; x += b.w + ls*b.n; } else x += b.w;
    });
    return x;
  };
  let end = lay(1, 0), used = 1;
  const justify = /Justified/.test(align) && !paraEnd && !tabEnd || align === "FullyJustified";     // 강제 줄바꿈(\n)으로 끝난 줄도 양끝 맞춤 (인디자인과 같음 — 89쪽 07 · 12번 첫 줄)
  if(justify || end > right + 0.01){
    const regionB = items.slice(region, e);
    const S = regionB.filter(b=>b.k==="s").reduce((s,b)=>s+b.w,0);
    const nChars = regionB.reduce((s,b)=>s+(b.n||0),0);
    const extra = right - end;
    if(S > 0){
      let r = 1 + extra/S, ls = 0;
      if(r > rMax && justify){ ls = (extra - S*(rMax-1)) / Math.max(1, nChars-1); r = rMax; }
      if(r < rMin) r = rMin;
      if(!justify && r > 1) r = 1;
      end = lay(r, ls); used = r;
    } else if(justify && nChars > 1){
      end = lay(1, extra/(nChars-1));
    }
  }
  const rt = items.findIndex(b => b.k === "r");          // 오른쪽 들여쓰기 탭(\u0008): 그 뒤 내용을 줄 오른끝에 붙인다 (106쪽 글 상자 '\u0008[상자]' — 상자가 칼럼 오른쪽에)
  if(rt >= 0 && end < right){ const d = right - end; items.forEach((b, k) => { if(k > rt) b.x += d; }); end = right; }
  if(align === "CenterAlign" || align === "RightAlign"){
    const d = (right - end) * (align === "CenterAlign" ? 0.5 : 1);
    items.forEach(b=>{ b.x += d; });
  }
  return {items, end, x0, 간격: used};                 // 간격 = 실제 낱말 간격 비율 (보통 1, 좁히면 < 1)
}
NB._시험 = {boxes, paragraphBreaks, canBreak};          // 점검용 (콘솔에서 줄 나눔 들여다보기)
})();
