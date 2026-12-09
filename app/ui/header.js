/* 공통 머리 (2026-11-17 다시 · 저녁 메뉴 둘로) — 왼쪽 'NE능률' + '교재 Web stack System' (누르면 교재 조판), 가운데 메뉴 둘 교재 조판 · 내 작업
   (교재 조판 = 영역 · 시험 대비 고르기 → 시리즈 · 교재 → 조판까지 한 흐름 · 내 작업 = 이어서 조판 · 할 일 · 새 원고 — 옛 홈은 내 작업과 같아서 합침)
   (고른 메뉴 굵게 + 빨강 밑줄 3px · 내 작업 옆 빨강 숫자 = 내 할 일), 오른쪽 알림 종 (빨강 점 → 내 작업) · 내 이름 칩 (누르면 차림: 관리자 설정 · 역할 바꿔 보기).
   책 안 화면 (조판 · 검수 · 교재 시스템) 은 이 머리 아래 책 띠 (ui/book-bar.js). 전체 공통 설정 = 관리자 설정 (admin-settings.html — 관리자만, 이름 칩 차림)
   쓰는 법: <header class="머리" data-on="교재 조판|내 작업"></header> + <script src="ui/header.js"></script> */
(function(){
  // 시연용 사용자 셋 (교정 협업 2026-11-25) — 이름 칩 차림에서 바꿈. 로그인 · 진짜 권한은 나중에 백엔드 (회사 로그인)
  // 시연용 사용자 — 편집기/users.json (서버 만들기/hyeobeop.py 와 같은 파일). 동기로 읽음: 다른 화면 코드가 window.내정보 를 바로 씀
  const usersFile = (() => { const x = new XMLHttpRequest(); x.open("GET", new URL("../users.json", document.currentScript.src), false); x.send(); return JSON.parse(x.responseText); })();
  const users = usersFile.사용자들;
  // 12/7 직급 · 역할을 '역할' 하나로 — 최고관리자 · 관리자 · 교정자 · 디자이너. 최고관리자는 권한이 관리자와 같아서 코드에는 관리자로 (최고관리자 = true 표시만)
  const roleName = {최고관리자: "최고관리자", 관리자: "PM/팀장", 교정자: "편집자", 디자이너: "디자이너"};
  for(const u of users){ u.역할이름 = roleName[u.역할] || u.역할; if(u.역할 === "최고관리자"){ u.최고관리자 = true; u.역할 = "관리자"; } }
  // 12/7 PC 마다 이름 고정 — 켜기 파일 (start.bat) 의 NE_USER 를 서버가 '고정' 으로 실어 줌. 있으면 고르기 없이 그 사람 (바꾸기 목록 숨김)
  const pinned = users.some(u => u.이름 === usersFile.고정) ? usersFile.고정 : "";
  let picked = pinned; try { if(pinned) localStorage.setItem("사용자", pinned); else picked = localStorage.getItem("사용자") || ""; } catch(e){}
  // 12/7 — 아무도 안 골랐으면 (또는 목록에 없는 이름) 첫 사람 (PM) 으로 들어가지 않고 '골라 주세요'. 권한은 가장 낮게 (편집자)
  const found = users.find(u => u.이름 === picked);
  const me = found ? {...found} : {이름: "", 소속: "", 역할: "교정자", 역할이름: "편집자", 선택안함: true};
  const params = new URLSearchParams(location.search);
  const book = params.get("book") || params.get("proof") || "파이널";
  let viewedBook = /\/series\.html$/.test(location.pathname) ? null : (params.get("book") || params.get("proof") || null);   // 함께 보는 사람 = 책 안에 들어갔을 때만 (그 책 사람들) — 목록 화면에서는 안 보임 (11/25 명진) · 12/8 교재 상세 (series, ?book= 가 붙어도) 에서도 안 보임
  const IC = {
    종: '<svg class="ic" viewBox="0 0 20 20"><path d="M10 3.5a4.5 4.5 0 0 0-4.5 4.5v3l-1.5 2.5h12l-1.5-2.5v-3A4.5 4.5 0 0 0 10 3.5zM8.3 15.5a1.8 1.8 0 0 0 3.4 0"/></svg>',
    아래: '<svg class="ic" viewBox="0 0 20 20"><path d="M6 8l4 4 4-4"/></svg>',
  };
  const initial = n => n[0];
  const eh = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));   // 12/8 코드리뷰 — 이름 칩 · 사용자 목록 글 이스케이프 (users.json 은 화면 [사용자 추가] 로도 바뀜)
  const okColor = c => /^#[0-9a-f]{3,8}$/i.test(String(c || "")) ? c : "#888";
  for(const h of document.querySelectorAll("header.head")){
    const on = h.dataset.on || "";
    const menu = [["교재 조판", "books.html", ""], ["내 작업", "my-work.html", '<span class="count" id="todo-count" hidden></span>']];
    h.innerHTML = `<a class="logo" href="books.html" title="교재 조판"><b>NE능률</b><span>교재 Web stack System</span></a>
      <nav>${menu.map(([t, u, done]) => `<a href="${u}"${t === on ? ' class="on" aria-current="page"' : ""}>${t}${done}</a>`).join("")}</nav>
      <div class="right"><div class="together" id="together" aria-label="지금 같은 교재를 보는 사람"></div>
        <div class="bell-wrap"><button class="bell" id="bell" title="알림" aria-label="알림" aria-haspopup="menu" aria-expanded="false">${IC.종}<i id="bell-dot" hidden></i></button>
          <div class="bell-menu" id="bell-menu" role="menu" hidden><div class="bell-title">알림</div><div id="bell-list"><p class="bell-empty">새 알림이 없어요</p></div></div></div>
        <div class="me-chip-wrap"><button class="me-chip" id="me-chip" aria-haspopup="menu" aria-expanded="false">${me.선택안함 ? `<b>?</b>이름 고르기<em>누구인지 골라 주세요</em>` : `<b>${eh(initial(me.이름))}</b>${eh(me.이름)}<em>${eh([me.소속, me.역할이름].filter(Boolean).join(" · "))}</em>`}${IC.아래}</button>
          <div class="me-menu" id="me-menu" role="menu" hidden>
            <div class="menu-title">${pinned ? "이 PC 사용자" : me.선택안함 ? "누구인지 골라 주세요" : "사용자 바꾸기"}</div>
            ${(pinned ? [] : users).map(u => `<button role="menuitemradio" aria-checked="${u.이름 === me.이름}" data-user="${eh(u.이름)}" class="user-row"><span class="avatar"><b style="background:${okColor(u.색)}">${eh(initial(u.이름))}</b></span><span>${eh(u.이름)}<small>${eh([u.소속, u.역할이름].filter(Boolean).join(" · "))}</small></span>${u.이름 === me.이름 ? '<em>✓</em>' : ""}</button>`).join("")}
            ${me.역할 === "관리자" ? '<hr><a href="admin-settings.html" role="menuitem">관리자 설정</a><button role="menuitem" id="demo-reset">시연 초기화<small>1회 1교부터 · 원고를 받은 그대로 · 교정 · 메모 비움</small></button>' : ""}
          </div></div></div>`;
  }
  const chip = document.getElementById("me-chip"), dropdown = document.getElementById("me-menu"), bell = document.getElementById("bell"), bellMenu = document.getElementById("bell-menu");
  if(chip){
    chip.onclick = e => { e.stopPropagation(); bellMenu.hidden = true; dropdown.hidden = !dropdown.hidden; chip.setAttribute("aria-expanded", !dropdown.hidden); };
    bell.onclick = e => { e.stopPropagation(); dropdown.hidden = true; bellMenu.hidden = !bellMenu.hidden; bell.setAttribute("aria-expanded", !bellMenu.hidden); };
    document.addEventListener("click", e => { if(!e.target.closest(".me-chip-wrap")) dropdown.hidden = true; if(!e.target.closest(".bell-wrap")) bellMenu.hidden = true; });
    dropdown.querySelectorAll("[data-user]").forEach(b => b.onclick = () => { try { localStorage.setItem("사용자", b.dataset.user); localStorage.setItem("교정자", b.dataset.user); } catch(e){} location.reload(); });
    if(me.선택안함){ dropdown.hidden = false; chip.setAttribute("aria-expanded", "true"); }   // 안 골랐으면 처음부터 고르기 차림을 열어 둠
    const timer = document.getElementById("demo-reset");
    if(timer) timer.onclick = async () => {
      if(!confirm("시연 처음 상태로 돌릴까요?\n1회 원고 = 받은 원고 그대로 · 1교 진행 중부터 · 교정 · 메모 · 팀원 비움")) return;   // 12/7 글만 새 상태에 맞춤 (기능은 그대로)
      const r = await fetch("/api/collab", {method: "POST", body: JSON.stringify({일: "초기화", 권: book, 회: "01", 누가: me.이름})}).then(r => r.json());
      if(r.오류) return window.toast ? toast(r.오류) : alert(r.오류);
      location.reload();
    };
  }
  me.역할 = me.역할 === "관리자" ? "관리자" : me.역할 === "디자이너" ? "디자이너" : "편집자";   // 다른 화면이 쓰는 이름 (관리자 · 디자이너 · 편집자) — 교정자 = 편집자 권한. 12/7 디자이너 더함
  me.교정자 = me.역할 !== "관리자";                                         // 디자이너도 교정은 승인 대기로 올림 (권한표 — 승인 · 확정은 PM)
  me.디자이너 = me.역할 === "디자이너";                                     // 12/7 — 디자인 값 반영 · 되돌리기 · 피그마 판 (교재 시스템). 관리자도 할 수 있는 일은 '디자인가능' 으로
  me.디자인가능 = me.역할 === "관리자" || me.역할 === "디자이너";
  window.currentUser = me;
  window.users = users;
  // 함께 보는 사람 (구글 시트처럼) — 같은 교재를 연 사람 동그라미 · 이니셜 · 색, 겹쳐서
  const escHtml = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));   // 12/8 동그라미 글 이스케이프 (서버도 users.json 사람만 돌려줌 — 이중으로 막음)
  const together = () => { const el = document.getElementById("together"); if(!viewedBook || me.선택안함){ if(el) el.innerHTML = ""; return; }   // 안 고른 사람은 '보는 중' 으로 안 남김
    if(document.hidden) return;                                             // 12/8 숨은 탭은 안 알림 (나감도 안 보냄 — 30초 뒤 저절로 빠짐)
    return fetch("/api/collab", {method: "POST", body: JSON.stringify({일: "함께", 권: viewedBook, 누가: me.이름})}).then(r => r.json()).then(j => {
    if(!el || !j.함께 || !viewedBook) return;
    const L = [...j.함께.filter(u => u.이름 !== me.이름), ...j.함께.filter(u => u.이름 === me.이름)];   // 12/8 나도 보임 — 맨 끝 (이름 칩 바로 왼쪽)
    el.innerHTML = L.map(u => `<span class="avatar" style="background:${/^#[0-9a-f]{3,8}$/i.test(u.색 || "") ? u.색 : "#888"}" title="${u.이름 === me.이름 ? "나 · " : ""}${escHtml(u.이름)} · ${escHtml(u.소속)} · ${escHtml(u.역할이름)} — 지금 보는 중">${escHtml(initial(u.이름))}</span>`).join("");   // 12/8 이스케이프 · 색은 #rgb 꼴만
  }).catch(() => {}); };
  window.viewTogether = bookInfo => { viewedBook = bookInfo || null; together(); };                // 시리즈 화면: 책을 고르면 그 책 사람들
  together(); setInterval(together, 5000);
  document.addEventListener("visibilitychange", () => { if(!document.hidden) together(); });   // 12/8 다시 보이면 바로 한 번
  window.addEventListener("pagehide", () => { if(viewedBook && !me.선택안함) try { navigator.sendBeacon("/api/collab", JSON.stringify({일: "함께", 권: viewedBook, 누가: me.이름, 나감: true})); } catch(e){} });   // 12/8 창을 닫으면 바로 빠짐
  // 내 할 일 수 · 종 알림 = 새 원고 도착 (목록에서 '회 열기')
  if(!me.선택안함) fetch("/api/inspect", {method: "POST", body: JSON.stringify({나: me.이름})}).then(r => r.json()).then(j => {
    const n = (j.메모 || []).length + (j.확정 || []).length;
    const count = document.getElementById("todo-count"), dot = document.getElementById("bell-dot");
    if(count){ count.hidden = !n; count.textContent = n; }
    const manuscript = j.원고 || [];
    if(dot) dot.hidden = !manuscript.length;
    const L = document.getElementById("bell-list");
    if(L && manuscript.length) L.innerHTML = manuscript.map(w => `<div class="bell-row"><div><b>새 원고 도착</b><span>${w.회 * 1}회 · ${w.회차 || ""}${w.버전 ? ` v${w.버전}` : ""}${w.문항 ? ` · ${w.문항}문항` : ""}</span><small>${w.받은날 || ""}</small></div><a class="btn small" href="book-editor.html?book=${encodeURIComponent(book)}&round=${w.회}">회 열기</a></div>`).join("");
  }).catch(() => {});
  window.toast = (t, ms) => { document.querySelectorAll(".notice").forEach(x => x.remove()); const el = document.createElement("div"); el.className = "notice"; el.setAttribute("role", "status"); el.textContent = t; document.body.appendChild(el); setTimeout(() => el.remove(), ms || 4000); };
  // 편집 막기 (12/7) — 이름을 안 골랐으면 고치는 요청을 보내지 않고 '골라 주세요' + 이름 칩 차림을 엶.
  // 화면마다 단추를 찾아 고치지 않고, 모든 화면이 쓰는 fetch 한 곳에서 거름. 서버도 이름 없는 쓰기를 거절 (serve_parts/api.py · collab.py)
  const pickMsg = "누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩";
  window.checkName = () => {                                                // 다른 화면 코드도 쓸 수 있게: if(!이름확인()) return;
    if(!me.선택안함) return true;
    window.toast(pickMsg, 5000);
    if(dropdown){ dropdown.hidden = false; chip.setAttribute("aria-expanded", "true"); }
    return false;
  };
  if(me.선택안함){
    const original = window.fetch.bind(window);
    const blockedApis = new Set(["ms-import", "typo-fix", "item-save", "q-save", "ms-reset", "spell-ignore", "ms-revert", "confirm", "q-swap", "edit-log", "proof-status", "apply", "revert", "figma-pan"]);   // 12/7 API 경로 영문 (/api/<영문>)
    const collabBlocked = new Set(["올리기", "제출", "반영", "반영안함", "되돌리기", "메모확인", "단계확정", "최종확정", "초기화"]);
    const fake = j => Promise.resolve(new Response(JSON.stringify(j), {headers: {"Content-Type": "application/json; charset=utf-8"}}));
    window.fetch = (u, o) => {
      try {
        const p = decodeURIComponent(new URL(typeof u === "string" ? u : u.url, location.href).pathname);
        if(p.startsWith("/api/") && o && String(o.method || "GET").toUpperCase() === "POST"){
          const endpoint = p.slice(5); let q = {}; try { q = JSON.parse(o.body || "{}"); } catch(e){}
          if(endpoint === "edit-save") return fake({저장: q._기준, 건너뜀: true});              // 저절로 저장 (회 바꿀 때 등) — 조용히 건너뜀
          if(endpoint === "collab" && q.일 === "본쪽") return fake({ok: true, 건너뜀: true});   // 본 쪽 기록 — 조용히 건너뜀
          if((endpoint === "collab" && collabBlocked.has(q.일)) || (blockedApis.has(endpoint) && !(endpoint === "ms-reset" && q.미리))){
            window.checkName();
            return fake({오류: pickMsg});
          }
        }
      } catch(e){}
      return original(u, o);
    };
  }
})();
