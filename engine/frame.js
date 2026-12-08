/* 복사: ~/Desktop/내신백신_웹조판_v2/편집기/엔진/frame.js (2026-11-12, 읽기만 해서 복사 — 원본은 고치지 않음). 이 폴더에서 고친 곳은 '수능 파이널:' 표시 */
/* 글상자 흘리기 — 줄을 위아래로 쌓고 그린다 (SVG 글자 · 기준선에 바로 놓음)   (2026-10-22 B, 새로 씀)
   인디자인 J 컴포저 규칙 (학출 89쪽에서 확인 — 문서/결정.md 2026-10-22 '줄 높이 규칙'):
   · 한 줄 안의 크기가 다른 글자는 전각 상자 가운데를 맞춘다 → 기준선 = 줄 가운데 + (엠위 − 0.5) × 크기
     (엠위 = 서체 전각 상자 위, 편집기/포맷/내신백신/fonts.json: 윤서체 0.80 · Times 0.83)
   · 줄 높이 = 그 줄 가장 큰 글자 크기 (글 속 상자가 더 크면 그 높이). 첫 줄 위 = 글상자 위 + 안여백 (첫 기준선 '전각 상자 높이')
   · 다음 줄 위 = 이번 줄 위 + 이번 줄 행간 (행간 = 그 줄 글자들 행간 중 가장 큰 값 — 문단 끝 ¶ 의 서식도 든다), 문단 사이는 + 뒤 · 앞 간격
   단위: 자리 mm (쪽 재단선 왼쪽 위 = 0), 글자 크기 pt */
