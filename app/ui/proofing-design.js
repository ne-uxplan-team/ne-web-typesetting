/* 교정툴 '교재 디자인' ← 지금 조판 디자인 (2026-12-07 B안)
   교정툴 (proofing/tool/viewer, 포트 8780) 이 ?site= 로 열리면 이 파일을 웹조판 서버에서 불러옴: <script src="{site}/web/proofing-design.js?book=…">
   하는 일: 조판 엔진의 style.js 를 그대로 불러 (서체 · 색 고르는 규칙이 조판과 같게) 그 책의 지금 서체 세트 · 단락 스타일 · 색을 읽고,
           교정툴 카드 클래스 (design/sync_final_q.css · sync_final_exp.css 의 시안 값) 를 덮는 <style> 하나를 넣음.
   바뀌는 것: 서체 · 크기 · 행간 · 자간 · 색. 줄바꿈 · 쪽 나눔은 브라우저가 하므로 엔진과 다를 수 있음 (엔진 지면은 교정 화면 [조판 지면] 으로).
   조판 쪽 파일은 읽기만 함. 장평 (가로 비율) 은 CSS 로 못 옮겨서 뺌. */

/* 12/9 위쪽 도구 줄을 웹조판 화면 결로 (app/ui/proofing-ui.css) + 보기만 (편집권 없음) 일 때 고치기 단추를 막음.
   교정툴 원본 (answer_key_viewer.html) 은 고치지 않고 여기서만 — 이 파일은 웹조판에서 열 때 (?site=) 만 불림 */
