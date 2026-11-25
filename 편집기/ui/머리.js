/* 공통 머리 (2026-11-17 다시 · 저녁 메뉴 둘로) — 왼쪽 'NE능률' + '교재 Web stack System' (누르면 교재 조판), 가운데 메뉴 둘 교재 조판 · 내 작업
   (교재 조판 = 영역 · 시험 대비 고르기 → 시리즈 · 교재 → 조판까지 한 흐름 · 내 작업 = 이어서 조판 · 할 일 · 새 원고 — 옛 홈은 내 작업과 같아서 합침)
   (고른 메뉴 굵게 + 빨강 밑줄 3px · 내 작업 옆 빨강 숫자 = 내 할 일), 오른쪽 알림 종 (빨강 점 → 내 작업) · 내 이름 칩 (누르면 차림: 관리자 설정 · 역할 바꿔 보기).
   책 안 화면 (조판 · 검수 · 교재 시스템) 은 이 머리 아래 책 띠 (ui/책띠.js). 전체 공통 설정 = 관리자 설정 (관리자.html — 관리자만, 이름 칩 차림)
   쓰는 법: <header class="머리" data-on="교재 조판|내 작업"></header> + <script src="ui/머리.js"></script> */
(function(){
  // 시연용 사용자 셋 (교정 협업 2026-11-25) — 이름 칩 차림에서 바꿈. 로그인 · 진짜 권한은 나중에 백엔드 (회사 로그인)
  const 사용자들 = [
    {이름: "김명진", 소속: "개발1팀", 직급: "PM", 역할: "관리자", 색: "#E60012"},
    {이름: "이OO", 소속: "개발1팀", 직급: "연구원", 역할: "교정자", 색: "#2F6FDE"},
    {이름: "김OO", 소속: "개발1팀", 직급: "연구원", 역할: "교정자", 색: "#1E9E62"},
  ];
  let 고른 = "김명진"; try { 고른 = localStorage.getItem("사용자") || "김명진"; } catch(e){}
  const 나 = {...(사용자들.find(u => u.이름 === 고른) || 사용자들[0])};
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
    const 메뉴 = [["교재 조판", "교재.html", ""], ["내 작업", "내작업.html", '<span class="수" id="할일수" hidden></span>']];
    h.innerHTML = `<a class="로고" href="교재.html" title="교재 조판"><b>NE능률</b><span>교재 Web stack System</span></a>
      <nav>${메뉴.map(([t, u, 끝]) => `<a href="${u}"${t === on ? ' class="on" aria-current="page"' : ""}>${t}${끝}</a>`).join("")}</nav>
      <div class="오른"><div class="함께" id="함께" aria-label="지금 같은 교재를 보는 사람"></div>
        <div class="종자리"><button class="종" id="종" title="알림" aria-label="알림" aria-haspopup="menu" aria-expanded="false">${IC.종}<i id="종점" hidden></i></button>
          <div class="종차림" id="종차림" role="menu" hidden><div class="종제목">알림</div><div id="종목록"><p class="종빈">새 알림이 없어요</p></div></div></div>
        <div class="나칩자리"><button class="나칩" id="나칩" aria-haspopup="menu" aria-expanded="false"><b>${이니셜(나.이름)}</b>${나.이름}<em>${나.소속} · ${나.직급}</em>${IC.아래}</button>
          <div class="나차림" id="나차림" role="menu" hidden>
            <div class="차림제목">사용자 바꾸기 <small>시연용</small></div>
            ${사용자들.map(u => `<button role="menuitemradio" aria-checked="${u.이름 === 나.이름}" data-사용자="${u.이름}" class="사용자줄"><span class="동"><b style="background:${u.색}">${이니셜(u.이름)}</b></span><span>${u.이름}<small>${u.소속} · ${u.직급} · ${u.역할}</small></span>${u.이름 === 나.이름 ? '<em>✓</em>' : ""}</button>`).join("")}
            ${나.역할 === "관리자" ? '<hr><a href="관리자.html" role="menuitem">관리자 설정</a><button role="menuitem" id="시연초기화">시연 초기화<small>1회 3교 · 승인 대기 7 · 처음 상태로</small></button>' : ""}
          </div></div></div>`;
  }
  const 칩 = document.getElementById("나칩"), 차림 = document.getElementById("나차림"), 종 = document.getElementById("종"), 종차림 = document.getElementById("종차림");
  if(칩){
    칩.onclick = e => { e.stopPropagation(); 종차림.hidden = true; 차림.hidden = !차림.hidden; 칩.setAttribute("aria-expanded", !차림.hidden); };
    종.onclick = e => { e.stopPropagation(); 차림.hidden = true; 종차림.hidden = !종차림.hidden; 종.setAttribute("aria-expanded", !종차림.hidden); };
    document.addEventListener("click", e => { if(!e.target.closest(".나칩자리")) 차림.hidden = true; if(!e.target.closest(".종자리")) 종차림.hidden = true; });
    차림.querySelectorAll("[data-사용자]").forEach(b => b.onclick = () => { try { localStorage.setItem("사용자", b.dataset.사용자); localStorage.setItem("교정자", b.dataset.사용자); } catch(e){} location.reload(); });
    const 초 = document.getElementById("시연초기화");
    if(초) 초.onclick = async () => {
      if(!confirm("시연 처음 상태로 돌릴까요?\n1회 원고 = 받은 원고 (+ 교정 거리 2곳) · 1 · 2교 확정 · 3교 진행 중 · 승인 대기 교정 5 · 메모 2")) return;
      const r = await fetch("/api/협업", {method: "POST", body: JSON.stringify({일: "초기화", 권, 회: "01", 누가: 나.이름})}).then(r => r.json());
      if(r.오류) return window.알림 ? 알림(r.오류) : alert(r.오류);
      location.reload();
    };
  }
  나.역할 = 나.역할 === "관리자" ? "관리자" : "편집자";                       // 다른 화면이 쓰는 이름 (관리자 · 편집자) 그대로 — 교정자 = 편집자 권한
  나.교정자 = 나.역할 !== "관리자";
  window.내정보 = 나;
  window.사용자들 = 사용자들;
  // 함께 보는 사람 (구글 시트처럼) — 같은 교재를 연 사람 동그라미 · 이니셜 · 색, 겹쳐서
  const 함께 = () => { const el = document.getElementById("함께"); if(!보는책){ if(el) el.innerHTML = ""; return; }
    return fetch("/api/협업", {method: "POST", body: JSON.stringify({일: "함께", 권: 보는책, 누가: 나.이름})}).then(r => r.json()).then(j => {
    if(!el || !j.함께 || !보는책) return;
    el.innerHTML = j.함께.map(u => `<span class="동" style="background:${u.색 || "#888"}" title="${u.이름} · ${u.소속 || ""} · ${u.직급 || ""} — 지금 보는 중">${이니셜(u.이름)}</span>`).join("");
  }).catch(() => {}); };
  window.함께보기 = 책 => { 보는책 = 책 || null; 함께(); };                // 시리즈 화면: 책을 고르면 그 책 사람들
  함께(); setInterval(함께, 5000);
  // 내 할 일 수 · 종 알림 = 새 원고 도착 (목록에서 '회 열기')
  fetch("/api/검수", {method: "POST", body: JSON.stringify({나: 나.이름})}).then(r => r.json()).then(j => {
    const n = (j.메모 || []).length + (j.확정 || []).length;
    const 수 = document.getElementById("할일수"), 점 = document.getElementById("종점");
    if(수){ 수.hidden = !n; 수.textContent = n; }
    const 원고 = j.원고 || [];
    if(점) 점.hidden = !원고.length;
    const L = document.getElementById("종목록");
    if(L && 원고.length) L.innerHTML = 원고.map(w => `<div class="종줄"><div><b>새 원고 도착</b><span>${w.회 * 1}회 · ${w.회차 || ""}${w.버전 ? ` v${w.버전}` : ""}${w.문항 ? ` · ${w.문항}문항` : ""}</span><small>${w.받은날 || ""}</small></div><a class="단추 작게" href="권편집기.html?권=${encodeURIComponent(권)}&회=${w.회}">회 열기</a></div>`).join("");
  }).catch(() => {});
  window.알림 = (t, ms) => { document.querySelectorAll(".알림").forEach(x => x.remove()); const el = document.createElement("div"); el.className = "알림"; el.setAttribute("role", "status"); el.textContent = t; document.body.appendChild(el); setTimeout(() => el.remove(), ms || 4000); };
})();
