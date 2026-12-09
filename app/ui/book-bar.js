/* 책 띠 (2026-11-17) — 교재 조판 안 공통: 경로 (교재 조판 › 시험 대비 › 수능 › 수능 SYNC › 책). 탭은 뺌 (사용자 — 교재 설정은 조판 화면 설정 판의 '교재 시스템' 링크로) · 책 이름을 누르면 조판.
   책 = 주소 ?book= (없으면 원고/목록.json 맨 앞). 경로는 포맷/분류표.json 에서 그 권 id 를 찾아 그림. 조판 탭은 마지막에 보던 회 · 문항으로 (localStorage '조판위치:<권>').
   window.책 = Promise {권, K (권 설정), 포맷 (?format= · localStorage '포맷:<권>' 로 보기 바꿈), 시리즈, 원본, 폴더 = 합친 ('포맷/<시리즈>/권_<포맷>/' — 만든 파일), 경로} — 화면들이 책 · 포맷 자리를 여기서 얻음 (책 이름 · 경로를 화면 코드에 박지 않음)
   쓰는 법: <nav class="책띠" data-on="조판|검수|설정"></nav> (조판 = 책 이름을 글로, 나머지 = 책 이름이 조판 링크) + <script src="ui/book-bar.js"></script> (header.js 다음, 화면 스크립트 앞) */
(function(){
  const q = new URLSearchParams(location.search), esc = t => String(t ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const J = u => fetch(u, {cache: "no-store"}).then(r => r.ok ? r.json() : null);
  const keyName = book => "조판위치:" + book;
  window.typesetPos = {
    읽기: book => { try { return JSON.parse(localStorage.getItem(keyName(book)) || "{}"); } catch(e){ return {}; } },
    쓰기: (book, v) => { try { localStorage.setItem(keyName(book), JSON.stringify({...window.typesetPos.읽기(book), ...v})); } catch(e){} },
  };
  window.bookInfo = (async () => {
    const book = q.get("book") || ((await J("../원고/목록.json")) || {권: []}).권[0];
    const [K, F, category] = await Promise.all([J(`../원고/권_${book}.json`), J("../포맷/목록.json"), J("../포맷/분류표.json")]);
    const defaultFormat = K.포맷;
    let views = q.get("format"); try { localStorage.removeItem("포맷:" + book); } catch(e){}   // 비교 보기 = 주소 ?format= 만 (디자인틀 고르기 칸 뺌 2026-11-18 — 예전에 고른 값은 지움)
    if(views && (F.포맷 || []).some(x => x.id === views)) K.포맷 = views;
    const fmt = (F.포맷 || []).find(x => x.id === K.포맷) || {};
    let series = K.포맷; for(let f = fmt; f && f.물려받는곳;) { series = f.물려받는곳; f = (F.포맷 || []).find(x => x.id === series); }   // 맨 위 시리즈 (만든 파일 자리)
    let trail = null;
    for(const [branch, o] of Object.entries(category.영어 || {})) for(const [cell, v] of Object.entries(o || {})) for(const [n, s] of Object.entries((v && v.시리즈) || {})){
      if(n.startsWith("_")) continue;
      for(const b of s.권 || []) if(b.권 === book) trail = {갈래: branch, 칸: cell, 시리즈: n, 이름: b.이름};
    }
    const markText = trail && trail.이름.split(" ")[0] === (trail.시리즈 || "").split(" ")[0] ? `${trail.시리즈} ${trail.이름.split(" ").slice(1).join(" ")}` : (trail || {}).이름;   // '수능 SYNC' + '수능 파이널 독해' → '수능 SYNC 파이널 독해'
    return {권: book, K, 기본포맷: defaultFormat, 표시: markText || K.교재명 || book, 포맷: K.포맷, 포맷들: (F.포맷 || []).filter(x => x.갈래 === "권"), 시리즈: series, 원본: `포맷/${series}/`, 폴더: `포맷/${series}/권_${K.포맷}/`, 합친: `포맷/${series}/권_${K.포맷}/`, 경로: trail || {이름: K.교재명 || book}};   // 폴더 = 그 포맷의 세트 · 서체 (만든 파일, 2026-11-17 포맷마다 따로) · 원본 = 시리즈 원본 폴더 (../ 붙여 읽음)
  })();
  window.bookInfo.then(B => {
    const place = window.typesetPos.읽기(B.권), P = B.경로, fieldUrl = P.칸 ? `series.html?field=${encodeURIComponent(P.칸)}` : "books.html";
    const typeset = `book-editor.html?book=${encodeURIComponent(B.권)}${place.회 ? `&round=${place.회}` : ""}${place.문항 ? `&item=${place.문항}` : ""}`;   // 마지막에 보던 회 · 문항
    for(const n of document.querySelectorAll("nav.book-band")){
      const here = n.dataset.on === "조판";
      n.setAttribute("aria-label", "교재");
      n.innerHTML = `<div class="in"><div class="path"><a href="books.html">교재 조판</a>${P.갈래 ? `<span>›</span><a href="books.html">${esc(P.갈래)}</a><span>›</span><a href="${fieldUrl}">${esc(P.칸)}</a><span>›</span><a href="${fieldUrl}">${esc(P.시리즈)}</a>` : ""}<span>›</span>${here ? `<b>${esc(P.이름)}</b>` : `<a class="book-name" href="${typeset}" title="조판으로">${esc(P.이름)}</a>`}</div></div>`;
    }
  }).catch(e => console.error("책 띠", e));
})();
