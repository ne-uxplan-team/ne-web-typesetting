#!/usr/bin/env node
/* 피그마 모형 — 피그마 없이 플러그인 (도구/figma_plugin/code.js) 을 돌려 보는 가짜 figma API (2026-11-18 디자인 시스템 판 왕복 시험).
   쓰는 법: node 도구/figma_mohyeong.js <내보내기.json> [--고침 '지문_상자|종류=먹선|paddingTop+=2.835'] [--직접값] [--서체없음 NanumMyeongjo] [--해설 <해설 내보내기.json>]
   --해설: 본문 판 → (고침) → [해설 판 만들기] → 본책 고침 · 공통 색 · 동료 그림이 그대로인지 + 해설 내보내기 (2026-11-18 덩어리 시험)
   --옛해설: 옛 판이 남긴 '해설/' 없는 해설 스타일 5 (옛 [본책] 안 글 · 동료 페이지 글이 씀) 을 미리 두고 [본문 판 만들기] 정리를 봄
   --서체 '지시문=Noto Serif KR|Bold;문항 번호=Roboto|Bold': 내보내기 전 텍스트 스타일 글꼴을 바꿈 (디자이너가 고친 것 흉내)
   --코멘트: 예시 수정 코멘트를 복사해 지문 상자 옆에 둔 것 흉내 → 내보내기 수정코멘트에 '부품 지문_상자' 로 담기는지 (고치지 않은 예시 복사본은 빠짐)
   --다시열기: 창이 닫힌 사이 바뀐 스타일 → 창을 다시 열면 표 칸이 파랗게 맞춰지는지
   --표고침: 스타일 · 색을 고치고 stylechange 를 보냄 → 서체 표 칸 · 색 카드 글이 따라 바뀌는지, 되돌리면 원래대로인지 · 표 칸을 누르면 견본이 골라지는지
   하는 일: [디자인 시스템 판 만들기] → (고침: 컴포넌트 하나 값 바꿈 · 직접값: 컴포넌트 안 글 하나에 직접 색) → [엔진으로 내보내기 (판)] → 파일.
   모형이 흉내 내는 것: 페이지 · 프레임 · 글 · 사각형 · 원 · 벡터 · 컴포넌트 · 변형 묶음 · 색 / 텍스트 스타일 · 서체 불러오기 (이 맥의 판 서체 목록) · 오토 레이아웃 크기 (대략).
   그림 크기 · 글 줄바꿈은 대략값 — 이 시험은 이름 · 스타일 연결 · 값 왕복을 보는 것. */
const fs = require('fs'), path = require('path'), vm = require('vm');
const ROOT = path.dirname(__dirname);
const args = process.argv.slice(2), out = args[0];
const opt = k => { const i = args.indexOf(k); return i >= 0 ? (args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true) : null; };

