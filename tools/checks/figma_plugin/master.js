/* 살아 있는 마스터 (2026-11-18 밤 명진) — [마스터 만들기]: 새 마스터 파일에서 누름. MASTER = master_build.py (엔진 1회 조판 → 스타일 · 부품으로 짤 자료).
   페이지 셋: '컴포넌트 · 부품' (쪽 틀 · 회 머리 · 회 표지 — 판과 같은 부품 + 문항 부품 12 — 아래 '문항 부품 컴포넌트') · '마스터 · 쪽' (짝수 · 홀수 마스터) · '견본 · 1회' (회 표지 + 시험지 1 ~ 3 쪽).
   글 = 판 텍스트 스타일 · 색 = 판 색 스타일 · 쪽 틀 · 회 머리 · 회 표지 = 부품 인스턴스 → 스타일 · 부품을 고치면 마스터 · 견본이 같이 바뀜 (살아 있음).
   다시 누르면 이 세 페이지만 새로 (다른 페이지는 안 건드림). 줄 나눔 · 넘침 · 선지 열 고르기는 엔진 — 견본은 엔진이 짠 자리 그대로. */
const 마스터페이지 = { 부품: '컴포넌트 · 부품', 마스터: '마스터 · 쪽', 견본: '견본 · 1회' };
const mm = v => (v || 0) * PX;
async function 글마디(parent, 스타일, runs, opt = {}) {                    // 텍스트 스타일 글 + 조각마다 스타일 · 굵게 · 기울임 · 밑줄 · 크기
  const t = figma.createText(); parent.appendChild(t);
  await 글채우기(t, 스타일, runs, opt); t.name = opt.name || 스타일;
  t.resize(Math.max(1, opt.w || opt.채움), Math.max(1, t.height));        // 폭 = 칸 폭 (채움 = 남은 폭 — 오토 레이아웃에서 늘어남)
  t.textAutoResize = 'HEIGHT';                                          // resize 뒤에 (피그마는 resize 가 크기 맞춤을 바꿈)
  if (오토(parent)) { t.layoutSizingHorizontal = opt.w ? 'FIXED' : 'FILL'; t.layoutSizingVertical = 'HUG'; }
  return t;
}
async function 글채우기(t, 스타일, runs, opt = {}) {                     // 글 마디 (새 글 · 부품 인스턴스 안 글) 에 글 + 조각 서식 — 인스턴스에서는 덮어쓰기
  const base = PTS[스타일] || PTS['영어 본문'];
  await figma.loadFontAsync(base.fontName);
  if (t.characters.length) await Promise.all(t.getStyledTextSegments(['fontName']).map(g => figma.loadFontAsync(g.fontName)));
  for (const r of runs) if (r.스타일 && PTS[r.스타일]) await figma.loadFontAsync(PTS[r.스타일].fontName);
  const 온 = 온스타일(runs, base);                                       // 글 전체가 한 스타일 (번호 = 원문자 · 문항 번호) 이면 그 스타일
  if (t.textStyleId !== 온.id && t.textStyleId !== figma.mixed) await t.setTextStyleIdAsync(온.id);   // 부품 글이 섞인 스타일 (묶음 번호 + 지시문) 이면 그대로      // 부품 (원본) 과 같은 스타일이면 안 넣음 — 넣으면 인스턴스 덮어쓰기가 되어 원본 서체를 바꿔도 안 따라옴 (2026-11-19)
  t.characters = runs.map(r => r.글).join('') || ' ';
  let i = 0;
  for (const r of runs) {
    const a = i, b = i + r.글.length; i = b; if (a === b) continue;
    if (r.스타일 && PTS[r.스타일] && PTS[r.스타일].id !== 온.id) await t.setRangeTextStyleIdAsync(a, b, PTS[r.스타일].id);
    const 바탕 = r.스타일 && PTS[r.스타일] ? PTS[r.스타일] : 온;
    if ((r.굵게 && !/Bold|Black|Heavy/i.test(바탕.fontName.style)) || (r.기울임 && !/Italic/i.test(바탕.fontName.style))) { const st = await 파생스타일(바탕, r.굵게 ? '굵게' : '기울임'); if (st) await t.setRangeTextStyleIdAsync(a, b, st.id); }   // 굵게 · 기울임 = 텍스트 스타일로 (서체를 직접 넣으면 인스턴스 글 전체가 스타일에서 떨어짐 — 2026-11-19 실제 점검 2차)
    if (r.밑줄) t.setRangeTextDecoration(a, b, 'UNDERLINE');
    if (r.크기) t.setRangeFontSize(a, b, r.크기);
  }
  if (t.fillStyleId !== PPS['먹-100'].id) await t.setFillStyleIdAsync(PPS['먹-100'].id);
  if (opt.align && t.textAlignHorizontal !== opt.align) t.textAlignHorizontal = opt.align;
  if (opt.이어짐 && t.paragraphIndent !== 0) t.paragraphIndent = 0;                               // 앞 단에서 이어진 글 — 첫 줄 들여쓰기 없음
  return t;
}
const 오토 = n => n && n.layoutMode && n.layoutMode !== 'NONE';
function 줄틀(parent, name, dir, w, 채움) {                              // 오토 레이아웃 프레임 — 폭 w (채움 = 부모 폭에 맞춤) · 높이 = 내용에 맞춤
  const f = figma.createFrame(); parent.appendChild(f); f.name = name; f.fills = []; f.clipsContent = false; f.layoutMode = dir; f.itemSpacing = 0;
  f.resize(Math.max(1, w), 10);                                         // 피그마: 오토 레이아웃 프레임을 resize 하면 두 축이 고정이 됨 → 아래에서 다시 맞춤 (2026-11-18 실제 피그마에서 겹친 일)
  f.layoutSizingHorizontal = 채움 && 오토(parent) ? 'FILL' : 'FIXED'; f.layoutSizingVertical = 'HUG';
  return f;
}
async function 마디(parent, n, W) {                                     // W = 이 마디가 놓일 폭 (px)
  const ins = await 부품쓰기(parent, n, W); if (ins) return ins;           // 문항 부품이 있는 마디 = 컴포넌트 인스턴스 (2026-11-19)
  if (n.k === '글') return 글마디(parent, n.스타일, n.글, { 채움: W, align: n.정렬, 이어짐: n.이어짐 });
  if (n.k === '줄') {                                                  // 번호 ⇥ 글 — 탭 대신 폭 고정 칸
    const f = 줄틀(parent, n.이름, 'HORIZONTAL', W, true);
    const 고정 = n.칸.reduce((a, c) => a + (c.w ? mm(c.w) : 0), 0);
    for (const c of n.칸) await 글마디(f, c.스타일, c.글, { w: c.w ? mm(c.w) : null, 채움: W - 고정, align: c.정렬 });
    return f;
  }
  if (n.k === '선지') {                                                // ① 글 — 한 줄에 1 · 2 · 5 칸 (열 고르기는 엔진)
    const f = 줄틀(parent, n.이름, 'HORIZONTAL', W, true);
    for (const c of n.칸) {
      const cell = 줄틀(f, '선지 칸', 'HORIZONTAL', W / n.열, true);       // 칸마다 같은 폭으로 늘어남
      await 글마디(cell, n.스타일, c.번호, { w: mm(n.번호폭), name: '원문자' });
      await 글마디(cell, n.스타일, c.글, { 채움: W / n.열 - mm(n.번호폭) });
    }
    return f;
  }
  if (n.k === '틀') return 틀(parent, n, W);
  if (n.k === '그림') {
    const f = figma.createFrame(); parent.appendChild(f); f.name = n.이름; f.fills = []; f.clipsContent = false; f.resize(Math.max(1, mm(n.w)), Math.max(1, mm(n.h)));
    for (const c of n.안) await 마디(f, c, mm(n.w));
    return f;
  }
  if (n.k === '벡터') {
    const v = figma.createVector(); parent.appendChild(v); v.name = n.이름 || '벡터';
    v.vectorPaths = [{ windingRule: n.채움 ? 'NONZERO' : 'NONE', data: n.경로.replace(/-?\d*\.?\d+/g, x => +(x * PX).toFixed(3)).replace(/([A-Z])/g, ' $1 ').trim() }];
    if (parent.layoutMode && parent.layoutMode !== 'NONE') v.layoutPositioning = 'ABSOLUTE';
    await styled(v, n.채움 && PPS[n.채움] ? n.채움 : null, n.선 && PPS[n.선] ? n.선 : null, mm(n.굵기)); v.strokeAlign = 'CENTER';
    return v;
  }
  if (n.k === '사각') {
    const r = figma.createRectangle(); parent.appendChild(r); r.name = n.그림자리 ? '그림 자리' : '사각';
    if (parent.layoutMode && parent.layoutMode !== 'NONE' && !n.그림자리) r.layoutPositioning = 'ABSOLUTE';   // 자유 자리를 먼저 — 오토 레이아웃 안에서 x · y 를 먼저 넣으면 흐름 끝 (상자 아래) 으로 감 (2026-11-19 편지 띠)
    r.x = mm(n.x); r.y = mm(n.y); r.resize(Math.max(1, mm(n.w)), Math.max(0.4, mm(n.h)));
    r.cornerRadius = mm(n.모서리); await styled(r, n.그림자리 ? '먹-15' : (n.채움 && PPS[n.채움] ? n.채움 : null), n.선 && PPS[n.선] ? n.선 : null, mm(n.굵기));
    return r;
  }
  return null;
}
async function 틀(parent, n, W) {                                       // 글상자 · 상자 = 세로 오토 레이아웃 (폭 고정 · 높이 자동) + 안쪽 여백 · 선 · 꾸밈
  const w = n.w ? mm(n.w) : W, [위, 오른, 아래, 왼] = n.안여백 || [0, 0, 0, 0];
  const f = 줄틀(parent, n.이름 || '틀', 'VERTICAL', w, false);
  f.paddingTop = mm(위); f.paddingRight = mm(오른); f.paddingBottom = mm(아래); f.paddingLeft = mm(왼);
  if (n.선 && PPS[n.선]) await styled(f, n.채움 && PPS[n.채움] ? n.채움 : null, n.선, mm(n.굵기)); else if (n.채움 && PPS[n.채움]) await styled(f, n.채움, null);
  if (n.빈단) { f.resize(w, mm(242)); f.strokes = [{ type: 'SOLID', color: LINE }]; f.strokeWeight = 1; f.dashPattern = [4, 4]; }   // 마스터 빈 단 — 자리만 (점선)
  let 뒤 = 0;
  for (const c of n.안) {
    const gap = 뒤 + (c.앞 || 0);
    if (gap > 0.01) { const s = figma.createFrame(); f.appendChild(s); s.name = 사이이름(gap); s.fills = []; s.resize(1, mm(gap)); s.layoutSizingHorizontal = 'FILL'; }
    await 마디(f, c, w - mm(왼) - mm(오른)); 뒤 = c.뒤 || 0;
  }
  for (const d of n.꾸밈 || []) await 마디(f, d, w);
  return f;
}
async function 흐름(pf, n) {                                            // 한 글이 여러 단으로 — 단을 차례로 채우다 넘치면 다음 단 (글 마디는 낱말 끝에서 잘라 '이어짐')
  const 단들 = [];
  for (const [k, d] of n.단.entries()) { const f = await 틀(pf, { 이름: k ? '오른단' : '왼단', w: d.w, 안여백: [0, 0, 0, 0], 안: [] }, mm(d.w)); f.x = mm(d.x); f.y = mm(d.y); 단들.push([f, mm(d.h)]); }
  let c = 0, 뒤 = 0, 첫 = true;
  const 넣기 = async (m) => { const [f] = 단들[c], gap = 첫 ? 0 : 뒤 + (m.앞 || 0); let s = null;
    if (gap > 0.01) { s = figma.createFrame(); f.appendChild(s); s.name = 사이이름(gap); s.fills = []; s.resize(1, mm(gap)); s.layoutSizingHorizontal = 'FILL'; }
    const node = await 마디(f, m, f.width); return [s, node]; };
  for (let m of n.안) {
    while (true) {
      const [f, h] = 단들[c], [s, node] = await 넣기(m);
      if (f.height <= h + 0.5 || c === 단들.length - 1) { 뒤 = m.뒤 || 0; 첫 = false; break; }
      if (s) s.remove(); node.remove();
      if (m.k === '글') {                                                 // 글 마디 — 이 단에 들어가는 만큼 (낱말 끝) 재서 자름
        const 글 = m.글.map(r => r.글).join(''), 끝 = [...글.matchAll(/ /g)].map(x => x.index + 1);
        let lo = 0, hi = 끝.length - 1, best = -1;
        while (lo <= hi) { const mid = (lo + hi) >> 1, [s2, t] = await 넣기({ ...m, 글: 자른조각(m.글, 0, 끝[mid]), 뒤: 0 }), ok = f.height <= h + 0.5; if (s2) s2.remove(); t.remove(); if (ok) { best = mid; lo = mid + 1; } else hi = mid - 1; }
        if (best >= 0) { await 넣기({ ...m, 글: 자른조각(m.글, 0, 끝[best]), 뒤: 0 }); m = { ...m, 글: 자른조각(m.글, 끝[best], 글.length), 앞: 0, 이어짐: true }; }
      }
      c++; 첫 = true; 뒤 = 0;
    }
  }
  const [끝단, 끝높이] = 단들[단들.length - 1]; 문항사이맞추기(끝단, 끝높이);   // 마지막 단 = 남는 높이를 문항 사이에 (엔진 규칙 G14 — 피그마 글 높이로)
}
function 자른조각(runs, a, b) { const out = []; let i = 0; for (const r of runs) { const x = Math.max(a, i), y = Math.min(b, i + r.글.length); if (y > x) out.push({ ...r, 글: r.글.slice(x - i, y - i) }); i += r.글.length; } return out; }
async function 마스터페이지준비(이름) {                                  // 같은 이름 페이지는 비우고 다시 (다른 페이지는 그대로)
  let p = figma.root.children.find(x => x.name === 이름);
  if (p) { await p.loadAsync(); for (const c of [...p.children]) c.remove(); } else { p = figma.createPage(); p.name = 이름; }
  return p;
}
async function runMaster() {
  if (typeof MASTER === 'undefined' || !MASTER) { plog('마스터 자료 없음 — python3 도구/figma_plugin/master_build.py --받기 뒤 build.py'); return; }
  PANREP.대체 = []; PANREP.못만듦 = []; PTS = {}; PPS = {}; PD = PAN.본문;
  await figma.loadAllPagesAsync();
  LABEL = await loadFirst([{ family: 'Pretendard', style: 'Regular' }, { family: 'Noto Sans KR', style: 'Regular' }, { family: 'Inter', style: 'Regular' }]);
  LABELB = await loadFirst([{ family: 'Pretendard', style: 'SemiBold' }, { family: 'Noto Sans KR', style: 'Bold' }, { family: 'Inter', style: 'Bold' }]) || LABEL;
  plog('색 · 텍스트 스타일…'); await panColors(PAN.공통.colors); await panColors(PD.colors); await panText();
  // 부품 — 판과 같은 그리기 (makePart)
  const pp = await 마스터페이지준비(마스터페이지.부품); await figma.setCurrentPageAsync(pp);
  const 부품 = {}; let cy = 0;
  문항부품 = {};
  for (const key of ['쪽_머리.첫쪽', '쪽_머리', '회_표지']) await 해(`부품 ${key}`, async () => {
    const p = PD.parts.find(x => x.key === key); if (!p) return;
    const c = await makePart(p); pp.appendChild(c); c.x = 0; c.y = cy; cy += c.height + 120; 부품[key] = c;
    if (key === '쪽_머리') 글속성들(c, ['쪽 번호', '회 안 쪽 번호']);   // 쪽마다 바뀌는 번호 = 글 속성 (견본은 속성 값으로)
  });
  await 해('부품 쪽_틀.첫쪽', async () => {                              // 회 첫 쪽 틀 = 첫 쪽 머리 (인스턴스) + 가운데 단 구분선 + 아래 쪽 번호 — 엔진 첫 쪽 자리 그대로 (2026-11-19: 전엔 선 · 쪽 번호가 견본에 낱개)
    const 첫 = MASTER.쪽.flatMap(p => p.노드).find(n => n.이름 === '쪽_틀.첫쪽'); if (!첫 || !부품['쪽_머리.첫쪽']) return;
    const T0 = 첫.틀, c = figma.createComponent(); pp.appendChild(c); c.name = '쪽_틀.첫쪽'; c.resize(mm(MASTER.판형.w), mm(MASTER.판형.h)); await styled(c, '종이', null);
    c.description = '회 첫 쪽 쪽 틀 — 첫 쪽 머리 (부품 인스턴스) + 가운데 단 구분선 + 아래 쪽 번호 (책 쪽). 짝 · 홀 쪽 틀 (쪽_머리) 과 같은 짜임';
    const h = 부품['쪽_머리.첫쪽'].createInstance(); c.appendChild(h); h.x = mm(T0.머리.x); h.y = mm(T0.머리.y);
    if (T0.선) { const L0 = T0.선, r = figma.createRectangle(); c.appendChild(r); r.name = '단 구분선'; r.x = mm(L0.x) - mm(L0.굵기) / 2; r.y = mm(L0.y1); r.resize(Math.max(0.1, mm(L0.굵기)), mm(L0.y2 - L0.y1)); await styled(r, PPS[L0.색] ? L0.색 : '먹-100'); }
    const n = T0.쪽번호; await T(c, '쪽 번호', n.글, { w: mm(n.w), align: 'CENTER', x: mm(n.x), y: mm(n.y) });
    글속성들(c, ['쪽 번호']); c.x = 0; c.y = cy; cy += c.height + 120; 부품['쪽_틀.첫쪽'] = c;
  });
  await 해('문항 부품', () => 문항부품만들기(pp, cy));
  const 인스턴스 = (n) => { const c = 부품[n.이름]; if (!c) return null; const src = c.type === 'COMPONENT_SET' ? c.children.find(k => k.name === n.변형) || c.children[0] : c; return src.createInstance(); };
  const 쪽그리기 = async (page, p, x, y) => {
    const W = MASTER.판형.w, H = MASTER.판형.h, pf = F(page, p.이름, x, y, mm(W), mm(H), {}); await styled(pf, '종이', null); pf.clipsContent = true;
    for (const n of p.노드) await 해(`${p.이름} ${n.k} ${n.이름 || ''}`, async () => {
      if (n.k === '부품') {
        const ins = 인스턴스(n); if (!ins) return; pf.appendChild(ins); ins.x = mm(n.x); ins.y = mm(n.y);
        for (const [이름, 글] of Object.entries(n.글바꿈 || {})) for (const t of 제글(ins, 이름)) {   // 이 부품 제 글만 (부품 안 부품 — 첫 쪽 머리 '제 3 교시' 꼬리표 — 은 안 건드림, 2026-11-19 버그)
          const 키 = (t.componentPropertyReferences || {}).characters; await figma.loadFontAsync(t.fontName);
          if (키) ins.setProperties({ [키]: 글 }); else t.characters = 글;
        }
        return;
      }
      if (n.k === '흐름') { await 흐름(pf, n); return; }
      const node = n.k === '틀' ? await 틀(pf, n, mm(n.w)) : await 마디(pf, n, mm(W));
      if (node && n.k === '틀' && n.이름 === '단' && n.h) 문항사이맞추기(node, mm(n.h));
      if (node && n.k === '틀') { node.x = mm(n.x); node.y = mm(n.y); }
    });
    return pf;
  };
  // 마스터 — 짝수 · 홀수 (쪽 틀 인스턴스 + 빈 단)
  const mp = await 마스터페이지준비(마스터페이지.마스터); await figma.setCurrentPageAsync(mp);
  await L(mp, '마스터 — 쪽 틀 (부품 인스턴스) + 단 자리. 판형 225 × 300 · 단 2 (88.5 mm · 간격 10 mm) — 디자인틀 파이널_1차', 0, -60, 20, { color: SUB });
  for (const [k, m] of MASTER.마스터.entries()) await 쪽그리기(mp, m, k * (mm(225) + 80), 0);
  // 견본 — 회 표지 + 시험지 1 ~ 3 쪽 (펼침면: 짝수 왼쪽 · 홀수 오른쪽)
  부품쓴수 = 0;
  const sp = await 마스터페이지준비(마스터페이지.견본); await figma.setCurrentPageAsync(sp);
  await L(sp, `견본 1회 — ${MASTER.바탕}`, 0, -60, 20, { color: SUB });
  let row = 0, col = 0;
  for (const p of MASTER.쪽) {
    if (p.쪽 % 2 === 0 && col) { row++; col = 0; }
    await 쪽그리기(sp, p, (p.쪽 % 2 === 0 ? 0 : mm(225)), row * (mm(300) + 120)); col++;
    if (p.쪽 % 2 === 1) { row++; col = 0; }
  }
  figma.viewport.scrollAndZoomIntoView(sp.children);
  부품쓴수 = sp.findAll(k => k.type === 'INSTANCE' && k.parent && k.parent.type !== 'INSTANCE').length;   // 견본 쪽에 남은 인스턴스 (단 나누기 재며 만들었다 지운 것 빼고 · 쪽 틀 · 표지 포함)
  const 못 = PANREP.못만듦, msg = `마스터 끝 — 마스터 ${MASTER.마스터.length} · 견본 ${MASTER.쪽.length}쪽 · 문항 부품 ${Object.keys(문항부품).length} · 인스턴스 ${부품쓴수} · 텍스트 스타일 ${Object.keys(PTS).length}` + (못.length ? ` · 못 만든 것 ${못.length}` : '');
  figma.notify(msg, { timeout: 8000, error: 못.length > 0 }); plog(msg + (못.length ? '\n· ' + 못.join('\n· ') : ''));
}

