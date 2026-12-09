/* 복사: ~/Desktop/내신백신_웹조판_v2/편집기/엔진/style.js (2026-11-12, 읽기만 해서 복사 — 원본은 고치지 않음). 이 폴더에서 고친 곳은 '수능 파이널:' 표시 */
/* 견본 패널 읽기 — 포맷 폴더의 template.json(인디자인 스타일) + fonts.json(서체 전각 상자) → 글자마다 서식   (2026-10-22 B 편집기 뼈대, 새로 씀)
   서식이 겹치는 순서: 단락 스타일 → 단락에 덮어쓴 값 → GREP 문자 스타일 → 글조각 문자 스타일 → 글조각에 덮어쓴 값
   (GREP 이 글조각 문자 스타일 아래인지 위인지는 89쪽에서 부딪히는 곳이 없어 아직 확인 못 함 — 부딪히면 대조로 정한다) */
(function(){
const NB = window.NB = window.NB || {};
NB.MM = 25.4/72;                                   // 1pt = 0.3528mm
NB.경고 = [];
const warnOnce = new Set();
NB.warn = (m) => { if(!warnOnce.has(m)){ warnOnce.add(m); NB.경고.push(m); console.warn(m); } };
NB.경고비우기 = () => { NB.경고.length = 0; warnOnce.clear(); };   /* 수능 파이널: 서체를 더 불러와 다시 짤 때 (typeset.html, 2026-11-19) */

NB.포맷폴더 = id => `포맷/${id}/`;   /* 수능 파이널: 기본값 내신백신 뺌 (엔진에 책 이름 없음) */                        // 디자인 포맷 폴더 (편집기/포맷/<이름>/ — 견본 패널 · 서체 · 색표 · 부품 · 지면 규칙 · 코너 구성, 문서/포맷_폴더_규칙.md)
NB.load = async function(base, tname){                                // tname = 덩어리 템플릿 (template_본문.json · template_해설.json — 디자인 시스템 두 덩어리, 2026-11-18)
  NB.base = base;
  if(!document.querySelector("link[data-fonts]")) await new Promise(ok => {   // 그 포맷의 서체 (@font-face — 만들기/fonts_css.py)
    const l = document.createElement("link"); l.rel = "stylesheet"; l.href = base + "fonts.css"; l.setAttribute("data-fonts", base); l.onload = l.onerror = ok; document.head.appendChild(l); });
  const [T, F, C] = await Promise.all([fetch(base+(tname || "template.json")).then(r=>r.json()), fetch(base+"fonts.json").then(r=>r.json()),   /* 수능 파이널: 덩어리 템플릿 이름 */
    fetch(base+"색표.json").then(r=>r.json()).catch(()=>({}))]);
  NB.T = T; NB.F = F; NB.색표 = C;                                  // 색표 = CMYK → 화면색 (ICC, 만들기/colors_icc.py)
  NB.서체바꿈 = await fetch(base+"서체바꿈.json").then(r=>r.json()).catch(()=>({}));   // 서체 바꿈표 — 책 전체 서체를 한 곳에서 갈아 끼움 (비면 견본 그대로)
  NB.부품 = {};                                                      // 부품 목록 (만들기/parts_build.py) — 모양 SVG + 글 자리
  try {
    const man = await fetch(base+"부품/부품.json").then(r=>r.json());
    await Promise.all(Object.entries(man).filter(([k]) => !k.startsWith("_")).map(async ([k, d]) => {
      if(d.파일){
        const s = await fetch(base+"부품/"+encodeURIComponent(d.파일)).then(r=>r.text());
        d.svg = s.replace(/^[\s\S]*?<svg[^>]*>/, "").replace(/<\/svg>\s*$/, "").replace(/<title>[\s\S]*?<\/title>|<desc>[\s\S]*?<\/desc>/g, "")
                 .replace(/<text data-자리="1"[\s\S]*?<\/text>/g, "");   // 피그마용 글은 빼고 — 글은 글 자리로 짠다
        const ids = {}; d.svg = d.svg.replace(/id="([^"]+)"/g, (m, v) => `id="${k}-${v}"`).replace(/url\(#([^)]+)\)/g, (m, v) => `url(#${k}-${v})`);   // 쪽마다 같은 부품 — id 겹침 줄이기
      }
      NB.부품[k] = d;
    }));
  } catch(e){ NB.warn("부품 목록 없음: " + e); }
  return T;
};

/* 색 견본 → 화면 색. 'Black' 은 인디자인이 RGB 로 내보낼 때와 같은 #231f20 */
NB.color = function(name, tint){
  if(!name || name === "None") return null;
  if(name === "Paper") return "#ffffff";
  let hex;
  if(NB.색표 && NB.색표[name]) hex = NB.색표[name];
  else if(name === "Black") hex = "#231f20";
  else {
    const c = NB.T.색[name];
    if(c) hex = c.rgb || c.rgb어림;
    else {
      const m = name.match(/^C=([\d.]+) M=([\d.]+) Y=([\d.]+) K=([\d.]+)$/), r = name.match(/^r(\d+)g(\d+)b(\d+)$/);
      const 같은 = m && Object.values(NB.T.색).find(t => t && t.rgb && Array.isArray(t.cmyk) && t.cmyk.join(" ") === m.slice(1).map(v => +v).join(" "));   /* 수능 파이널: 'C=0 M=0 Y=0 K=35' 같은 이름은 CMYK 가 같은 토큰 화면색으로 (인쇄 판 짝 · 화면 = 디자이너 PDF 와 같은 바꿈, 2026-11-23) */
      if(같은) hex = 같은.rgb;
      else if(m){ const [C,M_,Y,K] = m.slice(1).map(v=>+v/100); hex = "#"+[C,M_,Y].map(a=>Math.round(255*(1-a)*(1-K)).toString(16).padStart(2,"0")).join(""); }
      else if(r) hex = "#"+r.slice(1).map(v=>(+v).toString(16).padStart(2,"0")).join("");
      else { NB.warn(`색 견본 없음: ${name}`); hex = "#231f20"; }
    }
  }
  if(tint == null || tint < 0 || tint >= 100) return hex;
  const v = [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)), t = tint/100;
  return "#"+v.map(x=>Math.round(255-(255-x)*t).toString(16).padStart(2,"0")).join("");
};
NB.isTeacher = (name) => name === "교사용 별색" || name === "교사용-별색" || name === "문제지:교사용";   // 수능 파이널: 토큰 이름도

