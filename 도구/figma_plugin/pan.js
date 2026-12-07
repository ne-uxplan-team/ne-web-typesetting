/* 디자인 시스템 판 (2026-11-18) — 피그마 판 1차 꼴 그대로: 왼쪽 디자인 시스템 (컬러 · 서체 · 문자 스타일 · 디자인 요소 13) / 오른쪽 동료 디자인 지면 8쪽 + 번호 영역.
   덩어리 (2026-11-18 오후): '디자인 시스템 판' 페이지 하나에 섹션 둘 [본책] · [해설] — 섹션 이름으로 찾음 (엔진의 공통 = 먹 단계 · 종이는 두 섹션 컬러 칸에 '공통' 표시로 같이 보임).
     [본문 판 만들기] = [본책] 섹션만 다시 그림 (옛 [공통] 섹션이 있으면 그 섹션만 지움 — 색 스타일은 남김) · [해설 판 만들기] = [해설] 섹션만 (먹 단계 · 종이 색 스타일은 있는 것을 가져다 씀).
     다른 섹션 · 다른 페이지 · 섹션 밖 (동료가 따로 그린 것) 은 건드리지 않음. 해설 텍스트 스타일 · 색 스타일 · 컴포넌트 이름 앞 = '해설/'.
   PAN = pan_build.py 가 엔진 디자인틀 (포맷/파이널_1차) · IDML 에서 만든 값. 이름 = 엔진 키 (스타일 · 컴포넌트) — 내보내기 · 반영이 이름으로 짝지음.
   판 규칙: 컴포넌트 안 글 = 텍스트 스타일만 · 색 = 색 스타일만 · 고정 부품은 크기 고정 · 늘어나는 부품은 오토 레이아웃 + 안쪽 여백. 간격 규칙 · 넘침 사다리 · 쪽 배치는 넣지 않음. */
const PX = 72 / 25.4;                                                   // mm → px (1 pt = 1 px)
const PINK = { r: 0.91, g: 0.18, b: 0.45 }, BLUE = { r: 0.15, g: 0.45, b: 0.95 };   // 빨강 = 부품 번호 · 파랑 = 서체 번호 (판 표시만)
function tbadge(parent, t, x, y) {                                      // 서체 번호 T1 … (파란 둥근 꼬리표)
  const w = 14 + t.length * 7, b = figma.createRectangle(); parent.appendChild(b); b.name = '서체 ' + t; b.resize(w, 18); b.x = x; b.y = y; b.cornerRadius = 9; b.fills = [{ type: 'SOLID', color: BLUE }];
  const s = figma.createText(); parent.appendChild(s); s.fontName = LABELB || LABEL; s.fontSize = 11; s.characters = t; s.fills = [{ type: 'SOLID', color: { r: 1, g: 1, b: 1 } }];
  s.textAlignHorizontal = 'CENTER'; s.textAutoResize = 'NONE'; s.resize(w, 14); s.x = x; s.y = y + 2; s.name = '서체 번호 글 ' + t; b.locked = s.locked = true;
  return w;
}
const PANREP = { 대체: [], 맞추는중: [], 못만듦: [] };
async function 해(이름, fn) {                                          // 한 항목에서 오류가 나도 판 전체는 계속 — 끝에 '못 만든 것' 목록
  try { return await fn(); } catch (e) { PANREP.못만듦.push(`${이름}: ${e && e.message ? e.message : e}`); return null; }
}
let PTS = {}, PPS = {}, LABEL = null, LABELB = null;                                   // 텍스트 스타일 · 색 스타일 (이름 → 스타일) · 판 안내 글 서체

function plog(m) { figma.ui.postMessage({ type: 'log', msg: m }); }
function hexRGB(h) { h = h.replace('#', ''); return { r: parseInt(h.slice(0, 2), 16) / 255, g: parseInt(h.slice(2, 4), 16) / 255, b: parseInt(h.slice(4, 6), 16) / 255 }; }

async function loadFirst(cands) {
  for (const f of cands) { try { await figma.loadFontAsync(f); return f; } catch (e) { } }
  return null;
}
function famCands(f) {                                                  // 서체 이름 변형 (피그마 서체 목록 이름이 다를 수 있음)
  const fams = [f.family, f.family.replace(/([a-z])([A-Z])/g, '$1 $2'), { NanumMyeongjo: '나눔명조', NanumGothic: '나눔고딕' }[f.family]].filter(Boolean);
  const stys = [f.style, f.style.replace(/([a-z])([A-Z])/g, '$1 $2')];
  const out = []; for (const a of fams) for (const b of stys) out.push({ family: a, style: b }); return out;
}

/* ---------- 색 스타일 (이름 = 색.json 토큰) ---------- */
async function panColors(list, keep) {                                // keep = 이미 있는 스타일은 그대로 (공통 — 본문 · 해설이 같이 씀)
  const have = await figma.getLocalPaintStylesAsync();
  for (const c of list) await 해(`색 스타일 ${c.name}`, async () => {
    const old = have.find(x => x.name === c.name);
    if (old && keep) { PPS[c.name] = old; return; }
    const s = old || figma.createPaintStyle();
    s.name = c.name; s.description = `${c.group} · ${c.desc}`;
    s.paints = c.gradient
      ? [{ type: 'GRADIENT_LINEAR', gradientTransform: c.세로 ? [[0, 1, 0], [-1, 0, 1]] : [[1, 0, 0], [0, 1, 0]], gradientStops: c.gradient.map(([p, h]) => ({ position: p, color: { ...hexRGB(h), a: 1 } })) }]
      : [{ type: 'SOLID', color: hexRGB(c.rgb) }];
    PPS[c.name] = s;
  });
}

/* 글 상자 위 → 첫 줄 기준선 (px) — 서체 파일 hhea 위 · 아래 · 줄 사이 (pan_build 위아래), 고정 행간이면 남는 높이를 위아래 반씩
   (2026-11-19 — 전엔 0.9 em · 0.8 em 어림: 회 표지 안내 글 (행간 26 pt) 이 2 mm 내려가 ○ 기호가 떠 보였음) */
function 글기준(역할) {
  const st = PD.styles.find(x => x.name === 역할), z = PTS[역할].fontSize, m = st && st.위아래;
  if (!m) return z * 0.9;
  const 글높이 = (m[0] + m[1]) * z, 줄 = st.lead || (m[0] + m[1] + m[2]) * z;
  return (줄 - 글높이) / 2 + m[0] * z;
}

/* ---------- 텍스트 스타일 (이름 = 엔진 글 역할 · 컴포넌트 칸) ---------- */
async function panText() {
  const have = await figma.getLocalTextStylesAsync();
  for (const st of [...PD.styles, ...PD.chars.filter(c => c.make)]) await 해(`텍스트 스타일 ${st.name}`, async () => {
    let f = await loadFirst(famCands(st.font));
    if (!f) { f = await loadFirst([{ family: 'Inter', style: 'Regular' }]); PANREP.대체.push(`${st.name}: ${st.font.family} ${st.font.style} 없음 → ${f.family} (이 컴퓨터에 서체 설치 필요)`); }
    const s = have.find(x => x.name === st.name) || figma.createTextStyle();
    s.name = st.name; s.fontName = f; s.fontSize = st.size;
    s.lineHeight = st.lead ? { value: st.lead, unit: 'PIXELS' } : { unit: 'AUTO' };
    s.letterSpacing = { value: (st.track || 0) / 10, unit: 'PERCENT' };
    s.paragraphIndent = Math.max(0, st.indent || 0);                    // 피그마는 0 이상만 — 내어쓰기 (음수) 는 설명란에 엔진 값 (pan_build)
    s.textDecoration = st.underline ? 'UNDERLINE' : 'NONE';
    s.description = st.desc;
    PTS[st.name] = s;
  });
}

/* ---------- 서체 표 (항목 · 텍스트 스타일 줄마다 제 값 · 견본) — runPan · 판맞추기 같이 씀 ---------- */
async function 서체표그리기(left, y, LW) {
  const COL = [['번호', 64], ['항목', 132], ['텍스트 스타일', 250], ['서체', 420], ['굵기', 580], ['크기 pt', 640], ['행간 pt', 700], ['자간', 760], ['견본', 820]];
  const MK = Object.fromEntries((PD.fontmarks || []).map(m => [m.항목, m]));
  const head = F(left, '표 머리', 48, y, LW - 96, 36, { fill: BAND, r: 8 }); head.locked = true;
  for (const [h, x] of COL) await L(left, h, x, y + 10, 12, { color: SUB });
  y += 36;
  let 묶 = null;
  for (const it of PD.items) await 해(`서체 줄 ${it.항목}`, async () => {
    if (it.묶음 !== 묶) { 묶 = it.묶음; F(left, '묶음 ' + 묶, 48, y, LW - 96, 30, { fill: BAND }).locked = true; await L(left, 묶, 64, y + 8, 11, { color: SUB }); y += 30; }
    y += 6;
    for (const [k, r] of it.rows.entries()) {
      const smp = PTS[r.style] ? await T(left, r.style, (RL().서체 || {})[r.style] || r.sample, { x: 820, y }) : null;
      const note = r.들여쓰기주의 ? 14 : 0, h = Math.max(36 + note, (smp ? smp.height : 0) + 12);
      if (smp) smp.y = y + (h - smp.height) / 2;
      const mid = y + (h - note) / 2 - 8;
      if (k === 0) {
        const mk = MK[it.항목];
        if (mk && mk.T) tbadge(left, mk.T, 64, mid - 1); else await L(left, '지면 없음', 64, mid + 1, 10, { color: SUB });
        await L(left, it.항목, 132, mid, 13, { color: INK, bold: true });
      }
      const cell = async (k, text, x) => {                            // 표 칸 — 누르면 견본으로 (스타일이 오른쪽에 보임) · 스타일이 바뀌면 따라 고침 (판표고침)
        const t = await L(left, String(text), x, mid, 12, { color: INK });
        if (smp) { t.setPluginData('견본id', smp.id); if (k) 따라감(t, PTS[r.style], k, String(text), INK); }
        return t;
      };
      const sn = await cell(null, r.style, 250); sn.name = '스타일 줄 · ' + r.style;
      if (note) { const w = await L(left, '들여쓰기 칸 건드리지 않기', 250, mid + 17, 10, { color: AMBER }); w.name = '들여쓰기 주의 · ' + r.style; }
      await cell('서체', r.서체, 420); await cell('굵기', r.굵기, 580); await cell('크기', r.크기, 640); await cell('행간', r.행간, 700); await cell('자간', r.자간, 760);
      y += h;
    }
    y += 6; F(left, '줄', 48, y, LW - 96, 1, { fill: LINE }).locked = true; y += 1;
  });
  return y;
}

/* ---------- 간격 규칙 표 (참고 — 판에서 고치지 않음) — 본문 G1~G14 · 해설 J1~J11 (값 = 디자인틀, 엔진과 같음) ---------- */
async function 간격표그리기(left, y) {
  if (!(V().간격규칙 || []).length) return y;
  const 표 = n => { n.setPluginData('간격표', '1'); return n; };
  표(await L(left, '간격 규칙 — 엔진 값 (참고 · 판에서 고치지 않음)', 48, y, 22, { color: INK, bold: true }));
  표(await L(left, V().간격머리 || '잣대: 위가 글 = 마지막 줄 기준선 · 아래가 글 = 첫 줄 대문자 윗선 · 상자 = 선. 동료 메모의 프레임 값을 글자 기준으로 바꾼 확정 값 (IDML readme 6-1). 오른쪽 아래 엔진 조판 쪽이 이 값으로 짜임', 48, y + 34, 12, { color: SUB })); y += 70;
  for (const [rid, nm, v] of V().간격규칙) {
    const b = 표(F(left, rid, 48, y, 64, 28, { fill: rid === 'G14' ? { r: 0.51, g: 0.27, b: 0.82 } : rid === '+' ? { r: 0.55, g: 0.55, b: 0.55 } : { r: 0.18, g: 0.63, b: 0.26 }, r: 8 })); b.locked = true;
    await L(b, rid, 12, 6, 13, { color: { r: 1, g: 1, b: 1 }, bold: true });
    표(await L(left, nm, 128, y + 5, 14, { color: INK })); 표(await L(left, v, 560, y + 5, 14, { color: INK, bold: true })); y += 38;
  }
  return y + 30;
}

/* ---------- 엔진 값으로 맞추기 (판 그대로) — 2026-11-23: 동료가 고친 판 (그림 · 코멘트) 은 두고, 엔진 값만 판 스타일 · 색에 넣음 ----------
   텍스트 스타일 · 색 스타일 = 지금 디자인틀 값 (없는 스타일은 새로) · 간격 규칙 표만 다시 · 옛 판에 남은 변형 · 색 정리. 컴포넌트 그림 · 지면 · 수정 코멘트는 손대지 않음 */
