/* 수능 파이널 시스템 시트 — 피그마 플러그인 (개발용, 2026-11-12)
   단추 한 번 → 페이지 ① 서체 (텍스트 스타일) · ② 컬러 (색 스타일) · ③ 디자인 요소 (요청 시트의 빈 자리 — 2026-11-16).
   간격 · 여백 · 배치 값은 엔진 규칙이라 스타일 · 컴포넌트에 넣지 않는다 (④ 견본 쪽만 보기용으로 SYNC 지면 값에 놓음).
   이름 = 기본 세팅 역할 · 색역할 · 컴포넌트 이름 (문서/컴포넌트_넘겨받기_약속.md). 네트워크 쓰지 않음 (manifest allowedDomains none).
   다시 실행하면 같은 이름 스타일은 고쳐 쓰고, 네 페이지는 지우고 새로 그린다. */

const MM = 72 / 25.4;                                   // 피그마 1px = 1pt 로 그림 → 1mm = 2.835px
const m = v => v * MM;
const PAGES = ['① 서체', '② 컬러', '③ 디자인 요소'];   // ④ 견본 쪽은 컴포넌트를 받은 뒤 다시 (2026-11-16 — ③ 이 빈 자리로 바뀜)
const REPORT = { 대체: [], 임시: [] };   // 실행마다 새로
const FONT = {};
let TS = {}, PS = {};

function log(msg) { figma.ui.postMessage({ type: 'log', msg }); }

function rgb(cmyk, tint) {
  const [C, M_, Y, K] = cmyk.map(v => v / 100);
  let r = (1 - C) * (1 - K), g = (1 - M_) * (1 - K), b = (1 - Y) * (1 - K);
  if (tint != null) { const t = tint / 100; r = 1 - (1 - r) * t; g = 1 - (1 - g) * t; b = 1 - (1 - b) * t; }
  return { r, g, b };
}

/* 서체 불러오기 — 없으면 같은 집안 다른 굵기 → Inter, 그리고 '대체' 기록 */
async function useFont(f) {
  if (!f) f = { family: 'Inter', style: 'Regular' };
  const key = f.family + '|' + f.style;
  if (FONT[key]) { const t = FONT[key]; if (t.family !== f.family || t.style !== f.style) REPORT.대체.push(`${f.family} ${f.style} → ${t.family} ${t.style}`); return t; }
  const tries = [f];
  if (f.style === 'DemiLight') tries.push({ family: f.family, style: 'Light' });
  tries.push({ family: f.family, style: 'Regular' }, { family: 'Inter', style: 'Regular' });
  for (const t of tries) {
    try {
      await figma.loadFontAsync(t);
      if (t !== f) REPORT.대체.push(`${f.family} ${f.style} → ${t.family} ${t.style}`);
      FONT[key] = t;
      return t;
    } catch (e) { /* 다음 후보 */ }
  }
  throw new Error('Inter 서체도 없음');
}

async function getPage(name) {
  let p = figma.root.children.find(x => x.name === name);
  if (!p) { p = figma.createPage(); p.name = name; }
  await p.loadAsync();
  for (const n of p.children.slice()) n.remove();
  return p;
}

/* ---------- 스타일 ---------- */
async function makePaintStyles() {
  const have = await figma.getLocalPaintStylesAsync();
  for (const c of DATA.colors) {
    const s = have.find(x => x.name === c.name) || figma.createPaintStyle();
    s.name = c.name;
    const h = c.rgb.replace('#', '');
    s.paints = [{ type: 'SOLID', color: { r: parseInt(h.slice(0, 2), 16) / 255, g: parseInt(h.slice(2, 4), 16) / 255, b: parseInt(h.slice(4, 6), 16) / 255 } }];
    s.description = c.desc;
    PS[c.name] = s;
  }
}

async function makeTextStyles() {
  const have = await figma.getLocalTextStylesAsync();
  for (const st of DATA.styles) {
    const f = await useFont(st.font);
    const s = have.find(x => x.name === st.name) || figma.createTextStyle();
    s.name = st.name;
    s.fontName = f;
    s.fontSize = st.size;
    s.lineHeight = st.lead ? { value: st.lead, unit: 'PIXELS' } : { unit: 'AUTO' };
    s.letterSpacing = { value: (st.track || 0) / 10, unit: 'PERCENT' };   // 인디자인 자간 1/1000 em → %
    s.textDecoration = st.underline ? 'UNDERLINE' : 'NONE';
    const note = [];
    if (st.font && (f.family !== st.font.family || f.style !== st.font.style)) note.push(`대체: ${st.font.family} ${st.font.style} → ${f.family} ${f.style}`);
    if (st.sizeTemp) { note.push('크기 정해지지 않음 — 임시 14pt (디자인 받을 자리)'); REPORT.임시.push(st.name); }
    if (st.scale && st.scale !== 100) note.push(`장평 ${st.scale}% (피그마에 없음 — 엔진에서 씀)`);
    s.description = [`역할: ${st.role} · 서체역할: ${st.fontRole || '-'} ${st.weight || ''} · 색역할: ${st.color}`, ...note, `출처: ${st.source}`].join('\n');
    TS[st.name] = s; if (!TS[st.role]) TS[st.role] = s;   // 이름(요청 시트) 으로도, 역할로도 찾음
  }
}