/* 서체 이름 + 굵기 → fonts.css 의 font-family (견본 패널 서체 열쇠) */
NB.fontSwap = function(fam, sty){                                  // 바꿈표에 있으면 새 서체 PostScript (fonts.css 의 font-family), 없으면 null
  const S = NB.서체바꿈 || {}, e = S.바꿈 && S.바꿈[fam];
  if(!e) return null;
  const W = e.짝 ? (S.굵기짝 || {})[e.짝] || {} : e.굵기 || {}, w = sty || "Regular";
  const ps = W[w] || e["*"] || W["*"];
  if(!ps){ NB.warn(`서체 바꿈표: ${fam} ${w} 짝 없음 — 견본 서체 그대로`); return null; }
  if(!NB.F[ps]) NB.warn(`서체 바꿈표: ${ps} 파일 없음 — python3 만들기/fonts_css.py`);
  return ps;
};
NB.fontKey = function(fam, sty){
  const sw = NB.fontSwap(fam, sty); if(sw) return sw;
  const k = `${fam} ${sty||"Regular"}`.trim();
  if(NB.T.서체[k]) return k;
  const alt = Object.keys(NB.T.서체).find(x => NB.T.서체[x].family === fam);
  NB.warn(`서체 없음: ${k}${alt ? ` → ${alt} 로 대신` : ""}`);
  return alt || k;
};
NB.emTop = (key) => (NB.F[key] && NB.F[key].엠위) || 0.88;     // 전각 상자 위 (em 비율) — 파일 없는 서체는 일본어 전각 상자 기본 0.88