async function 판맞추기() {                                            // = 본문 · 해설 판을 지금 엔진 값으로 다시 그림 (수정 코멘트는 같은 자리에 남김) + 옛 판 찌꺼기 정리 → 엔진 = 피그마 (2026-11-23 명진)
  const 전 = (await figma.getLocalTextStylesAsync()).length;
  for (const 덩 of ['본문', '해설']) { plog(`${덩} 판 — 엔진 값으로 다시 …`); await runPan(덩); }
  const 결과 = [];
  const 옛색 = (await figma.getLocalPaintStylesAsync()).find(s => s.name === '해설-별색');
  if (옛색) { const 씀 = figma.root.findAll(n => n.fillStyleId === 옛색.id || n.strokeStyleId === 옛색.id).length; if (!씀) { 옛색.remove(); 결과.push("옛 색 '해설-별색' 지움"); } else 결과.push(`옛 색 '해설-별색' — 쓰는 곳 ${씀} 이라 남김`); }
  const 옛글 = ['밑줄'];                                                  // 11/18 판이 만들던 문자 스타일 — 지금은 디자인 요소 13 '밑줄' (선) 이 맡음. 쓰는 곳 없으면 지움
  for (const s of (await figma.getLocalTextStylesAsync()).filter(s => 옛글.includes(s.name))) {
    const 씀 = figma.root.findAll(n => n.type === 'TEXT' && (n.textStyleId === s.id || (typeof n.getStyledTextSegments === 'function' && n.getStyledTextSegments(['textStyleId']).some(g => g.textStyleId === s.id)))).length;
    if (!씀) { s.remove(); 결과.push(`옛 스타일 '${s.name}' 지움 (밑줄은 디자인 요소 13)`); } else 결과.push(`옛 스타일 '${s.name}' — 쓰는 곳 ${씀} 이라 남김`);
  }
  const 엔진글 = new Set([...PAN.본문.styles, ...PAN.본문.chars.filter(c => c.make), ...PAN.해설.styles].map(s => s.name));
  const 밖 = (await figma.getLocalTextStylesAsync()).filter(s => !엔진글.has(s.name)).map(s => s.name);
  plog(`엔진 값으로 맞춤 — 본문 · 해설 판 다시 (텍스트 스타일 ${전} → ${(await figma.getLocalTextStylesAsync()).length})${결과.length ? ' · ' + 결과.join(' · ') : ''}` + (밖.length ? `\n엔진에 없는 텍스트 스타일 (손대지 않음 — 쓸지 정하면 엔진에 넣거나 지움): ${밖.join(' · ')}` : ''));
  figma.notify('엔진 값으로 맞춤 — 판 전체 = 엔진, 수정 코멘트는 그대로');
}

/* ---------- 그리기 도우미 ---------- */
async function T(parent, styleName, chars, opt = {}) {                 // 글 = 텍스트 스타일만 (+ 색 스타일)
  const t = figma.createText(); parent.appendChild(t);
  const st = PTS[styleName]; await figma.loadFontAsync(st.fontName);
  await t.setTextStyleIdAsync(st.id); t.characters = chars; t.name = opt.name || styleName;
  await t.setFillStyleIdAsync(PPS[opt.color || '먹-100'].id);
  if (opt.w) { t.textAutoResize = 'HEIGHT'; t.resize(opt.w, t.height); }
  if (opt.align) t.textAlignHorizontal = opt.align;
  if (opt.x != null) { t.x = opt.x; t.y = opt.y; }
  if (opt.grow) t.layoutGrow = 1;
  return t;
}
const HC = r => ({ 메인: '해설/해설-별색', 메인_8: '해설/해설-별색-8', 메인_10: '해설/해설-별색-10', 메인_15: '해설/해설-별색-15', 메인_20: '해설/해설-별색-20', 상자라인: '먹-70', 상자라인_50: '먹-35', 먹: '먹-100', 종이: '종이', 쪽번호: '해설/먹-80' })[r] || r;   // 해설 색역할 → 색 스타일 (해설/색.json 바꿈과 같게)
const HS = r => '해설/' + r, HK = () => PD.vals.해설, HW = () => (PD.vals.해설단폭 || 89.5) * PX;   // 해설 단 폭 (지면 › 해설 › 단 — 본문 88.5 와 다름)                     // 해설 텍스트 스타일 · 해설_세트 엔진값
const 영 = /([A-Za-z0-9](?:[A-Za-z0-9'.,:;!?%&$\/\-–()\[\]{}+=* ]*[A-Za-z0-9'.)\]}%!?])?)/;   // 엔진 흘림_해설1차 와 같은 나눔 (한글 · 영어/숫자 · 원문자)
function 섞기(text, 한, 영어 = 'answer_본문_영어숫자', 원 = 'answer_본문_원문자') {   // 한 줄 글 → [[스타일, 글], …] — 한글 8 · 영어 8.5 Inter · 원문자 Gothic A1 (readme 7-1)
  const out = [];
  for (const [i, part] of text.split(영).entries()) {
    if (!part) continue;
    if (i % 2) { out.push([HS(영어), part]); continue; }
    for (const [j, p2] of part.split(/([\u2460-\u2473])/).entries()) if (p2) out.push([HS(j % 2 ? 원 : 한), p2]);
  }
  return out;
}
async function 놓기(parent, parts, x, 기준선, opt = {}) {                 // 글을 기준선 자리 (mm) 에 — 디자이너 인쇄 PDF 실측 자리 그대로 (피그마 글 상자 위 → 기준선 = 글기준). opt.right = 오른쪽 끝 x (mm) · opt.center = 가운데 폭 (mm)
  const t = await TR(parent, parts, { name: opt.name || parts.map(p => p[1]).join('') });
  t.y = 기준선 * PX - 글기준(parts[0][0]);
  t.x = opt.right != null ? opt.right * PX - t.width : opt.center != null ? (opt.center * PX - t.width) / 2 : x * PX;
  return t;
}
function 전각가운데(box, t, 스타일, H) {                                   // 높이 고정 상자 안 한 줄 — 인디자인처럼 전각 상자를 가운데 (기준선 = (H − 크기) / 2 + 0.88 × 크기). 피그마 기본 가운데는 서체 위아래 높이라 한글이 아래로 처짐 (2026-11-23 라벨)
  const z = PTS[스타일].fontSize, 기준 = 글기준(스타일), 목표 = (H - z) / 2 + 0.88 * z;
  box.counterAxisAlignItems = 'MIN'; box.paddingTop = Math.max(0, 목표 - 기준); box.paddingBottom = 0;
  box.counterAxisSizingMode = 'FIXED'; box.resize(box.width, H);
}
async function 칸채움(cell, 선이름, 선pt) {                               // 표 칸 — 줄 높이에 맞춰 늘림 · 선은 가운데 (이웃 칸 선과 겹쳐 한 줄)
  try { cell.layoutSizingVertical = 'FILL'; } catch (e) { cell.layoutAlign = 'STRETCH'; }
  if (선이름) { await cell.setStrokeStyleIdAsync(PPS[선이름].id); cell.strokeWeight = 선pt; cell.strokeAlign = 'CENTER'; }   // 면은 그대로
}
async function TR(parent, parts, opt = {}) {                            // 한 글 안 여러 스타일 [[스타일, 글, (색 스타일)], …]
  const t = figma.createText(); parent.appendChild(t);
  for (const [s] of parts) await figma.loadFontAsync(PTS[s].fontName);
  await t.setTextStyleIdAsync(PTS[parts[0][0]].id);
  t.characters = parts.map(p => p[1]).join(''); t.name = opt.name || parts.map(p => p[0]).join(' + ');
  let i = 0;
  for (const [s, c] of parts) { if (c.length) await t.setRangeTextStyleIdAsync(i, i + c.length, PTS[s].id); i += c.length; }
  await t.setFillStyleIdAsync(PPS[opt.color || '먹-100'].id);
  if (parts.some(p => p[2])) { let j = 0; for (const [, c, col] of parts) { if (col && c.length && t.setRangeFillStyleIdAsync) await t.setRangeFillStyleIdAsync(j, j + c.length, PPS[col].id); j += c.length; } }   // 글 조각마다 색 스타일 (해설 정답표 · 문항 머리)
  if (opt.w) { t.textAutoResize = 'HEIGHT'; t.resize(opt.w, t.height); }
  if (opt.align) t.textAlignHorizontal = opt.align;
  if (opt.grow) t.layoutGrow = 1;
  return t;
}
async function L(parent, text, x, y, size = 12, opt = {}) {             // 판 안내 글 (컴포넌트 밖 — 직접 값 허용) · 서체 = 교재 시스템 화면 글꼴 (Pretendard)
  const t = figma.createText(); parent.appendChild(t);
  t.fontName = opt.bold ? LABELB : LABEL; t.fontSize = size; t.characters = text; t.x = x; t.y = y; t.locked = true;   // 판 안내 글 = 잠금 (눌리지 않음 — 고쳐도 엔진과 안 이어짐)
  t.fills = [{ type: 'SOLID', color: opt.color || { r: 0.2, g: 0.2, b: 0.2 } }];
  if (opt.w) { t.textAutoResize = 'HEIGHT'; t.resize(opt.w, t.height); }
  return t;
}
function F(parent, name, x, y, w, h, opt = {}) {
  const f = figma.createFrame(); if (parent) parent.appendChild(f);
  f.name = name; f.x = x; f.y = y; f.resize(Math.max(1, w), Math.max(1, h)); f.fills = opt.fill ? [{ type: 'SOLID', color: opt.fill }] : []; f.clipsContent = false;
  if (opt.r) f.cornerRadius = opt.r;
  return f;
}
async function styled(n, fill, stroke, sw) {                            // 면 · 선 = 색 스타일만
  if (fill) await n.setFillStyleIdAsync(PPS[fill].id); else n.fills = [];
  if (stroke) { await n.setStrokeStyleIdAsync(PPS[stroke].id); n.strokeWeight = sw; n.strokeAlign = 'INSIDE'; }
  else if ('strokes' in n && n.strokes.length) n.strokes = [];   // 선 없음 = 선 지움 — 피그마 벡터는 기본 검정 선이 있어 '선 색 직접 값' 이 됐음 (2026-11-23 첫 반영 전 검사)
}
function auto(n, dir, gap, pad, fixedW) {                               // 늘어나는 부품 — 오토 레이아웃 + 안쪽 여백 (mm)
  n.layoutMode = dir; n.itemSpacing = gap || 0;
  [n.paddingTop, n.paddingRight, n.paddingBottom, n.paddingLeft] = (pad || [0, 0, 0, 0]).map(v => v * PX);
  if (dir === 'VERTICAL') { n.primaryAxisSizingMode = 'AUTO'; n.counterAxisSizingMode = 'FIXED'; }
  else { n.primaryAxisSizingMode = 'FIXED'; n.counterAxisSizingMode = 'AUTO'; }
  if (fixedW) n.resize(fixedW, Math.max(1, n.height));                  // 빈 오토 레이아웃 높이 0 → 피그마 resize 는 0.01 이상만
  if (dir === 'VERTICAL') { n.primaryAxisSizingMode = 'AUTO'; n.counterAxisSizingMode = 'FIXED'; } else { n.primaryAxisSizingMode = 'FIXED'; n.counterAxisSizingMode = 'AUTO'; }   // resize 뒤에 다시 — 피그마는 resize 가 두 축을 고정으로 바꿀 수 있음
}
function circle(parent, n, x, y, d = 22, color = PINK) {
  const c = figma.createEllipse(); parent.appendChild(c); c.resize(d, d); c.x = x; c.y = y; c.fills = [{ type: 'SOLID', color }]; c.name = '번호 ' + n; c.locked = true;
  const t = figma.createText(); parent.appendChild(t); t.fontName = LABELB || LABEL; t.fontSize = d * 0.55; t.characters = String(n);
  t.fills = [{ type: 'SOLID', color: { r: 1, g: 1, b: 1 } }]; t.textAlignHorizontal = 'CENTER'; t.textAlignVertical = 'CENTER'; t.textAutoResize = 'NONE'; t.resize(d, d); t.x = x; t.y = y;   // 원 가운데 t.name = '번호 글 ' + n; t.locked = true;
}