/* ---------- 이 파일 컴포넌트 읽기 (읽기만, 2026-11-19 명진: 김여진 님 '모의고사테스트' 컴포넌트를 참고해 마스터 컴포넌트 짜기)
   열린 파일의 컴포넌트 · 컴포넌트 세트 → 이름 · 페이지 · 설명 · 크기 · 변형 · 속성 · 오토 레이아웃 · 안 구조 (깊이 5) · 쓰는 텍스트 · 색 스타일 이름 · 쓰인 수 → JSON (파일로 저장).
   파일은 고치지 않음 (만들기 · 지우기 · 바꾸기 없음). 글은 앞 40자만 (원고 글을 통째로 옮기지 않음). */
async function readComps() {
  const 알림 = figma.notify('컴포넌트 읽는 중… (파일은 바꾸지 않음)', { timeout: Infinity }); log('컴포넌트 읽기 — 시작');
  try {
  await figma.loadAllPagesAsync();
  const 스타일이름 = async id => { if (!id || id === figma.mixed) return id === figma.mixed ? '섞임' : null; const s = await figma.getStyleByIdAsync(id); return s ? s.name : null; };
  const 칠 = ps => ps === figma.mixed ? '섞임' : (ps || []).filter(p => p.visible !== false).map(p => p.type === 'SOLID' ? '#' + ['r', 'g', 'b'].map(k => Math.round(p.color[k] * 255).toString(16).padStart(2, '0')).join('') + (p.opacity != null && p.opacity < 1 ? ` ${Math.round(p.opacity * 100)}%` : '') : p.type);
  const 판짜기 = n => n.layoutMode && n.layoutMode !== 'NONE' ? { 방향: n.layoutMode, 사이: n.itemSpacing, 여백: [n.paddingTop, n.paddingRight, n.paddingBottom, n.paddingLeft], 가로: n.layoutSizingHorizontal, 세로: n.layoutSizingVertical, 주축정렬: n.primaryAxisAlignItems, 교차정렬: n.counterAxisAlignItems, 줄바꿈: n.layoutWrap } : null;
  const 마디 = async (n, d) => {
    const o = { 종류: n.type, 이름: n.name, w: +n.width.toFixed(2), h: +n.height.toFixed(2), x: +(n.x || 0).toFixed(2), y: +(n.y || 0).toFixed(2) };
    const L = 판짜기(n); if (L) o.오토 = L;
    if (n.layoutPositioning === 'ABSOLUTE') o.자유자리 = true;
    if ('fills' in n) { o.칠 = 칠(n.fills); const s = await 스타일이름(n.fillStyleId); if (s) o.칠스타일 = s; }
    if ('strokes' in n && n.strokes.length) { o.선 = 칠(n.strokes); o.선굵기 = n.strokeWeight === figma.mixed ? '섞임' : n.strokeWeight; const s = await 스타일이름(n.strokeStyleId); if (s) o.선스타일 = s; }
    if ('cornerRadius' in n && n.cornerRadius) o.모서리 = n.cornerRadius === figma.mixed ? '섞임' : n.cornerRadius;
    if (n.type === 'TEXT') {
      o.글 = n.characters.slice(0, 40); o.글스타일 = await 스타일이름(n.textStyleId);
      o.서체 = n.fontName === figma.mixed ? '섞임' : `${n.fontName.family} ${n.fontName.style}`; o.크기 = n.fontSize === figma.mixed ? '섞임' : n.fontSize;
      o.자동크기 = n.textAutoResize;
    }
    if (n.type === 'INSTANCE') { const m = await n.getMainComponentAsync(); o.원본 = m ? (m.parent && m.parent.type === 'COMPONENT_SET' ? m.parent.name + ' / ' + m.name : m.name) : null; o.속성값 = n.componentProperties ? Object.fromEntries(Object.entries(n.componentProperties).map(([k, v]) => [k, v.value])) : null; }
    if (n.componentPropertyReferences) o.속성연결 = n.componentPropertyReferences;
    if ('children' in n && d < 5 && n.type !== 'INSTANCE') o.안 = await Promise.all(n.children.slice(0, 60).map(c => 마디(c, d + 1)));
    else if ('children' in n) o.안수 = n.children.length;
    return o;
  };
  const comps = [], 모두 = [];
  for (const page of figma.root.children) for (const n of page.findAllWithCriteria({ types: ['COMPONENT_SET', 'COMPONENT'] })) if (!(n.type === 'COMPONENT' && n.parent && n.parent.type === 'COMPONENT_SET')) 모두.push([page, n]);   // 변형은 세트 안에서
  log(`쪽 ${figma.root.children.length} · 컴포넌트 ${모두.length} — 하나씩 읽는 중`);
  const 쓰임 = {};
  for (const [, n] of 모두) { let k = 0; for (const c of n.type === 'COMPONENT_SET' ? n.children : [n]) k += (await c.getInstancesAsync()).length; 쓰임[n.id] = k; }
  for (const [i, [page, n]] of 모두.entries()) {
    if (i % 10 === 0) log(`  ${i + 1} / ${모두.length} — ${n.name}`);
    const o = { 쪽: page.name, 종류: n.type, 이름: n.name, 설명: n.description || '', w: +n.width.toFixed(2), h: +n.height.toFixed(2), 쓰인수: 쓰임[n.id] || 0, 오토: 판짜기(n) };
    try { o.속성 = Object.fromEntries(Object.entries(n.componentPropertyDefinitions || {}).map(([k, v]) => [k, { 종류: v.type, 기본: v.defaultValue, 고를것: v.variantOptions || null }])); } catch (e) {}
    o.안 = n.type === 'COMPONENT_SET' ? await Promise.all(n.children.map(c => 마디(c, 1))) : (await 마디(n, 0)).안 || [];
    comps.push(o);
  }
  const ts = await figma.getLocalTextStylesAsync(), cs = await figma.getLocalPaintStylesAsync();
  const data = { _: '이 파일 컴포넌트 읽기 (읽기만) — 수능 파이널 디자인 시스템 플러그인', 파일: figma.root.name, 쪽: figma.root.children.map(p => p.name),
    텍스트스타일: ts.map(s => ({ 이름: s.name, 서체: `${s.fontName.family} ${s.fontName.style}`, 크기: s.fontSize, 행간: s.lineHeight, 자간: s.letterSpacing })),
    색스타일: cs.map(s => ({ 이름: s.name, 칠: 칠(s.paints) })), comps };
  figma.ui.postMessage({ type: 'export', data, file: `컴포넌트_구조_${figma.root.name.replace(/[\\/:*?"<>|]/g, '_')}.json` });
  log(`컴포넌트 읽기 — ${figma.root.name}: 컴포넌트 ${comps.length} · 텍스트 스타일 ${ts.length} · 색 스타일 ${cs.length} → 창 맨 아래 [파일로 저장] (파일은 바꾸지 않음)`);
  알림.cancel(); figma.notify(`다 읽음 — 컴포넌트 ${comps.length}. 플러그인 창 맨 아래 '파일로 저장' 을 누르세요`, { timeout: 8000 });
  } catch (e) { 알림.cancel(); figma.notify('컴포넌트 읽기 멈춤: ' + (e && e.message || e), { error: true, timeout: 10000 }); throw e; }
}