let ID = 0; const STY = {}; const LOG = []; const NODES = {}, ON = { stylechange: [], selectionchange: [] };
/* 실제 피그마가 값 범위를 막는 속성 (어기면 피그마와 같은 꼴 오류) — 2026-11-18 paragraphIndent 음수로 진짜 피그마에서 멈춘 것을 모형이 미리 잡게 */
const MIXED = Symbol('mixed');
const hex2 = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v * 255).toString(16).padStart(2, '0')).join('');   // figma.mixed — 진짜 피그마처럼 창으로 보내면 멈춤 (structuredClone)
const RULE = { paragraphIndent: 0, paragraphSpacing: 0, fontSize: 1, paddingTop: 0, paddingRight: 0, paddingBottom: 0, paddingLeft: 0, counterAxisSpacing: 0, strokeWeight: 0, cornerRadius: 0, opacity: [0, 1] };
function guard(o, props) {
  for (const k of props) {
    let v = o[k];
    Object.defineProperty(o, k, { get: () => v, set: x => {
      const r = RULE[k], lo = Array.isArray(r) ? r[0] : r, hi = Array.isArray(r) ? r[1] : Infinity;
      if (typeof x === 'number' && (x < lo || x > hi || Number.isNaN(x))) throw new Error(`in set_${k}: Property '${k}' failed validation: Too ${x < lo ? 'small' : 'big'}: expected number to be ${x < lo ? '>=' + lo : '<=' + hi}`);
      v = x; }, configurable: true, enumerable: true });
  }
}
function guardLH(o) {                                                   // 행간 { unit: PIXELS | PERCENT, value ≥ 0 }
  let v = o.lineHeight;
  Object.defineProperty(o, 'lineHeight', { get: () => v, set: x => { if (x && x.unit !== 'AUTO' && !(x.value >= 0)) throw new Error("in set_lineHeight: Property 'lineHeight' failed validation: Too small: expected number to be >=0"); v = x; }, configurable: true, enumerable: true });
}
const FONTS = ['Tinos', 'Noto Serif KR', 'Noto Sans KR', 'Gothic A1', 'Inter 18pt', 'STIX Two Text', 'NanumMyeongjo', 'NanumGothic', 'Inter', 'Roboto'].filter(f => f !== opt('--서체없음'));
class N {
  constructor(type) { this.id = `${++ID}:1`; NODES[this.id] = this; this._pd = {}; this.type = type; this.name = type; this.children = []; this.parent = null; this.x = 0; this.y = 0; this._w = 100; this._h = 100;
    this.fills = []; this.strokes = []; this.strokeWeight = 0; this.layoutMode = 'NONE'; this.itemSpacing = 0; this.paddingTop = this.paddingRight = this.paddingBottom = this.paddingLeft = 0; this.fillStyleId = ''; this.strokeStyleId = '';
    this.cornerRadius = 0; this.opacity = 1; this.counterAxisSpacing = 0;
    guard(this, ['paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft', 'counterAxisSpacing', 'strokeWeight', 'cornerRadius', 'opacity']);
    for (const k of ['strokeTopWeight', 'strokeRightWeight', 'strokeBottomWeight', 'strokeLeftWeight'])   // 변마다 선 굵기 — 다르면 strokeWeight = figma.mixed (진짜 피그마와 같게, 2026-11-23)
      Object.defineProperty(this, k, { get: () => this._sides ? this._sides[k] : (typeof this.strokeWeight === 'number' ? this.strokeWeight : 0), set: x => {
        if (!this._sides) { const w = typeof this.strokeWeight === 'number' ? this.strokeWeight : 0; this._sides = { strokeTopWeight: w, strokeRightWeight: w, strokeBottomWeight: w, strokeLeftWeight: w }; }
        this._sides[k] = x; const v = Object.values(this._sides); this.strokeWeight = v.every(y => y === v[0]) ? v[0] : MIXED; }, configurable: true, enumerable: false }); }
  insertChild(i, n) { if (n.parent) n.parent.children = n.parent.children.filter(x => x !== n); n.parent = this; this.children.splice(i, 0, n); }
  appendChild(n) { if (n.parent) n.parent.children = n.parent.children.filter(x => x !== n); n.parent = this; this.children.push(n); }
  remove() { if (this.parent) this.parent.children = this.parent.children.filter(x => x !== this); this.parent = null; }
  resizeWithoutConstraints(w, h) { this.resize(w, h); }
  resize(w, h) { if (!(w >= 0.01) || !(h >= 0.01)) throw new Error(`in resize: Expected width and height to be >= 0.01 (${w}, ${h})`); this._w = w; this._h = h;
    if (this.layoutMode && this.layoutMode !== 'NONE') { this.primaryAxisSizingMode = 'FIXED'; this.counterAxisSizingMode = 'FIXED'; } }   // 피그마: 오토 레이아웃 프레임을 resize 하면 두 축 모두 고정이 됨 (2026-11-18 실제 피그마에서 겹친 일)
  set layoutSizingHorizontal(v) { this._lsh = v; const p = this.parent;   // 피그마 — 채움 (부모 방향에 따라 늘어남 · 늘림) · 내용에 맞춤 · 고정
    if (v === 'FILL' && p) { if (p.layoutMode === 'HORIZONTAL') this.layoutGrow = 1; else this.layoutAlign = 'STRETCH'; }
    if (v !== 'FILL' && p && p.layoutMode === 'HORIZONTAL') this.layoutGrow = 0;
    if (this.type === 'TEXT') { if (v === 'HUG') this.textAutoResize = 'WIDTH_AND_HEIGHT'; return; }
    if (this.layoutMode === 'HORIZONTAL') this.primaryAxisSizingMode = v === 'HUG' ? 'AUTO' : 'FIXED'; else if (this.layoutMode === 'VERTICAL') this.counterAxisSizingMode = v === 'HUG' ? 'AUTO' : 'FIXED'; }
  get layoutSizingHorizontal() { return this._lsh; }
  set layoutSizingVertical(v) { this._lsv = v; const p = this.parent;
    if (v === 'FILL' && p) { if (p.layoutMode === 'VERTICAL') this.layoutGrow = 1; else this.layoutAlign = 'STRETCH'; }
    if (this.type === 'TEXT') { if (v === 'HUG' && this.textAutoResize !== 'WIDTH_AND_HEIGHT') this.textAutoResize = 'HEIGHT'; return; }
    if (this.layoutMode === 'VERTICAL') this.primaryAxisSizingMode = v === 'HUG' ? 'AUTO' : 'FIXED'; else if (this.layoutMode === 'HORIZONTAL') this.counterAxisSizingMode = v === 'HUG' ? 'AUTO' : 'FIXED'; }
  get layoutSizingVertical() { return this._lsv; }