/* ---------- 디자인 요소 13 (컴포넌트 · 이름 = 엔진 키 · 변형 = 컴포넌트 속성) ---------- */
let PD = null;                                                          // 지금 그리는 덩어리 (PAN.본문 · PAN.해설)
const V = () => PD.vals;
const RL = () => PD.real || {};                                        // 엔진에 조판한 샘플 1회 견본 (pan_build real_samples — 없으면 우리 견본)
const COLW = () => V().지면.단.폭 * PX;
async function box(parent, kind, sample) {                              // 먹선 상자 (지문 상자 · 요약문 상자 안)
  const b = figma.createFrame(); parent.appendChild(b); b.name = '상자'; b.fills = [];
  const i = V().먹선.안여백; auto(b, 'VERTICAL', 0, [i.위, i.오른, i.아래, i.왼], COLW());
  await styled(b, null, '먹-100', V().먹선.선_pt);
  await T(b, '영어 들여쓰기 뒤0', sample, { w: COLW() - (i.왼 + i.오른) * PX });
  return b;
}
const DRAW = {
  async '쪽_머리.첫쪽'(c) {
    const H = V().머리.첫쪽, G = V().첫쪽글, W = 187 * PX, y0 = 14; c.resize(W, (42 - y0) * PX + 1);
    for (const g of H.글줄) await T(c, `쪽_머리.첫쪽.${g.칸 === '부제' ? '부제' : '과목'}`, G[g.칸], { w: W, align: 'CENTER', x: 0, y: (g.y - y0) * PX });
    await T(c, '회 안 쪽 번호', '1', { w: 10 * PX, align: 'RIGHT', x: W - 10 * PX, y: (V().머리.쪽번호.y - y0) * PX });
    for (const t of H.꼬리표) {
      const x = t.오른쪽 != null ? W - t.오른쪽 * PX - t.w * PX : (t.x || 0) * PX;
      const r = figma.createRectangle(); c.appendChild(r); r.name = '꼬리표 ' + t.칸; r.x = x; r.y = (t.y - y0) * PX; r.resize(t.w * PX, t.h * PX);
      r.cornerRadius = Math.min(t.모서리, t.h / 2) * PX; await styled(r, null, '먹-100', t.선굵기_pt);
      await T(c, t.칸 === '교시' ? '쪽 번호' : '쪽_머리.첫쪽.회', (G[t.칸] || '').replace('{회}', '1'), { w: t.w * PX, align: 'CENTER', x, y: (t.글y - y0) * PX });
    }
    const ln = figma.createRectangle(); c.appendChild(ln); ln.name = '머리선'; ln.x = 0; ln.y = (42 - y0) * PX - 0.5; ln.resize(W, 1); await styled(ln, '먹-100');
  },
  async '쪽_머리'(c, v) {                                               // 쪽 틀 — 짝수 (왼쪽 쪽) / 홀수 (오른쪽 쪽)
    const G = V().지면, left = v === '짝수', Lm = left ? G.여백.바깥 : G.여백.안쪽, W = (G.단.폭 * 2 + G.단.간격) * PX;
    c.resize(225 * PX, 300 * PX); await styled(c, '종이', null);
    await T(c, '쪽 머리 글', '영어 영역', { w: W, align: 'CENTER', x: Lm * PX, y: V().머리.글.y * PX });
    await T(c, '회 안 쪽 번호', left ? '2' : '3', { w: 10 * PX, align: left ? 'LEFT' : 'RIGHT', x: (left ? Lm : Lm + 187 - 10) * PX, y: V().머리.쪽번호.y * PX });
    const hl = figma.createRectangle(); c.appendChild(hl); hl.name = '머리선'; hl.x = Lm * PX; hl.y = G.머리선.y * PX - G.머리선.굵기_pt / 2; hl.resize(W, G.머리선.굵기_pt); await styled(hl, '먹-100');
    const mx = Lm + G.단.폭 + G.단.간격 / 2, ml = figma.createRectangle(); c.appendChild(ml); ml.name = '단 구분선';
    ml.x = mx * PX - G.가운데선.굵기_pt / 2; ml.y = G.머리선.y * PX; ml.resize(G.가운데선.굵기_pt, (G.본문.일반쪽.아래 - G.머리선.y) * PX); await styled(ml, '먹-100');
    const n = G.쪽번호; await T(c, '쪽 번호', left ? '- 2 -' : '- 3 -', { w: n.폭 * PX, align: 'CENTER', x: n.x[left ? '왼쪽쪽' : '오른쪽쪽'] * PX, y: n.y[0] * PX });
  },
  async '지문_상자'(c, v) {
    const R1 = RL(), S0 = 'Every spring, our reading club plants flowers in the school garden. This year we invite every student to join us.';
    const S = { 먹선: R1.먹선, 장문: R1.장문, '요약문 지문': R1['요약문 지문'] }[v] || S0;
    if (v === '장문 표기') {
      const r = R1['장문 표기'] || ['(A)', S0];
      auto(c, 'VERTICAL', 0, null, COLW());
      await T(c, '요약문 (A)(B)', r[0], { w: COLW(), align: 'CENTER' });
      await box(c, '장문', r[1]); return;
    }
    if (v === '편지') {
      const E = V().편지, i = E.안여백; auto(c, 'VERTICAL', 0, [i.위, i.오른, i.아래, i.왼], E.폭 * PX);
      await styled(c, null, E.선색, E.선_pt); c.cornerRadius = E.모서리 * PX;
      const bar = figma.createRectangle(); c.appendChild(bar); bar.layoutPositioning = 'ABSOLUTE'; bar.name = '편지 제목줄'; bar.x = 0; bar.y = 0; bar.resize(E.폭 * PX, E.띠.h * PX); if (E.띠.모서리) bar.cornerRadius = E.띠.모서리 * PX; await styled(bar, '지문_상자.편지.띠');
      const 색 = k => !k ? null : k === 'Paper' ? '종이' : k === '문제지:먹' ? '먹-100' : k.replace(/^문제지:회색_(\d+)$/, '먹-$1');   // 엔진 색 이름 → 판 색 스타일
      for (const [k, d] of E.단추.entries()) {                          // 엔진 꾸밈 그대로 (창 단추 · 기호 — 2026-11-23 마스터 인쇄 PDF 실측)
        if (!d.w && !d.경로) continue;
        const x = (E.폭 - (d.오른쪽 || 0) - (d.w || 0)) * PX, y = (d.y || 0) * PX, 이름 = d._ || '창 단추 ' + (k + 1);
        if (d.종류 === 'GraphicLine') {
          const v = figma.createVector(); c.appendChild(v); v.layoutPositioning = 'ABSOLUTE'; v.name = 이름;
          v.vectorPaths = [{ windingRule: 'NONE', data: d.경로.replace(/([\d.]+)/g, m => String(+(+m * PX).toFixed(3))).replace(/([ML])/g, ' $1 ').trim() }];
          v.x = x; v.y = y; await styled(v, null, 색(d.선), d.선굵기 * PX); v.strokeAlign = 'CENTER'; if (d.선끝 === '둥글게') v.strokeCap = 'ROUND';
          continue;
        }
        const r = figma.createRectangle(); c.appendChild(r); r.layoutPositioning = 'ABSOLUTE'; r.name = 이름;
        r.x = x; r.y = y; r.resize(d.w * PX, (d.h || d.w) * PX); if (d.모서리) r.cornerRadius = d.모서리 * PX;
        await styled(r, 색(d.채움), 색(d.선), (d.선굵기 || 0) * PX); if (d.선) r.strokeAlign = 'CENTER';
      }
      await T(c, '영어 본문', (R1.편지 || ['Dear Club Members,', 'We are happy to share some news with you.', 'Sincerely,', 'Mina Park']).join('\n'), { w: (E.폭 - i.왼 - i.오른) * PX });   // 편지 = 영어 본문 (첫 줄 안 들임 — 엔진 18번과 같게, 2026-11-19)
      return;
    }
    const i = V().먹선.안여백; auto(c, 'VERTICAL', 0, [i.위, i.오른, i.아래, i.왼], COLW()); await styled(c, null, '먹-100', V().먹선.선_pt);
    await T(c, '영어 들여쓰기 뒤0', S, { w: COLW() - (i.왼 + i.오른) * PX });
  },
  async '지문_상자.요약문'(c) {
    auto(c, 'VERTICAL', 0, null, COLW());
    const A = V().화살표, cell = F(c, '화살표 칸', 0, 0, COLW(), (A.칸높이 || A.칸 || 8) * PX); cell.layoutAlign = 'STRETCH';
    const ar = figma.createVector(); cell.appendChild(ar); ar.name = '화살표';
    ar.vectorPaths = [{ windingRule: 'NONZERO', data: (A.경로 || 'M1.14 0 L3.01 0 L3.01 2.225 L4.15 2.225 L2.075 3.85 L0 2.225 L1.14 2.225 Z').replace(/([\d.]+)/g, m => String(+(+m * PX).toFixed(3))).replace(/([MLZ])/g, ' $1 ').trim() }];   // 엔진 화살표 경로 그대로 (지문_상자 › 화살표)
    ar.x = COLW() / 2 - (A.w || 4.15) * PX / 2; ar.y = ((A.칸높이 || A.칸 || 8) - (A.h || 3.85)) * PX / 2; await styled(ar, '먹-100');
    await box(c, '요약문', RL().요약문 || 'Because surging exports raise the value of a currency, exporters may have to choose between losing buyers and accepting a smaller profit.');
  },
  async '지문_상자.안내문'(c) {                                          // 엔진 꾸밈 그대로 (지문_상자 › 안내문 › 꾸밈 = IDML u12c0 · u12be) — 오른쪽 아래 모서리를 깎은 테 + 접힘 (K15). 글이 늘면 아래 모서리 · 접힘이 따라 내려감 (제약 = 아래)
    const A = V().안내문, i = A.안여백, W = COLW(); auto(c, 'VERTICAL', 0, [i.위, i.오른, i.아래, i.왼], W);
    await styled(c, null, '먹-100', 0.4); c.strokeRightWeight = 0; c.strokeBottomWeight = 0;   // 테 = 위 · 왼쪽만 프레임 선, 오른쪽 · 아래 · 깎은 선은 따로 (모서리 깎기)
    const r = RL().안내문 || ['Spring Reading Festival', 'Join us for a week of stories and games!', '• When: April 1 to April 7, 2027', '• Where: School Library'];
    await T(c, '영어 제목', r[0], { w: W - (i.왼 + i.오른) * PX, align: 'CENTER' });
    await T(c, '안내문 본문', r.slice(1).join('\n'), { w: W - (i.왼 + i.오른) * PX });
    const H = c.height, w = W / PX, h = H / PX, 점 = 경 => [...경.replace(/\{w\}/g, w).replace(/\{h-([\d.]+)\}/g, (_, d) => h - d).replace(/\{h\}/g, h).matchAll(/[ML]\s*([\d.]+)\s+([\d.]+)/g)].map(m => [+m[1] * PX, +m[2] * PX]);
    const 테 = 점(A.꾸밈[0].경로), 굵 = (A.꾸밈[0].선굵기 || 0.141) * PX, [, , 깎1, 깎2] = 테;   // 테 = (0,0) (0,h) (깎1) (깎2 = w, h−) (w,0)
    const 붙임 = (n, 이름, x, y, con) => { c.appendChild(n); n.layoutPositioning = 'ABSOLUTE'; n.name = 이름; n.x = x; n.y = y; n.constraints = con; return n; };
    const 오 = 붙임(figma.createRectangle(), '테 오른쪽', W - 굵, 0, { horizontal: 'MAX', vertical: 'STRETCH' }); 오.resize(굵, 깎2[1]); await styled(오, '먹-100');
    const 아 = 붙임(figma.createRectangle(), '테 아래', 0, H - 굵, { horizontal: 'MIN', vertical: 'MAX' }); 아.resize(깎1[0], 굵); await styled(아, '먹-100');
    const 빗 = 붙임(figma.createVector(), '깎은 모서리', 깎1[0], 깎2[1], { horizontal: 'MAX', vertical: 'MAX' });
    빗.vectorPaths = [{ windingRule: 'NONE', data: `M 0 ${깎1[1] - 깎2[1]} L ${깎2[0] - 깎1[0]} 0` }]; await styled(빗, null, '먹-100', 굵); 빗.strokeAlign = 'CENTER';
    const 풀기 = 경 => {                                                 // 경로 그대로 (M · L · C · Z — 곡선 접힘, 2026-11-23 마스터 인쇄 PDF) → 피그마 벡터 글 (px, 자기 왼쪽 위 기준)
      const t = 경.replace(/\{([wh])([+-][\d.]+)?\}/g, (_, k, d) => (k === 'w' ? w : h) + (+d || 0)).match(/[MLCZ]|-?[\d.]+/g), xs = [], ys = [];
      let 짝 = 0; for (const v of t) if (!/[MLCZ]/.test(v)) (짝++ % 2 ? ys : xs).push(+v * PX);
      const x0 = Math.min(...xs), y0 = Math.min(...ys); 짝 = 0;
      return { x0, y0, data: t.map(v => /[MLCZ]/.test(v) ? v : (+(+v * PX - (짝++ % 2 ? y0 : x0)).toFixed(2))).join(' ') };
    };
    const Z = A.꾸밈[1], 접힌 = 풀기(Z.경로);
    const 접힘 = 붙임(figma.createVector(), '접힘 (K15)', 접힌.x0, 접힌.y0, { horizontal: 'MAX', vertical: 'MAX' });
    접힘.vectorPaths = [{ windingRule: 'NONZERO', data: 접힌.data }]; await styled(접힘, '먹-15', Z.선 ? '먹-100' : null, (Z.선굵기 || 0) * PX); if (Z.선) 접힘.strokeAlign = 'CENTER';   // 마스터: K15 면 + 먹 0.35 pt 테
  },
  async '도표_자리'(c) {
    const D = V().도표;
    if (D.가안svg) {                                                    // 가안 도표 (디자인틀 › 도표_자리 › 가안 — 동료 IDML 도표, 원고 도표 아님, 2026-11-19) — 벡터 그대로 · 색은 먹 단계 색 스타일로 잇기
      const g = figma.createNodeFromSvg(D.가안svg); c.appendChild(g); g.name = '가안 도표 — 동료 IDML (원고 도표 아님)';
      g.rescale(COLW() / g.width); g.x = 0; g.y = 0; c.resize(COLW(), g.height); c.fills = [];
      const 짝 = Object.entries(PPS).map(([n, st]) => [n, (st.paints[0] || {}).color]).filter(([, k]) => k);
      const 견본 = p => { if (!p || p.type !== 'SOLID') return null; const m = 짝.find(([, k]) => Math.abs(k.r - p.color.r) + Math.abs(k.g - p.color.g) + Math.abs(k.b - p.color.b) < 0.02); return m && PPS[m[0]]; };
      for (const n of [g, ...g.findAll()]) {
        if ('fills' in n && n.fills !== figma.mixed && n.fills.length === 1) { const st = 견본(n.fills[0]); if (st) await n.setFillStyleIdAsync(st.id); }
        if ('strokes' in n && n.strokes.length === 1) { const st = 견본(n.strokes[0]); if (st) await n.setStrokeStyleIdAsync(st.id); }
      }
      return;
    }
    c.resize(COLW(), (D.높이 || 87) * PX); await styled(c, null, '먹-100', 0.4);
    await T(c, '도표 제목', 'Weekly Reading Time by Grade (2026)', { w: COLW(), align: 'CENTER', x: 0, y: 3 * PX });
  },
  async '교사용_체크'(c) {
    const K = V().체크; const vc = figma.createVector(); c.appendChild(vc); vc.name = '체크';
    vc.vectorPaths = [{ windingRule: 'NONZERO', data: K.경로_pt.replace(/([A-Z])/g, ' $1 ').trim() }];
    c.resize(K.w_mm * PX, K.h_mm * PX); await styled(vc, '교사용-별색');
  },
  async '회_표지'(c) {                                                  // 도비라 (컴포넌트/회_표지 › 엔진값 › 요소) — 우리 책 왼쪽 (짝수) 쪽 꼴
    const E = V().표지, dx = E.기준쪽 === '오른쪽' ? (E.왼쪽쪽_옮김 || 0) : 0, G = E.글 || {};
    c.resize(225 * PX, 300 * PX); await styled(c, '종이', null);
    const 글 = k => String(G[k] ?? k).replace('{회}', '1').replace('{확인문구}', RL().확인문구 || E.확인문구 || '');
    const at = (t, e) => { t.x = (e.x + dx) * PX; t.y = e.기준선 * PX - 글기준(e.역할); };   // 글 자리 = 기준선
    for (const [k, e] of E.요소.entries()) await 해(`회_표지 요소 ${k + 1} (${e.종류})`, async () => {
      if (e.종류 === '사각형') { const r = figma.createRectangle(); c.appendChild(r); r.name = e._ || '사각형'; r.x = (e.x + dx) * PX; r.y = e.y * PX; r.resize(e.w * PX, e.h * PX); r.cornerRadius = Math.min(e.모서리 || 0, e.h / 2) * PX; await styled(r, e.면 || null, '먹-100', e.선_pt); }
      else if (e.종류 === '선') { const v = figma.createVector(); c.appendChild(v); v.name = e.점선 ? '점선' : '선'; v.vectorPaths = [{ windingRule: 'NONE', data: `M ${(e.x1 + dx) * PX} ${e.y1 * PX} L ${(e.x2 + dx) * PX} ${e.y2 * PX}` }]; await styled(v, null, '먹-100', e.선_pt); v.strokeAlign = 'CENTER'; if (e.점선) { v.dashPattern = e.점선.map(x => x * PX); v.strokeCap = 'ROUND'; } }
      else if (e.종류 === '글') { const t = await T(c, e.역할, 글(e.글), { w: e.w * PX, align: { 가운데: 'CENTER', 오른쪽: 'RIGHT' }[e.정렬] || 'LEFT' }); at(t, e); }
      else if (e.종류 === '글상자') {
        const r = figma.createRectangle(); c.appendChild(r); r.name = '확인 문구 상자';
        const t = await T(c, e.역할, 글(e.글)); r.x = (e.x + dx) * PX; r.y = e.위 * PX; r.resize(t.width + 2 * e.안여백 * PX, e.h * PX); await styled(r, e.면, '먹-100', e.선_pt);
        c.insertChild(c.children.indexOf(t), r); t.x = (e.x + dx + e.안여백) * PX; t.y = e.기준선 * PX - 글기준(e.역할);
      }
    });
  },
  async '밑줄'(c) {                                                     // 글 아래 선 — 기준선에서 아래로 위치 pt · 굵기 pt (영어 · 한글 따로) · 선 자리는 글 상자에서 잰 대략값
    const U = V().밑줄; c.resize(COLW(), 26);
    let x = 0;
    for (const [k, st, smp] of [['영어', '영어 본문', 'underlined words'], ['한글', '지시문', '밑줄 친 부분']]) {
      const t = await T(c, st, smp, { x, y: 0, name: `${k} 글` });
      const ln = figma.createRectangle(); c.appendChild(ln); ln.name = `${k} 밑줄 ${U[k].위치} pt 아래 · ${U[k].굵기} pt`;
      ln.x = x; ln.y = 글기준(st) + U[k].위치 - U[k].굵기 / 2; ln.resize(t.width, U[k].굵기); await styled(ln, '먹-100');
      x += t.width + 36;
    }
  },
  async '빈칸_밑줄'(c) {                                                // 빈칸 — 기준선 아래 0.76 mm + 더내림 · 폭 = 정답 길이 (여기선 22 mm 견본)
    const B = V().빈칸; c.resize(COLW(), 26);
    const a = await T(c, '영어 본문', 'focused on', { x: 0, y: 0, name: '앞 글' });
    const base = 글기준('영어 본문'), w = 22 * PX;
    const ln = figma.createRectangle(); c.appendChild(ln); ln.name = `빈칸 선 기준선 아래 ${(0.76 + B.더내림).toFixed(2)} mm · ${B.굵기_pt} pt · 폭 = 정답 길이`;
    ln.x = a.width + 4; ln.y = base + (0.76 + B.더내림) * PX - B.굵기_pt / 2; ln.resize(w, B.굵기_pt); await styled(ln, '먹-100');
    await T(c, '영어 본문', 'visibility', { x: a.width + 8 + w, y: 0, name: '뒤 글' });
  },
  /* ---- 해설 1차 마스터 부품 (2026-11-23) — 값 = 해설/컴포넌트/해설_세트 › 엔진값 (PD.vals.해설) · 글 = '해설/' 텍스트 스타일 · 색 = 색 스타일만 ---- */
  async '해설.회_머리'(c) {
    const Z = HK().회머리, W = 89.5 * PX; c.resize(W, 15.5 * PX);
    const 길 = Z.상자경로.map(([x, y], i) => `${i ? 'L' : 'M'} ${(x * PX).toFixed(2)} ${(y * PX).toFixed(2)}`).join(' ');
    const v = figma.createVector(); c.appendChild(v); v.name = '회 머리 상자 (열린 선)'; v.vectorPaths = [{ windingRule: 'NONE', data: 길 }]; await styled(v, null, HC('메인'), Z.상자선pt); v.strokeAlign = 'CENTER';
    const 사 = figma.createVector(); c.appendChild(사); 사.name = '사선'; const [[x1, y1], [x2, y2]] = Z.사선;
    사.x = x1 * PX; 사.y = y2 * PX; 사.vectorPaths = [{ windingRule: 'NONE', data: `M 0 ${((y1 - y2) * PX).toFixed(2)} L ${((x2 - x1) * PX).toFixed(2)} 0` }]; await styled(사, null, HC('메인'), Z.사선pt); 사.strokeAlign = 'CENTER';
    // 글 자리 = 인쇄 PDF 1쪽 실측 (상자 왼쪽 위 기준 mm): 「01회」 x 2 · 기준선 9.5 · 「파이널 모의고사」 오른쪽 끝 86 · 9.28 · 「본문 p.N」 오른쪽 끝 86 · 13.53
    await 놓기(c, [[HS('answer_헤드_회차숫자'), '01', HC('메인')], [HS('answer_헤드_회차한글'), '회', HC('메인')]], 2, 9.5, { name: '회' });
    if ((Z.제목글 || []).length) await 놓기(c, Z.제목글.map(g => [HS(HK().스타일[g.역할]), g.글, HC('메인')]), 0, 9.28, { right: 86, name: '제목' });
    await 놓기(c, [[HS('answer_페이지_한글'), '본문 ', HC('쪽번호')], [HS('answer_페이지_숫자'), 'p.8', HC('쪽번호')]], 0, 13.53, { right: 86, name: '본문 쪽 (회 표지 쪽 — 엔진이 셈)' });
  },
  async '해설.정답표'(c) {                                              // 89.5 × 32 면 메인 10% · 번호 = 3 + 14.5 × 칸 · 정답 = 번호 + 5.5 (탭) · 기준선 7.43 + 4.88 × 줄 (인쇄 PDF 1쪽 실측 · readme 4-2 탭)
    const A = HK().정답표; c.resize(89.5 * PX, A.높이 * PX); await styled(c, HC(A.면));
    const 답 = ['④', '②', '③', '②', '⑤', '②', '④', '③', '②', '②', '④', '③', '④', '①', '②', '⑤', '⑤', '③', '⑤', '④', '⑤', '③', '①', '②', '④', '③', '④', '④'];
    for (let k = 0; k < 28; k++) { const r = Math.floor(k / A.한줄), i = k % A.한줄, x = A.안여백[1] + 14.5 * i, y = 7.43 + 4.88 * r;
      await 놓기(c, [[HS('answer_정답박스_문제번호'), String(18 + k), HC('메인')]], x, y, { name: `${18 + k}` });
      await 놓기(c, [[HS('answer_정답박스'), 답[k], HC('먹')]], x + 5.5, y - 0.18, { name: `${18 + k} 정답` }); }
  },
  async '해설.문항_머리'(c) {
    const M = HK().머리, h = M.줄높이 * PX; c.resize(M.칸너비.reduce((a, b) => a + b, 0) * PX, h);
    let x = 0;
    for (const [k, w] of M.칸너비.entries()) {
      const cell = F(c, `칸 ${k + 1}`, x, 0, w * PX, h);
      const ln = figma.createRectangle(); cell.appendChild(ln); ln.name = `아래 선 ${M.선.굵기pt} pt`; ln.resize(w * PX, M.선.굵기pt); ln.y = h - M.선.굵기pt; await styled(ln, HC(M.선.색));
      if (k === 0) { await 놓기(cell, [[HS('answer_문제헤드_번호'), '19', HC('메인')]], 0, 5.37, { name: '번호' }); await 놓기(cell, [[HS('answer_문제헤드_답'), '①', HC('먹')]], M.번호_탭, 4.74, { name: '정답 (탭 8.5)' }); }   // 인쇄 PDF 1쪽 실측 기준선
      if (k === M.칸너비.length - 1) await 놓기(cell, [[HS('answer_문제헤드_유형_문자'), '심경 변화', HC('메인')]], 0, 4.87, { right: w, name: '유형' });
      x += w * PX;
    }
  },
  async '해설.라벨'(c, v) {                                             // 높이 4 · 좌우 0.8 · 기준선 3.01 (전각 가운데 — 인쇄 PDF 1쪽 실측)
    const Z = HK().라벨; await styled(c, HC(v === '오답 분석' ? Z.오답면 : Z.면));
    const t = await 놓기(c, [[HS('answer_라벨_문자'), v === '오답 분석' ? '오답 분석' : '문제 해설', HC('종이')]], Z.안여백[1], 3.01, { name: '라벨 글' });
    c.resize(t.width + (Z.안여백[1] + Z.안여백[3]) * PX, Z.높이 * PX);
  },
  async '해설.배경지식'(c) {
    const Z = HK().배경지식, W = HW(); auto(c, 'VERTICAL', 1.5 * PX, Array(4).fill(Z.안여백), W); await styled(c, HC(Z.면));
    const row = F(c, '라벨 + 제목', 0, 0, 1, 1); auto(row, 'HORIZONTAL', 2 * PX, [0, 0, 0, 0], W - 2 * Z.안여백 * PX); row.counterAxisAlignItems = 'CENTER';
    const lab = F(row, '테 라벨', 0, 0, Z.라벨.w * PX, Z.라벨.h * PX); await styled(lab, null, HC(Z.라벨.선), Z.라벨.선pt);   // 11.45 × 4 · 선 0.5 안쪽 · 글 가운데 · 기준선 3.01 (인쇄 PDF 4쪽)
    await 놓기(lab, [[HS('answer_라벨_색반전'), '배경지식', HC('메인')]], 0, 3.01, { center: Z.라벨.w, name: '배경지식' });
    await T(row, HS('answer_배경지식제목'), '허버트 사이먼의 만족화와 제한된 합리성', { color: HC('메인') });
    await TR(c, 섞기('‘만족화(satisficing)’는 ‘만족시키다’와 ‘충분하다’를 합친 말로, 미국의 학자 Herbert A. Simon이 1956년 논문에서 이 용어를 사용했다.', 'answer_배경지식본문'), { w: W - 2 * Z.안여백 * PX, name: '본문' });
  },
  async '해설.안내문'(c) {
    const Z = HK().안내문, W = HW(), iw = W - 2 * Z.안여백 * PX; auto(c, 'VERTICAL', 1 * PX, Array(4).fill(Z.안여백), W); await styled(c, null, HC(Z.선), Z.선pt);
    await T(c, HS('answer_안내문제목'), '겨울 별자리의 밤', { w: iw, align: 'CENTER' });
    await TR(c, 섞기('할로 천문대(Harlow Observatory)에 오셔서 겨울 하늘의 별자리를 알아보는 방법을 배워 보세요!', 'answer_해석_들여쓰기'), { w: iw, name: '소개' });
    await TR(c, [[HS('answer_본문_점문자'), '•'], [HS('answer_본문_하이픈'), ' 장소: 할로 천문대 야외 관측대']], { w: iw, name: '글머리 줄' });
  },
  async '해설.요약문'(c) {
    const W = HW(), A = HK().화살표, S = HK().표.요약상자; auto(c, 'VERTICAL', 2 * PX, [0, 0, 0, 0], W); c.counterAxisAlignItems = 'CENTER';
    const 화 = figma.createVector(); c.appendChild(화); 화.name = '화살표'; const [bw, bh] = A.막대, [tw, th] = A.삼각;
    const ty = bh - (A.겹침 || 0);                                          // 삼각형 위 = 막대 아래 − 겹침 (인쇄 PDF 2쪽: 막대 0.96 × 1.56 · 삼각형 2.52 × 1.32 · 겹침 0.38)
    화.vectorPaths = [{ windingRule: 'NONZERO', data: `M ${(tw - bw) / 2 * PX} 0 L ${(tw + bw) / 2 * PX} 0 L ${(tw + bw) / 2 * PX} ${ty * PX} L ${tw * PX} ${ty * PX} L ${tw / 2 * PX} ${(ty + th) * PX} L 0 ${ty * PX} L ${(tw - bw) / 2 * PX} ${ty * PX} Z` }]; await styled(화, HC(A.면));
    const box = F(c, '요약문 상자', 0, 0, 1, 1); auto(box, 'VERTICAL', 0, Array(4).fill(S.안여백), S.폭 * PX); await styled(box, null, HC(HK().표.선), HK().표.선pt); box.layoutAlign = 'STRETCH';
    await T(box, HS('answer_요약문'), '급증하는 자원 수출이 한 나라 통화의 (A) 가치를 높이기 때문에, 그 나라의 다른 수출업자들은 (B) 이윤 폭을 받아들이는 것 사이에서 선택해야 할 수도 있다.', { w: (S.폭 - 2 * S.안여백) * PX });
    const Z = HK().요약선지, rows = [['①', '공급(량)', '이윤 폭'], ['②', '주목도', '할인'], ['③', '안정성', '요금'], ['④', '유통', '수수료']];
    const 선 = F(c, '선지 (A)(B) — 자리 = 규칙 (readme 6-3)', 0, 0, W, 10); c.appendChild(선); 선.layoutAlign = 'STRETCH';
    const 재기 = async (parts) => { const t = await TR(선, parts, { name: '잼' }); const w = t.width; t.remove(); return w; };
    const a0 = await 재기([[HS('answer_본문_원문자'), '① ']]), aW = Math.max(...await Promise.all(rows.map(r => 재기(섞기(r[1], 'answer_본문_한글'))))), dots = await 재기([[HS('answer_요약문_선지'), '……']]);
    const bW = Math.max(...await Promise.all(rows.map(r => 재기(섞기(r[2], 'answer_본문_한글'))))), 점 = a0 + aW + Z.점앞 * PX, B = 점 + dots + Z.점뒤 * PX;
    const 줄 = 13 * 25.4 / 72 * PX, 앞 = 1 * PX;                                     // 행간 13 pt · 머리 줄 단락 앞 1 mm
    const hA = await TR(선, 섞기('(A)', 'answer_본문_한글'), { name: '(A)' }), hB = await TR(선, 섞기('(B)', 'answer_본문_한글'), { name: '(B)' });
    hA.x = a0 + aW / 2 - hA.width / 2; hA.y = 앞; hB.x = B + bW / 2 - hB.width / 2; hB.y = 앞;
    for (const [k, r] of rows.entries()) {
      const y = 앞 + 줄 * (k + 1);
      const t1 = await TR(선, [[HS('answer_본문_원문자'), r[0] + ' '], ...섞기(r[1], 'answer_본문_한글')], { name: `${r[0]} (A)` }); t1.x = 0; t1.y = y;
      const t2 = await TR(선, [[HS('answer_요약문_선지'), '……']], { name: `${r[0]} ……` }); t2.x = 점; t2.y = y;
      const t3 = await TR(선, 섞기(r[2], 'answer_본문_한글'), { name: `${r[0]} (B)` }); t3.x = B; t3.y = y;
    }
    선.resize(W, 앞 + 줄 * (rows.length + 1));
  },
  async '해설.흐름표'(c) {
    const T0 = HK().표, F0 = T0.흐름표, W = F0.칸너비.reduce((a, b) => a + b, 0) * PX; auto(c, 'VERTICAL', 0, [0, 0, 0, 0], W);
    const 줄 = async (단계, 내용) => { const row = F(c, `줄 ${단계}`, 0, 0, 1, 1); auto(row, 'HORIZONTAL', 0, [0, 0, 0, 0], W); row.counterAxisSizingMode = 'AUTO';
      const a = F(row, '1열', 0, 0, F0.칸너비[0] * PX, 10 * PX); auto(a, 'VERTICAL', 0, Array(4).fill(T0.안여백), F0.칸너비[0] * PX); a.primaryAxisAlignItems = 'CENTER'; await styled(a, HC(F0['1열면'])); await 칸채움(a, HC(T0.선), T0.선pt);
      await T(a, HS('answer_해설흐름표_1열'), 단계, { w: (F0.칸너비[0] - 2 * T0.안여백) * PX, align: 'CENTER' });
      const b = F(row, '2열', 0, 0, F0.칸너비[1] * PX, 10 * PX); auto(b, 'VERTICAL', 0, Array(4).fill(T0.안여백), F0.칸너비[1] * PX); b.primaryAxisAlignItems = 'CENTER'; await 칸채움(b, HC(T0.선), T0.선pt);
      await TR(b, 섞기(내용, 'answer_본문_한글'), { w: (F0.칸너비[1] - 2 * T0.안여백) * PX, name: '2열 글' }); };
    await 줄('빙하기의 영향', '- 빙상의 무게가 지각을 그 아래의 더 ① 무른(softer) 암석 속으로 내리누름');
    const tri = F(c, '삼각형 줄', 0, 0, W, F0.삼각줄높이 * PX); tri.layoutMode = 'HORIZONTAL'; tri.primaryAxisAlignItems = 'CENTER'; tri.counterAxisAlignItems = 'CENTER'; tri.primaryAxisSizingMode = 'FIXED'; tri.counterAxisSizingMode = 'FIXED'; tri.resize(W, F0.삼각줄높이 * PX);
    await styled(tri, null, HC(T0.선), T0.선pt); tri.strokeAlign = 'CENTER'; tri.strokeLeftWeight = 0; tri.strokeRightWeight = 0;   // 삼각형 줄 = 위 · 아래 선만 (readme 4-5)
    const 삼 = figma.createVector(); tri.appendChild(삼); 삼.name = '삼각형'; 삼.vectorPaths = [{ windingRule: 'NONZERO', data: `M 0 0 L ${F0.삼각[0] * PX} 0 L ${F0.삼각[0] / 2 * PX} ${F0.삼각[1] * PX} Z` }]; await styled(삼, HC(F0.삼각면));
    await 줄('느린 회복', '지각 아래 암석이 매우 느리게 흘러, 땅의 회복은 오랜 지연 뒤에야 이루어짐');
  },
  async '해설.단서표'(c) {
    const T0 = HK().표, D = T0.단서표, w2 = (HW() / PX - D.첫열) / 2, cw = [D.첫열, w2, w2], W = HW(); auto(c, 'VERTICAL', 0, [0, 0, 0, 0], W);
    const rows = [['단락', '내용', '주요 단서'], ['(A)', '같은 배부름 수준에서 먹은 음식의 매력만 줄어든 결과의 해석', 'At the same level of fullness']];
    for (const [ri, r] of rows.entries()) { const row = F(c, `줄 ${ri + 1}`, 0, 0, 1, 1); auto(row, 'HORIZONTAL', 0, [0, 0, 0, 0], W); row.counterAxisSizingMode = 'AUTO';
      for (const [ci, t] of r.entries()) { const cell = F(row, `칸 ${ci + 1}`, 0, 0, cw[ci] * PX, 6 * PX); auto(cell, 'VERTICAL', 0, Array(4).fill(T0.안여백), cw[ci] * PX); cell.primaryAxisAlignItems = 'CENTER';
        await styled(cell, ri === 0 ? HC(D.머리면) : ci === 0 ? HC(D.첫열면) : null); await 칸채움(cell, HC(T0.선), T0.선pt);
        await TR(cell, ri && ci === 2 ? [[HS('answer_단서표_영문'), t]] : 섞기(t, 'answer_본문_한글'), { w: (cw[ci] - 2 * T0.안여백) * PX, align: ri === 0 || ci === 0 ? 'CENTER' : 'LEFT', name: `칸 ${ci + 1} 글` }); } }
  },
  async '해설.오답표'(c) {
    const T0 = HK().표, O = T0.오답표, W = O.칸너비.reduce((a, b) => a + b, 0) * PX; auto(c, 'HORIZONTAL', 0, [0, 0, 0, 0], W); c.counterAxisSizingMode = 'AUTO'; await styled(c, null, HC(T0.선), T0.선pt);
    const 칸 = (i, pad) => { const f = F(c, `칸 ${i + 1}`, 0, 0, O.칸너비[i] * PX, O.최소줄높이 * PX); auto(f, 'VERTICAL', 1 * PX, pad || [0, 0, 0, 0], O.칸너비[i] * PX); try { f.layoutSizingVertical = 'FILL'; } catch (e) { f.layoutAlign = 'STRETCH'; } return f; };
    칸(0);
    const b = 칸(1, [O.첫위, O['2열여백'][1], O.끝아래, O['2열여백'][3]]); await styled(b, null, HC(O.가운데선색 || T0.선), O.가운데선pt); b.strokeLeftWeight = 0; b.strokeTopWeight = 0; b.strokeBottomWeight = 0;
    if (O.가운데선점간격pt) { try { const u = 25.4 / 72 * PX; b.dashPattern = [O.가운데선pt * u, (O.가운데선점간격pt - O.가운데선pt) * u]; } catch (e) {} }   // 가운데 점선 0.5 pt · K70 50 % (= 상자라인_50 → 먹-35) · 점 간격 1.51 pt (IDML Story_u42a 'Canned Dotted' — 피그마는 둥근 점이 없어 짧은 선으로)
    await TR(b, [[HS('answer_오답분석_영문'), '① '], [HS('answer_오답분석_영문_문자'), 'leaves people with too few real options to choose from']], { w: (O.칸너비[1] - O['2열여백'][1] - O['2열여백'][3]) * PX, name: '영문 선지' });
    await T(b, HS('answer_오답분석_한글'), '사람들에게 선택할 수 있는 실제 선택지를 너무 적게 남긴다', { w: (O.칸너비[1] - O['2열여백'][1] - O['2열여백'][3]) * PX });
    const d = 칸(2, [O.첫위, O['3열여백'][1], O.끝아래, O['3열여백'][3]]);
    await TR(d, 섞기('→ 밑줄의 a single key가 고를 수 있는 것이 하나뿐인 상황을 떠올리게 해 선택지 자체가 줄어든다는 뜻으로 읽힐 수 있다.', 'answer_오답분석_풀이', 'answer_오답분석_영문_문자'), { w: (O.칸너비[2] - O['3열여백'][1] - O['3열여백'][3]) * PX, name: '풀이' });
    칸(3);
  },
  async '해설.N행'(c) {                                                 // 6.5 × 3.2 · 양 끝 반원 · 선 0.3 · 「N」 x 1.18 · 기준선 2.48 (인쇄 PDF 4쪽 실측)
    const Z = HK().N행; c.resize(Z.w * PX, Z.h * PX); c.cornerRadius = Z.h / 2 * PX; await styled(c, null, HC(Z.선), Z.선pt);
    await 놓기(c, [[HS('answer_행수_숫자'), 'N'], [HS('answer_행수_행'), '행']], 1.18, 2.48, { name: 'N행' });
  },
  async '해설.낱말칸'(c) {
    const Z = HK().낱말칸; c.resize(Z.w * PX, Z.h * PX); await styled(c, null, HC(Z.선), Z.선pt);
  },
  async 자리(c, v, p) { c.resize(COLW(), 30 * PX); await styled(c, '종이', '먹-25', 1); await T(c, PD.items[0].대표, `${p.가칭} — 해설 디자인틀 대기`, { w: COLW(), align: 'CENTER', x: 0, y: 9 * PX }); },   // 해설 부품 (임시) — 이름 · 자리만
  async '해설'(c) { c.resize(COLW(), 40 * PX); await styled(c, '종이', '먹-25', 1); await T(c, '지시문', '해설 부품 — 해설 디자인틀 대기 (새로 필요)', { w: COLW(), align: 'CENTER', x: 0, y: 15 * PX }); },
};