/* ---------- 그리기 도우미 ---------- */
function colorOf(role, group) {
  const st = DATA.styles.find(x => x.role === role);
  const cr = st ? st.color : '먹';                                      // 색역할
  const hs = /해설|구문|어휘|오답|해석|키워드|한 문장/.test(group || (st && st.group) || '');
  return (hs && DATA.hsColor[cr]) || DATA.styleColor[cr] || '먹-100';
}

async function text(parent, chars, role, x, y, opt) {
  opt = opt || {};
  const s = TS[role];
  const t = figma.createText();
  t.fontName = s.fontName;
  t.characters = chars;
  await t.setTextStyleIdAsync(s.id);
  await t.setFillStyleIdAsync(PS[opt.color || colorOf(role)].id);
  t.name = opt.name || chars.slice(0, 30);
  parent.appendChild(t);
  t.x = x; t.y = y;
  if (opt.w) { t.textAutoResize = 'HEIGHT'; t.resize(opt.w, t.height); }
  if (opt.align) t.textAlignHorizontal = opt.align;
  return t;
}

async function rect(parent, x, y, w, h, opt) {
  opt = opt || {};
  const r = figma.createRectangle();
  r.name = opt.name || '모양';
  r.resize(Math.max(w, 0.01), Math.max(h, 0.01));
  r.x = x; r.y = y;
  if (opt.fill) await r.setFillStyleIdAsync(PS[opt.fill].id); else r.fills = [];
  if (opt.stroke) { await r.setStrokeStyleIdAsync(PS[opt.stroke].id); r.strokeWeight = opt.sw || 0.5; r.strokeAlign = 'INSIDE'; }
  if (opt.radius) r.cornerRadius = opt.radius;
  parent.appendChild(r);
  return r;
}

function frame(parent, name, x, y, w, h, opt) {
  opt = opt || {};
  const f = figma.createFrame();
  f.name = name; f.resize(w, h); f.x = x; f.y = y;
  f.fills = opt.bg ? [{ type: 'SOLID', color: opt.bg }] : [];
  f.clipsContent = false;
  parent.appendChild(f);
  return f;
}

function autoLayout(n, dir, gap, pad) {
  n.layoutMode = dir;
  n.primaryAxisSizingMode = 'AUTO';
  n.counterAxisSizingMode = 'AUTO';
  n.itemSpacing = gap || 0;
  const p = pad || [0, 0, 0, 0];
  n.paddingTop = p[0]; n.paddingRight = p[1]; n.paddingBottom = p[2]; n.paddingLeft = p[3];
}

/* ---------- ① 서체 ---------- */
async function pageFonts(p) {
  let y = 0;
  await text(p, '① 서체', '해설 회 머리 글', 0, y, { color: '먹-100' }); y += 40;   // 꼭 필요한 것만 (2026-11-17) — 설명 줄 없음
  const rep = frame(p, '안내/대체 서체', 0, y, 900, 10); y += 0;
  let x0 = 0, col = 0, yCol = [y + 40, y + 40];
  for (const g of DATA.groups) {
    const list = DATA.styles.filter(s => s.group === g);
    const c = col % 2, X = c * 980, Y = yCol[c];
    const box = frame(p, '묶음/' + g, X, Y, 940, 10);
    autoLayout(box, 'VERTICAL', 10, [16, 16, 16, 16]);
    box.counterAxisSizingMode = 'FIXED'; box.resize(940, box.height);
    box.strokes = [{ type: 'SOLID', color: rgb([0, 0, 0, 20]) }]; box.strokeWeight = 1; box.cornerRadius = 6;
    await text(box, g, '해설 칸 제목', 0, 0, { color: '먹-100' });
    for (const s of list) {
      const row = figma.createFrame(); row.name = s.name; row.fills = [];
      autoLayout(row, 'HORIZONTAL', 16); row.counterAxisAlignItems = 'BASELINE';
      box.appendChild(row);
      await text(row, s.name.split('/')[1], '어휘', 0, 0, { color: '먹-60', w: 220 });
      await text(row, s.sample, s.name, 0, 0, { color: s.color === '종이' ? '먹-100' : colorOf(s.role, s.group) });
    }
    yCol[c] = Y + box.height + 30; col++;
  }
  rep.y = 70;
  REPORT.대체 = [...new Set(REPORT.대체)];
  if (!REPORT.대체.length) { rep.remove(); return; }                   // 대체된 서체가 있을 때만 알림
  const msg = '대체된 서체: ' + REPORT.대체.join(' · ');
  await text(rep, msg, '해설 본문', 0, 0, { color: REPORT.대체.length ? '해설-별색' : '먹-60', w: 900, name: '대체 서체 알림' });
}