/* ---------- 문항 부품 컴포넌트 (2026-11-19 명진 — 김여진 님 「모의고사테스트」 짜임을 따름: 부품 = 컴포넌트 · 꼴 = 변형 · 글 = 글 속성, 견본 쪽 = 인스턴스)
   값 (서체 · 크기 · 간격 · 선 · 색) = 우리 판 스타일 · 디자인틀 (김여진 님 파일 값은 안 가져옴). 부품을 고치면 견본 쪽이 같이 바뀜.
   피그마 인스턴스는 안에 마디를 더할 수 없어 여러 단락 글 (편지 · 상자) = 글 하나에 줄바꿈 — 단락 앞뒤 2 mm 같은 단락 사이 간격은 빠짐 (책은 엔진). */
let 문항부품 = {}, 부품쓴수 = 0;
function 부품틀(name, dir, w) {
  const c = figma.createComponent(); c.name = name; c.fills = []; c.clipsContent = false; c.layoutMode = dir; c.itemSpacing = 0; c.resize(Math.max(1, w), 10);
  if (dir === 'VERTICAL') { c.primaryAxisSizingMode = 'AUTO'; c.counterAxisSizingMode = 'FIXED'; } else { c.primaryAxisSizingMode = 'FIXED'; c.counterAxisSizingMode = 'AUTO'; }
  return c;
}
function 변형묶기(page, comps, name, desc) {
  const s = figma.combineAsVariants(comps, page); s.name = name; s.description = desc;
  s.layoutMode = 'HORIZONTAL'; s.itemSpacing = 40; s.paddingTop = s.paddingBottom = s.paddingLeft = s.paddingRight = 20; s.primaryAxisSizingMode = 'AUTO'; s.counterAxisSizingMode = 'AUTO';
  s.strokes = [{ type: 'SOLID', color: { r: 0.6, g: 0.4, b: 0.95 } }]; s.dashPattern = [4, 4]; s.strokeWeight = 1;
  return s;
}
const 제글 = (c, 이름) => c.findAll(n => n.type === 'TEXT' && n.name === 이름 && !안인스턴스(n, c));   // 부품 제 글 (부품 안 다른 부품 인스턴스의 글은 빼고)
function 안인스턴스(n, 끝) { for (let p = n.parent; p && p !== 끝; p = p.parent) if (p.type === 'INSTANCE') return true; return false; }
function 글속성(target, comps, 이름, 기본) {                            // 글 속성 하나 — 이름이 같은 글 마디 (모든 변형) 에 잇기
  const key = target.addComponentProperty(이름, 'TEXT', 기본);
  for (const c of comps) for (const t of 제글(c, 이름)) t.componentPropertyReferences = { characters: key };
}
function 글속성들(c, 이름들) {                                          // 부품 (세트면 모든 변형) 의 글 마디마다 글 속성 — 견본은 속성 값으로 글을 넣어야 원본 서식이 따라옴 (2026-11-19 실제 피그마 점검: 글을 직접 넣으면 styledTextSegments 덮어쓰기)
  const comps = c.type === 'COMPONENT_SET' ? [...c.children] : [c];
  for (const 이름 of 이름들) { const t = comps.map(v => 제글(v, 이름)[0]).find(Boolean); if (t) 글속성(c, comps, 이름, t.characters); }
}
async function 문항부품만들기(pp, y0) {
  const W = mm(V().지면.단.폭), 번호폭 = mm(MASTER.라벨.문항), 선번호 = mm(MASTER.라벨.선지), 기호폭 = mm(MASTER.라벨.단락), R = RL(), 선R = R.선지 || {};
  pp.backgrounds = [{ type: 'SOLID', color: { r: 0.96, g: 0.96, b: 0.96 } }];   // 연회색 바탕 — 김여진 님 부품 페이지처럼 (검은 글 · 흰 상자가 보이게, 부품 이름표가 보이게 페이지에 바로 놓음)
  let y = y0 + 90;
  await L(pp, '문항 부품 — 부품 = 컴포넌트 · 꼴 = 변형 · 글 = 글 속성. 견본 쪽은 이 부품의 인스턴스 (부품을 고치면 견본이 같이 바뀜). 값 = 판 스타일 · 디자인틀 파이널_1차 · 견본 글 = 엔진 1회', 0, y0 + 20, 18, { color: SUB });
  const 놓기 = (c, 설명) => { pp.appendChild(c); c.x = 0; c.y = y; y += c.height + 72; if (설명) c.description = 설명; return c; };
  const 그리기 = async (name, key, v) => { const c = figma.createComponent(); c.name = name; c.fills = []; await DRAW[key](c, v); return c; };   // 판과 같은 그리기 (pan.js DRAW)
  const 지문이름 = c => { const t = c.findAll(n => n.type === 'TEXT').sort((a, b) => b.characters.length - a.characters.length)[0]; if (t) t.name = '지문'; };
  // 1 문항 머리 — 발문 · 번호만
  const [n0, s0] = (R.문항_번호 || {}).없음 || ['18.', '다음 글의 목적으로 가장 적절한 것은?'];
  const a = 부품틀('형태=발문', 'HORIZONTAL', W); await 글마디(a, '문항 번호', [{ 글: n0 }], { w: 번호폭, name: '번호' }); await 글마디(a, '지시문', [{ 글: s0 }], { 채움: W - 번호폭, name: '발문' });
  const b = 부품틀('형태=번호만', 'HORIZONTAL', W); await 글마디(b, '문항 번호', [{ 글: '31.' }], { w: 번호폭, name: '번호' });
  const 머리 = 변형묶기(pp, [a, b], '문항 머리', `번호 (스타일 문항 번호 · 칸 ${MASTER.라벨.문항} mm) + 발문 (지시문). 번호만 = 묶음 안 문항. 배점 [3점] 은 발문 끝에 이어 씀`);
  글속성(머리, [a, b], '번호', n0); 글속성(머리, [a], '발문', s0); 놓기(머리); 문항부품['문항 머리'] = 머리;
  // 2 지문 글 — 상자 없는 지문 단락
  const 지문샘플 = (R.서체 || {})['영어 들여쓰기 뒤0'] || 'A consumer may encounter a product in an online video, research it days later, and finally spot it on a store shelf.';
  const 지문들 = [];
  for (const [이름, 스타일] of [['첫 줄=들여씀', '영어 들여쓰기 뒤0'], ['첫 줄=안 들여씀', '영어 본문']]) { const c = 부품틀(이름, 'VERTICAL', W); await 글마디(c, 스타일, [{ 글: 지문샘플.replace(/…$/, 'research it days later, and finally spot it on a store shelf.') }], { 채움: W, name: '지문', align: 'JUSTIFIED' }); 지문들.push(c); }
  const p = 변형묶기(pp, 지문들, '지문 글', '지문 단락 하나 — 들여씀 = 영어 들여쓰기 뒤0 · 안 들여씀 = 영어 본문 (편지 · 단을 넘어 이어진 단락). 양끝 맞춤'); 글속성(p, 지문들, '지문', 지문샘플); 놓기(p); 문항부품['지문 글'] = p;
  // 3 지문 상자 — 먹선 · 편지 · 요약문 지문 (판과 같은 그리기 · 견본 글 = 1회 36 · 18 · 40)
  const 상자들 = []; for (const v of ['먹선', '편지', '요약문 지문']) { const c = await 그리기('종류=' + v, '지문_상자', v); 지문이름(c); 상자들.push(c); }
  const 상자세트 = 변형묶기(pp, 상자들, '지문 상자', '먹선 = 상자 지문 (36 …) · 편지 = 18번 창 상자 · 요약문 지문 = 40번 (선 굵기 · 안여백 = 디자인틀 지문_상자)'); 글속성들(상자세트, ['지문']); 문항부품['지문_상자'] = 놓기(상자세트);
  // 4 세트 지문 — 조각 ((A)~(D) 표기 + 상자, 43~45) · 한 덩어리 (41~42)
  const 세트들 = [await 그리기('형태=조각', '지문_상자', '장문 표기'), await 그리기('형태=한 덩어리', '지문_상자', '장문')]; 세트들.forEach(지문이름);
  for (const t of 세트들[0].findAll(n => n.type === 'TEXT' && n.name !== '지문')) t.name = '표기';
  const 표기 = 부품틀('형태=표기', 'VERTICAL', W); await 글마디(표기, '요약문 (A)(B)', [{ 글: ((R['장문 표기'] || [])[0]) || '(A)' }], { 채움: W, name: '표기', align: 'CENTER' }); 세트들.push(표기);   // 표기만 (견본 43~45 — 엔진은 표기 · 상자를 따로 흘림)
  { const 세 = 변형묶기(pp, 세트들, '세트 지문', '조각 = 43~45 (A)~(D) 표기 (가운데) + 상자 · 한 덩어리 = 41~42 상자 지문 · 표기 = (A)~(D) 만 (견본은 표기 · 상자가 따로 흐름). 묶음 지시문은 「묶음 지시문」 인스턴스'); 글속성들(세, ['표기', '지문']); 문항부품['세트 지문'] = 놓기(세); }
  // 5 선지 줄 — 배치 (한 줄에 하나 · 두 개씩 · 한 줄) × 언어 (영어 · 한글)
  const 줄들 = [];
  for (const [언어, 스타일, 샘플] of [['영어', '선택지 영어', 선R['2'] || []], ['한글', '선택지 한글', 선R['1'] || []]]) for (const [이름, n] of [['한 줄에 하나', 1], ['두 개씩', 2], ['한 줄', 5]]) {
    const c = 부품틀(`배치=${이름}, 언어=${언어}`, 'HORIZONTAL', W), 글들 = n === 5 ? (선R['5'] || ['(a)', '(b)', '(c)', '(d)', '(e)']) : 샘플;
    for (let k = 1; k <= n; k++) {
      const cell = 줄틀(c, `칸 ${k}`, 'HORIZONTAL', W / n, true);
      await 글마디(cell, '원문자', [{ 글: '①②③④⑤'[k - 1] }], { w: 선번호, name: `번호 ${k}` });
      await 글마디(cell, 스타일, [{ 글: 글들[k - 1] || '…' }], { 채움: W / n - 선번호, name: `선지 ${k}` });
    }
    줄들.push(c);
  }
  const 선세트 = 변형묶기(pp, 줄들, '선지 줄', `선지 한 줄 — 번호 칸 ${MASTER.라벨.선지} mm (원문자) + 글. 배치는 엔진이 가장 긴 선지로 고름 (1 · 2 · 5열). 언어 = 스타일 선택지 영어 · 한글. 견본 = 1회 19 · 18 · 42`); 글속성들(선세트, [1, 2, 3, 4, 5].flatMap(k => [`번호 ${k}`, `선지 ${k}`])); 문항부품['선지 줄'] = 놓기(선세트);
  // 6 (A)(B)(C) 단락
  const q = 부품틀('(A)(B)(C) 단락', 'HORIZONTAL', W); await 글마디(q, '영어 본문', [{ 글: '(A)' }], { w: 기호폭, name: '기호' }); await 글마디(q, '영어 본문', [{ 글: 'At the same level of fullness, the same person found one food less appealing than another.' }], { 채움: W - 기호폭, name: '내용', align: 'JUSTIFIED' });
  글속성(q, [q], '기호', '(A)'); 글속성(q, [q], '내용', 'At the same level of fullness, the same person found one food less appealing than another.'); 놓기(q, `순서 문항 (36 · 37) 단락 — 기호 칸 ${MASTER.라벨.단락} mm + 내용`); 문항부품['(A)(B)(C) 단락'] = q;
  // 7 묶음 지시문
  const [g0, g1] = R.묶음_지시 || ['[31~34] ', '다음 빈칸에 들어갈 말로 가장 적절한 것을 고르시오.'];
  const g = 부품틀('묶음 지시문', 'VERTICAL', W); await 글마디(g, '묶음 지시문', [{ 글: g0, 스타일: '묶음 번호' }, { 글: g1 }], { 채움: W, name: '지시문', align: 'JUSTIFIED' });
  글속성(g, [g], '지시문', g0 + g1); 놓기(g, '[31~34] · [41~42] 묶음 지시문 (번호 = 문자 스타일 묶음 번호)'); 문항부품['묶음 지시문'] = g;
  // 8 각주 — 하나 · 여럿 (한 줄에 나란히)
  const 주R = R.주석 || {}, 각들 = [];
  for (const [이름, 글] of [['하나', (주R['1'] || ['* tradable: 교역 가능한']).join('')], ['여럿', (주R.여럿 || ['* waning: 약해짐', '* commemorate: 기념하다']).join('　')]]) {
    const c = 부품틀('형태=' + 이름, 'VERTICAL', W); await 글마디(c, '주석 영어', [{ 글 }], { 채움: W, name: '각주', align: 'RIGHT' }); 각들.push(c);
  }
  const 각세트 = 변형묶기(pp, 각들, '각주', '오른쪽 맞춤 · 여럿 = 한 줄에 나란히 (사이 전각 빈칸) · 한글 = 주석 한글. 견본 = 1회 40 · 34'); 글속성들(각세트, ['각주']); 문항부품['각주'] = 놓기(각세트);
  // 9 요약 블록 — 화살표 + 요약 상자 + 선지 다섯 (부품 안 부품 = 인스턴스)
  const 요약상자 = 놓기(await 그리기('요약문 상자', '지문_상자.요약문'), '화살표 칸 + 요약문 상자 (40번)'); 문항부품['지문_상자.요약문'] = 요약상자;
  const 요 = 부품틀('요약 블록', 'VERTICAL', W);
  const ui = 요약상자.createInstance(); 요.appendChild(ui); ui.layoutSizingHorizontal = 'FILL';
  const 틈 = figma.createFrame(); 요.appendChild(틈); 틈.name = '간격 4.5 mm (G5 선 → 선지)'; 틈.fills = []; 틈.resize(1, mm(4.5)); 틈.layoutSizingHorizontal = 'FILL';
  for (const [k, 짝] of (선R['요약 짝'] || []).entries()) {
    const li = 변형고르기(문항부품['선지 줄'], '배치=한 줄에 하나, 언어=영어').createInstance(); 요.appendChild(li); li.layoutSizingHorizontal = 'FILL';
    const nt = li.findOne(t => t.type === 'TEXT' && t.name === '번호 1'), st = li.findOne(t => t.type === 'TEXT' && t.name === '선지 1');
    if (nt) await 글채우기(nt, '원문자', [{ 글: '①②③④⑤'[k] }]); if (st) await 글채우기(st, '선택지 영어', [{ 글: 짝 }]);
  }
  놓기(요, '40번 요약 — 요약문 상자 인스턴스 + 간격 4.5 mm (디자인틀 간격 G5) + 선지 줄 인스턴스 다섯 (요약 짝)'); 문항부품['요약 블록'] = 요;
  // 10 안내문 · 11 도표 · 13 밑줄 — 판과 같은 그리기
  { const 안 = await 그리기('안내문', '지문_상자.안내문'); 글속성들(안, ['영어 제목', '안내문 본문']); 문항부품['지문_상자.안내문'] = 놓기(안, '27 · 28번 안내문 상자 (표 = 원고 대기)'); }
  문항부품['도표_자리'] = 놓기(await 그리기('도표', '도표_자리'), '25번 도표 — 지금은 가안 (동료 IDML 도표 · 원고 도표 아님)');
  // 12 빈칸 — 밑줄 · 라벨 ((A)(B) 상자)
  const 빈 = V().빈칸 || {}, 빈1 = await 그리기('형태=밑줄', '빈칸_밑줄'), 빈2 = 부품틀('형태=라벨', 'VERTICAL', mm(25));
  빈2.primaryAxisAlignItems = 'MAX'; 빈2.counterAxisAlignItems = 'CENTER';
  await 글마디(빈2, '요약문 (A)(B)', [{ 글: '(A)' }], { w: mm(25), name: '라벨', align: 'CENTER' });
  빈2.strokes = []; const 선 = figma.createRectangle(); 빈2.appendChild(선); 선.name = `아래 선 ${빈.굵기_pt || 0.4} pt`; 선.resize(mm(25), 빈.굵기_pt || 0.4); await styled(선, '먹-100');
  문항부품['빈칸'] = 놓기(변형묶기(pp, [빈1, 빈2], '빈칸', `밑줄 = 31~34 빈칸 (굵기 ${빈.굵기_pt} pt · 폭 = 정답 길이) · 라벨 = 40번 요약문 (A)(B) 자리 (너비 25 mm · 아래 선 — IDML u2324)`));
  문항부품['밑줄'] = 놓기(await 그리기('밑줄', '밑줄'), '밑줄 친 글 — 기준선 아래 위치 · 굵기 (영어 · 한글 따로)');
  // 14 확인 사항 — 우리 디자인틀에 없음 → 자리만 (지어내지 않음)
  const 확 = 부품틀('확인 사항 (디자인 받을 자리)', 'VERTICAL', W); 확.paddingTop = 확.paddingBottom = 확.paddingLeft = 확.paddingRight = 12;
  확.strokes = [{ type: 'SOLID', color: { r: 0.6, g: 0.6, b: 0.6 } }]; 확.dashPattern = [4, 4]; 확.strokeWeight = 1;
  await 글마디(확, '하시라 글', [{ 글: '확인 사항 — 회차 끝 상자. 디자인틀 (동료 IDML) 에 없음 → 디자인 받을 자리' }], { 채움: W - 24, name: '안내' });
  놓기(확, '정해지지 않음 — 동료 디자인 받으면 채움 (문서/물어볼_것.md)'); 문항부품['확인 사항'] = 확;
}
const 변형고르기 = (c, 이름) => c.type === 'COMPONENT_SET' ? c.children.find(k => k.name === 이름) || c.children[0] : c;
async function 부품쓰기(parent, n, W) {                                 // 엔진 마디 → 문항 부품 인스턴스 (맞는 부품이 없으면 null — 예전처럼 낱개로 그림)
  if (!Object.keys(문항부품).length) return null;
  const 글마디들 = n.k === '틀' && (n.안 || []).length && n.안.every(c => c.k === '글');
  let src = null, 채울 = [];
  if (n.k === '줄' && n.이름 === '문항 머리' && 문항부품['문항 머리']) { src = 변형고르기(문항부품['문항 머리'], '형태=발문'); 채울 = [['번호', n.칸[0]], ['발문', n.칸[1]]]; }
  else if (n.k === '줄' && /^단락/.test(n.이름 || '') && 문항부품['(A)(B)(C) 단락']) { src = 문항부품['(A)(B)(C) 단락']; 채울 = [['기호', n.칸[0]], ['내용', n.칸[1]]]; }
  else if (n.k === '선지' && 문항부품['선지 줄'] && [1, 2, 5].includes(n.열)) {
    src = 변형고르기(문항부품['선지 줄'], `배치=${{ 1: '한 줄에 하나', 2: '두 개씩', 5: '한 줄' }[n.열]}, 언어=${n.스타일 === '선택지 한글' ? '한글' : '영어'}`);
    n.칸.forEach((c, k) => { 채울.push([`번호 ${k + 1}`, { 스타일: n.스타일, 글: c.번호 }]); 채울.push([`선지 ${k + 1}`, { 스타일: n.스타일, 글: c.글 }]); });
  }
  else if (n.k === '글') {
    const 글 = n.글.map(r => r.글).join('');
    if (n.스타일 === '요약문 (A)(B)' && W > mm(80) && 문항부품['세트 지문']) { src = 변형고르기(문항부품['세트 지문'], '형태=표기'); 채울 = [['표기', n]]; }   // 43~45 (A)~(D) — 단 폭 글만 (40번 글 속 (A)(B) 라벨은 아님)
    else if (/^\d+\.\s*$/.test(글) && 문항부품['문항 머리']) { src = 변형고르기(문항부품['문항 머리'], '형태=번호만'); 채울 = [['번호', n]]; }
    else if (['영어 본문', '영어 들여쓰기 뒤0'].includes(n.스타일) && 문항부품['지문 글']) { const 안 = n.이어짐 || n.스타일 === '영어 본문'; src = 변형고르기(문항부품['지문 글'], 안 ? '첫 줄=안 들여씀' : '첫 줄=들여씀'); 채울 = [['지문', 안 ? { ...n, 스타일: '영어 본문' } : n]]; }   // 이어진 단락 = 안 들여씀 변형 (들여쓰기를 직접 0 으로 하면 스타일에서 떨어짐)
    else if (/^주석/.test(n.스타일) && 문항부품['각주']) { src = 변형고르기(문항부품['각주'], /　/.test(글) ? '형태=여럿' : '형태=하나'); 채울 = [['각주', n]]; }
    else if (n.스타일 === '묶음 지시문' && 문항부품['묶음 지시문']) { src = 문항부품['묶음 지시문']; 채울 = [['지시문', n]]; }
  }
  else if (글마디들 && 문항부품['지문_상자'] && (n.꾸밈 || []).some(d => d.k === '사각' && d.채움 === '지문_상자.편지.띠')) { src = 변형고르기(문항부품['지문_상자'], '종류=편지'); 채울 = [['지문', 합친글(n.안)]]; }   // 편지 = 창 띠가 있는 상자
  else if (글마디들 && 문항부품['지문_상자.안내문'] && (n.꾸밈 || []).some(d => d.k === '벡터')) {   // 안내문 = 깎은 모서리 · 접힘 꾸밈 (27 · 28)
    const 제 = n.안.filter(c => c.스타일 === '영어 제목'), 본 = n.안.filter(c => c.스타일 !== '영어 제목');
    src = 문항부품['지문_상자.안내문']; 채울 = [...(제.length ? [['영어 제목', 합친글(제)]] : []), ...(본.length ? [['안내문 본문', 합친글(본)]] : [])];
  }
  else if (n.k === '사각' && n.그림자리 && 문항부품['도표_자리']) src = 문항부품['도표_자리'];   // 25번 도표 = 도표 부품 (가안)
  else if (글마디들 && 문항부품['지문_상자'] && n.선 && n.이름 === '상자') { src = 변형고르기(문항부품['지문_상자'], '종류=먹선'); 채울 = [['지문', 합친글(n.안)]]; }
  if (!src) return null;
  const ins = src.createInstance(); parent.appendChild(ins);
  if (오토(parent)) ins.layoutSizingHorizontal = n.k === '틀' && n.w ? 'FIXED' : 'FILL'; else if (n.k !== '틀') ins.resize(W, ins.height);
  for (const [이름, 칸] of 채울) {
    const t = ins.findOne(k => k.type === 'TEXT' && k.name === 이름); if (!t || !칸) continue;
    const runs = 칸.글 && 칸.글.length ? 칸.글 : [{ 글: ' ' }], 속 = (t.componentPropertyReferences || {}).characters;
    const o = { align: /^번호/.test(이름) ? null : 칸.정렬, 이어짐: n.이어짐 && n.k !== '글' };   // 번호 글 정렬 · 이어짐 들여쓰기는 덮어쓰지 않음 (지문 글은 안 들여씀 변형)
    if (속) await 속성채우기(ins, t, 속, 칸.스타일, runs, o);   // 글 속성이 있으면 속성 값으로 — 원본 서식 (서체 · 크기) 이 따라옴 (2026-11-19)
    else await 글채우기(t, 칸.스타일, runs, o);
  }
  부품쓴수++;
  return ins;
}
function 합친글(kids) {                                               // 여러 단락 → 글 하나 (줄바꿈) — 스타일은 첫 단락
  const runs = []; kids.forEach((c, k) => { if (k) runs.push({ 글: '\n' }); runs.push(...c.글); });
  return { 스타일: kids[0].스타일, 글: runs };
}

