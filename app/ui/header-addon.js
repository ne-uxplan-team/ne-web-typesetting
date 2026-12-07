/* 머리 덧붙이기 (2026-12-01, dev-hr — 루트 감싸는 층). 명진님 편집기/ui/header.js 는 고치지 않고, 그것이 만든 머리 뒤에 덧붙임.
   - GNB 1depth '관리' (사용자 · 권한 / 활동 기록 / 설정) — PM/팀장 · 최고관리자만 (시연: 이름 칩 역할 '관리자')
   - 이름 칩 차림엔 개인 것만: 내 계정 · 로그아웃 (관리자 설정 링크는 관리 › 설정으로 옮겼으니 뺌)
   명진님 화면 (/editor/*.html) 에는 server/render.py 가 이 파일을 끼워 넣고, 우리 화면 (app/pages/) 은 직접 부름. header.js 다음에 불러야 함 */
(function(){
  const h = document.querySelector("header.머리"), 나 = window.내정보 || {};
  if(!h || h.dataset.덧붙임) return;
  h.dataset.덧붙임 = "1";
  const nav = h.querySelector("nav");
  // 12/7 활동 기록 — 이름을 고른 사람이면 /api/ POST (JSON) 마다 _누가 를 실어 보냄 → 서버가 '누가' 를 남김 (server/serve_parts/activity.py).
  // 창구마다 화면 코드를 고치지 않으려고 fetch 한 곳에서. '_' 로 시작하는 칸은 서버가 저장하지 않음 (편집저장 등)
  if(나.이름 && !나.선택안함){
    const 원래 = window.fetch.bind(window);
    window.fetch = (u, o) => {
      try {
        const p = new URL(typeof u === "string" ? u : u.url, location.href).pathname;
        if(p.startsWith("/api/") && o && String(o.method || "GET").toUpperCase() === "POST" && typeof o.body === "string"){
          const q = JSON.parse(o.body || "{}");
          if(q && typeof q === "object" && !Array.isArray(q) && !q._누가) o = {...o, body: JSON.stringify({...q, _누가: 나.이름})};
        }
      } catch(e){}
      return 원래(u, o);
    };
  }
  // 12/7 동시 접속 (함께 보는 사람 동그라미 — 알림 종 왼쪽) 숨김 (사용자 요청). header.js 는 안 고침 — 보는 중 기록 (/api/협업 '함께') 은 그대로 돌고 화면에만 안 보임. 다시 보이려면 true
  const 함께_보임 = false;
  const 함께칸 = h.querySelector("#함께");
  if(함께칸 && !함께_보임) 함께칸.style.display = "none";
  const 교정_보임 = false;                                               // 12/2 일단 숨김 — 다시 보이려면 true (주소 /proofing 은 그대로 열림)
  if(nav && 교정_보임){                                                  // GNB '교정' — 모두 (12/2, header.js 대신 여기서 — web/proofing.html)
    const a = document.createElement("a");
    a.href = "/proofing"; a.textContent = "교정";
    if(h.dataset.on === "교정"){ a.className = "on"; a.setAttribute("aria-current", "page"); }
    nav.appendChild(a);
  }
  if(nav && 나.역할 === "관리자"){
    const a = document.createElement("a");
    a.href = "/admin/users"; a.textContent = "관리";
    if(h.dataset.on === "관리"){ a.className = "on"; a.setAttribute("aria-current", "page"); }
    nav.appendChild(a);
  }
  // 교정 = 책 안 3depth (12/2) — 교재 상세 '조판 열기' 아래 · 내 작업 책 카드 '검수' 옆에 [교정] 단추. 두 화면 다 다시 그려지므로 지켜보며 끼움
  const 교정단추 = () => {
    for(const 줄 of document.querySelectorAll(".바로들")){                // series.html 교재 상세
      const 조판 = 줄.querySelector('a[href^="book-editor.html"]');
      if(!조판 || 줄.querySelector("[data-교정]")) continue;
      const 권 = new URL(조판.href).searchParams.get("권"), a = document.createElement("a");
      a.className = "단추 크게"; a.dataset.교정 = ""; a.href = "/proofing?권=" + encodeURIComponent(권);
      a.innerHTML = "교정 열기" + (조판.querySelector("svg") ? 조판.querySelector("svg").outerHTML : "");
      조판.after(a);
    }
    for(const 줄 of document.querySelectorAll(".단추들")){                // my-work.html 책 카드
      const 검수 = 줄.querySelector('a[href^="my-work.html?권="]');
      if(!검수 || 줄.querySelector("[data-교정]")) continue;
      const a = document.createElement("a");
      a.className = "단추"; a.dataset.교정 = ""; a.textContent = "교정";
      a.href = "/proofing?권=" + encodeURIComponent(new URL(검수.href).searchParams.get("권"));
      검수.after(a);
    }
  };
  교정단추();
  new MutationObserver(교정단추).observe(document.body, {childList: true, subtree: true});

  // 책 안 탭 (12/7) — 책 띠 오른쪽 [교정 · 조판 · 교재 시스템]. 그 책에서의 역할마다 보이는 탭 · 처음 열리는 탭이 다름.
  // 처음 열리는 탭 = 내 작업 책 카드 (이어서 …) · 교재 상세 (… 열기) · 책 띠의 책 이름. 탭은 11/17 에 뺐던 것 — 명진님 book-bar.js 는 안 고치고 여기서 끼움.
  // 지금은 숨김: 교정툴이 책별 조판 원고를 읽기 전에는 탭이 '이 책의 교정' 으로 오해됨 → 위 교정 단추로만 들어감. 보이려면 true
  const 책탭_보임 = true;                                                // 12/7 사용자 요청으로 켬
  const 탭차례 = ["교정", "조판", "교재 시스템"];
  const 탭표 = {                                                          // 12/7 사용자 정함
    "편집자": {탭: ["교정", "조판"], 처음: "교정"},
    "디자이너": {탭: ["조판", "교재 시스템"], 처음: "조판"},
    "PM/팀장": {탭: ["교정", "조판", "교재 시스템"], 처음: "조판"},          // 최고관리자도 이 줄
  };
  if(책탭_보임) (async () => {
    // 역할 = 시안 계정 (mock/accounts.json) 의 그 책 역할 — 이름 칩 사용자 이름으로 찾음. 없으면 이름 칩 역할 (관리자 → PM/팀장 · 나머지 → 편집자).
    // 시연 · 확인용: 주소 ?보기=편집자|디자이너|PM 이면 그 역할로
    const 계정들 = await fetch("/web/mock/accounts.json", {cache: "no-store"}).then(r => r.ok ? r.json() : {}).then(D => Object.values(D).find(Array.isArray) || []).catch(() => []);
    const 내계정 = 계정들.find(a => a.이름 === 나.이름);
    const 보기 = new URLSearchParams(location.search).get("보기");
    const 역할 = 권 => {
      if(보기 === "PM" || 보기 === "최고관리자") return "PM/팀장";
      if(탭표[보기]) return 보기;
      if(나.역할 === "디자이너") return "디자이너";                        // 12/7 이름 칩 역할 디자이너 (header.js 가 관리자 · 디자이너 · 편집자 셋으로 앎) 가 먼저
      if(내계정){
        if(내계정.최고관리자) return "PM/팀장";
        const r = (내계정.책역할 || []).find(x => x.권 === 권);
        if(r && 탭표[r.역할]) return r.역할;
      }
      return 나.역할 === "관리자" ? "PM/팀장" : "편집자";
    };
    const 주소 = (탭, 권) => {
      const k = encodeURIComponent(권);
      if(탭 === "교정") return "/proofing?권=" + k;
      if(탭 === "교재 시스템") return "/editor/design-system.html?권=" + k;
      const 위치 = window.조판위치 ? window.조판위치.읽기(권) : {};          // 조판 = 마지막에 보던 회 · 문항
      return "/editor/book-editor.html?권=" + k + (위치.회 ? "&회=" + 위치.회 : "") + (위치.문항 ? "&문항=" + 위치.문항 : "");
    };
    const 처음 = 권 => 탭표[역할(권)].처음;
    const 권값 = a => { try { return new URL(a.href, location.href).searchParams.get("권"); } catch(e){ return null; } };
    const 지금탭 = n => n.dataset.on === "교정" ? "교정" : n.dataset.on === "조판" ? "조판" : /design-system\.html$/.test(location.pathname) ? "교재 시스템" : "";
    const 권 = window.책 ? await window.책.then(B => B.권).catch(() => null) : null;
    const 끼우기 = () => {
      if(권) for(const n of document.querySelectorAll("nav.책띠")){             // 책 띠 오른쪽 탭
        const 안 = n.querySelector(".안");
        if(!안 || 안.querySelector(".책탭")) continue;
        const 여기 = 지금탭(n), 보일 = 탭차례.filter(t => 탭표[역할(권)].탭.includes(t));
        const d = document.createElement("div");
        d.className = "책탭"; d.setAttribute("role", "navigation"); d.setAttribute("aria-label", "책 안 화면");
        d.style.cssText = "margin-left:-16px;";                            // 첫 탭 글자를 화면 왼쪽 글자 선에 맞춤 (탭 옆 여백 16px)
        d.innerHTML = 보일.map(t => `<a href="${주소(t, 권)}"${t === 여기 ? ' class="on" aria-current="page"' : ""}>${t}</a>`).join("");
        안.appendChild(d);
        // 12/7 경로 줄 숨김 (사용자 요청) — 탭이 보일 때만. 탭을 숨기면 (책탭_보임 false) 경로가 그대로 나옴. 지우지 않고 감춤
        const 경로 = 안.querySelector(".경로"); if(경로) 경로.style.display = "none";
        // (12/7 앞 시안: 경로 밑 줄에 탭 — flex-basis:100%;height:44px;margin:-12px 0 0 -16px + .안 padding-top:14px)
        const 이름 = n.querySelector("a.책이름");                            // 책 이름 → 처음 탭
        if(이름){ 이름.href = 주소(처음(권), 권); 이름.title = 처음(권) + "(으)로"; }
      }
      for(const a of document.querySelectorAll('.바로들 a.빨강[href^="book-editor.html"]:not([data-첫탭])')){   // 교재 상세 '조판 열기' → 처음 탭
        const k = 권값(a); if(!k) continue;
        a.dataset.첫탭 = ""; a.href = 주소(처음(k), k);
        if(a.firstChild && a.firstChild.nodeType === 3) a.firstChild.nodeValue = 처음(k) + " 열기";
      }
      for(const a of document.querySelectorAll('.단추들 a.빨강[href^="book-editor.html"]:not([data-첫탭])')){   // 내 작업 책 카드 '이어서 조판' → 처음 탭
        const k = 권값(a); if(!k) continue;
        a.dataset.첫탭 = "";
        if(처음(k) === "조판") continue;                                     // 조판이면 그대로 (회 · 문항 이어서)
        a.href = 주소(처음(k), k);
        if(a.firstChild && a.firstChild.nodeType === 3) a.firstChild.nodeValue = "이어서 " + 처음(k);
      }
      for(const a of document.querySelectorAll('.협오른 a[href^="book-editor.html"]:not([data-첫탭])')){   // 내 작업 진행 중 교재 (협업 판) '조판 열기 →' → 처음 탭
        const k = 권값(a); if(!k) continue;
        a.dataset.첫탭 = "";
        if(처음(k) === "조판") continue;
        a.href = 주소(처음(k), k);
        if(a.firstChild && a.firstChild.nodeType === 3) a.firstChild.nodeValue = 처음(k) + " 열기 →";
      }
    };
    끼우기();
    new MutationObserver(끼우기).observe(document.body, {childList: true, subtree: true});
  })();
  const 차림 = document.getElementById("나차림");
  if(차림){
    const 옛 = 차림.querySelector('a[href="admin-settings.html"]');
    if(옛) 옛.remove();
    const 자리 = 차림.querySelector("hr");                                  // 사용자 바꾸기 (시연) 목록 뒤 · 시연 초기화 앞
    const 묶음 = document.createElement("div");
    묶음.style.display = "contents";
    묶음.innerHTML = '<hr><a href="/account" role="menuitem">내 계정</a><a href="/login" role="menuitem" data-로그아웃>로그아웃</a>';
    자리 ? 차림.insertBefore(묶음, 자리) : 차림.appendChild(묶음);
    묶음.querySelector("[data-로그아웃]").onclick = () => { try { localStorage.removeItem("사용자"); localStorage.removeItem("교정자"); } catch(e){} };
  }
})();