async function makePart(p, maxW) {
  const draw = DRAW[p.key || p.name] || DRAW.자리;
  if (!p.variants.length) { const c = figma.createComponent(); c.name = p.name; c.fills = []; await draw(c, null, p); c.description = `${p.번호}. ${p.가칭} → ${p.name} · ${p.src}`; return c; }
  const cs = [];
  for (const v of p.variants) { const c = figma.createComponent(); c.name = `${p.prop}=${v}`; c.fills = []; await draw(c, v, p); cs.push(c); }
  const set = figma.combineAsVariants(cs, figma.currentPage); set.name = p.name; set.description = `${p.번호}. ${p.가칭} → ${p.name} · ${p.src}`;
  set.layoutMode = 'HORIZONTAL'; set.itemSpacing = 24; set.paddingTop = set.paddingBottom = set.paddingLeft = set.paddingRight = 12; set.primaryAxisSizingMode = 'AUTO'; set.counterAxisSizingMode = 'AUTO';
  if (maxW && set.width > maxW) { set.layoutWrap = 'WRAP'; set.counterAxisSpacing = 24; set.primaryAxisSizingMode = 'FIXED'; set.resize(maxW, set.height); set.primaryAxisSizingMode = 'FIXED'; set.counterAxisSizingMode = 'AUTO'; }   // 변형이 카드보다 넓으면 줄 바꿈 (카드 밖으로 안 나가게)
  return set;
}