async function 속성채우기(ins, t, 키, 스타일, runs, opt = {}) {            // 글 = 인스턴스 글 속성 값 (피그마가 권하는 길 — 원본 글 서식을 그대로 물려받음) + 다른 서식이 붙은 조각만 범위로 덮어씀
  const base = PTS[스타일] || PTS['영어 본문'];
  await Promise.all(t.getStyledTextSegments(['fontName']).map(g => figma.loadFontAsync(g.fontName)));
  for (const r of runs) if (r.스타일 && PTS[r.스타일]) await figma.loadFontAsync(PTS[r.스타일].fontName);
  const 온 = 온스타일(runs, base);
  ins.setProperties({ [키]: runs.map(r => r.글).join('') || ' ' });
  if (t.textStyleId !== 온.id && t.textStyleId !== figma.mixed) await t.setTextStyleIdAsync(온.id);   // 부품 글이 섞인 스타일 (묶음 번호 + 지시문) 이면 그대로
  let i = 0;
  for (const r of runs) {
    const a = i, b = i + r.글.length; i = b; if (a === b) continue;
    if (r.스타일 && PTS[r.스타일] && PTS[r.스타일].id !== 온.id) await t.setRangeTextStyleIdAsync(a, b, PTS[r.스타일].id);
    const 바탕 = r.스타일 && PTS[r.스타일] ? PTS[r.스타일] : 온;
    if ((r.굵게 && !/Bold|Black|Heavy/i.test(바탕.fontName.style)) || (r.기울임 && !/Italic/i.test(바탕.fontName.style))) { const st = await 파생스타일(바탕, r.굵게 ? '굵게' : '기울임'); if (st) await t.setRangeTextStyleIdAsync(a, b, st.id); }   // 굵게 · 기울임 = 텍스트 스타일로 (서체를 직접 넣으면 인스턴스 글 전체가 스타일에서 떨어짐 — 2026-11-19 실제 점검 2차)
    if (r.밑줄) t.setRangeTextDecoration(a, b, 'UNDERLINE');
    if (r.크기) t.setRangeFontSize(a, b, r.크기);
  }
  if (opt.align && t.textAlignHorizontal !== opt.align) t.textAlignHorizontal = opt.align;
  if (opt.이어짐 && t.paragraphIndent !== 0) t.paragraphIndent = 0;
}
function 온스타일(runs, base) {                                        // 글 조각이 모두 같은 문자 스타일이면 그 스타일이 글 전체 스타일 (부품 번호 글과 같게 — 범위 덮어쓰기를 안 만듦)
  const 글조각 = runs.filter(r => r.글 && r.글.trim()), 첫 = 글조각[0] && 글조각[0].스타일;
  return 첫 && PTS[첫] && 글조각.every(r => r.스타일 === 첫) ? PTS[첫] : base;
}