  get width() { if (this.layoutMode === 'HORIZONTAL' && this.primaryAxisSizingMode === 'AUTO') return this.paddingLeft + this.paddingRight + this.children.reduce((a, c) => a + c.width, 0) + this.itemSpacing * Math.max(0, this.children.length - 1); return this._w; }
  get height() {
    const kids = this.children.filter(c => c.layoutPositioning !== 'ABSOLUTE');
    if (this.layoutMode === 'HORIZONTAL' && this.layoutWrap === 'WRAP') {   // 줄 바꿈 오토 레이아웃 — 줄마다 가장 큰 높이
      const inner = this._w - this.paddingLeft - this.paddingRight, rows = [[]]; let x = 0;
      for (const c of kids) { if (rows[rows.length - 1].length && x + c.width > inner) { rows.push([]); x = 0; } rows[rows.length - 1].push(c); x += c.width + this.itemSpacing; }
      return this.paddingTop + this.paddingBottom + rows.reduce((a, r) => a + Math.max(0, ...r.map(c => c.height)), 0) + (this.counterAxisSpacing || 0) * (rows.length - 1); }
    if (this.layoutMode === 'VERTICAL' && this.primaryAxisSizingMode === 'AUTO') return this.paddingTop + this.paddingBottom + kids.reduce((a, c) => a + c.height, 0) + this.itemSpacing * Math.max(0, kids.length - 1);
    if (this.layoutMode === 'HORIZONTAL' && this.counterAxisSizingMode === 'AUTO') return this.paddingTop + this.paddingBottom + Math.max(0, ...kids.map(c => c.height));
    return this._h; }
  findAll(f) { const r = []; const w = n => { for (const c of n.children) { if (!f || f(c)) r.push(c); w(c); } }; w(this); return r; }
  findOne(f) { return this.findAll(f)[0] || null; }
  setProperties(o) { for (const [k, v] of Object.entries(o)) for (const t of this.findAll(n => n.type === 'TEXT' && (n.componentPropertyReferences || {}).characters === k)) t.characters = v; }   // 글 속성 값 → 이어진 글 (모형)
  addComponentProperty(이름, 종류, 기본) { if (!['COMPONENT', 'COMPONENT_SET'].includes(this.type) || (this.type === 'COMPONENT' && this.parent && this.parent.type === 'COMPONENT_SET')) throw new Error('글 속성은 세트 · 홀로 컴포넌트에만'); const k = `${이름}#${Object.keys(this.componentPropertyDefinitions || {}).length + 1}`; this.componentPropertyDefinitions = { ...(this.componentPropertyDefinitions || {}), [k]: { type: 종류, defaultValue: 기본 } }; return k; }   // 피그마 규칙 흉내 — 변형 하나에는 못 붙임
  async setFillStyleIdAsync(id) { 덮(this, '칠'); this.fillStyleId = id; this.fills = JSON.parse(JSON.stringify(STY[id].paints)); }
  async setStrokeStyleIdAsync(id) { this.strokeStyleId = id; this.strokes = JSON.parse(JSON.stringify(STY[id].paints)); }
  async loadAsync() { }
  async exportAsync() { return new Uint8Array(16); }
  createInstance() { const cp = n => { const c = n.type === 'TEXT' ? new TX() : new N(n.type === 'COMPONENT' ? 'INSTANCE' : n.type);   // 인스턴스 = 깊은 복사 (모형)
      for (const k of Object.keys(n)) if (!['id', 'type', 'children', 'parent', '_pd'].includes(k)) c[k] = n[k] instanceof N ? n[k] : (n[k] && typeof n[k] === 'object' && typeof n[k] !== 'symbol') ? JSON.parse(JSON.stringify(n[k])) : n[k];   // 부품 안 부품 (mainComponent) 은 그대로 잇기
      for (const k of n.children) c.appendChild(cp(k)); return c; };
    const i = cp(this); i.mainComponent = this; return i; }
  rescale(k) {                                                          // 피그마 rescale — 크기 · 자리 · 글 크기 · 선 · 모서리 · 여백을 같이
    const one = (n, top) => { if (!top) { n.x *= k; n.y *= k; } n._w *= k; n._h *= k; if (n.type === 'TEXT') n.fontSize *= k; if (typeof n.strokeWeight === 'number') n.strokeWeight *= k; else if (n._sides) for (const q in n._sides) n._sides[q] *= k; n.cornerRadius *= k;
      for (const p of ['paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft', 'itemSpacing']) n[p] *= k; for (const c of n.children) one(c, false); };
    one(this, true);
  }
  setPluginData(k, v) { this._pd[k] = v; }
  getPluginData(k) { return this._pd[k] || ''; }
}
const 인스안 = n => { for (let p = n.parent; p; p = p.parent) if (p.type === 'INSTANCE') return true; return false; };   // 인스턴스 안 마디인지 (덮어쓰기 셈 — 모형)
const 덮 = (n, k) => { if (인스안(n)) n._덮 = { ...(n._덮 || {}), [k]: ((n._덮 || {})[k] || 0) + 1 }; };
class TX extends N {
  constructor() { super('TEXT'); this._c = ''; this.segs = []; this.textAutoResize = 'WIDTH_AND_HEIGHT'; this.fontName = { family: 'Inter', style: 'Regular' }; this.fontSize = 12; this.textStyleId = ''; this.paragraphIndent = 0; this.paragraphSpacing = 0; this.lineHeight = { unit: 'AUTO' };
    guard(this, ['fontSize', 'paragraphIndent', 'paragraphSpacing']); guardLH(this); }
  set characters(v) { 덮(this, '글'); this._c = v; this.segs = [{ start: 0, end: v.length, textStyleId: this.textStyleId }]; }
  get characters() { return this._c; }
  _st() { return STY[this.textStyleId] || { fontSize: this.fontSize, lineHeight: { unit: 'AUTO' } }; }
  get width() { return this.textAutoResize === 'WIDTH_AND_HEIGHT' ? Math.max(...this._c.split('\n').map(l => l.length)) * this._st().fontSize * 0.5 : this._w; }
  get height() { const s = this._st(), lh = s.lineHeight && s.lineHeight.unit === 'PIXELS' ? s.lineHeight.value : s.fontSize * 1.2;
    const per = this.textAutoResize === 'WIDTH_AND_HEIGHT' ? 1e9 : Math.max(1, Math.floor(this._w / (s.fontSize * 0.5)));
    return this._c.split('\n').reduce((a, l) => a + Math.max(1, Math.ceil(l.length / per)), 0) * lh; }
  async setTextStyleIdAsync(id) { 덮(this, '스타일'); this.textStyleId = id; this.segs = [{ start: 0, end: this._c.length, textStyleId: id }]; }
  async setRangeTextStyleIdAsync(a, b, id) { 덮(this, '범위 스타일');
    const out = [];
    for (const s of this.segs) { if (s.end <= a || s.start >= b) out.push(s); else { if (s.start < a) out.push({ ...s, end: a }); if (s.end > b) out.push({ ...s, start: b }); } }
    out.push({ start: a, end: b, textStyleId: id }); this.segs = out.sort((x, y) => x.start - y.start); this.textStyleId = this.segs.every(s => s.textStyleId === id) ? id : figma.mixed; }
  setRangeFontName(a, b, f) { 덮(this, '범위 서체'); this._rf = [...(this._rf || []), [a, b, f]]; }
  setRangeTextDecoration(a, b, d) { 덮(this, '범위 밑줄'); this._rd = [...(this._rd || []), [a, b, d]]; }
  setRangeFontSize(a, b, z) { 덮(this, '범위 크기'); this._rz = [...(this._rz || []), [a, b, z]]; }
  getStyledTextSegments() { return this.segs.map(s => ({ characters: this._c.slice(s.start, s.end), textStyleId: s.textStyleId, fontName: this.fontName })); }
}
const style = (type, extra) => { const s = { id: `S:${++ID},`, type, name: '', description: '', ...extra, remove() { delete STY[s.id]; } }; STY[s.id] = s;
  if (type === 'TEXT') { s.paragraphIndent = 0; s.paragraphSpacing = 0; guard(s, ['fontSize', 'paragraphIndent', 'paragraphSpacing']); guardLH(s); }
  return s; };