/* ---------- ② 컬러 ---------- */
async function pageColors(p) {
  await text(p, '② 컬러', '해설 회 머리 글', 0, 0, { color: '먹-100' });
  const rows = [['먹', DATA.colors.filter(c => c.kind === '먹')], ['별색', DATA.colors.filter(c => c.kind === '별색')], ['종이', DATA.colors.filter(c => c.kind === '종이')]];
  let y = 60;
  for (const [title, list] of rows) {
    await text(p, title, '해설 칸 제목', 0, y, { color: '먹-100' }); y += 26;
    let x = 0;
    for (const c of list) {
      await rect(p, x, y, 120, 80, { fill: c.name, stroke: c.kind === '종이' ? '먹-20' : null, sw: 1, name: '견본/' + c.name });
      await text(p, c.name, '해설 문항 머리', x, y + 88, { color: '먹-100' });
      x += 170;
    }
    y += 200;
  }
}

/* ---------- ③ 디자인 요소 ---------- */
const COMP = {};
async function pageParts(p) {                                          // 요청 시트의 빈 자리 — 이름 · 변형 · '여기에 디자인' (D, 2026-11-16)
  await text(p, '③ 디자인 요소', '해설 회 머리 글', 0, 0, { color: '먹-100' });
  const made = [];
  const slot = async (c, d) => {                                        // 빈 자리 — 점선 테 + '여기에 디자인' + 정보
    const W = d.이름.startsWith('본문/회_표지') || d.이름.startsWith('앞부속/') ? m(112) : m(89.5), H = d.이름.startsWith('본문/회_표지') || d.이름.startsWith('앞부속/') ? m(150) : d.변형칸 ? m(36) : m(24);
    c.resize(W, H); c.fills = [];
    c.strokes = [{ type: 'SOLID', color: rgb([0, 0, 0, 40]) }]; c.dashPattern = [6, 4]; c.strokeWeight = 1;
    const t = await text(c, '여기에 디자인', '해설 칸 제목', m(2), m(2), { color: '먹-40', name: '안내/여기에 디자인' });
    await text(c, [`크기: ${String(d.크기).replace(/\s*\([^)]*\)/g, '')}`, `텍스트 스타일: ${(d.쓰는글 || []).join(' · ') || '—'}`, `색: ${(d.쓰는색 || []).join(' · ')}`].join('\n'),
               '어휘', m(2), t.y + t.height + m(1), { color: '먹-60', w: W - m(4), name: '안내/정보' });
    if (d.변형칸) {                                                      // 변형마다 정할 칸 (요청 시트 '변형 칸' — 2026-11-17 교사용 정답 체크)
      const v = d.변형칸, info = c.findOne(n => n.name === '안내/정보');
      await text(c, [`위치:`, `크기:`, `글줄과의 관계 (${v['고를 것']}):`].join('\n'),
                 '어휘', m(2), info.y + info.height + m(1.5), { color: '먹-100', w: W - m(4), name: '안내/변형마다 정할 것' });
    }
    c.description = [`요청 시트: ${d.이름}`, `엔진 파일: ${d.엔진}`, `크기: ${d.크기}`, `받는 꼴: ${d.받는꼴}`, `텍스트 스타일: ${(d.쓰는글 || []).join(' · ')}`, `색: ${(d.쓰는색 || []).join(' · ')}`, `판: ${d.판}`, `도련까지: ${d.도련}`].join('\n');
  };
  for (const r of DATA.요청.요소) {
    const d = { 이름: r['이름'], 크기: r['크기'], 받는꼴: r['받는 꼴'], 쓰는글: r['쓰는 글'], 쓰는색: r['쓰는 색'], 판: r['판'], 도련: r['도련까지'], 엔진: r['엔진 파일'] };
    if (r['변형'] && r['변형'].length) {
      const nodes = [];
      for (const v of r['변형']) { const c = figma.createComponent(); c.name = '변형=' + v; await slot(c, { ...d, 변형칸: (r['변형 칸'] || []).find(x => x['변형'] === v) }); p.appendChild(c); nodes.push(c); }
      const set = figma.combineAsVariants(nodes, p); set.name = d.이름;
      autoLayout(set, 'HORIZONTAL', 24, [16, 16, 16, 16]);
      set.description = nodes[0].description; COMP[d.이름] = set; made.push(set);
    } else {
      const c = figma.createComponent(); c.name = d.이름; await slot(c, d); p.appendChild(c); COMP[d.이름] = c; made.push(c);
    }
  }
  let x = 0, y = 110, rowH = 0;                                        // 줄 맞춰 놓기 — 묶음(본문 · 해설 · 앞부속)마다 새 줄
  let last = null;
  for (const n of made) {
    const g = n.name.split('/')[0];
    if ((last && g !== last) || x + n.width > 2400) { x = 0; y += rowH + 80; rowH = 0; }
    n.x = x; n.y = y; x += n.width + 60; rowH = Math.max(rowH, n.height); last = g;
  }
}