/* ---------- 고치는 법 (2026-11-18 밤 명진 — 피그마 처음 쓰는 사람용, 옛 판 '고치는 법' 꼴) — 판 왼쪽, 잠금 ---------- */
const RED = { r: 0.86, g: 0.2, b: 0.2 }, GREEN = { r: 0.13, g: 0.6, b: 0.3 };
async function 고칠곳(parent, text, x, y) { circle(parent, '✓', x, y, 20, GREEN); await L(parent, text, x + 28, y + 2, 13, { color: GREEN, bold: true }); }
const 가이드글 = [   // 명진 님 피그마 화면 (UI3 한글) 메뉴 이름 · 캡처 그대로 — [제목, 그림, 단계] (건드리지 않기 글은 뺌 — 잠긴 것은 눌리지 않음, 2026-11-18 밤)
  ['1. 컬러 (색 바꾸기)', ['채우기'],
    ['카드 위쪽 색 네모를 한 번 누릅니다.', "오른쪽 '채우기' 칸의 색 이름을 누릅니다 (그림 ①) → 목록 창이 열려요.", '목록에서 같은 이름 줄에 마우스를 올리고, 줄 끝 조절 막대 아이콘을 누릅니다 (2번 그림 ② 와 같은 아이콘).', '열린 창에서 색을 바꿉니다. 카드 위 색 칸이 바뀌면 된 거예요.']],
  ['2. 서체 (글꼴 · 크기 바꾸기)', ['글씨체목록', '스타일편집'],
    ["표 맨 오른쪽 '견본' 글을 한 번 누릅니다.", "오른쪽 '글씨체' 칸의 스타일 이름을 누릅니다 (그림 ①) → '텍스트 스타일' 목록이 열려요.", '같은 이름 줄에 마우스를 올리고, 줄 끝 조절 막대 아이콘을 누릅니다 (그림 ②). 줄 자체는 누르지 않아요.', "'텍스트 스타일 편집' 창 '속성' 에서 굵기 · 크기 · 행간 · 자간을 바꿉니다 (그림 ③).", '!서체 종류 (맨 위 칸, 그림 ✕) 를 바꾸려면 직접 고치지 말고 4번 수정 코멘트로 남겨 주세요 — 라이선스 · 허용 목록을 담당자가 확인해요.']],
  ['3. 디자인 요소 (부품 모양 바꾸기)', [],
    ['회색 칸 안 부품을 한 번 누릅니다 (변형이 여럿이면 그 안의 하나를 한 번 더).', "오른쪽 '외곽선' (선 굵기) · '외형' 의 모서리 반경 · '레이아웃' 의 여백 숫자를 고칩니다.", '부품 안 글자 · 색은 1번 · 2번 방법으로 바꿉니다.']],
  ['4. 수정 코멘트 (검수)', [],
    ['아래 빨간 예시 글을 한 번 누르고 ⌘C.', 'Esc 를 누른 뒤 ⌘V — 예시 위에 똑같은 글이 하나 더 생겨요.', '새 글을 고칠 곳 바로 옆 빈 곳으로 끌어 놓습니다 (부품 위에 놓으면 안으로 들어가요).', '두 번 눌러 하고 싶은 말로 바꾸고 Esc. 다 달았으면 담당자에게 알려 주세요.']],
];
const 메뉴표 = { 채우기: [[150, 52, '1'], [287, 50, '✕']], 글씨체목록: [[476, 38, '1'], [234, 182, '2'], [228, 364, '✕']], 스타일편집: [[82, 421, '3'], [352, 463, '✕']] };   // 표시는 글 · 아이콘을 가리지 않게 옆에   // 초록 번호 = 누르는 곳 · 빨강 ✕ = 누르지 않기 (분리 아이콘 · 목록의 다른 줄)
async function 메뉴그림(g, keys, y, GW) {
  const M = PD.메뉴 || {}, ks = keys.filter(k => M[k]); if (!ks.length) return y;
  const 칸 = (GW - 96 - 24 * (ks.length - 1)) / ks.length; let x = 48, 높 = 0;
  for (const k of ks) {
    const m = M[k], s = Math.min(칸 / m.w, 1.25), r = figma.createRectangle(); g.appendChild(r); r.name = '메뉴 그림 · ' + k; r.x = x; r.y = y; r.resize(m.w * s, m.h * s); r.cornerRadius = 8; r.locked = true;
    r.fills = [{ type: 'IMAGE', imageHash: figma.createImage(figma.base64Decode(m.b64)).hash, scaleMode: 'FILL' }];
    for (const [px, py, t] of 메뉴표[k] || []) circle(g, t, x + px * s - 13, y + py * s - 13, 26, t === '✕' ? 어둠.빨강 : 어둠.초록);
    x += m.w * s + 24; 높 = Math.max(높, m.h * s);
  }
  return y + 높 + 20;
}
const 예시글 = '수정 코멘트 예시 — 복사해서 고칠 곳 옆에 두고 내용을 바꾸세요', 빨강 = { r: 1, g: 0, b: 0 };
const 가이드폭 = 900, ORANGE = { r: 0.85, g: 0.45, b: 0.05 };
const 참고배율 = { 가이드: 0.75, 지면: 1 }, 참고바탕 = { r: 0.94, g: 0.94, b: 0.94 };   // 메인 = 디자인 시스템 (흰 판 · 원래 크기) · 고치는 법 = 참고 (작고 옅게) · 지면 · 1회 조판 = 회색 바탕만 · 크기 그대로 (번호 짝 보는 자리, 2026-11-18 밤 명진)
const 어둠 = { 바탕: { r: 0.17, g: 0.17, b: 0.17 }, 글: { r: 1, g: 1, b: 1 }, 옅음: { r: 0.72, g: 0.72, b: 0.72 }, 줄: { r: 0.32, g: 0.32, b: 0.32 }, 빨강: { r: 1, g: 0.42, b: 0.42 }, 초록: { r: 0.3, g: 0.82, b: 0.45 }, 꼬리표: { r: 0.27, g: 0.27, b: 0.27 } };   // 고치는 법 (어두운 판) — 빨강 · 초록은 어두운 바탕에서 잘 보이게 밝게
async function 참고표(parent, x, y, 어두움) { const t = await L(parent, '참고 — 고치지 않는 곳', 0, 0, 13, { color: 어두움 ? 어둠.옅음 : SUB, bold: true }), b = F(parent, '참고 꼬리표', x - t.width - 24, y, t.width + 24, 28, { fill: 어두움 ? 어둠.꼬리표 : { r: 0.86, g: 0.86, b: 0.86 }, r: 14 }); b.locked = true; parent.insertChild(parent.children.indexOf(b) + 1, t); t.x = b.x + 12; t.y = b.y + 6; }
async function 판지도(g, x0, y0, 지도) {                                // 한눈에 보기 — 판 실제 자리를 줄여서 · 구역마다 고침 (초록) · 보기용 (주황) · 건드리지 않기 (빨강)
  const s = 480 / 지도.폭,                                           // 지도 폭 480 px (고치는 법 폭의 반쯤)
    칸 = (x, y, w, h, 색, 투명) => { const r = figma.createRectangle(); g.appendChild(r); r.x = x0 + x * s; r.y = y0 + y * s; r.resize(Math.max(1, w * s), Math.max(1, h * s)); r.fills = [{ type: 'SOLID', color: 색, opacity: 투명 }]; r.cornerRadius = 4; r.locked = true; return r; };
  for (const b of 지도.바탕) {
    const r = 칸(b.x, b.y, b.w, b.h, b.색 || WHITE, 1); r.strokes = [{ type: 'SOLID', color: LINE }];
    if (b.node) await 해('판 지도 축소 그림', async () => { const img = figma.createImage(await b.node.exportAsync({ format: 'PNG', constraint: { type: 'SCALE', value: Math.min(1, s * 2) } })); r.fills = [{ type: 'IMAGE', imageHash: img.hash, scaleMode: 'FILL' }]; });   // 실제 판을 줄여 찍음
  }
  for (const z of 지도.구역) {
    const 색 = { 고침: GREEN, 보기: ORANGE, 금지: RED }[z.뜻], r = 칸(z.x, z.y, z.w, z.h, 색, 0.12); r.strokes = [{ type: 'SOLID', color: 색 }]; r.strokeWeight = 2;
    const 글 = await L(g, z.제목, 0, 0, 13, { color: WHITE, bold: true });   // 꼬리표 = 큰 글자 한 줄만 (2026-11-18 밤 명진)
    const tag = F(g, '지도 꼬리표 · ' + z.제목, r.x + 6, r.y + 6, 글.width + 16, 글.height + 8, { fill: 색, r: 6 }); tag.locked = true;
    g.insertChild(g.children.indexOf(tag) + 1, 글); 글.x = tag.x + 8; 글.y = tag.y + 4;
  }
  return 지도.높이 * s;
}
async function 가이드(page, 지도) {
  const GW = 가이드폭, g = F(page, '고치는 법', 0, 0, GW, 100, { fill: 어둠.바탕, r: 20 }); await 참고표(g, GW - 48, 52, true);   // 진한 회색 (피그마 패널 색) · 흰 글자 — 메인 (흰 판) 과 확 갈리게
  let y = 48;
  await L(g, '디자인 시스템 판 — 고치는 법', 48, y, 34, { color: 어둠.글, bold: true }); y += 64;
  circle(g, '1', 48, y, 20, 어둠.초록); await L(g, '초록 번호 = 누르는 곳', 76, y + 2, 14, { color: 어둠.글 }); circle(g, '✕', 300, y, 20, 어둠.빨강); await L(g, '빨강 ✕ = 누르지 마세요 (스타일 연결이 끊기거나 갈아 끼워져요)', 328, y + 2, 14, { color: 어둠.글 }); y += 40;
  if (지도) { await L(g, '한눈에 보기 — 판 지도 (이 고치는 법 오른쪽에 있는 판을 줄인 그림)', 48, y, 16, { color: 어둠.글, bold: true }); y += 30; y += await 판지도(g, 48, y, 지도) + 28; }
  await L(g, '막히면 ⌘Z 로 되돌리고, 모르겠으면 4번 수정 코멘트로 남겨 주세요.', 48, y, 14, { color: 어둠.옅음, w: GW - 96 }); y += 48;
  for (const [제목, 그림, 법] of 가이드글) {
    F(g, '줄', 48, y, GW - 96, 1, { fill: 어둠.줄 }); y += 32;
    await L(g, 제목, 48, y, 24, { color: 어둠.글, bold: true }); y += 48;
    y = await 메뉴그림(g, 그림, y, GW);
    let 번 = 0;
    for (const t of 법) {                                                // '!' 로 시작 = 경고 (번호 대신 빨간 ! · 빨간 글)
      const 경고 = t.startsWith('!'); circle(g, 경고 ? '!' : ++번, 48, y, 20, 경고 ? 어둠.빨강 : 어둠.초록);
      const a = await L(g, 경고 ? t.slice(1) : t, 80, y + 1, 14, { color: 경고 ? 어둠.빨강 : 어둠.글, w: GW - 128 }); y += Math.max(24, a.height) + 10;
    }
    y += 24;
  }
  await L(g, '예시 (눌러서 복사)', 80, y, 12, { color: 어둠.옅음 }); const 예y = y + 22; y += 70;
  const k = 참고배율.가이드; g.resize(GW, y + 24); g.rescale(k); g.locked = true;    // 참고 = 작게
  const 예 = figma.createText(); page.appendChild(예); 예.fontName = LABELB || LABEL; 예.fontSize = Math.round(16 * k); 예.characters = 예시글; 예.fills = [{ type: 'SOLID', color: 빨강 }];   // 코멘트 예시 = 잠그지 않음 (복사해서 씀)
  예.name = '수정 코멘트 (예시)'; 예.x = 80 * k; 예.y = 예y * k;
  return [g, 예];
}