/* ---------- 견본 따라옴 점검 (읽기만, 2026-11-19 명진: 부품을 고쳐도 견본이 안 따라옴) — 실제 피그마가 알려 주는 인스턴스 덮어쓰기 (instance.overrides)
   · 텍스트 스타일에서 떨어진 글 (textStyleId 없음 · 섞임) · 부품 밖 낱개 · 원본과 스타일이 다른 글 → JSON (파일로 저장). 만들기 · 지우기 · 바꾸기 없음 */
async function 견본점검() {
  const 알림 = figma.notify('견본 점검 중… (파일은 바꾸지 않음)', { timeout: Infinity });
  try {
    await figma.loadAllPagesAsync();
    const sp = figma.root.children.find(p => p.name === 마스터페이지.견본); if (!sp) { 알림.cancel(); figma.notify('견본 · 1회 페이지가 없음 — 마스터 파일에서 누르세요', { error: true }); return; }
    const 스타일 = {}; for (const st of await figma.getLocalTextStylesAsync()) 스타일[st.id] = st.name;
    const 이름 = id => id === figma.mixed ? '섞임' : (스타일[id] || (id ? '다른 파일 스타일' : '없음'));
    const 덮 = {}, 예 = {}, 더 = (k, ex) => { 덮[k] = (덮[k] || 0) + 1; if (ex && !예[k]) 예[k] = ex; };
    const insts = sp.findAll(n => n.type === 'INSTANCE');
    for (const i of insts) {
      const m = await i.getMainComponentAsync(), 부 = m ? (m.parent && m.parent.type === 'COMPONENT_SET' ? m.parent.name : m.name) : '원본 없음';
      for (const o of i.overrides || []) {
        const n = await figma.getNodeByIdAsync(o.id); if (!n) continue;
        for (const f of o.overriddenFields) if (!['characters', 'width', 'height', 'x', 'y', 'layoutSizingHorizontal', 'layoutSizingVertical', 'layoutGrow', 'layoutAlign', 'name', 'componentProperties'].includes(f)) 더(`${부} › ${n.name} › ${f}`, n.type === 'TEXT' ? n.characters.slice(0, 30) : n.name);
      }
    }
    const 글들 = sp.findAll(n => n.type === 'TEXT'), 떨어진 = {}, 안 = n => { for (let p = n.parent; p; p = p.parent) if (p.type === 'INSTANCE') return true; return false; };
    for (const t of 글들) { const id = t.textStyleId; if (!id || id === figma.mixed) { const k = `${안(t) ? '인스턴스 안' : '낱개'} › ${t.name} › 스타일 ${이름(id)}`; 떨어진[k] = (떨어진[k] || 0) + 1; } }
    const 낱개 = {}; for (const n of sp.findAll(n => ['TEXT', 'RECTANGLE', 'VECTOR', 'LINE', 'ELLIPSE'].includes(n.type) && !안(n))) { const k = `${n.type} ${n.name}`; 낱개[k] = (낱개[k] || 0) + 1; }
    const data = { _: '견본 따라옴 점검 (읽기만) — 수능 파이널 디자인 시스템 플러그인', 파일: figma.root.name, 인스턴스: insts.length, 글: 글들.length,
      '덮어쓰기 (원본을 바꿔도 안 따라오는 칸 — 글 내용 · 크기 · 자리는 뺌)': 덮, '덮어쓰기 예': 예, '스타일에서 떨어진 글': 떨어진, '부품 밖 낱개': 낱개, comps: [] };
    figma.ui.postMessage({ type: 'export', data, file: '견본_따라옴_점검.json' });
    const 덮수 = Object.values(덮).reduce((a, b) => a + b, 0), 떨수 = Object.values(떨어진).reduce((a, b) => a + b, 0);
    log(`견본 점검 — 인스턴스 ${insts.length} · 덮어쓰기 ${덮수} · 스타일에서 떨어진 글 ${떨수} · 낱개 ${Object.values(낱개).reduce((a, b) => a + b, 0)} → 창 맨 아래 [파일로 저장]`);
    알림.cancel(); figma.notify(`점검 끝 — 덮어쓰기 ${덮수} · 떨어진 글 ${떨수}. 창 맨 아래 '파일로 저장'`, { timeout: 8000 });
  } catch (e) { 알림.cancel(); throw e; }
}

