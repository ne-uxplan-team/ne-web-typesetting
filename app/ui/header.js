/* 공통 머리 (2026-11-17 다시 · 저녁 메뉴 둘로) — 왼쪽 'NE능률' + '교재 Web stack System' (누르면 교재 조판), 가운데 메뉴 둘 교재 조판 · 내 작업
   (교재 조판 = 영역 · 시험 대비 고르기 → 시리즈 · 교재 → 조판까지 한 흐름 · 내 작업 = 이어서 조판 · 할 일 · 새 원고 — 옛 홈은 내 작업과 같아서 합침)
   (고른 메뉴 굵게 + 빨강 밑줄 3px · 내 작업 옆 빨강 숫자 = 내 할 일), 오른쪽 알림 종 (빨강 점 → 내 작업) · 내 이름 칩 (누르면 차림: 관리자 설정 · 역할 바꿔 보기).
   책 안 화면 (조판 · 검수 · 교재 시스템) 은 이 머리 아래 책 띠 (ui/book-bar.js). 전체 공통 설정 = 관리자 설정 (admin-settings.html — 관리자만, 이름 칩 차림)
   쓰는 법: <header class="머리" data-on="교재 조판|내 작업"></header> + <script src="ui/header.js"></script> */
(function(){
  // 시연용 사용자 셋 (교정 협업 2026-11-25) — 이름 칩 차림에서 바꿈. 로그인 · 진짜 권한은 나중에 백엔드 (회사 로그인)
  // 시연용 사용자 — 편집기/users.json (서버 만들기/hyeobeop.py 와 같은 파일). 동기로 읽음: 다른 화면 코드가 window.내정보 를 바로 씀
  const 사용자파일 = (() => { const x = new XMLHttpRequest(); x.open("GET", new URL("../users.json", document.currentScript.src), false); x.send(); return JSON.parse(x.responseText); })();
  const 사용자들 = 사용자파일.사용자들;
  // 12/7 PC 마다 이름 고정 — 켜기 파일 (start.bat) 의 NE_USER 를 서버가 '고정' 으로 실어 줌. 있으면 고르기 없이 그 사람 (바꾸기 목록 숨김)
  const 고정 = 사용자들.some(u => u.이름 === 사용자파일.고정) ? 사용자파일.고정 : "";
  let 고른 = 고정; try { if(고정) localStorage.setItem("사용자", 고정); else 고른 = localStorage.getItem("사용자") || ""; } catch(e){}
  // 12/7 — 아무도 안 골랐으면 (또는 목록에 없는 이름) 첫 사람 (PM) 으로 들어가지 않고 '골라 주세요'. 권한은 가장 낮게 (편집자)
  const 찾은 = 사용자들.find(u => u.이름 === 고른);
  const 나 = 찾은 ? {...찾은} : {이름: "", 소속: "", 직급: "", 역할: "교정자", 선택안함: true};
  const 주소 = new URLSearchParams(location.search);
  const 권 = 주소.get("권") || 주소.get("교정") || "파이널";
  let 보는책 = 주소.get("권") || 주소.get("교정") || null;                 // 함께 보는 사람 = 책 안에 들어갔을 때만 (그 책 사람들) — 목록 화면에서는 안 보임 (11/25 명진)
  const IC = {
    종: '<svg class="ic" viewBox="0 0 20 20"><path d="M10 3.5a4.5 4.5 0 0 0-4.5 4.5v3l-1.5 2.5h12l-1.5-2.5v-3A4.5 4.5 0 0 0 10 3.5zM8.3 15.5a1.8 1.8 0 0 0 3.4 0"/></svg>',
    아래: '<svg class="ic" viewBox="0 0 20 20"><path d="M6 8l4 4 4-4"/></svg>',
  };
  const 이니셜 = n => n[0];
  for(const h of document.querySelectorAll("header.머리")){
    const on = h.dataset.on || "";
    const 메뉴 = [["교재 조판", "books.html", ""], ["내 작업", "my-work.html", '<span class="수" id="할일수" hidden></span>']];
    h.innerHTML = `<a class="로고" href="books.html" title="교재 조판"><b>NE능률</b><span>교재 Web stack System</span></a>
      <nav>${메뉴.map(([t, u, 끝]) => `<a href="${u}"${t === on ? ' class="on" aria-current="page"' : ""}>${t}${끝}</a>`).join("")}</nav>
      <div class="오른"><div class="함께" id="함께" aria-label="지금 같은 교재를 보는 사람"></div>
        <div class="종자리"><button class="종" id="종" title="알림" aria-label="알림" aria-haspopup="menu" aria-expanded="false">${IC.종}<i id="종점" hidden></i></button>
          <div class="종차림" id="종차림" role="menu" hidden><div class="종제목">알림</div><div id="종목록"><p class="종빈">새 알림이 없어요</p></div></div></div>
        <div class="나칩자리"><button class="나칩" id="나칩" aria-haspopup="menu" aria-expanded="false">${나.선택안함 ? `<b>?</b>이름 고르기<em>누구인지 골라 주세요</em>` : `<b>${이니셜(나.이름)}</b>${나.이름}<em>${[나.소속, 나.직급].filter(Boolean).join(" · ")}</em>`}${IC.아래}</button>
          <div class="나차림" id="나차림" role="menu" hidden>
            <div class="차림제목">${고정 ? "이 PC 사용자" : 나.선택안함 ? "누구인지 골라 주세요" : "사용자 바꾸기"}</div>
            ${(고정 ? [] : 사용자들).map(u => `<button role="menuitemradio" aria-checked="${u.이름 === 나.이름}" data-사용자="${u.이름}" class="사용자줄"><span class="동"><b style="background:${u.색}">${이니셜(u.이름)}</b></span><span>${u.이름}<small>${[u.소속, u.직급, u.역할].filter(Boolean).join(" · ")}</small></span>${u.이름 === 나.이름 ? '<em>✓</em>' : ""}</button>`).join("")}
            ${나.역할 === "관리자" ? '<hr><a href="admin-settings.html" role="menuitem">관리자 설정</a><button role="menuitem" id="시연초기화">시연 초기화<small>1회 3교 · 승인 대기 7 · 처음 상태로</small></button>' : ""}
          </div></div></div>`;
  }
  const 칩 = document.getElementById("나칩"), 차림 = document.getElementById("나차림"), 종 = document.getElementById("종"), 종차림 = document.getElementById("종차림");
  if(칩){
    칩.onclick = e => { e.stopPropagation(); 종차림.hidden = true; 차림.hidden = !차림.hidden; 칩.setAttribute("aria-expanded", !차림.hidden); };
    종.onclick = e => { e.stopPropagation(); 차림.hidden = true; 종차림.hidden = !종차림.hidden; 종.setAttribute("aria-expanded", !종차림.hidden); };
    document.addEventListener("click", e => { if(!e.target.closest(".나칩자리")) 차림.hidden = true; if(!e.target.closest(".종자리")) 종차림.hidden = true; });
    차림.querySelectorAll("[data-사용자]").forEach(b => b.onclick = () => { try { localStorage.setItem("사용자", b.dataset.사용자); localStorage.setItem("교정자", b.dataset.사용자); } catch(e){} location.reload(); });
    if(나.선택안함){ 차림.hidden = false; 칩.setAttribute("aria-expanded", "true"); }   // 안 골랐으면 처음부터 고르기 차림을 열어 둠
    const 초 = document.getElementById("시연초기화");
    if(초) 초.onclick = async () => {
      if(!confirm("시연 처음 상태로 돌릴까요?\n1회 원고 = 받은 원고 (+ 교정 거리 2곳) · 1 · 2교 확정 · 3교 진행 중 · 승인 대기 교정 5 · 메모 2")) return;
      const r = await fetch("/api/협업", {method: "POST", body: JSON.stringify({일: "초기화", 권, 회: "01", 누가: 나.이름})}).then(r => r.json());
      if(r.오류) return window.알림 ? 알림(r.오류) : alert(r.오류);
      location.reload();
    };
  }
  나.역할 = 나.역할 === "관리자" ? "관리자" : 나.역할 === "디자이너" ? "디자이너" : "편집자";   // 다른 화면이 쓰는 이름 (관리자 · 디자이너 · 편집자) — 교정자 = 편집자 권한. 12/7 디자이너 더함
  나.교정자 = 나.역할 !== "관리자";                                         // 디자이너도 교정은 승인 대기로 올림 (권한표 — 승인 · 확정은 PM)
  나.디자이너 = 나.역할 === "디자이너";                                     // 12/7 — 디자인 값 반영 · 되돌리기 · 피그마 판 (교재 시스템). 관리자도 할 수 있는 일은 '디자인가능' 으로
  나.디자인가능 = 나.역할 === "관리자" || 나.역할 === "디자이너";
  window.내정보 = 나;
  window.사용자들 = 사용자들;
  // 함께 보는 사람 (구글 시트처럼) — 같은 교재를 연 사람 동그라미 · 이니셜 · 색, 겹쳐서
  const 함께 = () => { const el = document.getElementById("함께"); if(!보는책 || 나.선택안함){ if(el) el.innerHTML = ""; return; }   // 안 고른 사람은 '보는 중' 으로 안 남김
    return fetch("/api/협업", {method: "POST", body: JSON.stringify({일: "함께", 권: 보는책, 누가: 나.이름})}).then(r => r.json()).then(j => {
    if(!el || !j.함께 || !보는책) return;
    el.innerHTML = j.함께.map(u => `<span class="동" style="background:${u.색 || "#888"}" title="${u.이름} · ${u.소속 || ""} · ${u.직급 || ""} — 지금 보는 중">${이니셜(u.이름)}</span>`).join("");
  }).catch(() => {}); };
  window.함께보기 = 책 => { 보는책 = 책 || null; 함께(); };                // 시리즈 화면: 책을 고르면 그 책 사람들
  함께(); setInterval(함께, 5000);
  // 내 할 일 수 · 종 알림 = 새 원고 도착 (목록에서 '회 열기')
  if(!나.선택안함) fetch("/api/검수", {method: "POST", body: JSON.stringify({나: 나.이름})}).then(r => r.json()).then(j => {
    const n = (j.메모 || []).length + (j.확정 || []).length;
    const 수 = document.getElementById("할일수"), 점 = document.getElementById("종점");
    if(수){ 수.hidden = !n; 수.textContent = n; }
    const 원고 = j.원고 || [];
    if(점) 점.hidden = !원고.length;
    const L = document.getElementById("종목록");
    if(L && 원고.length) L.innerHTML = 원고.map(w => `<div class="종줄"><div><b>새 원고 도착</b><span>${w.회 * 1}회 · ${w.회차 || ""}${w.버전 ? ` v${w.버전}` : ""}${w.문항 ? ` · ${w.문항}문항` : ""}</span><small>${w.받은날 || ""}</small></div><a class="단추 작게" href="book-editor.html?권=${encodeURIComponent(권)}&회=${w.회}">회 열기</a></div>`).join("");
  }).catch(() => {});
  window.알림 = (t, ms) => { document.querySelectorAll(".알림").forEach(x => x.remove()); const el = document.createElement("div"); el.className = "알림"; el.setAttribute("role", "status"); el.textContent = t; document.body.appendChild(el); setTimeout(() => el.remove(), ms || 4000); };
  // 편집 막기 (12/7) — 이름을 안 골랐으면 고치는 요청을 보내지 않고 '골라 주세요' + 이름 칩 차림을 엶.
  // 화면마다 단추를 찾아 고치지 않고, 모든 화면이 쓰는 fetch 한 곳에서 거름. 서버도 이름 없는 쓰기를 거절 (serve_parts/api.py · collab.py)
  const 골라말 = "누구인지 먼저 골라 주세요 — 오른쪽 위 이름 칩";
  window.이름확인 = () => {                                                // 다른 화면 코드도 쓸 수 있게: if(!이름확인()) return;
    if(!나.선택안함) return true;
    window.알림(골라말, 5000);
    if(차림){ 차림.hidden = false; 칩.setAttribute("aria-expanded", "true"); }
    return false;
  };
  if(나.선택안함){
    const 원래 = window.fetch.bind(window);
    const 막을 = new Set(["원고넣기", "오탈자고치기", "문항저장", "문제저장", "받은원고로", "맞춤법무시", "원고되돌리기", "확정", "문제바꾸기", "편집기록", "교정상태", "적용", "되돌리기", "피그마판"]);
    const 협업막을 = new Set(["올리기", "제출", "반영", "반영안함", "되돌리기", "메모확인", "단계확정", "최종확정", "초기화"]);
    const 가짜 = j => Promise.resolve(new Response(JSON.stringify(j), {headers: {"Content-Type": "application/json; charset=utf-8"}}));
    window.fetch = (u, o) => {
      try {
        const p = decodeURIComponent(new URL(typeof u === "string" ? u : u.url, location.href).pathname);
        if(p.startsWith("/api/") && o && String(o.method || "GET").toUpperCase() === "POST"){
          const 창구 = p.slice(5); let q = {}; try { q = JSON.parse(o.body || "{}"); } catch(e){}
          if(창구 === "편집저장") return 가짜({저장: q._기준, 건너뜀: true});              // 저절로 저장 (회 바꿀 때 등) — 조용히 건너뜀
          if(창구 === "협업" && q.일 === "본쪽") return 가짜({ok: true, 건너뜀: true});   // 본 쪽 기록 — 조용히 건너뜀
          if((창구 === "협업" && 협업막을.has(q.일)) || (막을.has(창구) && !(창구 === "받은원고로" && q.미리))){
            window.이름확인();
            return 가짜({오류: 골라말});
          }
        }
      } catch(e){}
      return 원래(u, o);
    };
  }
})();