/* ---------- 서체 세트 바꾸기 — 텍스트 스타일의 서체만 (이름 · 레이어 그대로) ---------- */
async function switchSet(id) {
  const S = DATA.sets[id];
  if (!S) { log('세트 없음: ' + id); return; }
  REPORT.대체 = [];
  const have = await figma.getLocalTextStylesAsync();
  let n = 0;
  for (const st of DATA.styles) {
    const s = have.find(x => x.name === st.name);
    if (!s) continue;
    const o = (S.덮어쓰기 || {})[st.role] || {};                       // 세트의 글 역할 덮어쓰기 (예: C 지시문 = 한글 명조)
    const fr = o.fontRole || st.baseRole || st.fontRole, w = o.weight || st.baseWeight || st.weight;
    const want = S.서체[`${fr} ${w}`] || S.서체[`${fr} 보통`];
    const f = await useFont(want);
    s.fontName = f; n++;
  }
  REPORT.대체 = [...new Set(REPORT.대체)];
  const msg = `서체 세트 → ${S.이름}: 텍스트 스타일 ${n}개 서체만 바꿈` + (S.공유 ? '' : ' · ⚠ 상용 세트 — 비교용, 공유 금지') + (REPORT.대체.length ? ` · 대체 ${REPORT.대체.length}: ` + REPORT.대체.join(' · ') : '');
  figma.notify(msg, { timeout: 8000 }); log(msg);
}

/* ---------- 엔진으로 내보내기 — 텍스트 스타일 · 색 스타일 · ③ 컴포넌트(모양 SVG) → JSON (파일로 저장, 네트워크 없음) ---------- */
function hex(c) { return '#' + [c.r, c.g, c.b].map(v => Math.round(v * 255).toString(16).padStart(2, '0')).join(''); }
async function exportForEngine() {
  await figma.loadAllPagesAsync();
  const ts = await figma.getLocalTextStylesAsync(), ps = await figma.getLocalPaintStylesAsync();
  const styles = ts.map(s => ({ name: s.name, font: s.fontName, size: s.fontSize, lineHeight: s.lineHeight, letterSpacing: s.letterSpacing,
    underline: s.textDecoration === 'UNDERLINE' }));
  const colors = ps.filter(s => s.paints.length && s.paints[0].type === 'SOLID').map(s => ({ name: s.name, rgb: hex(s.paints[0].color), description: s.description }));
  const comps = [];
  const page = figma.root.children.find(p => p.name === '③ 디자인 요소');
  if (page) {
    await page.loadAsync();
    for (const n of page.children) {
      if (n.type !== 'COMPONENT' && n.type !== 'COMPONENT_SET') continue;
      for (const c of (n.type === 'COMPONENT_SET' ? n.children : [n])) {
        const bytes = await c.exportAsync({ format: 'SVG', svgIdAttribute: true, svgOutlineText: false });   // 글은 글로 · 레이어 이름은 id 로
        const styleName = async id => { if (!id || typeof id !== 'string') return null; const st = await figma.getStyleByIdAsync(id); return st ? st.name : null; };
        const 값 = { 선굵기_px: c.strokeWeight || 0, 선색: await styleName(c.strokeStyleId), 모서리_px: c.cornerRadius || 0, 바탕: await styleName(c.fillStyleId),
                    안쪽여백_px: [c.paddingTop || 0, c.paddingRight || 0, c.paddingBottom || 0, c.paddingLeft || 0], 정렬: c.primaryAxisAlignItems || null };   // 늘어나는 부품은 값으로 (D)
        comps.push({ name: n.name, variant: n.type === 'COMPONENT_SET' ? c.name : null, w: c.width, h: c.height, svg: Array.from(bytes), 값 });
      }
    }
  }
  const data = { 꼴: '수능파이널-시스템시트-내보내기/1', 파일: figma.root.name, 만든때: new Date().toISOString(), 세트: DATA.curSet, styles, colors, comps };
  figma.ui.postMessage({ type: 'export', data });
  log(`내보내기 — 텍스트 스타일 ${styles.length} · 색 ${colors.length} · 컴포넌트 ${comps.length} → 창 아래 [파일로 저장]`);
}