const ATTR = ["서체","굵기","크기","행간","장평","세로비율","자간","색","색농도","밑줄","밑줄색","밑줄굵기","밑줄위치","기준선","위첨자","대소문자","줄바꿈안함","기울기","문자정렬","글선","글선농도","글선굵기","밑줄농도","문항","끝비움","줄높이빼기"];   // 수능 파이널: 문항 = 원고 문항 번호 표시 (그림에 data-q, 서식 아님) · 줄높이빼기 = 줄 높이를 키우지 않는 글 (문항 번호 — frame.js lineMetrics, 2026-11-23)
function pick(dst, src){ if(!src) return dst; for(const k of ATTR) if(src[k] !== undefined && src[k] !== null) dst[k] = src[k]; return dst; }
NB.charStyle = (name) => { if(!name || name.startsWith("$ID/")) return null; const s = NB.T.문자스타일[name]; if(!s) NB.warn(`문자 스타일 없음: ${name}`); return s; };
NB.paraStyle = (name) => { const s = NB.T.단락스타일[name]; if(!s){ NB.warn(`단락 스타일 없음: ${name}`); return NB.T.단락스타일["[No paragraph style]"] || {크기:12, 행간:"Auto", 서체:"Times New Roman MT Std", 굵기:"Regular", 짜기:{}}; } return s; };

/* 글자 서식 하나로 — 단위: 크기 · 행간 pt, 장평 %, 자간 1/1000em */
NB.attrs = function(P, grepCS, cs, ov){
  const a = pick(pick(pick(pick({}, P), NB.charStyle(grepCS)), NB.charStyle(cs)), ov);
  a.font = NB.fontKey(a.서체, a.굵기);
  a.size = a.크기 || 12; a.scale = (a.장평 || 100)/100; a.track = a.자간 || 0;
  const auto = ((P.짜기 && P.짜기.자동행간) || 120)/100;
  a.lead = (a.행간 === "Auto" || a.행간 == null) ? a.size*auto : +a.행간;
  a.fill = NB.color(a.색 || "Black", a.색농도); a.teacher = NB.isTeacher(a.색);
  a.stroke = a.글선 && !/None/.test(a.글선) && a.글선굵기 ? NB.color(a.글선, a.글선농도) : null;   // 글자 테두리 (인디자인 글자 획)
  a.et = NB.emTop(a.font);
  return a;
};

/* 인디자인 GREP → 자바스크립트 정규식. \l · \u (소문자 · 대문자), ~ 특수 문자 몇 가지 */
NB.grepRE = function(src){
  let out = "", inCls = false;
  const Q = {"'": "'\u2018\u2019", '"': '"\u201c\u201d'};          // 인디자인 GREP: ' 는 곧은 · 둥근 작은따옴표 모두, " 는 큰따옴표 모두 (89쪽 I’m 의 ’ 가 Times 로)
  const quote = ch => inCls ? Q[ch] : `[${Q[ch]}]`;
  for(let i = 0; i < src.length; i++){
    const c = src[i];
    if(c === "\\" && (src[i+1] === "'" || src[i+1] === '"')){ out += quote(src[i+1]); i++; continue; }
    if(c === "'" || c === '"'){ out += quote(c); continue; }
    if(c === "\\" && i+1 < src.length){
      const n = src[i+1]; i++;
      if(n === "l") out += inCls ? "a-z" : "[a-z]";
      else if(n === "u") out += inCls ? "A-Z" : "[A-Z]";
      else if(n === "<" || n === ">") out += "\\b";
      else if(/[A-Za-z0-9]/.test(n) || "^$\\.*+?()[]{}|/".includes(n) || (n === "-" && inCls)) out += "\\" + n;
      else out += n;                                        // \' \" 처럼 인디자인은 받지만 자바스크립트(u)는 못 받는 탈출 → 글자 그대로
      continue;
    }
    if(c === "~" && i+1 < src.length){
      const n = src[i+1], map = {"=":"–","_":"—","-":"­","~":"‑","<":" ","/":" ","|":" ",">":" ","m":" ","S":" ","s":" ","b":"\\n","k":"\\n"};
      if(map[n] !== undefined){ out += map[n]; i++; continue; }
    }
    if(c === "[" && !inCls) inCls = true; else if(c === "]" && inCls) inCls = false;
    out += c;
  }
  try { return new RegExp(out, "gu"); } catch(e){ NB.warn(`GREP 식을 읽지 못함: ${src}`); return null; }
};
})();