async function 파생스타일(바탕, 꼴) {                                    // '<스타일> · 굵게 / 기울임' 텍스트 스타일 — 없으면 바탕 스타일 값으로 만듦 (조각 서식용 · 다시 만들어도 이름으로 찾아 씀)
  const 이름 = `${바탕.name} · ${꼴}`; if (PTS[이름]) return PTS[이름];
  let st = (await figma.getLocalTextStylesAsync()).find(x => x.name === 이름);
  if (!st) {
    const f = await loadFirst([{ family: 바탕.fontName.family, style: 꼴 === '굵게' ? 'Bold' : 'Italic' }, ...(꼴 === '기울임' ? [{ family: 'STIX Two Text', style: 'Italic' }] : [])]); if (!f) return null;
    st = figma.createTextStyle(); st.name = 이름; st.fontName = f; st.fontSize = 바탕.fontSize; st.lineHeight = 바탕.lineHeight; st.letterSpacing = 바탕.letterSpacing; st.paragraphIndent = 바탕.paragraphIndent || 0;
    st.description = `조각 서식 — ${바탕.name} 의 ${꼴} (견본 지문 · 안내문 속 ${꼴} 글자). 서체를 바꾸려면 이 스타일도 같이`;
  }
  await figma.loadFontAsync(st.fontName); PTS[이름] = st; return st;
}