const page = name => { const p = new N('PAGE'); p.name = name; p.selection = []; return p; };
const ROOTN = new N('DOCUMENT'); ROOTN.name = '모형 파일'; ROOTN.appendChild(page('Page 1'));
let UIH = null, EXPORT = null;
const figma = {
  mixed: MIXED, root: ROOTN, currentPage: ROOTN.children[0],
  async loadAllPagesAsync() { }, createPage() { const p = page('Page'); ROOTN.appendChild(p); return p; },
  async setCurrentPageAsync(p) { figma.currentPage = p; },
  viewport: { scrollAndZoomIntoView() { } }, notify: m => LOG.push('알림: ' + m),
  showUI() { }, ui: { postMessage: m => { structuredClone(m); if (m.type === 'log') LOG.push(m.msg); if (m.type === 'export') EXPORT = m; }, set onmessage(f) { UIH = f; }, get onmessage() { return UIH; } },
  async loadFontAsync(f) { if (!FONTS.includes(f.family)) throw new Error('서체 없음 ' + f.family); },
  async getLocalPaintStylesAsync() { return Object.values(STY).filter(s => s.type === 'PAINT'); },
  async getLocalTextStylesAsync() { return Object.values(STY).filter(s => s.type === 'TEXT'); },
  createPaintStyle: () => style('PAINT', { paints: [] }), createTextStyle: () => style('TEXT', { fontName: null, fontSize: 12, lineHeight: { unit: 'AUTO' }, letterSpacing: { value: 0, unit: 'PERCENT' } }),
  async getStyleByIdAsync(id) { return STY[id] || null; },
  createFrame: () => new N('FRAME'), createText: () => new TX(), createRectangle: () => new N('RECTANGLE'), createEllipse: () => new N('ELLIPSE'), createVector: () => { const v = new N('VECTOR'); v.strokes = [{ type: 'SOLID', color: { r: 0, g: 0, b: 0 } }]; v.strokeWeight = 1; return v; },   // 진짜 피그마처럼 새 벡터에 기본 검정 선 (2026-11-23) createNodeFromSvg: svg => { const f = new N('FRAME'), m = svg.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/); f.resize(+m[1], +m[2]); (svg.match(/<path[^>]*>/g) || []).forEach(t => { const v = new N('VECTOR'), c = (t.match(/fill="#([0-9a-f]{6})"/) || [])[1]; if (c) v.fills = [{ type: 'SOLID', color: { r: parseInt(c.slice(0, 2), 16) / 255, g: parseInt(c.slice(2, 4), 16) / 255, b: parseInt(c.slice(4), 16) / 255 } }]; f.appendChild(v); }); return f; },   // SVG 가져오기 흉내 — 크기 + 경로마다 벡터 (색만)
  createComponent: () => new N('COMPONENT'), createSection: () => new N('SECTION'),
  combineAsVariants(ns, parent) { const s = new N('COMPONENT_SET'); parent.appendChild(s); for (const n of ns) s.appendChild(n); s.primaryAxisSizingMode = 'AUTO'; return s; },
  on(ev, f) { (ON[ev] = ON[ev] || []).push(f); }, async getNodeByIdAsync(id) { return NODES[id] || null; },
  createImage: b => ({ hash: 'img' + b.length }), base64Decode: s => Buffer.from(s, 'base64'), closePlugin() { },
};
const code = fs.readFileSync(opt('--옛코드') || path.join(ROOT, '도구/figma_plugin/code.js'), 'utf8');   // --옛코드 = 옛 플러그인으로 판을 만들고 [엔진 값으로 맞추기] 는 새 코드로 (2026-11-23)
vm.runInNewContext(code, { figma, __html__: '', console, Buffer, TextDecoder, Symbol, Math, JSON, Object, Array, String, Number, Promise, Date, Error, RegExp });
(async () => {
  let 옛 = null;
  if (opt('--해설')) {                                                   // 예전 판 흉내 — [공통] 섹션 (안 그림) + 먹-100 색 스타일이 이미 있음
    const p0 = figma.createPage(); p0.name = '디자인 시스템 판'; const sec = figma.createSection(); sec.name = '공통'; p0.appendChild(sec); sec.appendChild(new N('FRAME'));
    const m = figma.createPaintStyle(); m.name = '먹-100'; m.paints = [{ type: 'SOLID', color: { r: 0, g: 0, b: 0 } }]; 옛 = { 섹션: sec, 먹id: m.id };
  }
  let 옛해설 = null;
  if (opt('--옛해설')) {                                                 // 옛 판 흉내 — 옛 [본책] 섹션 안 글이 '구문 영어' 를, 동료 페이지 글이 '해설 본문' 을 씀 · 나머지 셋은 쓰는 곳 없음
    const p0 = ROOTN.children.find(p => p.name === '디자인 시스템 판') || (() => { const p = figma.createPage(); p.name = '디자인 시스템 판'; return p; })();
    const sec = figma.createSection(); sec.name = '본책'; p0.appendChild(sec);
    const 동 = figma.createPage(); 동.name = '동료 해설 시안';
    const ids = {};
    for (const n of ['해설 본문', '구문 영어', '해설 칸 제목', '해설 문항 머리', '해설 문항 번호']) { const t = figma.createTextStyle(); t.name = n; t.fontName = { family: 'Noto Serif KR', style: 'Regular' }; ids[n] = t.id; }
    const a = new TX(); sec.appendChild(a); a.characters = 'old'; await a.setTextStyleIdAsync(ids['구문 영어']);
    const b = new TX(); 동.appendChild(b); b.characters = '글쓴이는 행사 일정을 알리고 있다.'; await b.setTextStyleIdAsync(ids['해설 본문']);
    옛해설 = { ids, 동글: b };
  }
  if (opt('--마스터')) {                                                // 새 마스터 파일 흉내 — [마스터 만들기] 만 (판 없음)
    await UIH({ type: 'master' });
    const 페이지 = ROOTN.children.filter(p => p.name !== 'Page 1').map(p => `${p.name} (${p.children.length})`);
    const 견 = ROOTN.children.find(p => p.name === '견본 · 1회'), 쪽 = 견 ? 견.children.filter(n => n.type === 'FRAME') : [];
    const 글 = 견 ? 견.findAll(n => n.type === 'TEXT') : [], 스없음 = 글.filter(t => !t.textStyleId && !t.locked && t.parent && t.parent.type !== 'PAGE');
    console.log(JSON.stringify({ 페이지, 견본쪽: 쪽.map(f => f.name), 인스턴스: 견 ? 견.findAll(n => n.type === 'INSTANCE').map(n => n.name) : [], 부품페이지: ROOTN.children.find(p => p.name === '컴포넌트 · 부품').children.map(n => n.type + ' ' + n.name), 견본첫쪽: 쪽[1] ? 쪽[1].children.map(n => n.type + ' ' + n.name) : [],
      글수: 글.length, '스타일 없는 글': 스없음.length, 문항머리: 견 ? 견.findAll(n => n.name === '문항 머리').length : 0, 선지: 견 ? 견.findAll(n => /^선지 \d칸$/.test(n.name)).length : 0, 상자: 견 ? 견.findAll(n => n.name === '상자').length : 0,
      로그: LOG.filter(l => /마스터 끝|못 만든|멈춤/.test(l)),
      낱개: (() => { const 안 = n => { for (let p = n.parent; p; p = p.parent) if (p.type === 'INSTANCE') return true; return false; };   // 견본에서 부품 인스턴스 밖 그림 · 글 (원본을 고쳐도 안 따라옴)
        const c = {}; for (const n of (견 ? 견.findAll(k => ['TEXT', 'RECTANGLE', 'VECTOR', 'LINE'].includes(k.type) && !안(k)) : [])) { const k = `${n.type} ${n.name}`; c[k] = (c[k] || 0) + 1; } return c; })(),
      덮어씀: (() => { const c = {}; for (const i of (견 ? 견.findAll(k => k.type === 'INSTANCE') : [])) for (const t of i.findAll(k => k.type === 'TEXT')) for (const [k, v] of Object.entries(t._덮 || {})) c[`${i.name} › ${t.name} › ${k}`] = (c[`${i.name} › ${t.name} › ${k}`] || 0) + 1; return c; })() }, null, 1));
    process.exit(0);
  }
  await UIH({ type: 'pan', 덩: '본문' });
  if (옛해설) {
    const 남은 = Object.values(STY).filter(x => x.type === 'TEXT' && Object.keys(옛해설.ids).includes(x.name)).map(x => x.name);
    const 옮김 = STY[옛해설.ids['해설 본문']];
    console.error('옛 해설 정리 —', JSON.stringify({ '해설/ 없는 옛 이름 남음': 남은, '쓰는 곳 있던 해설 본문': 옮김 ? 옮김.name : '지워짐', '동료 글 연결': STY[옛해설.동글.textStyleId] ? STY[옛해설.동글.textStyleId].name : '끊김',
      '지운 것': Object.entries(옛해설.ids).filter(([, id]) => !STY[id]).map(([n]) => n), 로그: LOG.filter(l => l.startsWith('옛 해설')) }));
  }
  if (옛) 옛.결과 = { '옛 [공통] 섹션 지움': !ROOTN.children.find(p => p.name === '디자인 시스템 판').children.includes(옛.섹션), '먹-100 색 스타일 남음 (같은 것)': Object.values(STY).filter(x => x.type === 'PAINT' && x.name === '먹-100').map(x => x.id).join() === 옛.먹id };
  if (opt('--두번')) {                                                  // 핫 리로드 뒤 다시 누름 — 같은 이름 스타일은 고쳐 쓰고 판은 새로
    const 전 = { 텍스트: Object.values(STY).filter(s => s.type === 'TEXT').length, 색: Object.values(STY).filter(s => s.type === 'PAINT').length };
    LOG.length = 0; await UIH({ type: 'pan', 덩: '본문' });
    const 후 = { 텍스트: Object.values(STY).filter(s => s.type === 'TEXT').length, 색: Object.values(STY).filter(s => s.type === 'PAINT').length };
    console.error('두 번째 실행 — 스타일 수 전', JSON.stringify(전), '후', JSON.stringify(후), '판 페이지', ROOTN.children.filter(p => p.name === '디자인 시스템 판').length, '섹션', ROOTN.children.find(p => p.name === '디자인 시스템 판').children.filter(n => n.type === 'SECTION').map(n => n.name).join(' · '));
  }
  const pg = ROOTN.children.find(p => p.name === '디자인 시스템 판');
  if (!pg || !pg.children.length) { console.log(JSON.stringify({ 판: '안 만들어짐', 로그: LOG }, null, 1)); process.exit(2); }
  const 본책 = pg.children.find(n => n.type === 'SECTION' && n.name === '본책');
  const comps = 본책.findAll(n => n.type === 'COMPONENT_SET' || (n.type === 'COMPONENT' && n.parent.type !== 'COMPONENT_SET'));
  const made = { 페이지: pg.name, 컴포넌트: comps.map(c => c.name + (c.type === 'COMPONENT_SET' ? ` (${c.children.map(k => k.name).join(', ')})` : '')),
    텍스트스타일: Object.values(STY).filter(s => s.type === 'TEXT').length, 색스타일: Object.values(STY).filter(s => s.type === 'PAINT').length,
    지면: pg.findAll(n => n.type === 'FRAME' && /^\d+쪽$/.test(n.name)).map(n => n.name), 번호원: pg.findAll(n => n.type === 'ELLIPSE').length,
    서체표시: { 표: pg.findAll(n => /^서체 T\d+$/.test(n.name) && n.parent && n.parent.name === '디자인 시스템').length, 지면: pg.findAll(n => / 서체 · /.test(n.name)).map(n => n.name.split(' · ').slice(0, 2).join(' ')) } };
  const g = opt('--고침');
  if (g) {                                                               // 부품 하나 고침 — '이름|변형|칸+=값'
    const [nm, vr, ex] = g.split('|'), [k, d] = ex.split('+=');
    const set = comps.find(c => c.name === nm); const c = vr ? set.children.find(x => x.name === vr) : set;
    made.고침 = `${nm} ${vr || ''} ${k}: ${c[k]} → ${c[k] + Number(d)}`; c[k] = c[k] + Number(d);
  }
  const hx = opt('--해설');
  if (hx) {                                                              // 덩어리 시험 — 본문 고친 채 [해설 판 만들기]
    const 동료 = new N('FRAME'); 동료.name = '동료 시안'; pg.appendChild(동료); 동료.x = -5000;          // 섹션 밖 · 다른 페이지 = 동료 그림
    const 딴 = figma.createPage(); 딴.name = '동료 페이지'; 딴.appendChild(new N('FRAME'));
    const 먹 = Object.values(STY).find(x => x.type === 'PAINT' && x.name === '먹-100'); 먹.paints = [{ type: 'SOLID', color: { r: 0.2, g: 0, b: 0 } }];   // 디자이너가 공통 색을 고침
    const 본책id = 본책.id, 색수 = Object.values(STY).filter(x => x.type === 'PAINT').length, 먹ids = Object.values(STY).filter(x => x.type === 'PAINT' && /^(먹-|종이$)/.test(x.name)).map(x => x.id).join();
    const 전값 = g ? (() => { const [nm, vr, ex] = g.split('|'), k = ex.split('+=')[0]; const set = comps.find(c => c.name === nm); return (vr ? set.children.find(x => x.name === vr) : set)[k]; })() : null;
    LOG.length = 0; await UIH({ type: 'pan', 덩: '해설' });
    const 섹션들 = pg.children.filter(n => n.type === 'SECTION');
    const 본책2 = 섹션들.find(n => n.name === '본책'), 해설 = 섹션들.find(n => n.name === '해설');
    const 후값 = g ? (() => { const [nm, vr, ex] = g.split('|'), k = ex.split('+=')[0]; const set = 본책2.findAll(n => n.name === nm)[0]; return (vr ? set.children.find(x => x.name === vr) : set)[k]; })() : null;
    const 겹침 = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
    made.해설시험 = { 섹션: 섹션들.map(n => n.name), '본책 그대로 (같은 섹션)': 본책2 && 본책2.id === 본책id, '본문 고친 값 남음': g ? `${전값} → ${후값} (${전값 === 후값 ? '남음 ✔' : '사라짐 ✘'})` : '고침 없음',
      ...옛.결과, '먹 단계 · 종이 스타일 다시 안 만듦': Object.values(STY).filter(x => x.type === 'PAINT' && /^(먹-|종이$)/.test(x.name)).map(x => x.id).join() === 먹ids, '공통 색 고친 값 남음': JSON.stringify(먹.paints[0].color) === JSON.stringify({ r: 0.2, g: 0, b: 0 }),
      '색 스타일 수': `${색수} → ${Object.values(STY).filter(x => x.type === 'PAINT').length}`, '동료 그림 남음': pg.children.includes(동료) && ROOTN.children.includes(딴) && 딴.children.length === 1,
      '섹션 겹침 없음': !섹션들.some((a, i) => 섹션들.some((b, j) => i < j && 겹침(a, b))),
      '컬러 칸 공통 표시': 섹션들.map(n => `${n.name} ${n.findAll(k => k.type === 'TEXT' && k.characters === '공통 — 본책 · 해설 같이 씀').length}`).join(' · '),
      해설컴포넌트: 해설 ? 해설.findAll(n => n.type === 'COMPONENT').map(n => n.name) : [], 해설스타일: Object.values(STY).filter(x => x.name.startsWith('해설/')).map(x => x.name) };
    await UIH({ type: 'panExport', 덩: '해설' }); fs.writeFileSync(hx, JSON.stringify(EXPORT.data, null, 1));
    made.해설시험.내보내기 = { 스타일: EXPORT.data.styles.length, 색: EXPORT.data.colors.map(c => c.name), 컴포넌트: EXPORT.data.comps.map(c => c.name) };
  }
  if (opt('--직접값')) { const t = comps[2].findAll(n => n.type === 'TEXT')[0]; t.segs[0].textStyleId = ''; t.fills = [{ type: 'SOLID', color: { r: 1, g: 0, b: 0 } }]; t.fillStyleId = ''; made.직접값 = `${comps[2].name} › ${t.name} 에 스타일 없는 글 · 직접 색`; }
  if (opt('--표고침')) {                                                // 디자이너가 스타일 · 색을 고침 → 판 표가 따라감 · 되돌리면 원래대로 · 표 칸 → 견본
    const 쏘기 = async (ev, e) => { for (const f of ON[ev]) await f(e); await new Promise(r => setTimeout(r, 0)); };
    const st = Object.values(STY).find(x => x.type === 'TEXT' && x.name === '지시문'), 칸 = () => pg.findAll(n => n.type === 'TEXT' && n.getPluginData('스타일id') === st.id).map(n => `${n.getPluginData('칸')}=${n.characters}${n.fills[0].color === undefined || n.fills[0].color.b > 0.9 ? ' (파랑)' : ''}`);
    const 전 = 칸(), 원 = { f: st.fontName, z: st.fontSize };
    st.fontName = { family: 'Noto Serif KR', style: 'Bold' }; st.fontSize = 12; await 쏘기('stylechange', { styleChanges: [{ type: 'STYLE_PROPERTY_CHANGE', id: st.id, properties: ['fontName', 'fontSize'] }] });
    const 후 = 칸();
    st.fontName = 원.f; st.fontSize = 원.z; await 쏘기('stylechange', { styleChanges: [{ type: 'STYLE_PROPERTY_CHANGE', id: st.id, properties: ['fontName', 'fontSize'] }] });
    const 되돌림 = 칸();
    const ps = Object.values(STY).find(x => x.type === 'PAINT' && x.name === '교사용-별색'), 색글 = () => pg.findAll(n => n.type === 'TEXT' && n.getPluginData('스타일id') === ps.id).map(n => n.characters);
    const 색전 = 색글(); ps.paints = [{ type: 'SOLID', color: { r: 1, g: 0, b: 0 } }]; await 쏘기('stylechange', { styleChanges: [{ type: 'STYLE_PROPERTY_CHANGE', id: ps.id, properties: ['paints'] }] });
    const 칸하나 = pg.findAll(n => n.type === 'TEXT' && n.getPluginData('스타일id') === st.id)[0];
    pg.selection = [칸하나]; await 쏘기('selectionchange');
    console.error('표 따라 고침 —', JSON.stringify({ 전, '지시문 Bold 12 로': 후, 되돌림, '되돌림 = 전': JSON.stringify(되돌림) === JSON.stringify(전), 색전, 색후: 색글(),
      '표 칸 누름 → 고른 것': pg.selection.map(n => `${n.type} ${n.name} (스타일 ${STY[n.textStyleId] ? STY[n.textStyleId].name : '-'})`) }, null, 0));
  }
  if (opt('--코멘트')) {                                                // 검수자가 예시를 복사해 지문 상자 옆에 두고 고침 + 예시 그대로 하나 (안 담겨야)
    const 예 = pg.findAll(n => n.name === '수정 코멘트 (예시)')[0], 지 = 본책.findAll(n => n.name === '지문_상자')[0];
    const c = new TX(); 지.parent.appendChild(c); c.characters = '먹선 굵기 0.5 pt 로'; c.fills = [{ type: 'SOLID', color: { r: 1, g: 0, b: 0 } }]; c.x = 지.x + 지.width + 10; c.y = 지.y;
    const d = new TX(); 예.parent.appendChild(d); d.characters = 예.characters; d.fills = 예.fills; d.x = 예.x; d.y = 예.y + 40;
    made.코멘트 = { 예시: !!예, '예시 잠김 아님': 예 && !예.locked };
  }
  if (opt('--다시열기')) {                                              // 플러그인 창이 닫힌 사이 팀원이 스타일을 고침 (이벤트 없음) → 창을 다시 열면 표가 맞춰지는지
    const st = Object.values(STY).find(x => x.type === 'TEXT' && x.name === '지시문'); st.fontSize = 12;
    for (const k of Object.keys(ON)) ON[k] = [];
    vm.runInNewContext(code, { figma, __html__: '', console, Buffer, TextDecoder, Symbol, Math, JSON, Object, Array, String, Number, Promise, Date, Error, RegExp });
    await new Promise(r => setTimeout(r, 50));
    made.다시열기 = { 표칸: pg.findAll(n => n.type === 'TEXT' && n.getPluginData('스타일id') === st.id && n.getPluginData('칸') === '크기').map(n => n.characters + (n.fills[0].color.b > 0.9 ? ' (파랑)' : '')), 로그: LOG.filter(l => l.startsWith('판 표 맞춤')) };
    st.fontSize = 10;
  }
  if (opt('--맞추기')) {                                                // 2026-11-23 — 동료가 판을 고친 뒤 [엔진 값으로 맞추기]: 스타일 · 색 · 간격 표만 엔진 값, 동료 그림 · 코멘트는 그대로
    const 색 = Object.values(STY).find(x => x.type === 'PAINT' && x.name === '먹-70'); 색.paints = [{ type: 'SOLID', color: { r: 0.302, g: 0.302, b: 0.302 } }];   // 옛 판 값 (#4d4d4d)
    const 지시 = Object.values(STY).find(x => x.type === 'TEXT' && x.name === '지시문'); 지시.fontSize = 13;
    const 편지 = pg.findAll(n => n.type === 'COMPONENT' && n.name === '종류=편지')[0], 동료단추 = new N('RECTANGLE'); 동료단추.name = '동료 단추'; if (편지) 편지.appendChild(동료단추);
    const 빨 = new TX(); 본책.appendChild(빨); 빨.characters = '상자 위쪽 그래픽 수정'; 빨.fills = [{ type: 'SOLID', color: { r: 1, g: 0, b: 0 } }];
    const 밑 = figma.createTextStyle(); 밑.name = '밑줄';
    const 해설스타일전 = Object.values(STY).filter(x => x.type === 'TEXT' && x.name.startsWith('해설/')).length;
    if (opt('--옛코드')) { for (const k of Object.keys(ON)) ON[k] = []; vm.runInNewContext(fs.readFileSync(path.join(ROOT, '도구/figma_plugin/code.js'), 'utf8'), { figma, __html__: '', console, Buffer, TextDecoder, Symbol, Math, JSON, Object, Array, String, Number, Promise, Date, Error, RegExp }); await new Promise(r => setTimeout(r, 50)); }
    const 요소전 = (() => { const sec = pg.children.find(n => n.type === 'SECTION' && n.name === '해설'), l = sec && sec.findOne(n => n.type === 'FRAME' && n.name === '디자인 시스템'); return l ? l.children.find(n => n.type === 'TEXT' && n.characters === '디자인 요소').y : null; })();
    LOG.length = 0; await UIH({ type: 'panSync' });
    const 해설섹 = pg.children.find(n => n.type === 'SECTION' && n.name === '해설'), 왼 = 해설섹 && 해설섹.findOne(n => n.type === 'FRAME' && n.name === '디자인 시스템');
    const 본책새 = pg.children.find(n => n.type === 'SECTION' && n.name === '본책');
    made.맞추기 = { '먹-70 = 엔진 값': hex2(색.paints[0].color), '지시문 크기 = 엔진': 지시.fontSize, '동료 그림 → 엔진 그림': !pg.findAll(n => n.name === '동료 단추').length, '코멘트 남음 (새 섹션 안)': !!(본책새 && 본책새.children.includes(빨)), '창 단추 기호': 본책새 ? 본책새.findAll(n => /최소화|최대화|닫기/.test(n.name)).length : 0,
      "옛 '밑줄' 스타일 지움": !Object.values(STY).includes(밑), "'영어 기울임' 판이 맡음": Object.values(STY).some(x => x.type === 'TEXT' && x.name === '영어 기울임'), '해설 스타일 수': `${해설스타일전} → ${Object.values(STY).filter(x => x.type === 'TEXT' && x.name.startsWith('해설/')).length}`,
      '해설 디자인 요소 제목 y': `${Math.round(요소전)} → ${왼 ? Math.round(왼.children.find(n => n.type === 'TEXT' && n.characters === '디자인 요소').y) : '?'}`,
      '해설 표 끝 < 디자인 요소': 왼 ? (() => { const 요 = 왼.children.find(n => n.type === 'TEXT' && n.characters === '디자인 요소').y, 줄 = 왼.children.filter(n => n.type === 'TEXT' && n.name.startsWith('스타일 줄 · ')); return Math.max(...줄.map(n => n.y)) < 요; })() : null,
      '해설 간격 표': 왼 ? 왼.findAll(n => n.type === 'TEXT' && /^J\d+$/.test(n.characters)).map(n => n.characters).join(' ') : '없음',
      '해설 간격 표에 G 없음': 왼 ? !왼.findAll(n => n.type === 'TEXT' && /^G\d+$/.test(n.characters)).length : null, 로그: LOG.filter(l => /맞춤|멈춤|못/.test(l)) };
    if (hx) { await UIH({ type: 'panExport', 덩: '해설' }); fs.writeFileSync(hx, JSON.stringify(EXPORT.data, null, 1)); }   // 맞춘 뒤 해설 내보내기 (본문은 끝에서)
  }
  const 서 = opt('--서체');
  if (서) for (const x of 서.split(';')) {                              // 디자이너가 글꼴을 바꿈
    const [n, f] = x.split('='), [family, style] = f.split('|'), t = Object.values(STY).find(s => s.type === 'TEXT' && s.name === n);
    made.서체바꿈 = [...(made.서체바꿈 || []), `${n}: ${t.fontName.family} ${t.fontName.style} → ${family} ${style}`]; t.fontName = { family, style };
  }
  await UIH({ type: 'panExport', 덩: '본문' });
  fs.writeFileSync(out, JSON.stringify(EXPORT.data, null, 1));
  console.log(JSON.stringify({ ...made, 로그: LOG.filter(l => /끝|내보내기|멈춤|없음|못 만든/.test(l)) }, null, 1));
})().catch(e => { console.error('멈춤', e.stack); process.exit(1); });
