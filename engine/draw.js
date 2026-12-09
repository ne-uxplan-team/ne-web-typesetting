/* 복사: ~/Desktop/내신백신_웹조판_v2/편집기/엔진/draw.js (2026-11-12, 읽기만 해서 복사 — 원본은 고치지 않음). 이 폴더에서 고친 곳은 '수능 파이널:' 표시 */
/* 쪽 그리기 — 마스터(쪽 번호 · 꼬리말) + 글상자들 → 쪽 SVG (도련 포함)   (2026-10-22 B, 새로 씀)
   마스터 개체는 견본 패널 '마스터' 그대로 (IDML 마스터 글상자 자리 · 글조각 서식). 쪽 번호 = {쪽번호}. 짝수 쪽 = 왼쪽 */
(function(){
const NB = window.NB;

/* 쪽을 넘어 이어진 글상자 모으기 — 그리기 전에 쪽들(차례대로)을 한 번 (앱 · PDF 화면). 같은 글(story) 글상자를 쪽 차례 · 쌓인 순서로 */
NB.이음준비 = function(pages){
  const R = {};
  for(const pg of pages) if(pg) [...(pg.글상자 || [])].map((f, i) => ({f, i})).sort((a, b) => (a.f.순서 ?? 0) - (b.f.순서 ?? 0))
    .forEach(({f, i}) => { if(f.종류 === "TextFrame" && f.story) (R[f.story] = R[f.story] || []).push({쪽: pg.쪽, f, i}); });
  for(const k in R){ const L = R[k]; const h = L.findIndex(x => !x.f.이어짐 && x.f.문단 && x.f.문단.length); if(h > 0) L.unshift(...L.splice(h, 1)); if(h < 0 || L.length < 2) delete R[k]; }
  NB.이야기 = R;
};

NB.masterSVG = function(name, no, opt, lesson){
  const M = NB.T.마스터[name];
  if(!M){ NB.warn(`마스터 없음: ${name}`); return ""; }
  const pg = M.length === 2 ? M[no % 2 === 0 ? 0 : 1] : M[0];
  let svg = "";
  for(const e of pg.개체){
    if(e.종류 !== "TextFrame" || !e.글조각) continue;
    const para = {스타일: e.단락스타일 || "$ID/NormalParagraphStyle", 덮어씀: e.정렬 ? {정렬: e.정렬} : {},
      글조각: e.글조각.map(r => ({글: (lesson ? r.글.replace(/^Lesson\s*\d+\s+\S.*$/, lesson) : r.글).replace(/\{쪽번호\}/g, String(no)), 문자스타일: null,   // 쪽 꼬리말 레슨 = 원고 레슨 (page.레슨줄, 흘리기 엔진)
        덮어씀: Object.fromEntries(Object.entries({서체:r.서체, 굵기:r.굵기, 크기:r.크기, 색:r.색, 기준선:r.기준선, 자간:r.자간}).filter(([k,v]) => v != null))}))};
    svg += NB.layFrame({w:e.w, h:e.h, 안여백:[0,0,0,0], 세로맞춤:e.세로맞춤 || "TopAlign", 문단:[para]}, e.x, e.y, opt).svg;
  }
  return svg;
};

/* 쪽 하나: {쪽, 마스터, 글상자[]} → <svg> */
NB.pageSVG = function(page, opt){
  NB.지금쪽 = page.쪽;
  const S = NB.T.판면, B = S.도련, W = S.판형.가로, H = S.판형.세로;
  let body = "", under = "", over = 0, overMax = 0;
  const items = [...(page.글상자 || [])].sort((a, b) => (a.순서 ?? 0) - (b.순서 ?? 0));   // 인디자인 쌓인 순서대로 (아래 것 먼저)
  for(const f of items) if(f.종류 === "TextFrame" && f.문단 && f.story){                 // 이어진 글상자: 같은 글(story)의 뒤 글상자들을 첫 글상자에 달아 흘림
    const nx = items.filter(g => g !== f && g.이어짐 && g.story === f.story);
    if(nx.length) f.이음틀 = nx;
  }
  const lay = {};                                                       // 쪽을 넘어 이어진 글 (본문 분석 76 → 77 · 78쪽, 2026-10-27 사용자 '오른쪽 쪽이 비어 있니') — NB.이음준비 가 모은 같은 글 글상자 전체로 흘리고 이 쪽 글상자 줄만
  const R = NB.이야기 || {};
  for(const f of items){
    const all = f.종류 === "TextFrame" && f.story && R[f.story];
    if(!all || all.length < 2 || !all.some(x => x.쪽 !== page.쪽)) continue;
    const mine = all.filter(x => x.쪽 === page.쪽);
    if(!mine.length || mine[0].f !== f || lay[f.story]){ f._건너뜀 = true; continue; }   // 이 쪽의 같은 글 글상자 중 첫 것만 그 글을 흘림
    const H0 = all[0];
    lay[f.story] = {...H0.f, 이음남쪽: H0.쪽 !== page.쪽, 이음틀: all.slice(1).map(x => ({...x.f, _남쪽: x.쪽 !== page.쪽})), _열쇠: `${H0.쪽}:${H0.i}`};
    f._건너뜀 = false;
  }
  for(const f of items){
    if(f.종류 === "TextFrame" && f.story && lay[f.story]){
      if(f._건너뜀){ if(f.채움 || f.선) body += NB.shapeSVG({...f, 문단:null}, 0, 0, opt); continue; }
      if(f.채움 || f.선) body += NB.shapeSVG({...f, 문단:null}, 0, 0, opt);
      const g = lay[f.story]; body += NB.layFrame(g, g.x, g.y, opt && opt.편집 ? {...opt, 열쇠: g._열쇠} : opt).svg;   // 편집 열쇠 = 첫 글상자 (글은 거기 들어 있음)
      continue;
    }
    if(f.종류 === "TextFrame" && f.문단){
      if(f.채움 || f.선) body += NB.shapeSVG({...f, 문단:null}, 0, 0, opt);
      const r = NB.layFrame(f, f.x, f.y, opt && opt.편집 ? {...opt, 열쇠: `${page.쪽}:${page.글상자.indexOf(f)}`} : opt); body += f.회전 && f.회전점 ? `<g transform="rotate(${f.회전} ${f.회전점[0]} ${f.회전점[1]})">${r.svg}</g>` : r.svg;   /* 수능 파이널: 글상자 회전 (OMR 뒷면 「자르는 선」 180°, 2026-12-02) */ if(r.over){ over++; overMax = Math.max(overMax, r.overBy || 0); }   // 편집: 문단마다 열쇠 '쪽:글상자:문단[/글조각:문단 …]
      if(NB.틀기록) NB.틀기록.push({쪽: page.쪽, 순서: f.순서, x: f.x, y: f.y, w: f.w, h: f.h, 글바닥: +r.bottom.toFixed(2), 잉크바닥: +r.ink.toFixed(2), 문단바닥: r.paraBottoms, 문단위: r.paraTops, 줄상자: r.lineBoxes, 줄: r.lines, 고정바닥: r.anch != null ? +r.anch.toFixed(2) : null, 고정들: (r.anchList || []).map(o => ({...o, x: +(o.x - f.x).toFixed(2), y: +(o.y - f.y).toFixed(2)}))});   // 지면 규칙 분석용 (?frame=1)
    }
    else if((f.순서 ?? 0) < 0 && f.종류 !== "TextFrame") under += NB.shapeSVG(f, 0, 0, opt);   // 쪽 바탕 (순서 < 0 — 흘리기 쪽바탕_<코너>)은 마스터 아래: 원본 54 · 106쪽 서술형 주황 바탕 위에 쪽 번호가 보임 (인디자인 층 — 쪽 번호 층이 위)
    else if(f.종류 !== "TextFrame" || f.채움 || f.선) body += NB.shapeSVG(f, 0, 0, opt);   // 글 없는 글상자도 채움 · 선은 그림 (구성과 특징 크림 바탕 2쪽 — 진단 F-1)
  }
  if(over) NB.warn(`${page.쪽}쪽: 넘친 글상자 ${over} (최대 ${overMax.toFixed(1)}mm)`);
  return `<svg class="page" data-p="${page.쪽}" xmlns="http://www.w3.org/2000/svg" viewBox="${-B} ${-B} ${W+2*B} ${H+2*B}" width="${W+2*B}mm" height="${H+2*B}mm">`
    + `<rect x="${-B}" y="${-B}" width="${W+2*B}" height="${H+2*B}" fill="#fff"/>`
    + under + NB.masterSVG(page.마스터 || "B-마스터", page.표시쪽 ?? page.쪽, opt, page.레슨줄)
    + (page.회전 === 90 ? `<g transform="matrix(0 1 -1 0 ${W} 0)">${body}</g>` : page.회전 === -90 ? `<g transform="matrix(0 -1 1 0 0 ${H})">${body}</g>` : body) + `</svg>`;   /* 수능 파이널: 쪽 회전 — 눕혀 놓는 쪽 (OMR 답안지, 2026-12-02): 쪽 글상자는 바로 선 좌표 (가로 H × 세로 W), 90 = 시계 방향 · −90 = 반대 */
};
})();