/* 문항 사이 다시 나누기 (2026-11-19 명진: 마스터 9쪽 오른단이 넘침) — 피그마엔 장평이 없어 글이 엔진보다 길어 엔진이 나눈 문항 사이를 그대로 넣으면 넘침.
   단을 다 채운 뒤 피그마 실제 글 높이로 남는 높이를 재서 문항 사이 (G14) 를 엔진 규칙대로 다시 나눔 — 고르게 · 최소 · 최대 (디자인틀 간격.json › 문항사이). 넘치면 최소에서 멈춤 */
function 사이이름(gap) { return gap >= 15 ? '문항 사이' : '간격'; }   // 문항 사이 (G14 ≥ 최소 20) — 문항 안 간격 (G1~G13) 은 8 mm 아래
function 문항사이맞추기(col, H) {
  const 사이 = col.children.filter((c, k) => k > 0 && c.name === '문항 사이'); if (!사이.length || !H) return;
  const M = MASTER.문항사이 || {}, 최소 = mm(M.최소 || 0), 최대 = M.최대 ? mm(M.최대) : Infinity;
  const 글 = col.height - 사이.reduce((a, c) => a + c.height, 0), g = Math.max(최소, Math.min(최대, (H - 글) / 사이.length));
  for (const c of 사이) c.resize(c.width, Math.max(0.01, g));
  if (글 + g * 사이.length > H + 0.5) PANREP.못만듦.push(`${col.parent ? col.parent.name : ''} ${col.name} — 문항 사이 최소 ${M.최소} mm 로도 ${((글 + g * 사이.length - H) / PX).toFixed(1)} mm 넘침 (피그마 글이 엔진보다 김 — 장평 없음)`);
}