/* ---------- 판 — 섹션 셋 ---------- */
const 판페이지 = '디자인 시스템 판', 섹션이름 = { 본문: '본책', 해설: '해설' };
const AMBER = { r: 0.6, g: 0.45, b: 0.1 }, INK = { r: 0.11, g: 0.11, b: 0.11 }, SUB = { r: 0.42, g: 0.42, b: 0.42 }, LINE = { r: 0.89, g: 0.89, b: 0.89 }, BAND = { r: 0.96, g: 0.96, b: 0.96 }, WHITE = { r: 1, g: 1, b: 1 };
function 섹션(page, name) { return page.children.find(n => n.type === 'SECTION' && n.name === name) || null; }
function 겹침(a, b) { return a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height; }
function 새섹션(page, name, at, w, h, skip) {                                 // 옛 섹션 자리에 — 처음이거나 커져서 남과 겹치면 맨 아래 빈 곳
  const sec = figma.createSection(); page.appendChild(sec); sec.name = name; sec.resizeWithoutConstraints(w, h);
  const others = page.children.filter(n => n !== sec && !skip.includes(n));
  if (at) { sec.x = at.x; sec.y = at.y; }
  if (!at || others.some(n => 겹침(sec, n))) { sec.x = at ? at.x : 0; sec.y = others.length ? Math.max(...others.map(n => n.y + n.height)) + 200 : 0; }
  return sec;
}
function 빨간글(n) { return n.type === 'TEXT' && !n.locked && !n.fillStyleId && (n.fills || []).some(f => f.type === 'SOLID' && f.color.r > 0.9 && f.color.g < 0.15 && f.color.b < 0.15) && !n.characters.startsWith(예시글.slice(0, 8)); }   // 수정 코멘트 (검수자 빨간 글)
function 담기(page, name, frames) {                                      // 다 그린 판 → 섹션에 담음 · 옛 같은 이름 섹션만 지움 — 검수자 빨간 코멘트는 새 섹션 같은 자리로 옮겨 남김 (2026-11-23)
  const old = 섹션(page, name), at = old ? { x: old.x, y: old.y } : null;
  const 남길 = [];
  if (old) for (const t of old.findAll(빨간글)) { let x = 0, y = 0; for (let k = t; k && k !== old; k = k.parent) { x += k.x; y += k.y; } 남길.push({ t, x, y }); }
  for (const c of 남길) page.appendChild(c.t);
  if (old) old.remove();
  const PADS = 80, w = Math.max(...frames.map(f => f.x + f.width)) + PADS * 2, h = Math.max(...frames.map(f => f.y + f.height)) + PADS * 2;
  const sec = 새섹션(page, name, at, w, h, frames);
  for (const f of frames) { const x = f.x, y = f.y; sec.appendChild(f); f.x = x + PADS; f.y = y + PADS; }
  for (const c of 남길) { sec.appendChild(c.t); c.t.x = c.x; c.t.y = c.y; }
  if (남길.length) plog(`${name}: 수정 코멘트 ${남길.length} 그대로 남김`);
  return sec;
}
async function 색카드(parent, list, y, LW) {                         // c.note = 묶음 머리 옆 작은 표시
  let gx = 48, last = null;
  for (const c of list) {
    if (c.group !== last) { if (last) { y += 120; gx = 48; } const g = await L(parent, c.group, 48, y, 14, { color: INK, bold: true }); if (c.note) await L(parent, c.note, 48 + g.width + 12, y + 2, 11, { color: SUB }); y += 28; last = c.group; }
    const card = F(parent, c.name, gx, y, 150, 104, { fill: WHITE, r: 10 }); card.strokes = [{ type: 'SOLID', color: LINE }]; card.strokeWeight = 1; card.locked = true;
    await L(card, c.name, 12, 60, 13, { color: INK, bold: true });
    const sh = await L(card, c.short || '', 12, 80, 11, { color: SUB }); if (PPS[c.name]) 따라감(sh, PPS[c.name], '색', c.short || '', SUB);
    const sw = F(parent, '색 · ' + c.name, gx, y, 150, 50, { r: 10 }); await styled(sw, c.name);   // 색 칸 = 카드 위 (카드는 잠금) — 눌러서 채우기의 색 스타일을 편집
    gx += 164; if (gx + 150 > LW - 48) { gx = 48; y += 118; }
  }
  return y + 140;
}
async function runPan(덩 = '본문') {
  PANREP.대체 = []; PANREP.못만듦 = []; PTS = {}; PPS = {}; PD = PAN[덩];
  await figma.loadAllPagesAsync();
  LABEL = await loadFirst([{ family: 'Pretendard', style: 'Regular' }, { family: 'Noto Sans KR', style: 'Regular' }, { family: 'Apple SD Gothic Neo', style: 'Regular' }, { family: 'Inter', style: 'Regular' }]);
  LABELB = await loadFirst([{ family: 'Pretendard', style: 'SemiBold' }, { family: 'Pretendard', style: 'Bold' }, { family: 'Noto Sans KR', style: 'Bold' }, { family: 'Apple SD Gothic Neo', style: 'Bold' }, { family: 'Inter', style: 'Bold' }]) || LABEL;
  let page = figma.root.children.find(p => p.name === 판페이지);
  if (!page) { page = figma.createPage(); page.name = 판페이지; }
  await figma.setCurrentPageAsync(page);
  const 옛공통 = 섹션(page, '공통');                                      // 예전 판의 [공통] 섹션 — 본문 판을 다시 그릴 때 섹션 (안 그림) 만 지움, 색 스타일은 그대로
  if (옛공통 && 덩 === '본문') { 옛공통.remove(); plog('옛 [공통] 섹션 지움 (색 스타일은 남김)'); }
  await panColors(PAN.공통.colors, 덩 === '해설');                          // 먹 단계 · 종이 = 파일 전체에 하나 — 본문 판은 엔진 값으로 고쳐 씀, 해설 판은 있는 것을 가져다 씀 (없는 것만 새로)
  plog('색 스타일…'); await panColors(PD.colors);
  plog('텍스트 스타일…'); await panText();
  // 왼쪽 — 디자인 시스템 (교재 시스템 › 디자인 시스템 화면과 같은 골조: 컬러 · 서체 · 디자인 요소)
  const GX = 가이드폭 * 참고배율.가이드 + 80, 자리 = {};                                   // 왼쪽 = 고치는 법 (잠금 · 판을 다 그린 뒤 지도와 함께) · 그 오른쪽 = 디자인 시스템
  const LW = 1400, left = F(page, '디자인 시스템', GX, 0, LW, 100, { fill: WHITE, r: 20 });
  let y = 48;
  await L(left, `디자인 시스템 · ${덩}`, 48, y, 34, { color: INK, bold: true }); await L(left, PAN.draft, LW - 300, y + 14, 13, { color: SUB }); y += 90;
  // 컬러 — 먹 단계 · 종이 (엔진 공통 — 두 섹션에 같이 보임) + 이 덩어리 것
  자리.컬러 = y - 16; await L(left, '컬러', 48, y, 22, { color: INK, bold: true }); await 고칠곳(left, '색 칸을 눌러 → 오른쪽 채우기의 색 스타일 이름 → 색 편집', 120, y + 6); y += 48;
  y = await 색카드(left, [...PAN.공통.colors.map(c => ({ ...c, group: '먹 단계 · 종이', note: '공통 — 본책 · 해설 같이 씀' })), ...PD.colors], y, LW);
  // 서체 — 교재 시스템 서체 항목 차례 · 줄 = 텍스트 스타일마다 제 값 (항목은 교재 시스템에서 같이 움직이는 묶음일 뿐 — 서체 · 크기는 스타일마다 다를 수 있음, 2026-11-18 밤)
  자리.서체 = y - 16; await L(left, '서체', 48, y, 22, { color: INK, bold: true }); await 고칠곳(left, '견본 글을 눌러 → 오른쪽 텍스트 스타일 → 스타일 편집', 120, y + 6); y += 48;
  y = await 서체표그리기(left, y, LW);
  y += 56;
  // 디자인 요소 — 디자이너가 꼭 확인할 그래픽만 (pan_build 그래픽 · 선부품 — 번호는 _목록.json 그대로) · 번호 · 이름 · 엔진 키 · 모양 · 상태
  자리.요소 = y - 16; await L(left, '디자인 요소', 48, y, 22, { color: INK, bold: true }); await 고칠곳(left, '회색 칸 안 부품을 눌러 선 굵기 · 모서리 · 안쪽 여백 고치기', 190, y + 6); y += 48;
  let cx = 48, rowH = 0;
  for (const p of PD.parts) {
    const comp = await 해(`컴포넌트 ${p.name}`, () => makePart(p, LW - 96 - 36 - 24));
    if (!comp) continue;
    const cw = Math.min(LW - 96, Math.max(400, comp.width + 60));   // 회색 칸 (18 ~ cw−18) 안 부품 (30 ~) — 좌우 12 씩 (2026-11-19 — +48 이면 넓은 부품 (회 표지) 오른쪽 여백 0)
    if (cx + cw > LW - 48) { cx = 48; y += rowH + 24; rowH = 0; }
    const card = F(left, `${p.번호} ${p.가칭}`, cx, y, cw, 100, { fill: { r: 1, g: 1, b: 1 }, r: 14 });
    card.strokes = [{ type: 'SOLID', color: LINE }]; card.strokeWeight = 1;
    circle(card, p.번호, 18, 18);
    await L(card, p.가칭, 50, 19, 15, { color: INK, bold: true }); await L(card, p.name, 50, 42, 11, { color: SUB });
    F(card, '모양', 18, 68, cw - 36, comp.height + 24, { fill: BAND, r: 8 });
    card.locked = true; left.appendChild(comp); comp.x = cx + 30; comp.y = y + 80;   // 카드 (번호 · 제목 · 꼬리표) 는 잠금 — 부품만 카드 위에서 눌림
    const by = 68 + comp.height + 36, ok = /^받음/.test(p.상태);
    const sb = F(card, '상태', 18, by, Math.max(44, p.상태.length * 11 + 18), 24, { fill: ok ? { r: 0.89, g: 0.96, b: 0.9 } : { r: 1, g: 0.95, b: 0.8 }, r: 12 });
    await L(sb, p.상태, 9, 5, 11, { color: ok ? { r: 0.15, g: 0.5, b: 0.25 } : { r: 0.6, g: 0.45, b: 0.1 } });
    card.resize(cw, by + 42); rowH = Math.max(rowH, card.height); cx += cw + 24;
  }
  y += rowH + 48;
  y = await 간격표그리기(left, y);
  left.resize(LW, y); 자리.끝 = y - 24;
  // 오른쪽 — 지면 (번호 = 왼쪽 디자인 요소 번호)
  const PW = 225 * PX, PH = 300 * PX, RX = GX + LW + 120;
  const right = PD.pages.length ? F(page, '지면', RX, 0, 4 * PW + 5 * 40, 2 * PH + 220, {}) : null;   // 해설 = 동료 해설 1차 마스터 인쇄 PDF (2026-11-23)
  if (right) right.locked = true;                                       // 참고 지면 = 잠금
  if (right) {
    await L(right, '지면', 0, 0, 34, { color: SUB, bold: true });
    for (const [k, n] of PD.pages.entries()) await 해(`지면 ${n}쪽`, async () => {
      const x = (k % 4) * (PW + 40), yy = 80 + Math.floor(k / 4) * (PH + 60);
      await L(right, n + '쪽', x, yy - 26, 15, { color: { r: 0.8, g: 0.8, b: 0.8 } });
      const pf = F(right, n + '쪽', x, yy, PW, PH, { fill: { r: 1, g: 1, b: 1 } });
      if (PD.images[n]) { const img = figma.createImage(figma.base64Decode(PD.images[n])); pf.fills = [{ type: 'IMAGE', imageHash: img.hash, scaleMode: 'FILL' }]; }
      for (const [num, rs] of Object.entries(PD.regions)) for (const r of rs) {
        if (r.쪽 !== n) continue;
        const [x0, y0, x1, y1] = r.mm, rc = figma.createRectangle(); pf.appendChild(rc);
        rc.name = `${num} 영역 · ${r.출처}`; rc.x = x0 * PX - 2; rc.y = y0 * PX - 2; rc.resize((x1 - x0) * PX + 4, Math.max(4, (y1 - y0) * PX + 4)); rc.fills = [];
        rc.strokes = [{ type: 'SOLID', color: PINK }]; rc.strokeWeight = 1.5; rc.dashPattern = [5, 3];
        circle(pf, Number(num), x0 * PX - 12, y0 * PX - 12, 18);
      }
      for (const m of (PD.fontmarks || [])) {                            // 서체 대표 한 줄 — 파란 테 (부품 테보다 4 px 바깥) + T 번호 (오른쪽 위 — 부품 번호는 왼쪽 위)
        if (m.쪽 !== n || !m.T) continue;
        const [x0, y0, x1, y1] = m.mm, rc = figma.createRectangle(); pf.appendChild(rc);
        rc.name = `${m.T} 서체 · ${m.항목} · ${m.글}`; rc.x = x0 * PX - 5; rc.y = y0 * PX - 5; rc.resize((x1 - x0) * PX + 10, (y1 - y0) * PX + 10); rc.fills = [];
        rc.strokes = [{ type: 'SOLID', color: BLUE }]; rc.strokeWeight = 1.5;
        tbadge(pf, m.T, x1 * PX + 7, y0 * PX - 14);
      }
    });
    const O = PD.ours || {};
    if (O.images && Object.keys(O.images).length) await 해('1회 조판', async () => {   // 엔진에 조판한 샘플 1회 (왼쪽 견본 글이 나온 지면)
      const oy = 2 * PH + 240, n = O.쪽수, cols = 7, sw = PW * 0.5, sh = PH * 0.5; 자리.조판 = oy;
      await L(right, '1회 조판', 0, oy, 26, { color: SUB, bold: true });
      for (let k = 1; k <= n; k++) {
        const x = ((k - 1) % cols) * (sw + 24), yy = oy + 70 + Math.floor((k - 1) / cols) * (sh + 46);
        await L(right, `${O.첫쪽 + k - 1}쪽`, x, yy - 22, 12, { color: { r: 0.8, g: 0.8, b: 0.8 } });
        const pf = F(right, `1회 ${O.첫쪽 + k - 1}쪽`, x, yy, sw, sh, { fill: { r: 1, g: 1, b: 1 } });
        const img = figma.createImage(figma.base64Decode(O.images[k])); pf.fills = [{ type: 'IMAGE', imageHash: img.hash, scaleMode: 'FILL' }];
      }
      right.resize(right.width, oy + 70 + Math.ceil(n / cols) * (sh + 46));
    });
  }
  if (right) {                                                          // 참고 = 옅은 회색 바탕 + 여백 + '참고' 꼬리표, 작게
    for (const c of right.children) { c.x += 40; c.y += 40; }
    right.resize(right.width + 80, right.height + 80); right.fills = [{ type: 'SOLID', color: 참고바탕 }]; right.cornerRadius = 20; await 참고표(right, right.width - 40, 44);
    if (참고배율.지면 !== 1) right.rescale(참고배율.지면);
    if (자리.조판) 자리.조판 = (자리.조판 + 40) * 참고배율.지면;
  }
  const LX = LW + 120, 지도 = { 폭: LX + (right ? right.width : 0), 높이: Math.max(left.height, right ? right.height : 0),
    바탕: [{ x: 0, y: 0, w: LW, h: left.height, node: left }, ...(right ? [{ x: LX, y: 0, w: right.width, h: right.height, 색: BAND, node: right }] : [])],
    구역: [{ x: 24, y: 자리.컬러, w: LW - 48, h: 자리.서체 - 자리.컬러 - 8, 뜻: '고침', 제목: '여기서 고치기', 말: '컬러 — 색 칸 → 스타일 편집' },
      { x: 24, y: 자리.서체, w: LW - 48, h: 자리.요소 - 자리.서체 - 8, 뜻: '보기', 제목: '표는 보기용', 말: '서체는 견본 → 스타일 편집' },
      { x: 24, y: 자리.요소, w: LW - 48, h: 자리.끝 - 자리.요소, 뜻: '고침', 제목: '여기서 고치기', 말: '디자인 요소 — 회색 칸 안 부품' },
      ...(right ? [{ x: LX, y: 0, w: right.width, h: (자리.조판 || right.height) - 24, 뜻: '금지', 제목: '건드리지 마세요', 말: '동료 지면 — 참고 그림' }] : []),
      ...(right && 자리.조판 ? [{ x: LX, y: 자리.조판, w: right.width, h: right.height - 자리.조판, 뜻: '금지', 제목: '건드리지 마세요', 말: '1회 조판 — 엔진이 다시 그림' }] : [])] };
  const [guide, 예시] = await 가이드(page, 지도);
  const sec = 담기(page, 섹션이름[덩], right ? [guide, 예시, left, right] : [guide, 예시, left]);
  if (덩 === '본문') await 옛해설정리();                                // 옛 판 (덩어리 나누기 전) 이 만든 '해설/' 없는 해설 스타일 — 판을 다 바꿔 그린 뒤
  figma.viewport.scrollAndZoomIntoView([sec]);
  const 못 = PANREP.못만듦;
  const msg = `판 끝 — 색 ${Object.keys(PPS).length} · 텍스트 스타일 ${Object.keys(PTS).length} · 컴포넌트 ${PD.parts.length - 못.filter(x => x.startsWith('컴포넌트')).length}/${PD.parts.length} · 지면 ${PD.pages.length}쪽` + (PANREP.대체.length ? ` · 없는 서체 ${PANREP.대체.length}` : '') + (못.length ? ` · 못 만든 것 ${못.length}` : '');
  figma.notify(msg, { timeout: 8000, error: 못.length > 0 });
  plog(msg + (PANREP.대체.length ? '\n없는 서체:\n' + PANREP.대체.join('\n') : '') + (못.length ? '\n못 만든 것 (건너뛰고 계속 만듦):\n· ' + 못.join('\n· ') : ''));
}