(function(){
const NB = window.NB, MM = NB.MM;
const esc = s => s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
const f2 = v => +v.toFixed(3);

function textSVG(t, x, y, a, ls){                                  // 수능 파이널: 글 조각에 문항 표시 (덮어씀 › 문항) 가 있으면 data-q — 해설 문항 쪽을 원고 번호로 찾음 (글자 크기로 찾지 않음, 2026-11-17)
  if(!t.trim()) return "";
  const sp = (a.track/1000*a.size + (ls||0)/a.scale) * MM;
  const tr = `translate(${f2(x)} ${f2(y)})` + (a.scale !== 1 || (a.세로비율 && a.세로비율 !== 100) ? ` scale(${a.scale} ${f2((a.세로비율 || 100)/100)})` : "") + (a.기울기 ? ` skewX(${f2(-a.기울기)})` : "");   // 세로 비율(인디자인 VerticalScale — 기준선에서 위로, 'PART Ⅰ' 의 Ⅰ 115%, 검수 6차 B⑦) · 기울기(Skew, 가짜 기울임 °) — 앞부속 1쪽 머리말 15° (검수 6차 B②). 글 폭은 그대로
  return `<text transform="${tr}" style="white-space:pre;font-kerning:normal;text-rendering:optimizeLegibility" font-family="'${a.font}'" font-size="${f2(a.size*MM)}"${sp ? ` letter-spacing="${f2(sp)}"` : ""} fill="${a.fill}"${a.문항 ? ` data-q="${a.문항}"` : ""}${a.stroke ? ` stroke="${a.stroke}" stroke-width="${f2(a.글선굵기*MM)}" stroke-linejoin="round" paint-order="stroke"` : ""}>${esc(t)}</text>`;   /* 수능 파이널: data-q */
}

/* 줄 하나의 세로 값 (pt) */
function lineMetrics(L){
  let S = 0, lead = 0, obj = 0, et = 0.88, push = false;
  for(const b of L.items){
    const as = b.segs ? b.segs.map(s=>s.a) : [b.a];
    for(const a of as){ if(!a || a.줄높이빼기) continue; if(a.size > S) et = a.et ?? et; S = Math.max(S, a.size); lead = Math.max(lead, a.lead); }   /* 수능 파이널: 줄높이빼기 글 (문항 번호) 은 줄 높이 · 행간을 정하지 않음 (2026-11-23) */
    if(b.k === "o" && b.inline){ obj = Math.max(obj, (b.obj.h||0)/MM); if(b.obj.종류 === "표" || !b.a || b.a.행간 === "Auto" || b.a.행간 == null) push = true; }   // 인디자인: 표는 늘 제 높이, 그 밖 글 속 개체는 자동 행간일 때만 줄을 밂
  }
  if(!S) for(const b of L.items) for(const a of (b.segs ? b.segs.map(s=>s.a) : [b.a])) if(a){ if(a.size > S) et = a.et ?? et; S = Math.max(S, a.size); lead = Math.max(lead, a.lead); }   /* 수능 파이널: 줄에 그 글뿐이면 예전대로 */
  const H = Math.max(S, obj);
  if(obj - lead > 1.5 / MM) push = true;                              // 행간보다 1.5mm 넘게 큰 개체는 고정 행간이어도 밂 — 원본 실측: 쓰기 줄 5.5 · 빈칸 5.6mm (행간 6.0 · 5.3) 안 밂, 낱말 상자 15.6mm (18쪽) · 표 밂
  return {S, H, et, lead: obj > S && push ? Math.max(lead, H + (lead - S)) : lead};   // 큰 글 속 상자: 상자 높이 + (행간 − 글자 크기) — 89쪽 09번 상자 0.14mm 차. 고정 행간 줄의 글 속 개체(쓰기 줄 · 빈칸 묶음)는 밀지 않음 (PART Ⅱ 1과 본문 ① 문항 원본 13.0mm · 밀면 14.8mm, 문법 121쪽 9문항 원본 102mm · 밀면 115mm — 2026-11-10 검수 F)
}

/* 도형 하나 (IDML 개체 꼴: 경로 · 채움 · 선 · 모서리, 글상자면 글까지) — (ox, oy) 만큼 옮겨 그린다. 교사용 별색 도형은 학생용에서 뺀다 */
/* 부품 (만들기/parts_build.py): 모양 = SVG, 글 = 글 자리 ({값} 채움). it = {종류:"부품", 이름, x, y, 값} — (ox, oy) 에 부품 원점 */
NB.partSVG = function(it, ox, oy, opt){
  const d = NB.부품 && NB.부품[it.이름];
  if(!d){ NB.warn(`부품 없음: ${it.이름}`); return ""; }
  if(d.교사 && opt && opt.학생) return "";
  const x0 = d.x || 0, y0 = d.y || 0;
  let svg = d.svg ? `<g transform="translate(${f2(ox - x0)} ${f2(oy - y0)})">${d.svg}</g>` : "";
  for(const fr of (d.글자리 || [])){
    const v = it.값 || {};
    const keys = (d.값 && d.값.length ? d.값 : ["회차", "정답쪽", "제목"]).map(k => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");   // 부품이 밝힌 글 자리 값 ({단계} · {단계이름} …)
    const f2_ = JSON.parse(JSON.stringify(fr).replace(new RegExp(`\\{(${keys})\\}`, "g"), (m, k) => {
      if(v[k] == null){ NB.warn(`부품 ${it.이름}: 값 없음 {${k}}`); return "?"; } return String(v[k]); }));
    svg += NB.layFrame(f2_, ox + fr.x, oy + fr.y, opt).svg;          // 글 자리는 부품 원점 기준
  }
  return svg;
};

NB.부품감싸기 = (o, svg) => o && o.부품 && svg ? `<g data-부품="${o.부품}"${o.부품변형 ? ` data-변형="${o.부품변형}"` : ""}>${svg}</g>` : svg;   /* 수능 파이널: 디자인 요소 (디자인틀 컴포넌트 키) 표시 — 그림은 그대로 (2026-11-23) */
NB.shapeSVG = function(it, ox, oy, opt){
  if(!it) return "";
  if(it.부품 && !it._감쌈) return NB.부품감싸기(it, NB.shapeSVG({...it, _감쌈: true}, ox, oy, opt));   /* 수능 파이널: 디자인 요소 표시 (교재 시스템 견본이 이 자리를 잘라 보여 줌, 2026-11-23) */
  if(it.종류 === "부품") return NB.partSVG(it, ox + (it.x || 0), oy + (it.y || 0), opt);
  if(it.종류 === "Group"){ const g = (it.항목 || []).map(c => NB.shapeSVG(c, ox, oy, opt)).join(""); return it.불투명 != null && it.불투명 < 1 && g ? `<g opacity="${it.불투명}">${g}</g>` : g; }   // 그룹 투명도 (효과 '불투명도' — 말풍선 사람 얼굴 40%, IDML BlendingSetting)
  const hide = c => opt && opt.학생 && NB.isTeacher(c);
  let svg = "";
  if(it.꾸밈 && it.w && it.h){                                        // 수능 파이널: 상자 꾸밈 (디자인틀 — 편지 제목줄 · 창 단추 · 안내문 테 · 접힌 모서리). 자리 = 상자 기준 (오른쪽 · 아래에서 잴 수 있음), 경로의 {w} {h-2.5} 는 그린 상자 크기로. 상자 테 · 글보다 아래에 깔림
    const X = ox + (it.x || 0), Y = oy + (it.y || 0);
    for(const c of it.꾸밈){
      const w = c.w || 0, h = c.h || 0, x = c.오른쪽 != null ? it.w - c.오른쪽 - w : (c.x || 0), y = c.아래 != null ? it.h - c.아래 - h : (c.y || 0);
      const 경로 = c.경로 && c.경로.replace(/\{([wh])([+-][\d.]+)?\}/g, (m, k, d) => f2((k === "w" ? it.w : it.h) + (+d || 0)));
      svg += 경로 ? NB.shapeSVG({...c, 경로, x: 0, y: 0, 모서리: null}, X + x, Y + y, opt) : NB.shapeSVG({...c, x, y}, X, Y, opt);
    }
  }
  let fill = it.채움 && !hide(it.채움) ? NB.color(it.채움, it.채움농도) : null;
  if(it.그라디언트){                                                  // 수능 파이널: 가로 그라데이션 [[위치 %, 색 이름]] (디자인틀 1차 편지 제목줄 — 먹 농도끼리)
    const id = "grd" + (NB.자르기수 = (NB.자르기수 || 0) + 1);
    svg += `<linearGradient id="${id}" x1="0" y1="0" x2="${it.그라디언트방향 === "세로" ? 0 : 1}" y2="${it.그라디언트방향 === "세로" ? 1 : 0}">${it.그라디언트.map(([at, c]) => `<stop offset="${at}%" stop-color="${NB.color(c)}"/>`).join("")}</linearGradient>`;
    fill = `url(#${id})`;
  }
  const stroke = it.선 && !hide(it.선) && it.선굵기 ? NB.color(it.선, it.선농도) : null;
  if(fill || stroke){
    const dash = it.파선 && stroke ? ` stroke-dasharray="${it.파선.map(f2).join(" ")}"${it.선끝 === "둥글게" ? ` stroke-linecap="round"` : ""}` : (it.선끝 === "둥글게" && stroke ? ` stroke-linecap="round"` : "");   /* 수능 파이널: 파선 아닌 선도 둥근 끝 (편지 창 단추 × — IDML EndCap Round, 2026-11-23) */   // 점선 = 길이 0 파선 + 둥근 끝 (인디자인 Japanese Dots — idml_page)
    const paint = `fill="${fill || "none"}"${stroke ? ` stroke="${stroke}" stroke-width="${f2(it.선굵기)}"` : ""}${dash}`;
    if(dash && it.틈색 && it.경로 && !hide(it.틈색)) svg += `<path transform="translate(${f2(ox)} ${f2(oy)})" d="${it.경로}" fill="none" stroke="${NB.color(it.틈색)}" stroke-width="${f2(it.선굵기)}"/>`;   // 파선 틈 색 (밑에 깔고 위에 파선)
    const shape = (dx, dy, pt) => (it.모서리 && it.w && it.h && it.종류 !== "GraphicLine" && !(it.경로 && !boxPath(it.경로)))
        ? `<rect x="${f2(ox + dx + it.x)}" y="${f2(oy + dy + it.y)}" width="${f2(it.w)}" height="${f2(it.h)}" rx="${f2(Math.min(it.모서리, it.h/2, it.w/2))}" ${pt}/>`
      : it.경로 ? `<path transform="translate(${f2(ox + dx)} ${f2(oy + dy)})" d="${it.경로}" ${pt}/>`
      : it.w && it.h ? `<rect x="${f2(ox + dx + (it.x || 0))}" y="${f2(oy + dy + (it.y || 0))}" width="${f2(it.w)}" height="${f2(it.h)}" ${pt}/>` : "";   // 경로 없는 글상자 = 제 상자 (구성과 특징 크림 바탕 2쪽 · 지문 분석 꼬리표 보라 34쪽 — 진단 F-1)
    const sh = it.그림자; if(sh && fill && !hide(sh.색)){                   // 효과 '그림자' — 같은 모양을 비껴 밑에, 크기(흐림)가 있으면 가우스 흐림 (인디자인 크기 ≈ 표준편차 × 2 — 구성과 특징 이름표 1.11mm, 2026-11-10 검수)
      let flt = "";
      if(sh.흐림 > 0){ const id = "shd" + (NB.자르기수 = (NB.자르기수 || 0) + 1); svg += `<filter id="${id}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="${f2(sh.흐림 / 2)}"/></filter>`; flt = ` filter="url(#${id})"`; }
      svg += shape(sh.x, sh.y, `fill="${NB.color(sh.색)}" fill-opacity="${sh.불투명}"${flt}`);
    }
    svg += shape(0, 0, paint);
  }
  if(it.링크 && it.링크.그림 && it.링크.경계 && it.경로){                // 링크 그림 (만들기/links_build.py — PDF 쪽 · 그림 파일 → PNG): 그림 안 좌표(pt) → 변환 → 쪽(mm), 틀 모양으로 잘라 냄 (앞부속 구성과 특징, 2026-11-09)
    const L = it.링크, k = 25.4 / 72, [a, b, c, d, e, f] = L.변환, [l0, t0, r0, b0] = L.경계;
    const id = "pic" + (NB.자르기수 = (NB.자르기수 || 0) + 1);
    const cp = it.모서리 && it.w && it.h && boxPath(it.경로) ? `<rect x="${f2(ox + it.x)}" y="${f2(oy + it.y)}" width="${f2(it.w)}" height="${f2(it.h)}" rx="${f2(Math.min(it.모서리, it.h/2, it.w/2))}"/>` : `<path transform="translate(${f2(ox)} ${f2(oy)})" d="${it.경로}"/>`;   // 둥근 모서리 틀은 둥글게 잘라 냄 (구성과 특징 이름표 3.34mm)
    svg += `<clipPath id="${id}">${cp}</clipPath>`
         + `<g clip-path="url(#${id})"><image href="../${encodeURI(L.그림)}" x="${l0}" y="${t0}" width="${r0 - l0}" height="${b0 - t0}" preserveAspectRatio="none"`
         + ` transform="translate(${f2(ox)} ${f2(oy)}) matrix(${a*k} ${b*k} ${c*k} ${d*k} ${(e - L.원점[0])*k} ${(f - L.원점[1])*k})"/></g>`;
  }
  if(it.그림 && it.w && it.h)                                        // 수능 파이널: 단순 그림 (원고 그림 파일 — src 는 typeset.html 기준 경로)
    svg += `<image href="${encodeURI(it.그림)}" x="${f2(ox + (it.x||0))}" y="${f2(oy + (it.y||0))}" width="${f2(it.w)}" height="${f2(it.h)}" preserveAspectRatio="xMidYMid meet"/>`;
  if(it.안){                                                          // 틀 안에 붙인 것 (안쪽에 붙이기 — 의사소통 말풍선 사람 얼굴 62쪽 · Words 배지 빗금 58쪽)
    const inner = it.안.map(c => NB.shapeSVG(c, ox, oy, opt)).join("");
    if(it.경로){                                                       // 인디자인처럼 틀 모양 밖은 잘라 냄 (2026-10-27 사용자: 58쪽 빗금이 쪽에 퍼져 보임)
      const id = "cut" + (NB.자르기수 = (NB.자르기수 || 0) + 1);
      const shape = it.모서리 && it.w && it.h && boxPath(it.경로) ? `<rect x="${f2(ox + it.x)}" y="${f2(oy + it.y)}" width="${f2(it.w)}" height="${f2(it.h)}" rx="${f2(Math.min(it.모서리, it.h/2, it.w/2))}"/>` : `<path transform="translate(${f2(ox)} ${f2(oy)})" d="${it.경로}"/>`;
      svg += `<clipPath id="${id}">${shape}</clipPath><g clip-path="url(#${id})">${inner}</g>`;
    } else svg += inner;
  }
  if(it.종류 === "TextFrame" && it.문단){
    const r = NB.layFrame(it, ox + (it.x||0), oy + (it.y||0), opt); svg += r.svg;
    if(it._높이고정 && r.over && opt && opt.편집) svg += `<rect x="${f2(ox + (it.x||0) + it.w - 2.4)}" y="${f2(oy + (it.y||0) + it.h - 2.4)}" width="2.4" height="2.4" fill="#fff" stroke="#e00" stroke-width="0.25"/><path d="M${f2(ox + (it.x||0) + it.w - 1.2)} ${f2(oy + (it.y||0) + it.h - 2)}v1.6M${f2(ox + (it.x||0) + it.w - 2)} ${f2(oy + (it.y||0) + it.h - 1.2)}h1.6" stroke="#e00" stroke-width="0.3"/>`;   // 넘친 글 (인디자인 빨간 +) — 편집 화면만
  }
  return svg;
};
function boxPath(d){                                  // 경로 점이 모두 네 모서리에 있으면 (돌리지 않은) 사각형 — 아니면 경로대로 (◆ 글머리 = 45° 돌린 사각형, 62쪽)
  const n = (d.match(/-?[\d.]+/g) || []).map(Number); if(n.length < 8) return true;
  const xs = n.filter((_, i) => i % 2 === 0), ys = n.filter((_, i) => i % 2 === 1);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), e = 0.05;
  return xs.every((x, i) => (Math.abs(x - x0) < e || Math.abs(x - x1) < e) && (Math.abs(ys[i] - y0) < e || Math.abs(ys[i] - y1) < e));
}

/* 표 — 칸마다 채움 · 글(칸 = 작은 글상자) · 네 변 선. 줄 높이 · 칸 너비는 IDML 값 그대로 (C: 원고에서 올 때는 글에 맞춰 늘림) */
NB.tableSVG = function(t, ox, oy, opt){
  const X = [0], Y = [0];
  t.칸너비.forEach(w => X.push(X[X.length-1] + w)); t.줄높이.forEach(h => Y.push(Y[Y.length-1] + h));
  let fills = "", body = "", lines = "";
  for(const [ci_, c] of t.칸들.entries()){
    const [rs, cs] = c.합침 || [1,1];
    const x = ox + X[c.칸], y = oy + Y[c.줄], w = X[c.칸+cs] - X[c.칸], h = Y[c.줄+rs] - Y[c.줄];
    if(c.채움 && c.채움 !== "Paper") fills += `<rect x="${f2(x)}" y="${f2(y)}" width="${f2(w)}" height="${f2(h)}" fill="${NB.color(c.채움, c.채움농도)}"/>`;
    body += NB.layFrame({w, h, 안여백:c.안여백, 세로맞춤:c.세로맞춤, 문단:c.문단}, x, y, opt && opt.열쇠 ? {...opt, 열쇠: `${opt.열쇠}/칸${ci_}`} : opt).svg;   // 표 칸 = 열쇠 …/칸N
    const E = c.선 || {}, ln = (e, x1, y1, x2, y2) => e ? `<line x1="${f2(x1)}" y1="${f2(y1)}" x2="${f2(x2)}" y2="${f2(y2)}" stroke="${NB.color(e.색, e.농도)}" stroke-width="${f2(e.굵기)}"${e.파선 ? ` stroke-dasharray="${e.파선.map(f2).join(" ")}"${e.선끝 === "둥글게" ? ` stroke-linecap="round"` : ""}` : ""}/>` : "";   /* 수능 파이널: 칸 선 파선 · 둥근 끝 (점선 — 해설 오답표 가운데 선, 2026-11-23) */
    lines += ln(E.위, x, y, x+w, y) + ln(E.아래, x, y+h, x+w, y+h) + ln(E.왼, x, y, x, y+h) + ln(E.오른, x+w, y, x+w, y+h);
  }
  return fills + body + lines;
};

/* fr: {w,h, 안여백[위,왼,아래,오른], 세로맞춤, 문단}, (X,Y) = 글상자 왼쪽 위 (mm). opt: {학생:true} */
NB.layFrame = function(fr, X, Y, opt){
  const ins = fr.안여백 || [0,0,0,0];
  let W = (fr.w - ins[1] - ins[3]) / MM;
  if(fr.자동크기 && /Width/.test(fr.자동크기)){        // 폭 자동 = 줄을 나누지 않고 글에 맞춰 넓힘 — 자동 기준점 쪽은 그대로 (인디자인 자동 크기, 63쪽 말풍선 'Thank you for helping me.')
    let mx = 0;
    for(const p2 of (fr.문단 || [])){ const {lines} = NB.compose({...p2, 덮어씀: {...(p2.덮어씀 || {}), 정렬: "LeftAlign"}}, 1e5);
      for(const L of lines){ const vis = L.items.filter(q => q.k !== "p" && q.k !== "n" && q.k !== "s"); if(vis.length) mx = Math.max(mx, Math.max(...vis.map(q => (q.x || 0) + (q.w || 0)))); } }
    if(mx > W){ const grow = (mx - W) * MM, ref = fr.자동기준 || "CenterPoint";
      X -= /Right/.test(ref) ? grow : /Left/.test(ref) ? 0 : grow / 2; W = mx + 0.01; }
  }
  for(const para of (fr.문단 || [])) for(const r of para.글조각){                // 높이를 모르는 글 속 상자 (흘리기 엔진이 원고에서 만든 것) — 안 글을 흘려 높이를 정한다
    const o = r.개체;
    if(o && o.종류 === "TextFrame" && o.w == null && o.문단){            // 폭 없는 글 속 글상자 = 글 폭에 맞춤 (인디자인 자동 크기 — 본문 익히기 고르기 상자 '네모박스', 79쪽)
      const ins2 = o.안여백 || [0,0,0,0]; let wmax = 0;
      for(const p2 of o.문단){ const {lines} = NB.compose({...p2, 덮어씀: {...(p2.덮어씀 || {}), 정렬: "LeftAlign"}}, 1e5);   // 왼쪽 맞춤으로 재어 글 끝 = 글 폭
        for(const L of lines){ const vis = L.items.filter(q => q.k !== "p" && q.k !== "n"); if(!vis.length) continue;
          wmax = Math.max(wmax, Math.max(...vis.map(q => (q.x || 0) + (q.w || 0)))); } }
      o.w = +(wmax*MM + ins2[1] + ins2[3]).toFixed(3);
    }
    if(o && NB.풀이맞춤 && o.개체스타일 === "풀이매담" && o.h != null && !o._h){ o._h = o.h; o.h = null; }   // 재기용 (?fitSolution=1): 원본 풀이 글상자 높이 대신 글 높이로 (원본 단 안 간격 분석)
    if(o && o.종류 === "TextFrame" && o.h == null && o.문단){ const ins2 = o.안여백 || [0,0,0,0]; o.h = +(NB.layFrame({...o, h: null}, 0, 0, opt).bottom + ins2[2]).toFixed(3); }
  }
  const plan = [];                                    // [{L, top(mm), m, para, lft}]
  let top = Y + ins[0], firstLine = true;
  const chain = [{X, Y, h: fr.h, ins, on: !fr.이음남쪽}, ...(fr.이음틀 || []).map(g => ({X: g.x, Y: g.y, h: g.h, ins: g.안여백 || [0,0,0,0], on: !g._남쪽}))];   // on = 지금 그리는 쪽의 글상자 (쪽을 넘어 이어진 글 — 다른 쪽 글상자에 든 줄은 그 쪽에서 그림)   // 이어진 글상자 (인디자인 글 흐름 연결 — 58쪽 Words 왼단 → 오른단, 2026-10-27)
  let ci = 0;
  const paraBottoms = [], paraTops = [], paraCols = [];   /* 수능 파이널: paraCols = 문단 첫 줄이 놓인 이음 글상자 번호 (이어 흐름 쪽 문항 사이 — heullim, 2026-11-19) */                             // 문단마다 마지막 줄 전각 상자 아래 (글상자 위에서 mm) — 흘리기 엔진이 문항을 문단 사이에서 나눌 때
  const KK = (fr.비킴 || []).filter(o => o && o.아래 > o.위);    // 비킴 [{위, 아래, 왼}] (글상자 왼쪽 위에서 mm): 이 높이를 지나는 줄은 '왼' 보다 오른쪽에서 시작 (원본 93쪽 Grammar 띠 옆 풀이 줄)
  let prevM = null, prevTop = null;                                    // 앞 줄 (앞줄기준선부터)
  for(const [pi, para] of (fr.문단 || []).entries()){
    let {P, lines} = NB.compose(para, W);
    if(!firstLine && P.앞줄기준선부터 != null && prevM){                // 글 속 큰 상자 단락 (정답 및 해설 정답 · 해석 상자): 앞 줄 행간 대신 앞 줄 기준선 + 앞 줄 글자 크기 × 이 값 (+ 앞 단락 뒤 · 이 단락 앞) 부터
      const after = top - (prevTop + prevM.lead*MM);                     //   인디자인 해설 IDML 실측: 4쪽 [07-08] 해석 머리(8pt) 기준선 → 상자 위 0.61 + 앞 1.0 · 2쪽 코너 머리(12pt) 기준선 → 정답 상자 0.85 + 뒤 3.0 = 0.2 em. 이 값을 쓴 단락만 (PART Ⅰ · Ⅱ 는 안 씀)
      const base = prevM.H > prevM.S ? prevTop + prevM.H*MM : prevTop + prevM.H*MM/2 + (prevM.et - 0.5)*prevM.S*MM;   // 앞 줄이 상자 줄이면 기준선 = 상자 아래 (상자는 기준선 위에 앉음 — 2쪽 STEP 1 상자 아래 → STEP 2 상자 2.35 = 뒤 1.5 + 0.85)
      top = base + P.앞줄기준선부터*prevM.S*MM + after;
    }
    if(!firstLine) top += (P.앞 || 0);
    if(P.붙임 && ci < chain.length - 1 && !firstLine){                  /* 수능 파이널: 다음과 붙임 (해설 디자인틀 1차 — 문항 머리 · 라벨은 다음 글 첫 줄과 함께, 넘으면 다음 단 맨 위로. readme 6-4) */
      let y = top, last = null;
      const 줄들 = (pp, all) => { const ls = NB.compose(pp, W).lines; return all ? ls : ls.slice(0, 1); };
      for(let j = pi; j < fr.문단.length; j++){
        const pp = fr.문단[j], PP = {...NB.paraStyle(pp.스타일), ...(pp.덮어씀 || {})}, all = j === pi || PP.붙임;
        if(j > pi) y += (PP.앞 || 0);
        for(const L of 줄들(pp, all)){ const m = lineMetrics(L); last = {y, m}; y += m.lead*MM; }
        if(!all) break;
        y += (PP.뒤 || 0);
      }
      const C0 = chain[ci];
      if(last && C0.h && last.y + last.m.H*MM > C0.Y + C0.h - C0.ins[2] + 0.1){ ci++; top = chain[ci].Y + chain[ci].ins[0]; }
    }
    if(KK.length){
      const tops = []; let t = top;
      for(const L of lines){ const m = lineMetrics(L); tops.push([t - Y, t - Y + m.H*MM, m.lead*MM]); t += m.lead*MM; }
      const at = k => { if(k < tops.length) return tops[k]; const [a, z, ld] = tops[tops.length-1]; const d = (k - tops.length + 1) * ld; return [a + d, z + d, ld]; };
      const need = k => { const [a, z] = at(k); let x = 0; for(const o of KK) if(z > o.위 + 0.3 && a < o.아래 - 0.3) x = Math.max(x, (o.왼 - ins[1]) / MM); return x; };
      if(tops.some((_, k) => need(k) > 0)) ({P, lines} = NB.compose(para, W, need));
    }
    for(const [li, L] of lines.entries()){
      const m = lineMetrics(L);
      const C = chain[ci];
      if(ci < chain.length - 1 && C.h && top + m.H*MM > C.Y + C.h - C.ins[2] + 0.1){   // 이 글상자 아래를 넘으면 다음 이어진 글상자 맨 위로 (문단 앞 간격은 글상자 맨 위에서 빼는 인디자인 방식)
        ci++; top = chain[ci].Y + chain[ci].ins[0];
      }
      plan.push({L, top, m, lft: chain[ci].X + chain[ci].ins[1], ci, pi});
      prevTop = top; top += m.lead * MM; prevM = m;
      firstLine = false;
    }
    const firstL = plan[plan.length - lines.length];
    paraTops.push(firstL && lines.length ? +(firstL.top - Y).toFixed(2) : null); paraCols.push(firstL && lines.length ? firstL.ci : null);      // 문단 첫 줄 전각 상자 위 (흘리기 엔진 — 블록 안 풀이가 다음 문항에 닿는지)   /* 수능 파이널: paraCols */
    const lastL = plan[plan.length-1];
    paraBottoms.push(lastL ? +(lastL.top + lastL.m.H*MM - Y).toFixed(2) : 0);
    if(lines.length) top += (P.뒤 || 0);
  }
  // 세로 맞춤 (가운데 · 아래) — 마지막 줄 전각 상자 아래까지를 글 높이로
  let dy = 0;
  if(plan.length && fr.세로맞춤 && fr.세로맞춤 !== "TopAlign" && fr.h && chain.length === 1){
    const last = plan[plan.length-1], used = last.top + last.m.H*MM - (Y + ins[0]), room = fr.h - ins[0] - ins[2];
    dy = fr.세로맞춤 === "CenterAlign" ? (room - used)/2 : fr.세로맞춤 === "BottomAlign" ? room - used : 0;
  }
  let svg = "", anchBottom = null; const anchList = [];   // anchList: 고정 개체 자리 (배지 · 풀이 — 흘리기 엔진이 풀이를 배지 옆으로 비킬 때)                    // 고정 개체 아래 끝 (교사용 풀이가 다음 문항과 겹치는지 — 흘리기 엔진)
  const left = X + ins[1];
  for(const {L, top, m, lft, pi, ci: cj} of plan){
    if(!chain[cj].on) continue;
    const left = lft; let ls = "";               // 줄 하나 — 편집용 열쇠(opt.열쇠)가 있으면 문단마다 <g data-k> 로 감쌈 (2026-10-27 편집 기능)
    const okey = (o) => { if(!(opt && opt.열쇠)) return opt; const ri = (fr.문단[pi].글조각 || []).findIndex(r => r.개체 === o); return {...opt, 열쇠: `${opt.열쇠}:${pi}/${ri}`}; };
    const c = top + dy + m.H*MM/2;                  // 줄 가운데 (mm)
    if(NB.줄기록){                                    // 줄 대조용 (?lines=1): 줄마다 글 · 자리 — 학생용이면 교사용 글은 뺀다
      const t = L.items.map(b => b.segs ? b.segs.filter(s => !(opt && opt.학생 && s.a.teacher)).map(s => s.t).join("") : (b.k === "s" ? " " : "")).join("");
      NB.줄기록.push({쪽: NB.지금쪽, x: f2(left + (L.items[0] ? L.items[0].x : 0)*MM), y: f2(c), 글: t, 간격: +(L.간격 || 1).toFixed(3)});
    }
    for(const b of L.items){
      if(b.k === "o"){
        if(!b.inline){                                // 사용자 지정 고정 (배지 · 교사용 풀이 · 체크): 흐름 밖. 기준점 왼쪽 위 · 고정 글자 자리 · 줄 기준선만 —
          const o = b.obj, A = o.고정설정 || {};      //   '줄 기준선' = J 컴포저 줄 전각 상자 아래 (89쪽 07번 배지 0.09mm)
          const fromFrame = A.HorizontalReferencePoint === "TextFrame" && (A.AnchorPoint || "TopLeftAnchor") === "TopLeftAnchor";   // 가로 기준 = 글상자 (본문 분석 Q 정답 — 보조단 글 왼쪽에서)
          if((A.AnchorPoint || "TopLeftAnchor") === "TopLeftAnchor" && ((A.HorizontalReferencePoint || "AnchorLocation") === "AnchorLocation" || fromFrame) && (A.VerticalReferencePoint || "LineBaseline") === "LineBaseline"){
            let ox = fromFrame ? left + (o.고정x || 0) : left + b.x*MM + (o.고정x || 0); let oy = c + m.H*MM/2 + (o.고정y || 0);
            if(o.아래맞춤 != null && o.h != null) oy = c + m.H*MM/2 - o.h + o.아래맞춤;   // 옆 풀이: 아래를 고정 줄 아래(+아래맞춤)에 맞추고 위로 (원본 67 · 101쪽)
            if(!fromFrame && b.x*MM + (o.고정x || 0) > W*MM + 0.5) ox = left + b.x*MM - (o.고정x || 0);
            if(o.옮김){ ox += o.옮김.dx || 0; oy += o.옮김.dy || 0; }   // 편집기에서 끌어 옮긴 교사용 풀이 (고침 '풀이…', 2026-10-27)
            if(o.h != null) anchBottom = Math.max(anchBottom ?? -1e9, oy + o.h);
            anchList.push({파일: o.파일 || o.이름 || "", 스타일: o.개체스타일 || "", x: +ox.toFixed(2), y: +oy.toFixed(2), w: +(o.w || 0).toFixed(2), h: +((o.글자리 && o.글자리[0] ? o.글자리[0].h : o.h) || 0).toFixed(2)});   // 글상자 폭을 넘으면 고정 글자 자리 − 어긋남 (교사용 풀이 '풀이매담' +78: 줄 끝 탭 뒤 고정 → 원본은 글 시작 자리, 90쪽)
            ls += o.종류 === "Group" ? (o.항목 || []).map(it => NB.shapeSVG(it, ox, oy, okey(o))).join("") : NB.shapeSVG({...o, x:0, y:0}, ox, oy, okey(o));
          } else NB.warn(`고정 개체 자리 규칙 없음: ${JSON.stringify(A)}`);
          continue;
        }
        const o = b.obj, ox = left + b.x*MM, oy = c + m.H*MM/2 - (o.h||0) - (o.기준선이동 || 0)*MM;   // 바닥 = 줄 전각 상자 아래 (89쪽 빈칸 밑줄 0.06mm · 대화 상자 · 표 위 = 줄 위), 감싼 글자 기준선 이동(pt)만큼 위로 (64쪽 TOPIC 띠 점)
        if(o.종류 === "표") ls += NB.부품감싸기(o, NB.tableSVG(o, ox, oy, okey(o)));   /* 수능 파이널: 부품 표시 */
        else if(o.종류 === "Group") ls += NB.부품감싸기(o, (o.항목 || []).map(it => NB.shapeSVG(it, ox, oy, opt)).join(""));
        else ls += NB.shapeSVG({...o, x:0, y:0}, ox, oy, okey(o));
        continue;
      }
      if(b.k === "s" && b.a && b.a.밑줄 && !(opt && opt.학생 && (b.a.teacher || NB.isTeacher(b.a.밑줄색)))){        // 밑줄 낱말 사이 빈칸도 잇는다 (앞뒤가 같은 밑줄일 때 — 본문 분석 'has solved' 형광펜 · 'a club at our school')
        const i2 = L.items.indexOf(b), nx = L.items[i2+1], pv = L.items[i2-1];
        if(nx && nx.segs && nx.segs[0].a.밑줄 && pv && pv.segs && pv.segs[pv.segs.length-1].a.밑줄 && nx.segs[0].a.밑줄색 === b.a.밑줄색){
          const a = b.a, y = c + (a.et - 0.5)*a.size*MM - (a.기준선||0)*MM;
          const uy = y + (a.밑줄위치 != null ? a.밑줄위치 : a.size*0.1)*MM, uw = (a.밑줄굵기 != null ? a.밑줄굵기 : a.size/20)*MM;
          ls = `<line x1="${f2(left + b.x*MM)}" y1="${f2(uy)}" x2="${f2(left + nx.x*MM)}" y2="${f2(uy)}" stroke="${NB.color(a.밑줄색 || a.색 || "Black", a.밑줄색 ? a.밑줄농도 : a.색농도)}" stroke-width="${f2(uw)}"/>` + ls;
        }
      }
      if(!b.segs) continue;
      let x = left + b.x*MM;
      const sp = L.items[L.items.indexOf(b)+1];
      const tail = sp && sp.k === "s" ? " " : "";          // 낱말 뒤 빈칸을 실제 글자로 (PDF 에서 낱말이 원본처럼 나뉘게 — 자리에는 영향 없음)
      for(const [si, s] of b.segs.entries()){
        const a = s.a, w = NB.width(s.t, a) + (b.ls||0)*[...s.t].length;
        const y = (a.문자정렬 === "AlignEmTop" ? c - m.H*MM/2 + a.et*a.size*MM : c + (a.et - 0.5)*a.size*MM) - (a.기준선||0)*MM;   // 문자 정렬 '전각 상자 위': 글자 전각 상자 위 = 줄 위 (번호 ⇥ 상자 — 번호가 상자 위쪽에)
        if(!(opt && opt.학생 && a.teacher)){
          let ul = "";
          if(a.밑줄 && !(opt && opt.학생 && NB.isTeacher(a.밑줄색))){      // 밑줄 색이 교사용 별색이면 학생용에서 뺌 (본문 익히기 ① 고르기 정답 답선 '#교사용답밑줄' — 원본 학출엔 없음)
            const uy = y + (a.밑줄위치 != null ? a.밑줄위치 : a.size*0.1)*MM, uw = (a.밑줄굵기 != null ? a.밑줄굵기 : a.size/20)*MM;
            ul = `<line x1="${f2(x)}" y1="${f2(uy)}" x2="${f2(x + w*MM)}" y2="${f2(uy)}" stroke="${NB.color(a.밑줄색 || a.색 || "Black", a.밑줄색 ? a.밑줄농도 : a.색농도)}" stroke-width="${f2(uw)}"/>`;
          }
          const thick = a.밑줄 && (a.밑줄굵기 || 0) > a.size * 0.3;          // 굵은 밑줄 = 형광펜 (본문 분석 '#교_본문_형광펜' 13pt) — 글 밑에 깐다
          ls += (thick ? ul : "") + textSVG(s.t + (si === b.segs.length-1 ? tail : ""), x, y, a, b.ls) + (thick ? "" : ul);
        }
        x += w*MM;
      }
    }
    svg += opt && opt.열쇠 && ls ? `<g data-k="${opt.열쇠}:${pi}">${ls}</g>` : ls;
  }
  const lastP = plan[plan.length-1];
  const bottom = lastP ? lastP.top + dy + lastP.m.H*MM : Y;
  const inked = [...plan].reverse().find(q => q.L.items.some(b => (b.segs && b.segs.some(s => s.t.trim())) || (b.k === "o" && b.inline)));   // 눈에 보이는 마지막 줄 (빈 문단 · 빈 줄 빼고)
  const ink = inked ? inked.top + dy + inked.m.H*MM : Y;
  const lineBoxes = plan.map(q => { const vis = q.L.items.filter(it => (it.segs && it.segs.some(sg => sg.t.trim())) || (it.k === "o" && it.inline));   // 줄마다 글 가로 범위 (흘리기 엔진 — 첨삭 메모가 다음 줄 글에 닿는지)
    if(!vis.length) return null; return [+((q.lft + Math.min(...vis.map(it => it.x)) * MM) - X).toFixed(2), +((q.lft + Math.max(...vis.map(it => it.x + (it.w || 0))) * MM) - X).toFixed(2), +(q.top + dy - Y).toFixed(2), +(q.top + dy + q.m.H*MM - Y).toFixed(2)]; }).filter(Boolean);
  const CL = chain[lastP ? lastP.ci : 0];
  return {svg, bottom, ink, paraBottoms, paraTops, paraCols, lineBoxes, lines: plan.length, over: CL.h ? bottom > CL.Y + CL.h + 0.5 : false, overBy: CL.h ? +(bottom - CL.Y - CL.h).toFixed(1) : 0, anch: anchBottom, anchList};   /* 수능 파이널: paraCols */
};
})();