/* ---------- 실행 ---------- */
async function run() {
  REPORT.대체 = []; REPORT.임시 = []; TS = {}; PS = {};
  for (const k in COMP) delete COMP[k];
  await figma.loadAllPagesAsync();
  log('색 스타일…'); await makePaintStyles();
  log('텍스트 스타일 · 서체…'); await makeTextStyles();
  const pg = [];
  for (const n of PAGES) pg.push(await getPage(n));
  log('① 서체'); await pageFonts(pg[0]);
  log('② 컬러'); await pageColors(pg[1]);
  log('③ 디자인 요소'); await pageParts(pg[2]);
  await figma.setCurrentPageAsync(pg[0]);
  figma.viewport.scrollAndZoomIntoView(pg[0].children);
  const msg = `끝 — 텍스트 스타일 ${DATA.styles.length} · 색 ${DATA.colors.length} · 컴포넌트 ${Object.keys(COMP).length}` +
    (REPORT.대체.length ? ` · 대체 서체 ${REPORT.대체.length} (① 서체 맨 위에 적음)` : ' · 대체 서체 없음');
  figma.notify(msg, { timeout: 8000 });
  log(msg + (REPORT.대체.length ? '\n' + REPORT.대체.join('\n') : ''));
  figma.ui.postMessage({ type: 'done' });
}

figma.showUI(__html__, { width: 340, height: 520, title: '수능 파이널 디자인 시스템' });
figma.ui.postMessage({ type: 'sets', sets: Object.entries(DATA.sets).map(([id, s]) => ({ id, name: s.이름 })), cur: DATA.curSet });
figma.ui.onmessage = async msg => {
  if (msg.type === 'run') {
    try { await run(); } catch (e) { log('멈춤: ' + (e && e.message ? e.message : e)); figma.notify('멈춤: ' + e, { error: true }); }
  }
  if (msg.type === 'set') { try { await switchSet(msg.id); } catch (e) { log('멈춤: ' + e); } figma.ui.postMessage({ type: 'done' }); }
  if (msg.type === 'export') { try { await exportForEngine(); } catch (e) { log('멈춤: ' + e); } figma.ui.postMessage({ type: 'done' }); }
  if (msg.type === 'pan') { try { await runPan(msg.덩 || '본문'); } catch (e) { log('멈춤: ' + (e && e.stack ? e.stack : e)); figma.notify('멈춤: ' + e, { error: true }); } figma.ui.postMessage({ type: 'done' }); }   // 디자인 시스템 판 (pan.js)
  if (msg.type === 'master') { try { await runMaster(); } catch (e) { log('멈춤: ' + (e && e.stack ? e.stack : e)); figma.notify('멈춤: ' + e, { error: true }); } figma.ui.postMessage({ type: 'done' }); }   // 살아 있는 마스터 (master.js) — 새 마스터 파일에서
  if (msg.type === 'checkMaster') { try { await 견본점검(); } catch (e) { log('멈춤: ' + (e && e.stack ? e.stack : e)); figma.notify('점검 멈춤: ' + e, { error: true }); } figma.ui.postMessage({ type: 'done' }); }
  if (msg.type === 'readComps') { try { await readComps(); } catch (e) { log('멈춤: ' + (e && e.stack ? e.stack : e)); } figma.ui.postMessage({ type: 'done' }); }
  if (msg.type === 'panSync') { try { await 판맞추기(); } catch (e) { log('멈춤: ' + (e && e.stack ? e.stack : e)); } figma.ui.postMessage({ type: 'done' }); }
  if (msg.type === 'panExport') { try { await exportPan(msg.덩 || '본문'); } catch (e) { log('멈춤: ' + e); } figma.ui.postMessage({ type: 'done' }); }
  if (msg.type === 'close') figma.closePlugin();
};