(() => {
  const me = document.currentScript; if(!me) return;
  const SITE = new URL(me.src).origin;
  document.documentElement.classList.add("ne-ui");
  /* 12/10 교 대조 · 모아보기 (보기 전용 화면 #altView) 에서는 고치기 단추 ([해설 교정] · [지문 교정] · 되돌리기 · B I U 형광) 를 숨김 — 눌러도 고쳐지지 않는데 켜져 보였음 */
  const alt = document.getElementById("altView");
  if(alt){ const sync = () => document.documentElement.classList.toggle("ne-alt-view", !alt.hidden); new MutationObserver(sync).observe(alt, {attributes: true, attributeFilter: ["hidden"]}); sync(); }
  if(!document.getElementById("proofing-ui")){
    const l = document.createElement("link"); l.id = "proofing-ui"; l.rel = "stylesheet"; l.href = SITE + "/web/proofing-ui.css";
    document.head.appendChild(l);
  }

  /* 보기만: 교정 화면 [편집하기] 전에는 [해설 교정] · [지문 교정] · 되돌리기 · 다시 · B I U 형광 을 막음 (전엔 눌려서 고칠 수 있는 것처럼 보였지만 저장이 안 됐음).
     교정툴은 교정 화면이 보내는 {교정: "편집권", 켬} 으로 EDIT_RO · body.ro 를 바꿈 — 그걸 보고 따라감. 편집권이 풀리면 교정 모드도 끔 (고친 것은 그대로 남음) */
  if(new URLSearchParams(location.search).get("panel") !== "1") return;
  const TIP = "위쪽 [편집하기] 를 눌러야 고칠 수 있어요";
  const top = document.querySelector("header.top"); if(!top) return;
  const g = name => { try { return (0, eval)(name); } catch(e){ return undefined; } };   // 교정툴 스크립트의 let · const (EDIT_RO · mode · DOC …) 는 window 에 안 붙어 전역 이름으로 읽음
  const isRO = () => document.body.classList.contains("ro") || g("typeof EDIT_RO !== 'undefined' && EDIT_RO") === true;
  const targets = () => [...["expBtn", "bodyBtn", "undoBtn", "redoBtn"].map(id => document.getElementById(id)), ...top.querySelectorAll("[data-cmd]")].filter(Boolean);
  let busy = false, wasRO = null;
  function sync(){
    if(busy) return; busy = true;
    try {
      const ro = isRO(), unlocked = wasRO === true && !ro; wasRO = ro;   // 값이 같아도 속성을 쓰면 MutationObserver 가 다시 불리므로 바뀔 때만 씀
      for(const b of targets()){
        if(ro){
          if(!b.classList.contains("ne-ro-lock")){ b.dataset.neTitle = b.title || ""; b.classList.add("ne-ro-lock"); }
          if(!b.disabled) b.disabled = true;
          if(b.title !== TIP) b.title = TIP;
        } else if(b.classList.contains("ne-ro-lock")){
          b.classList.remove("ne-ro-lock"); b.title = b.dataset.neTitle || ""; delete b.dataset.neTitle;
          b.disabled = (b.id === "expBtn" || b.id === "bodyBtn") ? !g("typeof DOC !== 'undefined' && !!DOC") : false;
        }
      }
      if(unlocked) g("typeof undoBtnState === 'function' && undoBtnState()");           // 되돌리기 · 다시 는 교정툴 셈 (쌓인 것이 있을 때만) — 풀린 그때 한 번
      const mode = g("typeof mode !== 'undefined' ? mode : null");
      if(ro && mode && (mode.exp || mode.body)){                                         // 편집권이 풀리면 교정 모드를 끄고 보기 화면으로
        mode.exp = false; mode.body = false;
        g("typeof DOC !== 'undefined' && DOC ? render() : applyEditing()");
      }
    } catch(e){ console.warn("[교정 보기만]", e); }
    finally { busy = false; }
  }
  new MutationObserver(sync).observe(document.body, {attributes: true, attributeFilter: ["class"]});
  new MutationObserver(sync).observe(top, {attributes: true, subtree: true, attributeFilter: ["disabled", "title"]});
  const block = e => { if(isRO() && e.target.closest && e.target.closest(".ne-ro-lock")){ e.preventDefault(); e.stopImmediatePropagation(); } };
  window.addEventListener("click", block, true); window.addEventListener("mousedown", block, true);
  window.addEventListener("keydown", e => {                                                // Ctrl+Z · Y (교정 되돌리기) 도 보기만이면 막음 — 글 칸 · 코멘트 칸 안은 그대로
    if(!isRO() || !(e.ctrlKey || e.metaKey) || !/^[zy]$/i.test(e.key)) return;
    const t = e.target; if(t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    e.preventDefault(); e.stopImmediatePropagation();
  }, true);
  sync();
})();

/* 12/9 [Claude로 맞추기] — '지문 고친 뒤 해설 확인 필요' 띠 (.linkbar, 교정툴 renderLinkbar) 의 안내 글 「AI 로 맞추려면 … Claude Code 에 …」 자리에 단추.
   교정툴 원본 [Claude로 반영] (proofing/tool/app/refresh.py) 과 같은 길 — 저장하지 않음 · 올리지 않음 (12/9 박혜련 결정):
   ① 누르면 이 교정툴의 지금 문항 (ENVS — 저장 안 한 고침 포함) 과 저장 안 한 지문 고침 (ORIG → ENVS, 교정툴 diffPaths · isBodyEditPath) 을
      교정 화면 (부모, app/pages/proofing.html) 에 {ne: "claude-run", 문항, 화면} 으로 보냄 → 부모가 /api/claude-run (server/serve_parts/claude_run.py)
   ② 끝나면 부모가 {ne: "claude-apply", 제안} 을 보냄 → 여기서 교정툴 함수로 **저장 안 한 고침** 으로 넣음 (checkpoint = 되돌리기 한 번 · setPath · EDITS ·
      saveDraft · render — 사람이 친 고침과 같은 기록 꼴, by "claude" → 여백 메모 머리 '<이름> · Claude' · 저장하면 _report.edits 에도 by claude 로 남음)
      → {ne: "claude-applied", 넣음, 못넣음} 으로 답함. 그 사이 사람이 같은 칸을 고쳤으면 그 칸은 넣지 않음
   서버가 못 하는 곳 (Render · 사내망 서버 · 다른 PC 화면 · claude 없음 — GET /api/claude-run?check=1) 이면 단추 없이 안내 글 그대로.
   교정툴 원본 (answer_key_viewer.html) 은 고치지 않음 — 띠는 다시 그려질 때마다 innerHTML 을 새로 쓰므로 그때마다 다시 넣음. [표시 지우기] 는 그대로 사람이 */
(() => {
  const me = document.currentScript; if(!me) return;
  if(new URLSearchParams(location.search).get("panel") !== "1" || window.parent === window) return;
  const SITE = new URL(me.src).origin;
  let ok = false, running = null;                                         // running = 지금 Claude 가 맞추는 문항 (부모가 알려 줌)
  const label = b => running ? (running === b.dataset.neItem ? "Claude 가 맞추는 중…" : "Claude로 맞추기") : "Claude로 맞추기";
  function put(){
    if(!ok) return;
    for(const s of document.querySelectorAll(".linkbar span.muted:not([data-ne-claude])")){
      const m = s.textContent.match(/Claude Code 에 「(.+?)번 지문/); if(!m) continue;
      s.dataset.neClaude = "1"; s.hidden = true;
      const b = document.createElement("button"); b.type = "button"; b.className = "btn ne-claude-run"; b.dataset.neItem = m[1];
      b.title = `이 PC 의 Claude Code (회사 계정) 가 ${m[1]}번 해석 · 해설 · 유형 블록 · 오답 분석을 고친 지문 (저장 전 포함) 에 맞춰 고칠 안을 만들어요 — 저장 안 한 고침으로 들어가니 보고 [저장] 해 주세요. 구문 해설 · 정답은 안 바꿔요`;
      b.textContent = label(b); b.disabled = !!running;
      s.before(b);
    }
  }
  function sync(){ for(const b of document.querySelectorAll(".ne-claude-run")){ b.textContent = label(b); b.disabled = !!running; } }
  let queued = false;
  new MutationObserver(() => { if(queued) return; queued = true; requestAnimationFrame(() => { queued = false; put(); }); }).observe(document.body, {childList: true, subtree: true});
  /* 누름은 mousedown 에서 받음 — 지문 칸에서 막 고친 뒤 단추를 누르면 칸을 벗어나며 (blur) 교정툴이 고침을 담고 띠를 다시 그려
     단추가 바뀌어 click 이 안 옴 (12/9 시험). 교정툴이 칸을 벗어날 때 (focusout) 고침을 담은 뒤 보냄 — 한글 조합 중이면 교정툴이 0.4초까지 기다려서 0.45초 뒤.
     키보드 (Enter · Space) 는 click (detail 0) 으로 */
  const g = name => { try { return (0, eval)(name); } catch(e){ return undefined; } };   // 교정툴의 let · const (ENVS · EDITS · clone …) 는 window 에 안 붙어 전역 이름으로 읽음
  const T = () => g("({ENVS, ORIG, EDITS, EDIT_RO, FILE, WHO, MYCOLOR, envOf, getPath, setPath, clone, qlabel, diffPaths, isBodyEditPath, checkpoint, saveDraft, render})");
  function screen(item){                                                  // 지금 문항 (저장 전 그대로) + 저장 안 한 지문 고침
    const t = T(); if(!t || !t.ENVS) return null;
    const ei = t.envOf(parseInt(item, 10)); if(ei < 0) return null;
    const env = t.clone(t.ENVS[ei]), orig = t.ORIG[ei] || {};
    const changes = t.diffPaths(orig, t.ENVS[ei]).filter(c => t.isBodyEditPath(c.path) && typeof c.before === "string" && typeof c.after === "string");
    return {파일: t.FILE, 봉투: env, 지문고침: changes.map(c => ({경로: c.path, 전: c.before, 후: c.after}))};
  }
  const send = (b, wait) => setTimeout(() => window.parent.postMessage({ne: "claude-run", 문항: b.dataset.neItem, 화면: screen(b.dataset.neItem)}, SITE), wait);
  window.addEventListener("mousedown", e => {
    const b = e.button === 0 && e.target.closest && e.target.closest(".ne-claude-run"); if(!b || b.disabled) return;
    send(b, 450);
  }, true);
  window.addEventListener("click", e => {
    const b = e.target.closest && e.target.closest(".ne-claude-run"); if(!b) return;
    e.preventDefault(); e.stopPropagation();
    if(e.detail === 0 && !b.disabled) send(b, 0);
  }, true);
  /* ② Claude 안 → 저장 안 한 고침. 기록 꼴 · 열쇠 (env|경로 JSON) 는 교정툴 commitField 와 같음 → 칸 '고침' 표시 · 여백 메모 · 되돌리기 · [저장] 이 그대로 */
  function apply(d){
    const t = T(), done = [], skip = [];
    if(!t || !t.ENVS) return {오류: "교정툴이 아직 문항을 읽지 않았어요"};
    if(t.EDIT_RO) return {오류: "보기만이에요 (편집권 없음) — 넣지 않았어요. 위쪽 [편집하기] 뒤 다시 눌러 주세요"};
    if(d.파일 && t.FILE !== d.파일) return {오류: "교정툴이 다른 회를 열고 있어 넣지 않았어요"};
    const ei = t.envOf(parseInt(d.문항, 10)), env = t.ENVS[ei]; if(!env) return {오류: `${d.문항}번 문항을 찾지 못했어요`};
    const todo = (d.제안 || []).filter(c => {
      if(JSON.stringify(t.getPath(env, c.경로) ?? null) === JSON.stringify(c.전 ?? null)) return true;
      skip.push({칸: c.칸, 이유: "Claude 가 도는 사이 이 칸을 고쳐서 넣지 않았어요"}); return false;
    });
    if(!todo.length) return {넣음: done, 못넣음: skip};
    t.checkpoint(ei, "Claude 맞춤");                                       // 되돌리기 한 번에 Claude 고침 모두
    const at = new Date().toISOString(), E = t.EDITS;
    for(const c of todo){
      const after = t.clone(c.후), key = ei + "|" + JSON.stringify(c.경로), prev = E.find(x => x.key === key);
      t.setPath(env, c.경로, after);
      if(prev){ prev.after = after; prev.at = at; prev.by = "claude"; if(JSON.stringify(prev.before) === JSON.stringify(after)) E.splice(E.indexOf(prev), 1); }   // 저장 전에 사람이 고친 칸 — '전' 은 처음 것 그대로
      else E.push({key, env: ei, q: t.qlabel(env), path: c.경로, before: t.clone(c.전), after, at, who: t.WHO, color: t.MYCOLOR, by: "claude"});
      done.push({칸: c.칸});
    }
    t.saveDraft(); t.render();
    const card = document.querySelectorAll("main section.card")[ei];
    if(card){ card.scrollIntoView({block: "start"}); card.classList.remove("flash"); void card.offsetWidth; card.classList.add("flash"); }
    return {넣음: done, 못넣음: skip};
  }
  window.addEventListener("message", e => {                               // 부모 → {ne: "claude-run-state", 도는중, 문항} · {ne: "claude-apply", id, 문항, 파일, 제안}
    if(e.origin !== SITE || e.source !== window.parent || !e.data) return;
    if(e.data.ne === "claude-run-state"){ running = e.data.도는중 ? String(e.data.문항 || "") : null; sync(); }
    if(e.data.ne === "claude-apply"){
      let r; try { r = apply(e.data); } catch(err){ r = {오류: "교정툴에 넣지 못했어요: " + err.message}; }
      window.parent.postMessage({ne: "claude-applied", id: e.data.id, ...r}, SITE);
    }
  });
  fetch(SITE + "/api/claude-run?check=1", {cache: "no-store"}).then(r => r.json()).then(j => { ok = !!(j && j.되나); put(); }).catch(() => {});
})();

/* 12/9 지난 교정 문항 고르기 (#showOldQ) — [보고 있는 문항 / 전체 문항] 만 남김.
   번호 하나를 골라도 거르는 건 '지난 교정' 표시뿐이고 (코멘트 · 이번 교 고침은 그대로) 그 문항으로 가지도 않아 "안 바뀐다" 로 보였음.
   교정툴이 파일을 열 때마다 번호 목록을 다시 채우므로 (fillOldScope) 그때마다 번호 항목을 뺌. 골라 둔 번호가 있었으면 '보고 있는 문항' 으로 */
(() => {
  const sel = document.getElementById("showOldQ"); if(!sel) return;
  const trim = () => {
    const extra = [...sel.options].filter(o => o.value !== "view" && o.value !== "all"); if(!extra.length) return;
    const was = sel.value; extra.forEach(o => o.remove());
    if(was !== "view" && was !== "all"){ sel.value = "view"; sel.dispatchEvent(new Event("change")); }
  };
  new MutationObserver(trim).observe(sel, {childList: true});
  trim();
})();

(async () => {
  const me = document.currentScript, params = new URL(me.src), SITE = params.origin;
  const len = p => SITE + encodeURI(p);
  const json = p => fetch(len(p), {cache: "no-store"}).then(r => { if(!r.ok) throw new Error(`${p} ${r.status}`); return r.json(); });
  const msg = m => console.warn("[조판 디자인]", m);
  try {
    // 1) 엔진 스타일 읽기 (조판 화면과 같은 파일)
    await new Promise((ok, no) => { const s = document.createElement("script"); s.src = len("/editor/엔진/style.js"); s.onload = ok; s.onerror = () => no(new Error("엔진 style.js 를 못 읽음")); document.head.appendChild(s); });
    const NB = window.NB;

    // 2) 권 → 포맷 → 시리즈 → 서체 세트 (typeset.html 과 같은 셈)
    const bookName = params.searchParams.get("book") || (await json("/원고/목록.json")).권[0];
    const K = await json(`/원고/권_${bookName}.json`);
    const formats = (await json("/포맷/목록.json")).포맷;
    let series = K.포맷; for(let f = formats.find(x => x.id === K.포맷); f && f.물려받는곳;){ series = f.물려받는곳; f = formats.find(x => x.id === series); }
    const mergedDir = `/editor/포맷/${series}/권_${K.포맷}/`;
    const set = params.searchParams.get("set") || (await json(mergedDir + "세트.json")).고른세트;
    const base = len(`${mergedDir}세트_${set}/`);
    const isSplit = await fetch(len(`${mergedDir}본문/출처.json`), {method: "HEAD"}).then(r => r.ok).catch(() => false);   // 덩어리 (본문 · 해설) 로 나뉜 포맷

    // 3) 서체 세트 fonts.css — 영어 · 원문자만 크기를 바꿔 섞을 때 쓸 서체 파일 자리
    const fontText = await fetch(base + "fonts.css").then(r => r.text());
    const file = {};                                                    // family → 범위 없는 첫 서체 파일 (그 서체의 바탕)
    for(const m of fontText.matchAll(/@font-face\s*\{([^}]*)\}/g)){
      const b = m[1], fam = (b.match(/font-family:\s*"([^"]+)"/) || [])[1], src = (b.match(/url\("?([^")]+)"?\)/) || [])[1];
      if(fam && src && !/unicode-range/.test(b) && !file[fam]) file[fam] = new URL(src, base).href;
    }

    const weights = ["보통", "가늘게", "굵게", "기울임", "굵은기울임"];
    const roleKey = f => { const w = weights.find(x => f.endsWith(" " + x)); return w ? f.slice(0, -w.length - 1) : null; };
    const exists = f => !!file[f] || fontText.includes(`"${f}"`);
    const pairFont = (f, w) => { const r = roleKey(f); return r && exists(`${r} ${w}`) ? `${r} ${w}` : null; };   // 같은 역할의 굵게 · 기울임
    let fontSeq = 0;
    const faces = [];
    /* 섞은 서체: 한글 바탕 서체 + 영어 (다른 크기) + 원문자 (다른 크기). 영어 · 원문자는 size-adjust 로 바탕 크기에 맞춤 (교정툴 시안과 같은 방식) */
    function mixFonts(baseFont, en, orig){
      const nameText = `조판섞음${++fontSeq}`;
      if(en && file[en.font]) faces.push(`@font-face{font-family:"${nameText}";src:url("${file[en.font]}");unicode-range:U+0020-007E,U+00A0-024F,U+2013-2014,U+2018-201D,U+2026;size-adjust:${(en.size / baseFont.size * 100).toFixed(2)}%;}`);
      if(orig && file[orig.font]) faces.push(`@font-face{font-family:"${nameText}";src:url("${file[orig.font]}");unicode-range:U+2460-2473;size-adjust:${(orig.size / baseFont.size * 100).toFixed(2)}%;}`);
      return `"${nameText}","${baseFont.font}"`;
    }
    const val = (a, override = {}) => {                                         // 스타일 하나 → CSS 선언
      const family = override.가족 || `"${a.font}"`;
      return [`font-family:${family}`, `font-size:${a.size}pt`, override.행간 === false ? "" : `line-height:${a.lead}pt`, `letter-spacing:${(a.track / 1000).toFixed(3)}em`,
        override.색 === false || !a.fill ? "" : `color:${a.fill}`, "font-weight:normal", "font-style:normal"].filter(Boolean).join(";");
    };
    const boldText = (sel, a) => {                                         // 안쪽 <b> · <i> 는 같은 역할의 굵게 · 기울임 서체로 (없으면 브라우저 흉내)
      const b = pairFont(a.font, "굵게"), i = pairFont(a.font, "기울임");
      // 12/7 굵기 · 기울임은 그대로 두고 (700 · italic) 브라우저 흉내만 끔 (font-synthesis:none) — 서체 파일 모양 그대로 · 파일을 못 불러도 대신 서체가 굵게 ·
      //      브라우저가 굵은 글로 알아 교정툴 [B] 로 켜고 끄기가 됨 (전엔 font-weight:normal 이라 [B] 를 다시 눌러도 안 꺼지고, 서체를 못 불러오면 굵게 안 보였음)
      return (b ? `${sel} b,${sel} strong{font-family:"${b}";font-weight:700;font-synthesis:none;}` : "") + (i ? `${sel} i,${sel} em{font-family:"${i}";font-style:italic;font-synthesis:none;}` : "");
    };
    /* 12/9 <b> · <i> 안 영어 = 엔진 글 역할 '영어_굵게' · '영어_기울임' 서체 (해설_세트 › 글역할 — Inter 굵게 · 기울임), 한글은 같은 역할의 굵게 · 기울임.
       전엔 boldText 만이라 영어도 한글 서체의 굵게 · 기울임으로 보였음. 영어 서체 파일이 없으면 이 규칙을 안 넣어 boldText 그대로 */
    let SET = null, enB = null, enI = null, famBody = null, famSyn = null, famVocab = null, spacing = null;
    const boldMix = (sel, a) => {
      const koB = pairFont(a.font, "굵게") || a.font, koI = pairFont(a.font, "기울임") || a.font;
      return (enB && file[enB.font] ? `${sel} b,${sel} strong{font-family:${mixFonts({font: koB, size: a.size}, enB, null)};font-weight:700;font-synthesis:none;}` : "")
           + (enI && file[enI.font] ? `${sel} i,${sel} em{font-family:${mixFonts({font: koI, size: a.size}, enI, null)};font-style:italic;font-synthesis:none;}` : "");
    };

    const rule = [];
    const color = n => NB.T.색 && NB.T.색[n] ? NB.color(n) : null;
    async function read(chunkName){ await NB.load(base, isSplit ? `template_${chunkName}.json` : "template.json"); }
    const S = n => { const P = NB.T.단락스타일[n] || NB.T.문자스타일[n]; if(!P){ msg(`스타일 없음: ${n}`); return null; } return NB.attrs(P); };
    const row = (sel, a, override) => { if(a) rule.push(`${sel}{${val(a, override)}}`); };

    // 4) 문제 (본문 덩어리) — 화면 '교재 디자인' (body.dz-q .col.q) + 인쇄 '문제만' (#qbook)
    await read("본문");
    {
      const passage = S("영어 본문"), stem = S("지시문"), num = S("문항 번호"), group = S("묶음 지시문"), groupNo = S("묶음 번호"),
            choiceKo = S("선택지 한글"), choiceEn = S("선택지 영어"), orig = S("원문자"), note = S("주석 영어"), noteKo = S("주석 한글");
      if(passage){
        const passageFamily = mixFonts(passage, null, orig);
        row("body.dz-q .col.q,body.dz-q .col.q p,body.dz-q .col.q .given", passage, {가족: passageFamily}); rule.push(boldText("body.dz-q .col.q p", passage));
        row("#qbook .qpass,#qmeasure .qpass,.qpages .qpass", passage, {가족: passageFamily});
        rule.push(`#qbook,#qmeasure,.qpages{--q-passage:${passageFamily};--q-ink:${passage.fill};}`);
      }
      if(stem){ const family = mixFonts(stem, passage, null); row("body.dz-q .col.q .stem", stem, {가족: family}); row("#qbook .qstem,#qmeasure .qstem,.qpages .qstem", stem, {가족: family}); rule.push(`#qbook,#qmeasure,.qpages{--q-stem:${family};}`); }
      if(num){ row("body.dz-q .col.q .qno", num, {행간: false}); row("#qbook .qstem .no,#qmeasure .qstem .no,.qpages .qstem .no,#qbook .qnumonly,#qmeasure .qnumonly", num, {행간: false}); rule.push(`#qbook,#qmeasure,.qpages{--q-num:"${num.font}";}`); }
      if(group) row("body.dz-q .col.q .stem:has(.qno.set),#qbook .qgroup,#qmeasure .qgroup", group);
      if(groupNo) row("body.dz-q .col.q .qno.set", groupNo, {행간: false});
      if(choiceKo){ const family = mixFonts(choiceKo, choiceEn, orig); row("body.dz-q .col.q .choices,body.dz-q .col.q .ab-head", choiceKo, {가족: family}); row("#qbook .qch,#qmeasure .qch,.qpages .qch", choiceKo, {가족: family}); rule.push(`#qbook,#qmeasure,.qpages{--q-choice:${family};}`); }
      if(note){ const family = mixFonts(noteKo || note, note, null); const baseFont = noteKo || note; row("body.dz-q .col.q .footnote,#qbook .qfn,#qmeasure .qfn", {...baseFont, lead: note.lead}, {가족: family}); }
    }

    // 5) 해설 (해설 덩어리) — 화면 '교재 디자인' (body.dz-a) + 인쇄 '정답·해설만' (body.pm-a)
    await read("해설");
    {
      const bodyText = S("해설 본문"), translation = S("해석"), syntax = S("구문"), syntaxEn = S("구문 영어"), lineNo = S("구문 행 번호"), vocab = S("어휘"), vocabEn = S("어휘 영어"),
            wrongExpl = S("오답 분석 설명"), wrongEn = S("오답 분석 영어"), header = S("해설 문항 머리"), itemNo = S("해설 문항 번호"), type = S("해설 유형 꼬리표"),
            cell = S("해설 칸 제목"), answerTable = S("해설 정답표"), roundNo = S("해설 회 머리 번호"), roundText = S("해설 회 머리 글");
      /* 12/9 해설 세트 (디자인틀 › 해설 › 컴포넌트/해설_세트.json — 조판 엔진 흘림_해설1차.js 가 읽는 값) — 부품 면 색 이름 · 글 역할 (영어 · 굵게 · 기울임) · 간격 (mm).
         없으면 (옛 포맷) 아래는 전과 같게 */
      SET = await json(`${isSplit ? mergedDir + "해설/" : mergedDir}컴포넌트/해설_세트.json`).then(j => j.엔진값 || null).catch(() => null);
      const GR = (SET && SET.글역할) || {};
      const enR = GR.영어 ? S(GR.영어) : null;                               // 엔진 영어 (Inter) — 없으면 '구문 영어'
      enB = GR.영어_굵게 ? S(GR.영어_굵게) : null; enI = GR.영어_기울임 ? S(GR.영어_기울임) : null;
      const en = enR || syntaxEn;
      const cssVars = [];
      const accent = color("해설:강조_주"), tint20 = color("해설:별색_20"), gray = color("해설:회색_70"), ink = color("해설:먹");
      if(accent) cssVars.push(`--sp:${accent}`);
      if(tint20) cssVars.push(`--sp-mark:${tint20}`, `--sp-box:${tint20}`, `--sp-bg:${tint20}`, `--sp-th:${tint20}`);
      if(gray) cssVars.push(`--sp-gray:${gray}`);
      if(ink) cssVars.push(`--sp-ink:${ink}`);
      if(bodyText){ famBody = mixFonts(bodyText, en, null); cssVars.push(`--sp-ko:${famBody}`); }
      if(syntax){ famSyn = mixFonts(syntax, en, null); cssVars.push(`--sp-ko-s:${famSyn}`); }
      if(cssVars.length) rule.push(`body.dz-a,body.pm-a{${cssVars.join(";")}}@media print{body.pm-a{${cssVars.join(";")}}}`);
      const A = s => s.split(",").map(x => `body.dz-a ${x.trim()}`).join(",");
      if(bodyText){ row(A(".col.a,.answers"), bodyText, {가족: "var(--sp-ko)"}); row(A(".col.a .ordtab,.col.a .steptab"), bodyText, {가족: "var(--sp-ko)"}); rule.push(boldText("body.dz-a .col.a", bodyText)); rule.push(boldMix("html.ne-ui body.dz-a .col.a", bodyText)); }
      if(translation) row(A('.col.a [data-path=\'["interpretation"]\']'), translation, {가족: "var(--sp-ko)"});
      if(syntax){ row(A(".col.a .syn"), syntax, {가족: "var(--sp-ko-s)"}); rule.push(boldMix("html.ne-ui body.dz-a .col.a .syn", syntax)); }
      if(lineNo) row(A(".col.a .syn .line"), lineNo, {행간: false, 색: false});
      if(vocab){ famVocab = mixFonts(vocab, enR || vocabEn, null); row(A(".col.a .vocablist"), vocab, {가족: famVocab}); rule.push(boldMix("html.ne-ui body.dz-a .col.a .vocablist", vocab)); }
      if(wrongExpl) row(A(".col.a .oaitem"), wrongExpl, {가족: mixFonts(wrongExpl, wrongEn, null)});
      if(header){ row(A(".col.a .anum,.col.a .anssel"), header, {행간: false}); }
      if(itemNo) row(A(".col.a .anum .n"), itemNo, {행간: false});
      if(type) row(A(".col.a .atype"), type, {행간: false});
      if(cell) row(A(".col.a .pill"), cell, {행간: false});
      if(answerTable) row(A(".answers .ansgrid,.answers .ansgrid > span"), answerTable, {행간: false, 색: false});
      if(itemNo) rule.push(`${A(".answers .ansgrid .n")}{color:${itemNo.fill};}`);
      if(roundNo) row(A(".answers .ttl .rno"), roundNo, {행간: false, 색: false});
      if(roundText) row(A(".answers .ttl .rtitle"), roundText, {행간: false, 색: false});

      /* 12/9 해설 세트 값으로 부품 모양 — 면 색 (이름 → 색.json) · 배경지식 글 · 간격. 웹조판 (html.ne-ui) + 교재 디자인 (body.dz-a) 에서만 */
      if(SET){
        const split = s => { const out = [""]; let depth = 0; for(const c of s){ if(c === "(") depth++; if(c === ")") depth--; if(c === "," && !depth) out.push(""); else out[out.length - 1] += c; } return out; };
        const X = s => split(s).map(x => `html.ne-ui body.dz-a ${x.trim()}`).join(",");   // 맨 바깥 쉼표만 (:is( , ) 안은 그대로)
        const put = (sel, decl) => { if(decl) rule.push(`${X(sel)}{${decl}}`); };
        const named = n => n ? color("해설:" + n) : null;
        const box = SET.배경지식 || {}, label = SET.라벨 || {}, table = SET.표 || {}, oaTable = table.오답표 || {}, ST = SET.스타일 || {};
        // 1) 면 색 — 교정툴은 모두 별색 20% 였음. 엔진 = 배경지식 상자 메인_8 · 오답 표 왼쪽 칸 메인_8 · 오답 이름표 메인_15 (글 메인) · 정답표 메인_10 …
        const bgFace = named(box.면), oaCell = named((oaTable.칸면 || []).find(Boolean)), oaFace = named(label.오답면), oaInk = named(label.오답글), ansFace = named((SET.정답표 || {}).면);
        const line = named(table.선), midLine = named(oaTable.가운데선색), clue = table.단서표 || {}, flow = table.흐름표 || {};
        put(".col.a .bg", bgFace && `background:${bgFace}`);
        put(".col.a .oarow", oaCell && `background:${oaCell}`);
        put(".col.a .pill.oa", [oaFace && `background:${oaFace}`, oaInk && `color:${oaInk}`].filter(Boolean).join(";"));
        put(".answers .ansgrid", ansFace && `background:${ansFace}`);
        put(".col.a .oaitem,.col.a .pill.oa + .oaitem,.col.a .subq + .pill.oa + .oaitem", line && `border-color:${line};border-width:${table.선pt || .25}pt`);
        put(".col.a .oaarrow", midLine && `border-left:${oaTable.가운데선pt || .5}pt dotted ${midLine}`);
        put(".col.a .ordtab th", named(clue.머리면) && `background:${named(clue.머리면)}`);
        put(".col.a .ordtab td:first-child", named(clue.첫열면) && `background:${named(clue.첫열면)}`);
        put(".col.a .flowlab", named(flow["1열면"]) && `background:${named(flow["1열면"])}`);
        // 3) 배경지식 — 제목 · 본문 · 테 라벨 = 엔진 스타일 (해설_세트 › 스타일 › 배경_제목 · 배경_본문 · 배경_라벨문자), 안 여백 · 라벨 크기 = 해설_세트 › 배경지식
        const bgTitle = ST.배경_제목 && S(ST.배경_제목), bgBody = ST.배경_본문 && S(ST.배경_본문), bgLab = ST.배경_라벨문자 && S(ST.배경_라벨문자);
        if(bgTitle){ row(X(".col.a .bg .bgtitle"), bgTitle, {가족: mixFonts(bgTitle, enB || enR || syntaxEn, null)}); if(bgTitle.뒤 != null) put(".col.a .bg .bgtitle", `margin-bottom:${bgTitle.뒤}mm`); }
        if(bgBody){ row(X(".col.a .bg > [data-path]"), bgBody, {가족: mixFonts(bgBody, en, null)}); rule.push(boldMix("html.ne-ui body.dz-a .col.a .bg > [data-path]", bgBody)); }
        if(bgLab){
          const L = box.라벨 || {};
          row(X(".col.a .bg .bglab"), bgLab, {행간: false});
          put(".col.a .bg .bglab", `display:inline-block;box-sizing:border-box;${L.w ? `width:${L.w}mm;padding:0;` : `padding:0 ${(label.안여백 || [])[1] ?? .8}mm;`}height:${L.h || 4}mm;line-height:${L.h || 4}mm;`
            + `text-align:center;white-space:nowrap;vertical-align:baseline;border:${L.선pt || .5}pt solid ${named(L.선) || "currentColor"}`);
        }
        if(box.안여백 != null) put(".col.a .bg", `padding:${box.안여백}mm`);
        // 4) 간격 — 글 종류마다 줄 재기 (서체를 불러온 뒤) 가 필요해 넣은 다음에 (아래 7)
        spacing = {G: SET.간격 || {}, X, kinds: [
          bodyText && famBody && {tail: "div[data-path]", a: bodyText, fam: famBody,                   // 해석 · (문제 해설 = 이름 없는 <div> 안 <p>)
            top: ":is(div[data-path],div:not([class]):has(> p:first-child),p:not(.syn))", bottom: ":is(div[data-path],div:not([class]):has(> p:last-child),p:not(.syn),.shown)", zero: "div[data-path],div:not([class]),p:not(.syn)"},
          syntax && famSyn && {tail: ".syn", a: syntax, fam: famSyn},
          vocab && famVocab && {tail: ".vocablist", a: vocab, fam: famVocab}].filter(Boolean)};
      }
    }

    // 6) 넣기 — 교정툴 시안 CSS 뒤에 (같은 선택자면 뒤가 이김)
    const frame = document.createElement("style"); frame.id = "typeset-design";
    frame.textContent = `/* 조판 디자인 — ${K.교재명 || bookName} · 포맷 ${K.포맷} · 세트 ${set} (웹조판 ${SITE}) */\n` + faces.join("\n") + "\n" + rule.join("\n");
    document.head.appendChild(frame);

    // 7) 12/9 간격 — 해설_세트 › 간격 (mm, 글자 기준: 글 위 = 첫 줄 대문자 윗선 · 글 아래 = 끝 줄 기준선 · 머리 = 머리 선 · 라벨 · 표 · 상자 = 면 · 선 바깥).
    //    CSS 여백은 줄 상자 끝부터라 글 종류마다 '줄 위 → 기준선' · '기준선 → 줄 아래' 를 브라우저에서 재어 뺌 (서체 · 크기 · 행간이 바뀌어도 따라감). 남는 차이 ~0.5 mm
    if(spacing){
      try {
        const {G, X, kinds} = spacing, PT = 25.4 / 72, PX = 25.4 / 96, out = [];
        const mm = v => `${Math.max(0, v).toFixed(2)}mm`;
        async function lineBox(fam, a){                                 // 한 줄 상자: b = 줄 위 → 기준선, d = 기준선 → 줄 아래 (mm)
          await Promise.race([document.fonts.load(`${a.size}pt ${fam}`, "가Ag").catch(() => null), new Promise(r => setTimeout(r, 3000))]);
          const d = document.createElement("div"), m = document.createElement("span");
          // 10배로 재고 나눔 — 1배로 재면 기준선이 px 로 반올림돼 0.2 mm 까지 틀림 (교정툴 카드는 zoom 1.25 · 배율도 있음)
          d.style.cssText = `position:absolute;left:-100000px;top:0;visibility:hidden;white-space:nowrap;font-family:${fam};font-size:${a.size * 10}pt;line-height:${a.lead * 10}pt;letter-spacing:0`;
          d.textContent = "가Ag"; m.style.cssText = "display:inline-block;width:0;height:0;vertical-align:baseline"; d.appendChild(m);
          document.body.appendChild(d);
          const r = d.getBoundingClientRect(), b = (m.getBoundingClientRect().top - r.top) * PX / 10, h = r.height * PX / 10; d.remove();
          return {b, d: h - b};
        }
        const has = k => G[k] != null;
        if(has("머리>라벨")) out.push(`${X(".col.a .ahead")}{margin-bottom:${G["머리>라벨"]}mm}`);
        const after = [".oaitem"];                                         // 이름표 아래 여백 (교정툴 .8 mm) 을 0 으로 할 뒤 요소 — 여기서 간격을 주는 것만 (나머지는 교정툴 그대로)
        if(has("라벨>표")) out.push(`${X(".col.a .pill.oa + .oaitem")}{margin-top:${G["라벨>표"]}mm}`);
        if(has("표>라벨")) out.push(`${X(".col.a .oaitem + .pill")}{margin-top:${G["표>라벨"]}mm}`);
        if(has("상자>라벨")) out.push(`${X(".col.a .bg + .pill")}{margin-top:${G["상자>라벨"]}mm}`);
        for(const k of kinds){
          const {b, d} = await lineBox(k.fam, k.a), cap = ((NB.F[k.a.font] || {}).캡높이 || 0.7) * k.a.size * PT, top = b - cap;   // top = 줄 위 → 대문자 윗선
          (spacing.잰값 = spacing.잰값 || []).push({글: k.tail, 기준선: +b.toFixed(2), 아래: +d.toFixed(2), 캡: +cap.toFixed(2)});
          const T = k.top || k.tail, B = k.bottom || k.tail;
          if(has("라벨>글")){ out.push(`${X(`.col.a > .pill + ${T}`)}{margin-top:${mm(G["라벨>글"] - top)}}`); after.push(k.zero || k.tail); }
          if(has("표>글")) out.push(`${X(`.col.a > .oaitem + ${T}`)}{margin-top:${mm(G["표>글"] - top)}}`);
          if(has("상자>글")) out.push(`${X(`.col.a > .bg + ${T}`)}{margin-top:${mm(G["상자>글"] - top)}}`);
          if(has("글>라벨")) out.push(`${X(`.col.a > ${B} + .pill`)}{margin-top:${mm(G["글>라벨"] - d)}}`);
          if(has("글>상자")) out.push(`${X(`.col.a > ${B} + .pill.bgpill + .bg,.col.a > ${B} + .vadd + .pill.bgpill + .bg`)}{margin-top:${mm(G["글>상자"] - d)}}`);   // 어휘 뒤엔 숨은 어휘 더하기 칸 (.vadd)
        }
        // 문제 해설 칸이 표 (순서 · 삽입 표) 로 시작 · 끝나면 라벨>표 · 표>라벨
        const tab = ":is(table,.ordtab,.steptab)";
        if(has("라벨>표")) out.push(`${X(`.col.a > .pill + div:not([class]):has(> ${tab}:first-child)`)}{margin-top:${G["라벨>표"]}mm}`, `${X(`.col.a div:not([class]) > ${tab}:first-child`)}{margin-top:0}`);
        // 형제 여백은 겹쳐 (큰 쪽) — 이름표 아래를 0 으로 해야 위 값이 그대로. (:has 안에 :has 를 못 써서 문제 해설 칸 = 이름 없는 div 통째로 · 그 밖의 꼴은 교정툴 .8 mm 그대로 둠)
        out.push(`${X(`.col.a > .pill:has(+ :is(${after.join(",")}))`)}{margin-bottom:0}`, `${X(".col.a > .pill + div:not([class])")}{margin-top:.8mm}`);
        if(has("표>라벨")) out.push(`${X(`.col.a > div:not([class]):has(> ${tab}:last-child) + .pill`)}{margin-top:${G["표>라벨"]}mm}`, `${X(`.col.a div:not([class]) > ${tab}:last-child`)}{margin-bottom:0}`);
        frame.textContent += "\n/* 간격 — 해설_세트 */\n" + out.join("\n");
      } catch(e){ msg("간격을 못 맞춤 (교정툴 시안 간격 그대로): " + e.message); }
    }
    window.typesetDesign = {권: bookName, 포맷: K.포맷, 세트: set, 서체: base + "fonts.css", 간격: spacing && spacing.잰값};
    document.dispatchEvent(new CustomEvent("조판디자인", {detail: window.typesetDesign}));
  } catch(e){ msg("조판 디자인을 못 읽어 교정툴 시안 그대로 둡니다: " + e.message); }
})();
