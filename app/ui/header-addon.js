/* 머리 덧붙이기 (2026-12-01, dev-hr — 루트 감싸는 층). 명진님 편집기/ui/header.js 는 고치지 않고, 그것이 만든 머리 뒤에 덧붙임.
   - GNB 1depth '관리' (사용자 · 권한 / 활동 기록 / 설정) — PM/팀장 · 최고관리자만 (시연: 이름 칩 역할 '관리자')
   - 이름 칩 차림엔 개인 것만: 내 계정 · 로그아웃 (관리자 설정 링크는 관리 › 설정으로 옮겼으니 뺌)
   명진님 화면 (/editor/*.html) 에는 server/render.py 가 이 파일을 끼워 넣고, 우리 화면 (app/pages/) 은 직접 부름. header.js 다음에 불러야 함 */
(function(){
  const h = document.querySelector("header.head"), me = window.currentUser || {};
  if(!h || h.dataset.extra) return;
  h.dataset.extra = "1";
  const nav = h.querySelector("nav");
  // 12/7 활동 기록 — 이름을 고른 사람이면 /api/ POST (JSON) 마다 _누가 를 실어 보냄 → 서버가 '누가' 를 남김 (server/serve_parts/activity.py).
  // 창구마다 화면 코드를 고치지 않으려고 fetch 한 곳에서. '_' 로 시작하는 칸은 서버가 저장하지 않음 (편집저장 등)
  if(me.이름 && !me.선택안함){
    const original = window.fetch.bind(window);
    window.fetch = (u, o) => {
      try {
        const p = new URL(typeof u === "string" ? u : u.url, location.href).pathname;
        if(p.startsWith("/api/") && o && String(o.method || "GET").toUpperCase() === "POST" && typeof o.body === "string"){
          const q = JSON.parse(o.body || "{}");
          if(q && typeof q === "object" && !Array.isArray(q) && !q._누가) o = {...o, body: JSON.stringify({...q, _누가: me.이름})};
        }
      } catch(e){}
      return original(u, o);
    };
  }
  // 12/7 원고 넣기 확인 — 원고 넣기 (/api/ms-import, 원고팀 새 형식) 를 보내기 전에 서버에 미리 물어봄 (serve_parts/api.py '미리').
  // · 다시 넣기 (이미 원고가 있는 회) = PM (관리자) 만 — 아니면 막고 안내
  // · 다시 넣기면 '고친 곳 N개가 원고에서 빠지고 기록만 남아요' 확인 · 파일 회차가 지금 보는 회와 다르면 확인
  // 조판 화면 (book-editor.html) 코드는 안 고치고 fetch 한 곳에서
  // 12/10 확인은 window.confirm 대신 작은 확인 창 (neDialog) — PM 이 다시 넣을 때 '교정 기록 비우기' 체크 상자 (기본 해제)를 넣으려고.
  // 창 꼴 = 관리 › 사용자 추가 창 (ne.css .cover · .modal, admin.css .check 꼴). Esc 취소 · Enter 확인 · Tab 은 창 안에서만 돎 · 닫으면 원래 자리로 초점
  window.neDialog = ({제목 = "확인", 글 = "", 체크 = "", 확인만 = false, 확인글 = "확인"} = {}) => new Promise(done => {
    const back = document.activeElement, cover = document.createElement("div");
    const escT = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
    cover.className = "cover"; cover.id = "ne-dialog";
    cover.innerHTML = `<div class="modal" role="${확인만 ? "alertdialog" : "dialog"}" aria-modal="true" aria-labelledby="ne-dialog-title" aria-describedby="ne-dialog-text">`
      + `<div class="modal-head"><h2 id="ne-dialog-title">${escT(제목)}</h2></div>`
      + `<div class="modal-body"><p id="ne-dialog-text" style="margin:0;white-space:pre-line;line-height:1.65;font-size:15px">${escT(글)}</p>`
      + (체크 ? `<label class="check" style="display:flex;align-items:flex-start;gap:10px;font-size:15px;margin-top:18px;cursor:pointer"><input type="checkbox" id="ne-dialog-check" style="width:18px;height:18px;margin-top:2px;flex:none;accent-color:var(--먹)"><span>${escT(체크)}</span></label>` : "")
      + `</div><div class="modal-foot">${확인만 ? "" : '<button class="btn" type="button" data-no>취소</button>'}<button class="btn ink" type="button" data-yes>${escT(확인글)}</button></div></div>`;
    document.body.appendChild(cover);
    const box = cover.querySelector(".modal"), chk = cover.querySelector("#ne-dialog-check");
    const close = ok => { document.removeEventListener("keydown", key, true); cover.remove(); try { back && back.focus && back.focus(); } catch(e){} done({확인: ok, 체크: !!(ok && chk && chk.checked)}); };
    const key = e => {
      if(e.key === "Escape"){ e.preventDefault(); e.stopPropagation(); close(false); }
      else if(e.key === "Enter" && !(e.target && e.target.matches && e.target.matches("[data-no]"))){ e.preventDefault(); e.stopPropagation(); close(true); }
      else if(e.key === "Tab"){                                              // 초점 가두기
        const f = [...box.querySelectorAll("button, input")], i = f.indexOf(document.activeElement);
        e.preventDefault(); f[(i + (e.shiftKey ? -1 : 1) + f.length) % f.length].focus();
      }
    };
    document.addEventListener("keydown", key, true);
    cover.querySelector("[data-yes]").onclick = () => close(true);
    if(!확인만) cover.querySelector("[data-no]").onclick = () => close(false);
    cover.onclick = e => { if(e.target === cover) close(false); };
    cover.querySelector("[data-yes]").focus();
  });
  {
    const original2 = window.fetch.bind(window);
    const fake = j => Promise.resolve(new Response(JSON.stringify(j), {headers: {"Content-Type": "application/json; charset=utf-8"}}));
    window.fetch = async (u, o) => {
      try {
        const p = decodeURIComponent(new URL(typeof u === "string" ? u : u.url, location.href).pathname);
        if(p === "/api/ms-import" && o && typeof o.body === "string"){
          const q = JSON.parse(o.body || "{}");
          if(q && q.새형식 && !q.미리 && !q.확인){
            const m = await original2(u, {...o, body: JSON.stringify({...q, 미리: true})}).then(r => r.json()).catch(() => null);
            if(m && m.미리){
              const params = new URLSearchParams(location.search);
              const screenRound = +((typeof S !== "undefined" && S && S.회) || params.get("round") || params.get("회") || 0);   // S = 조판 화면 상태 (지금 회)
              const msg = [];
              if(screenRound && screenRound !== +m.회) msg.push(`이 원고 파일은 ${m.회차} (${+m.회}회) 예요. 지금 보고 있는 회는 ${screenRound}회예요 — ${+m.회}회로 들어가요.`);
              if(m.다시){
                if(!m.관리자) return fake({오류: `${+m.회}회에는 이미 원고가 있어요. 원고 다시 넣기는 PM (관리자) 만 할 수 있어요 — PM 에게 부탁해 주세요.`});
                msg.push(`${+m.회}회에는 이미 원고 (v${m.버전 || 1}) 가 있어요. 새 원고로 바꾸면 v${(m.버전 || 1) + 1} 이 돼요.`);
                if(m.고친수) msg.push(`지금 원고에 고친 곳 ${m.고친수}개 (${(m.고친문항 || []).slice(0, 8).map(n => n + "번").join(", ")}${(m.고친문항 || []).length > 8 ? " …" : ""})`
                  + (m.반영교정 ? ` · 반영된 교정 ${m.반영교정}건` : "") + `이 있어요.\n새 원고로 바꾸면 이 고침은 원고에서 빠지고 기록 (보관) 만 남아요.`);
              }
              // 12/10 PM 이 다시 넣을 때만 '교정 기록 비우기' (교정 목록 · 팀원 진행 · 교정툴 지난 교정 메모 · 코멘트 — 서버가 보관한 뒤 비움, 단계는 그대로)
              const k = m.기록있음 || {}, 메모 = (k.메모 || 0) + (k.코멘트 || 0);
              const 체크 = m.다시 && m.관리자 && (k.교정 || k.팀원 || 메모) ? `교정 기록 비우기 (교정 ${k.교정 || 0} · 팀원 ${k.팀원 || 0} · 메모 ${메모} — 옛 기록은 보관돼요)` : "";
              let clear = false;
              if(msg.length){
                const a = await window.neDialog({제목: m.다시 ? "원고 다시 넣기" : "원고 넣기", 글: msg.join("\n\n") + "\n\n계속할까요?", 체크});
                if(!a.확인) return fake({오류: "원고 넣기를 취소했어요"});
                clear = a.체크;
              }
              o = {...o, body: JSON.stringify({...q, 확인: true, ...(clear ? {기록비우기: true} : {})})};
            }
          }
        }
      } catch(e){}
      return original2(u, o);
    };
  }
  // 12/7 동시 접속 (함께 보는 사람 동그라미 — 알림 종 왼쪽) 숨김 (사용자 요청). header.js 는 안 고침 — 보는 중 기록 (/api/collab '함께') 은 그대로 돌고 화면에만 안 보임. 다시 보이려면 true
  const SHOW_TOGETHER = true;                                              // 12/8 다시 켬 (시연 사람 뺌 · 내 동그라미 · 숨은 탭 멈춤 · 닫으면 바로 빠짐)
  const togetherEl = h.querySelector("#together");
  if(togetherEl && !SHOW_TOGETHER) togetherEl.style.display = "none";
  // 12/8 [내 작업] 옆 할 일 수 숨김 — 역할을 안 보고 메모 + 확정을 세서 편집자에게도 남의 메모 · PM 확정 대기가 잡힘. header.js 셈 · /api/inspect 는 그대로 (hidden 만 바꿔서 이 display 는 안 풀림). 다시 보이려면 true
  const SHOW_TODO_COUNT = false;
  const todoCountEl = h.querySelector("#todo-count");
  if(todoCountEl && !SHOW_TODO_COUNT) todoCountEl.style.display = "none";
  const SHOW_PROOF = false;                                               // 12/2 일단 숨김 — 다시 보이려면 true (주소 /proofing 은 그대로 열림)
  if(nav && SHOW_PROOF){                                                  // GNB '교정' — 모두 (12/2, header.js 대신 여기서 — web/proofing.html)
    const a = document.createElement("a");
    a.href = "/proofing"; a.textContent = "교정";
    if(h.dataset.on === "교정"){ a.className = "on"; a.setAttribute("aria-current", "page"); }
    nav.appendChild(a);
  }
  if(nav && me.역할 === "관리자"){
    const a = document.createElement("a");
    a.href = "/admin/users"; a.textContent = "관리";
    if(h.dataset.on === "관리"){ a.className = "on"; a.setAttribute("aria-current", "page"); }
    nav.appendChild(a);
  }
  // 교정 = 책 안 3depth (12/2) — 교재 상세 '조판 열기' 위 (12/7 맨 위로) · 내 작업 책 카드 '검수' 옆에 [교정] 단추. 두 화면 다 다시 그려지므로 지켜보며 끼움
  const proofBtn = () => {
    for(const row of document.querySelectorAll(".shortcuts")){                // series.html 교재 상세
      const typeset = row.querySelector('a[href^="book-editor.html"]');
      if(!typeset || row.querySelector("[data-proof]")) continue;
      const book = new URL(typeset.href).searchParams.get("book"), a = document.createElement("a");
      a.className = "btn large"; a.dataset.proof = ""; a.href = "/proofing?book=" + encodeURIComponent(book);
      a.innerHTML = "교정 열기" + (typeset.querySelector("svg") ? typeset.querySelector("svg").outerHTML : "");
      typeset.before(a);                                                  // 12/7 교정을 맨 위로
    }
    for(const row of document.querySelectorAll(".btns")){                // my-work.html 책 카드
      const inspect = row.querySelector('a[href^="my-work.html?book="]');
      if(!inspect || row.querySelector("[data-proof]")) continue;
      const a = document.createElement("a");
      a.className = "btn"; a.dataset.proof = ""; a.textContent = "교정";
      a.href = "/proofing?book=" + encodeURIComponent(new URL(inspect.href).searchParams.get("book"));
      inspect.after(a);
    }
  };
  proofBtn();
  new MutationObserver(proofBtn).observe(document.body, {childList: true, subtree: true});

  // 책 안 탭 (12/7) — 책 띠 오른쪽 [교정 · 조판 · 교재 시스템]. 그 책에서의 역할마다 보이는 탭 · 처음 열리는 탭이 다름.
  // 처음 열리는 탭 = 내 작업 책 카드 (이어서 …) · 교재 상세 (… 열기) · 책 띠의 책 이름. 탭은 11/17 에 뺐던 것 — 명진님 book-bar.js 는 안 고치고 여기서 끼움.
  // 지금은 숨김: 교정툴이 책별 조판 원고를 읽기 전에는 탭이 '이 책의 교정' 으로 오해됨 → 위 교정 단추로만 들어감. 보이려면 true
  const SHOW_BOOK_TABS = true;                                                // 12/7 사용자 요청으로 켬
  const tabOrder = ["교정", "조판", "교재 시스템"];
  const tabTable = {                                                          // 12/7 사용자 정함
    "편집자": {탭: ["교정", "조판"], 처음: "교정"},
    "디자이너": {탭: ["조판", "교재 시스템"], 처음: "조판"},
    "PM/팀장": {탭: ["교정", "조판", "교재 시스템"], 처음: "조판"},          // 최고관리자도 이 줄
  };
  if(SHOW_BOOK_TABS) (async () => {
    // 역할 = 시안 계정 (mock/accounts.json) 의 그 책 역할 — 이름 칩 사용자 이름으로 찾음. 없으면 이름 칩 역할 (관리자 → PM/팀장 · 나머지 → 편집자).
    // 시연 · 확인용: 주소 ?view=editor|designer|pm|superadmin 이면 그 역할로
    const accounts = await fetch("/web/mock/accounts.json", {cache: "no-store"}).then(r => r.ok ? r.json() : {}).then(D => Object.values(D).find(Array.isArray) || []).catch(() => []);
    const myAccount = accounts.find(a => a.이름 === me.이름);
    const views = {editor: "편집자", designer: "디자이너", pm: "PM", superadmin: "최고관리자"}[new URLSearchParams(location.search).get("view")] || "";   // 12/7 주소 값 영문 → 탭표 열쇠 (한글)
    const roleKey = book => {
      if(views === "PM" || views === "최고관리자") return "PM/팀장";
      if(tabTable[views]) return views;
      if(me.역할 === "디자이너") return "디자이너";                        // 12/7 이름 칩 역할 디자이너 (header.js 가 관리자 · 디자이너 · 편집자 셋으로 앎) 가 먼저
      if(myAccount){
        if(myAccount.최고관리자) return "PM/팀장";
        const r = (myAccount.책역할 || []).find(x => x.권 === book);
        if(r && tabTable[r.역할]) return r.역할;
      }
      return me.역할 === "관리자" ? "PM/팀장" : "편집자";
    };
    const params = (tab, book) => {
      const k = encodeURIComponent(book);
      if(tab === "교정") return "/proofing?book=" + k;
      if(tab === "교재 시스템") return "/editor/design-system.html?book=" + k;
      const place = window.typesetPos ? window.typesetPos.읽기(book) : {};          // 조판 = 마지막에 보던 회 · 문항
      return "/editor/book-editor.html?book=" + k + (place.회 ? "&round=" + place.회 : "") + (place.문항 ? "&item=" + place.문항 : "");
    };
    const initial0 = book => tabTable[roleKey(book)].처음;
    const bookVal = a => { try { return new URL(a.href, location.href).searchParams.get("book"); } catch(e){ return null; } };
    const currentTab = n => n.dataset.on === "교정" ? "교정" : n.dataset.on === "조판" ? "조판" : /(design-system|templates)\.html$/.test(location.pathname) ? "교재 시스템" : "";   // 12/7 templates.html (교재 페이지 구성 · 콘텐츠 BB) 도 교재 시스템
    const book = window.bookInfo ? await window.bookInfo.then(B => B.권).catch(() => null) : null;
    const insertTabs = () => {
      if(book) for(const n of document.querySelectorAll("nav.book-band")){             // 책 띠 오른쪽 탭
        const inside = n.querySelector(".in");
        if(!inside || inside.querySelector(".book-tab")) continue;
        const here = currentTab(n), visibleList = tabOrder.filter(t => tabTable[roleKey(book)].탭.includes(t));
        const d = document.createElement("div");
        d.className = "book-tab"; d.setAttribute("role", "navigation"); d.setAttribute("aria-label", "책 안 화면");
        d.style.cssText = "margin-left:-16px;";                            // 첫 탭 글자를 화면 왼쪽 글자 선에 맞춤 (탭 옆 여백 16px)
        d.innerHTML = visibleList.map(t => `<a href="${params(t, book)}"${t === here ? ' class="on" aria-current="page"' : ""}>${t}</a>`).join("");
        inside.appendChild(d);
        // 12/7 경로 줄 숨김 (사용자 요청) — 탭이 보일 때만. 탭을 숨기면 (책탭_보임 false) 경로가 그대로 나옴. 지우지 않고 감춤
        const trail = inside.querySelector(".path"); if(trail) trail.style.display = "none";
        // (12/7 앞 시안: 경로 밑 줄에 탭 — flex-basis:100%;height:44px;margin:-12px 0 0 -16px + .안 padding-top:14px)
        const nameText = n.querySelector("a.book-name");                            // 책 이름 → 처음 탭
        if(nameText){ nameText.href = params(initial0(book), book); nameText.title = initial0(book) + "(으)로"; }
      }
      for(const a of document.querySelectorAll('.shortcuts a.red[href^="book-editor.html"]:not([data-first-tab])')){   // 교재 상세 '조판 열기' → 처음 탭
        const k = bookVal(a); if(!k) continue;
        a.dataset.firstTab = ""; a.href = params(initial0(k), k);
        if(a.firstChild && a.firstChild.nodeType === 3) a.firstChild.nodeValue = initial0(k) + " 열기";
      }
      for(const a of document.querySelectorAll('.btns a.red[href^="book-editor.html"]:not([data-first-tab])')){   // 내 작업 책 카드 '이어서 조판' → 처음 탭
        const k = bookVal(a); if(!k) continue;
        a.dataset.firstTab = "";
        if(initial0(k) === "조판") continue;                                     // 조판이면 그대로 (회 · 문항 이어서)
        a.href = params(initial0(k), k);
        if(a.firstChild && a.firstChild.nodeType === 3) a.firstChild.nodeValue = "이어서 " + initial0(k);
      }
      for(const a of document.querySelectorAll('.collab-right a[href^="book-editor.html"]:not([data-first-tab])')){   // 내 작업 진행 중 교재 (협업 판) '조판 열기 →' → 처음 탭
        const k = bookVal(a); if(!k) continue;
        a.dataset.firstTab = "";
        if(initial0(k) === "조판") continue;
        a.href = params(initial0(k), k);
        if(a.firstChild && a.firstChild.nodeType === 3) a.firstChild.nodeValue = initial0(k) + " 열기 →";
      }
    };
    insertTabs();
    new MutationObserver(insertTabs).observe(document.body, {childList: true, subtree: true});
  })();
  const dropdown = document.getElementById("me-menu");
  // 12/7 숨김 (사용자) → 12/9 다시 켬 (사용자 요청) — /account · /login 은 아직 시안 (화면 위 안내 띠). 진짜 로그인 · 계정은 시스템화 (AX팀) 때
  const SHOW_ACCOUNT = true;                                              // 이름 칩 차림 '내 계정 · 로그아웃' (화면 /account · /login 은 주소로 그대로 열림)
  const SHOW_DEMO_RESET = false;                                          // 이름 칩 차림 '시연 초기화' (header.js 가 관리자에게 그림 — 여기서 감춤)
  if(dropdown){
    const old = dropdown.querySelector('a[href="admin-settings.html"]');
    if(old) old.remove();
    const slot = dropdown.querySelector("hr");                                  // 사용자 바꾸기 (시연) 목록 뒤 · 시연 초기화 앞
    if(SHOW_ACCOUNT){
      const group = document.createElement("div");
      group.style.display = "contents";
      group.innerHTML = '<hr><a href="/account" role="menuitem">내 계정</a><a href="/login" role="menuitem" data-logout>로그아웃</a>';
      slot ? dropdown.insertBefore(group, slot) : dropdown.appendChild(group);
      group.querySelector("[data-logout]").onclick = () => { try { localStorage.removeItem("사용자"); localStorage.removeItem("교정자"); } catch(e){} };
    }
    const reset = dropdown.querySelector("#demo-reset");
    if(reset && !SHOW_DEMO_RESET){
      reset.hidden = true; reset.style.display = "none";
      if(slot && slot.nextElementSibling === reset) slot.style.display = "none";   // 앞 가름줄도 (관리자 설정 링크를 뺀 뒤 그 줄만 남음)
    }
  }

  // 서체 검사 (12/7) — 책 화면 (책 띠가 있는 조판 · 교정 · 교재 시스템) 에서, 그 책 디자인틀이 쓰는 서체 파일이 이 서버에 다 있는지 봄.
  // 없으면 브라우저가 다른 서체로 그려 글 폭이 달라짐 → 넘침 · 줄바꿈이 틀어짐 (12/7 SS4fit 이 없어 넘침이 났던 일). 빠진 파일을 빨간 띠로 알림
  // 주소에 ?fontSample=1 을 붙이면 서체가 빠진 것처럼 예시 띠만 띄움 (확인 · 시연용 — 서체 파일은 그대로)
  const fontSample = new URLSearchParams(location.search).get("fontSample") === "1"
    ? {세트: "D", 없음: ["SS4fit-Regular.ttf", "SS4fit-Italic.ttf", "SS4fit-Bold.ttf", "SS4fit-BoldItalic.ttf", "GothicA1-ExtraBold.ttf"]} : null;
  if(window.bookInfo) window.bookInfo.then(B => fontSample || fetch("/api/font-check", {method: "POST", body: JSON.stringify({권: B.권})}).then(r => r.json())).then(j => {
    if(!j || !(j.없음 || []).length) return;
    const band = document.createElement("div"); band.id = "font-missing-band";
    band.setAttribute("role", "alert");
    band.style.cssText = "display:flex;gap:12px;align-items:flex-start;padding:12px var(--옆,24px);background:#FDECEC;color:#B42318;font-size:14px;line-height:1.6;border-bottom:1px solid #F5C2C0;";
    const nameText = j.없음.slice(0, 6).join(" · ") + (j.없음.length > 6 ? ` 외 ${j.없음.length - 6}개` : "");
    band.innerHTML = `<b style="flex:none">⚠ 서체 ${j.없음.length}개 없음</b><span>서체 세트 ${j.세트} 가 쓰는 파일이 이 서버에 없어서 다른 서체로 그려요 — <b>넘침 · 줄바꿈이 실제 지면과 달라요.</b><br>`
      + `<small>${nameText.replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]))} · 받은 서체를 <code>_work/받은서체/</code> 에 넣고 <code>python pipeline/template_build.py</code> 를 돌린 뒤 새로고침</small></span>`;
    const slot = document.querySelector("nav.book-band") || h;
    slot.after(band);
  }).catch(() => {});

  // 서체에 없는 글자 (12/8) — 조판 지면 (typeset.html iframe) 이 다 짠 뒤 {빠진글자, 판, 회} 를 보냄. 세트 서체 어디에도 없어 컴퓨터 서체로 그려지는 글자 (★ 등)
  // → 출고 때 PDF 에 Type 3 서체로 박혀 출고 검사에서 걸림. 교정 · 조판 화면에 노란 띠로 미리 알림 (경고만 — 저장 · 반영은 그대로, 12/7 바로 반영)
  // 판 (문제지 · 해설) 마다 따로 받아 모아 보여 줌 · 회가 바뀌면 비움. 조판 지면을 켜야 (교정 화면 [조판 지면]) 검사함
  const missByPanel = {}; let missRound = null;
  window.addEventListener("message", e => {
    if(e.origin !== location.origin || !e.data || !Array.isArray(e.data.빠진글자)) return;
    if(e.data.회 !== missRound){ for(const k in missByPanel) delete missByPanel[k]; missRound = e.data.회; }
    missByPanel[e.data.판 || ""] = e.data.빠진글자;
    const rows = Object.entries(missByPanel).flatMap(([pn, list]) => list.map(x => ({...x, 판: pn})));
    let band = document.getElementById("missing-glyph-band");
    if(!rows.length){ if(band) band.remove(); return; }
    if(!band){
      band = document.createElement("div"); band.id = "missing-glyph-band"; band.setAttribute("role", "status");
      band.style.cssText = "display:flex;gap:12px;align-items:flex-start;padding:10px var(--옆,24px);background:#FFF6DB;color:#7A4B00;font-size:14px;line-height:1.6;border-bottom:1px solid #F1D48A;";
      const slot = document.getElementById("font-missing-band") || document.querySelector("nav.book-band") || h;
      slot.after(band);
    }
    const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
    const where = x => `${x.판 || ""} ${x.문항.length ? x.문항.map(n => n + "번").join(" · ") : x.쪽.map(p => p + "쪽").join(" · ")}`.trim();
    band.innerHTML = `<b style="flex:none">⚠ 서체에 없는 글자</b><span>${rows.map(x => `<b style="font-size:16px">${esc(x.글자)}</b> (${esc(where(x))})`).join(" · ")}<br>`
      + `<small>지금 서체로 그릴 수 없어 컴퓨터에 깔린 다른 서체로 그려져요. 이대로 두면 출고 검사 (Type 3 서체) 에서 걸려요. 이 글자를 지우거나 다른 글자로 바꿔 주세요.</small></span>`;
  });

  // 알림 읽음 (12/7) — 알림 종 '새 원고 도착' 은 사람마다 읽으면 사라짐 (서버 serve_parts/notice.py).
  // 읽음 = 알림의 [회 열기] 를 누를 때 · 조판 화면을 그 회로 열 때 (주소 ?book=&round=). 이름을 안 골랐으면 아무것도 안 함
  const readMark = (book, round) => { if(!me.이름 || !round) return;
    fetch("/api/notice-read", {method: "POST", keepalive: true, body: JSON.stringify({나: me.이름, 권: book || "파이널", 회: round})}).catch(() => {}); };
  const bellList = document.getElementById("bell-list");
  if(bellList) bellList.addEventListener("click", e => {
    const a = e.target.closest && e.target.closest('a[href*="round="]'); if(!a) return;
    const u = new URL(a.href, location.href); readMark(u.searchParams.get("book"), u.searchParams.get("round"));
  });
  if(/book-editor\.html$/.test(location.pathname)){
    const u = new URLSearchParams(location.search); if(u.get("round")) readMark(u.get("book"), u.get("round"));
  }

  // 원고 넣기 안내 ⓘ (12/7) — 조판 화면 [원고 넣기] 단추 오른쪽 끝에 i 표시만 (한 줄 따로 안 씀). 단추와 따로라 눌러도 원고 넣기가 안 열림.
  // 마우스를 올리거나 누르면 말풍선 (book-editor.html 은 안 고침)
  const importBtn = document.getElementById("ms-import");
  if(importBtn && !importBtn.hidden && !document.getElementById("ms-import-hint")){   // 12/7 조판 화면은 숨김 (원고 넣기는 교정 화면으로) — 보이는 단추에만
    const wrap = document.createElement("div");                           // 단추를 감싸 i 를 그 위 오른쪽에 띄움
    wrap.style.cssText = "position:relative;";
    importBtn.before(wrap); wrap.appendChild(importBtn);
    const row = document.createElement("div");
    row.id = "ms-import-hint";
    row.style.cssText = "position:absolute;top:0;right:0;bottom:0;left:0;pointer-events:none;";
    row.innerHTML = `<button type="button" aria-label="원고 넣기 안내" aria-expanded="false" aria-describedby="ms-import-msg" style="pointer-events:auto;position:absolute;right:14px;top:50%;transform:translateY(-50%);display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;padding:0;border:1.5px solid rgba(255,255,255,.75);border-radius:50%;background:none;color:#fff;font-size:12px;font-weight:700;font-style:normal;line-height:1;cursor:pointer">i</button>`
      + `<div id="ms-import-msg" role="tooltip" hidden style="pointer-events:auto;position:absolute;top:calc(100% + 8px);left:0;right:0;z-index:50;padding:14px 16px;border-radius:12px;background:#1d1d1f;color:#fff;font-size:13px;line-height:1.65;box-shadow:0 8px 24px rgba(0,0,0,.18)">`
      + `<b style="display:block;margin-bottom:4px;font-size:14px">원고 JSON 넣기</b>`
      + `한 회에 <b>본문 · 해설 두 파일</b>을 같이 넣어 주세요.<br>`
      + `어느 회로 들어갈지는 <b>파일 안의 회차 (set)</b> 가 정해요. 예: FINAL-02 면 2회로 들어가요.<br>`
      + `넣으면 그 회 원고가 새 원고로 바뀌고, 지금까지 고친 기록은 보관돼요.</div>`;
    wrap.appendChild(row);
    const btn = row.querySelector("button"), msg = row.querySelector("#ms-import-msg");
    const showIt = v => { msg.hidden = !v; btn.setAttribute("aria-expanded", String(v)); };
    let pinned = false;
    btn.addEventListener("mouseenter", () => showIt(true));
    btn.addEventListener("mouseleave", () => { if(!pinned) showIt(false); });
    btn.addEventListener("focus", () => showIt(true));
    btn.addEventListener("blur", () => { pinned = false; showIt(false); });
    btn.addEventListener("click", () => { pinned = !pinned; showIt(pinned); });
    document.addEventListener("keydown", e => { if(e.key === "Escape"){ pinned = false; showIt(false); } });
  }
})();