/* 판 표 따라 고침 (2026-11-18 밤) — 디자이너가 텍스트 스타일 · 색 스타일을 고치면 서체 표 칸 · 색 카드 글을 그 값으로 (바뀐 칸 = 파랑, 되돌리면 원래 글 · 색).
   피그마 규칙: 플러그인 창이 열려 있을 때만 이벤트가 옴 — 창을 닫았다 열면 [본문 판 만들기] 없이도 다음 고침부터 다시 따라감.
   표 칸을 누르면 그 줄 견본을 골라 줌 (오른쪽 패널에 텍스트 스타일이 바로 보임). */
const 굵기말 = st => /Semi|Demi|Bold|Black|Heavy/.test(st) ? '굵게' : /Light|Thin/.test(st) ? '가늘게' : /Italic/.test(st) ? '기울임' : '보통';   // 엔진 굵기 말 (보통 · 굵게 · 가늘게 · 기울임)
function 판값(s, k) {                                                  // 스타일의 피그마 값 (견줄 때)
  if (k === '서체') return s.fontName.family;
  if (k === '굵기') return s.fontName.style;
  if (k === '크기') return String(s.fontSize);
  if (k === '행간') return s.lineHeight.unit === 'PIXELS' ? String(+s.lineHeight.value.toFixed(2)) : s.lineHeight.unit === 'PERCENT' ? s.lineHeight.value + '%' : '—';
  if (k === '자간') return String(Math.round((s.letterSpacing.value || 0) * 10));
  if (k === '색') { const p = s.paints[0] || {}; return p.type === 'SOLID' ? hex2(p.color) : (p.gradientStops || []).map(g => hex2(g.color)).join(' → '); }
}
function 보임(s, k) {                                                  // 바뀐 값을 표에 쓰는 글
  if (k === '서체') return { NanumMyeongjo: '나눔명조', NanumGothic: '나눔고딕' }[s.fontName.family] || s.fontName.family;
  if (k === '굵기') return `${굵기말(s.fontName.style)} (${s.fontName.style})`;
  if (k === '자간') return 판값(s, k) === '0' ? '—' : 판값(s, k);
  if (k === '색') return `화면 ${판값(s, k)} · 바뀜 (내보내기 때 엔진으로)`;
  return 판값(s, k);
}
function 따라감(t, st, k, 원, 원색) { t.setPluginData('칸', k); t.setPluginData('스타일id', st.id); t.setPluginData('원', 원); t.setPluginData('원값', 판값(st, k)); t.setPluginData('원색', JSON.stringify(원색)); }
async function 판표고침(ids) {                                           // 돌려줌 = 원래 값과 다른 칸 수
  let 다름 = 0;
  for (const pg of figma.root.children.filter(p => p.name === 판페이지)) {
    if (pg.loadAsync) await pg.loadAsync();
    for (const t of pg.findAll(n => n.type === 'TEXT' && ids.has(n.getPluginData('스타일id')))) {
      const s = await figma.getStyleByIdAsync(t.getPluginData('스타일id')), k = t.getPluginData('칸');
      if (!s) continue;
      const 같음 = 판값(s, k) === t.getPluginData('원값'), 글 = 같음 ? t.getPluginData('원') : 보임(s, k);
      if (t.characters !== 글) { await figma.loadFontAsync(t.fontName); t.characters = 글; }
      t.fills = [{ type: 'SOLID', color: 같음 ? JSON.parse(t.getPluginData('원색')) : BLUE }];
      if (!같음) 다름++;
    }
  }
  return 다름;
}
(async () => {                                                          // 플러그인 창을 열 때 한 번 — 창이 닫혀 있던 동안 (팀원 등) 바뀐 스타일도 표에 파랗게 맞춤 (개발용 플러그인은 명진 님 컴퓨터에만)
  try {
    const ids = new Set([...(await figma.getLocalTextStylesAsync()), ...(await figma.getLocalPaintStylesAsync())].map(s => s.id));
    const n = await 판표고침(ids); if (n) plog(`판 표 맞춤 — 창이 닫혀 있던 동안 바뀐 칸 ${n} (파랗게 표시)`);
  } catch (e) { }
})();
figma.on('stylechange', e => {
  const ids = new Set(e.styleChanges.filter(c => c.type === 'STYLE_PROPERTY_CHANGE').map(c => c.id));
  if (ids.size) return 판표고침(ids).catch(err => plog('표 따라 고침 멈춤: ' + err));
});
figma.on('selectionchange', async () => {
  const sel = figma.currentPage.selection;
  const id = sel.length === 1 && sel[0].getPluginData ? sel[0].getPluginData('견본id') : '';
  if (!id) return;
  const t = await figma.getNodeByIdAsync(id);
  if (t) figma.currentPage.selection = [t];
});

/* 옛 해설 스타일 (2026-11-18) — 덩어리 나누기 전 판이 '해설/' 없이 만든 해설 텍스트 스타일 (해설 본문 · 구문 영어 · 해설 칸 제목 · 해설 문항 머리 · 해설 문항 번호).
   쓰는 곳이 없으면 지움 · 있으면 '해설/' 이름으로 — 이미 '해설/' 것이 있으면 쓰는 글을 그쪽에 잇고 옛 것을 지움 (연결 유지) */
async function 옛해설정리() {
  const 이름 = new Set(PAN.해설.styles.map(s => s.name.replace(/^해설\//, '')));
  const all = await figma.getLocalTextStylesAsync(), 옛 = all.filter(s => 이름.has(s.name));
  if (!옛.length) return;
  const 글 = [];
  for (const pg of figma.root.children) { if (pg.loadAsync) await pg.loadAsync(); 글.push(...pg.findAll(n => n.type === 'TEXT')); }
  for (const s of 옛) await 해(`옛 해설 스타일 ${s.name}`, async () => {
    const 옛이름 = s.name, 쓴 = 글.filter(t => t.getStyledTextSegments(['textStyleId']).some(g => g.textStyleId === s.id));
    if (!쓴.length) { s.remove(); plog(`옛 해설 스타일 '${옛이름}' — 쓰는 곳 없어 지움`); return; }
    const 새 = all.find(x => x.name === '해설/' + 옛이름);
    if (!새) { s.name = '해설/' + 옛이름; plog(`옛 해설 스타일 '${옛이름}' → '${s.name}' (쓰는 곳 ${쓴.length} — 연결 그대로)`); return; }
    await figma.loadFontAsync(새.fontName); await figma.loadFontAsync(s.fontName);
    for (const t of 쓴) { let i = 0; for (const g of t.getStyledTextSegments(['textStyleId'])) { if (g.textStyleId === s.id) await t.setRangeTextStyleIdAsync(i, i + g.characters.length, 새.id); i += g.characters.length; } }
    s.remove(); plog(`옛 해설 스타일 '${옛이름}' — 쓰는 곳 ${쓴.length} 을 '${새.name}' 에 잇고 옛 것 지움`);
  });
}

/* ---------- 엔진으로 내보내기 (판) — 이름 · 값 · 직접 값 검사 → JSON 파일 (네트워크 없음) ---------- */
function 선굵(n) {                                                     // 선 굵기 — 변마다 다르면 figma.mixed (Symbol) 라 창으로 못 보냄 → 가장 굵은 변 + 변마다 값 (2026-11-23 '멈춤: Cannot unwrap symbol')
  const w = n.strokeWeight;
  if (typeof w === 'number') return { w, sides: null };
  const sides = ['strokeTopWeight', 'strokeRightWeight', 'strokeBottomWeight', 'strokeLeftWeight'].map(k => typeof n[k] === 'number' ? n[k] : 0);
  return { w: Math.max(0, ...sides), sides };
}
const 보낼수있게 = d => JSON.parse(JSON.stringify(d, (k, v) => typeof v === 'symbol' ? '섞임' : v));   // 남은 figma.mixed → '섞임' (창으로 보낼 수 있게)
function hex2(c) { return '#' + [c.r, c.g, c.b].map(v => Math.round(v * 255).toString(16).padStart(2, '0')).join(''); }
async function exportPan(덩 = '본문') {                                // 덩어리마다 — 본문 = [본책] 섹션 + 해설/ 아닌 스타일 · 해설 = [해설] 섹션 + 해설/ 스타일. 공통 색은 둘 다 (공통 표시)
  await figma.loadAllPagesAsync();
  const 내것 = n => (덩 === '해설') === n.startsWith('해설/'), 공통 = new Set(PAN.공통.colors.map(c => c.name));
  const ts = (await figma.getLocalTextStylesAsync()).filter(s => 내것(s.name)), ps = (await figma.getLocalPaintStylesAsync()).filter(s => 내것(s.name) || 공통.has(s.name));
  const nameOf = async id => { if (!id || typeof id !== 'string') return null; const s = await figma.getStyleByIdAsync(id); return s ? s.name : null; };
  const styles = ts.map(s => ({ name: s.name, font: s.fontName, size: s.fontSize, lineHeight: s.lineHeight, letterSpacing: s.letterSpacing, paragraphIndent: s.paragraphIndent || 0, underline: s.textDecoration === 'UNDERLINE' }));
  const colors = ps.map(s => ({ name: s.name, rgb: s.paints[0] && s.paints[0].type === 'SOLID' ? hex2(s.paints[0].color) : null, gradient: s.paints[0] && s.paints[0].gradientStops ? s.paints[0].gradientStops.map(g => [g.position, hex2(g.color)]) : null, description: s.description, 공통: 공통.has(s.name) }));
  const pg = figma.root.children.find(p => p.name === 판페이지); if (pg) await pg.loadAsync();
  const page = pg && 섹션(pg, 섹션이름[덩]);
  const comps = [], direct = [];
  if (!page) plog(`[${섹션이름[덩]}] 섹션이 없음 — 먼저 [${덩} 판 만들기]`);
  if (page) {
    const all = page.findAll(n => n.type === 'COMPONENT' || n.type === 'COMPONENT_SET').filter(n => n.type === 'COMPONENT_SET' || !n.parent || n.parent.type !== 'COMPONENT_SET');
    for (const n of all) {
      for (const c of (n.type === 'COMPONENT_SET' ? n.children : [n])) {
        const rec = { name: n.name, variant: n.type === 'COMPONENT_SET' ? c.name : null, w: c.width, h: c.height, layout: c.layoutMode || 'NONE',
          pad: [c.paddingTop || 0, c.paddingRight || 0, c.paddingBottom || 0, c.paddingLeft || 0], gap: c.itemSpacing || 0, stroke: 선굵(c).w, strokeSides: 선굵(c).sides,
          strokeStyle: await nameOf(c.strokeStyleId), fillStyle: await nameOf(c.fillStyleId), radius: typeof c.cornerRadius === 'number' ? c.cornerRadius : 0, kids: [] };
        for (const k of c.findAll(() => true)) {
          const where = `${n.name}${rec.variant ? ' ' + rec.variant : ''} › ${k.name}`;
          if (k.type === 'TEXT') {
            const segs = k.getStyledTextSegments(['textStyleId']);
            for (const s of segs) if (!s.textStyleId) direct.push({ 곳: where, 무엇: '글에 텍스트 스타일 없음', 글: s.characters.slice(0, 20) });
            rec.kids.push({ name: k.name, styles: await Promise.all(segs.map(s => nameOf(s.textStyleId))), w: k.width, h: k.height });
          } else rec.kids.push({ name: k.name, type: k.type, x: k.x, y: k.y, w: k.width, h: k.height, stroke: 'strokeWeight' in k ? 선굵(k).w : 0, strokeSides: 'strokeWeight' in k ? 선굵(k).sides : null, fillStyle: await nameOf(k.fillStyleId), strokeStyle: await nameOf(k.strokeStyleId), pad: k.layoutMode ? [k.paddingTop, k.paddingRight, k.paddingBottom, k.paddingLeft] : null, gap: k.itemSpacing || 0 });
          if (k.fills && k.fills.length && !k.fillStyleId && k.fills[0].type !== 'IMAGE') direct.push({ 곳: where, 무엇: k.type === 'TEXT' ? '글 색 직접 값' : '면 색 직접 값' });
          if (k.strokes && k.strokes.length && !k.strokeStyleId) direct.push({ 곳: where, 무엇: '선 색 직접 값' });
        }
        if (c.fills && c.fills.length && !c.fillStyleId) direct.push({ 곳: `${n.name}${rec.variant ? ' ' + rec.variant : ''}`, 무엇: '면 색 직접 값' });
        if (c.strokes && c.strokes.length && !c.strokeStyleId) direct.push({ 곳: `${n.name}${rec.variant ? ' ' + rec.variant : ''}`, 무엇: '선 색 직접 값' });
        comps.push(rec);
      }
    }
  }
  const 코멘트 = page ? await 코멘트들(page, nameOf) : [];
  const data = { 꼴: '수능파이널-디자인시스템판-내보내기/2', 덩어리: 덩, 섹션: 섹션이름[덩], 파일: figma.root.name, 만든때: new Date().toISOString(), styles, colors, comps, 직접값: direct, 수정코멘트: 코멘트 };
  figma.ui.postMessage({ type: 'export', data: 보낼수있게(data), file: `엔진용_디자인시스템판_${덩}.json` });
  plog(`내보내기 (${덩}) — 텍스트 스타일 ${styles.length} · 색 ${colors.length} · 컴포넌트 ${comps.length} · 직접 값 ${direct.length} · 수정 코멘트 ${코멘트.length} → 창 아래 [파일로 저장]`);
}
/* 수정 코멘트 (2026-11-18 밤) — 섹션 안 새빨강 (#FF0000) 글 (스타일 없음 · 잠기지 않음 · 예시 글 빼고) + 가장 가까운 부품 · 견본 스타일 · 색 칸 */
async function 코멘트들(sec, nameOf) {
  const 자리 = n => { if (n.absoluteBoundingBox) return n.absoluteBoundingBox; let x = 0, y = 0; for (let k = n; k && k !== sec; k = k.parent) { x += k.x; y += k.y; } return { x, y, width: n.width, height: n.height }; };
  const 빨간 = 빨간글;
  const 후보 = sec.findAll(n => !n.locked && (n.type === 'COMPONENT_SET' || (n.type === 'COMPONENT' && n.parent.type !== 'COMPONENT_SET') || (n.type === 'TEXT' && typeof n.textStyleId === 'string' && n.textStyleId && !(n.parent && /^COMPONENT/.test(n.parent.type))) || (n.type !== 'TEXT' && n.fillStyleId && !/^COMPONENT/.test(n.type))));
  const 사이 = (a, b) => Math.hypot(Math.max(0, a.x - (b.x + b.width), b.x - (a.x + a.width)), Math.max(0, a.y - (b.y + b.height), b.y - (a.y + a.height)));
  const out = [];
  for (const t of sec.findAll(빨간)) {
    const a = 자리(t); let best = null, d0 = Infinity;
    for (const c of 후보) { const d = 사이(a, 자리(c)); if (d < d0) { d0 = d; best = c; } }
    const 곳 = !best ? null : /^COMPONENT/.test(best.type) ? `부품 ${best.name}` : best.type === 'TEXT' ? `스타일 ${await nameOf(best.textStyleId)}` : `색 ${await nameOf(best.fillStyleId)}`;
    out.push({ 글: t.characters, 곳, 거리: Math.round(d0) });
  }
  return out;
}
