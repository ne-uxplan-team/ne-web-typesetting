/* 관리 공통 (2026-12-01, dev-hr — 부가 페이지 화면 시안. 루트 감싸는 층 web/ — 명진님 편집기/ 는 안 고침). 역할 · 권한 표 · 가짜 데이터 읽기 · 관리 2depth 탭 · 보는 사람.
   화면 먼저 (동작은 나중): 계정 · 활동은 mock/*.json 가짜 데이터, 고쳐도 저장되지 않음. 진짜 로그인 · 서버 권한 확인은 다음 단계.
   근거: 기획/PRD.md 2 · 6장, 기획/정책_의견_정리_명진님_1126.md (역할 넷 · 한 사람 여러 역할 · 책마다 다른 역할 · D5),
         12/1 정함 — 역할 이름은 PRD 이름 · 책마다 역할 · 사람 · 역할 관리는 PM/팀장도 */
(function(){
  const roles = [
    // 12/8 지금 기능에 맞춤 (아래 권한표와 같이)
    {id: "편집자", 누구: "연구원 · 원고팀 · 개발팀", 설명: "원고 넣기 (원고가 없는 회) · 교정 (바로 반영) · 메모. 원고를 쓰는 사람 = 교정하는 사람", 책마다: false},
    {id: "PM/팀장", 누구: "PM · 팀장 (명진님 의견: 확정자)", 설명: "편집자 일 + 반영 안 함 · 교 확정 · 인쇄용 출고 · 원고 다시 넣기 · 디자인 반영 · 사람 추가 · 활동 기록", 책마다: false},
    {id: "디자이너", 누구: "디자인 (명진님 의견: 디자인 관리)", 설명: "피그마에서 디자인 값을 고치고 미리 보기 · 반영 · 되돌리기 · 메모 확인 (조판 · 디자인 수정 요청). 교정 · 원고 넣기에도 참여 (확정 · 출고는 안 함)", 책마다: false},
    {id: "최고관리자", 누구: "시스템 (명진님 의견: 시스템 관리)", 설명: "모든 책 · 모든 기능. 지금은 PM/팀장과 같은 권한으로 움직임 (로그인을 붙일 때 나눔)", 책마다: false},
  ];
  // [할 일, 편집자, PM/팀장, 디자이너, 최고관리자 (12/1: 모든 기능)] — "o" 됨 · "-" 안 됨 · "책" 담당 교재만 · "?:설명" 정할 것
  // 12/8 지금 기능에 맞춤 (기능 · 권한 코드는 그대로 — 표만). 뺀 줄: 시험 붓기 · 책조립틀 · 새 시리즈 · 교재 만들기 · 확정 전 인쇄용 PDF · 원고 되돌리기 · 문제 바꾸기 · 설정 (없는 기능 · 숨긴 기능).
  // 최고관리자 = 지금 코드에선 관리자와 같은 권한 · 범위만 모든 책. "책" (담당 교재만) 은 아직 구현 안 됨 — 지금은 모든 책 (범례에 적음)
  const permTable = [
    ["조판 · 판 · 기록 보기", "o", "o", "o", "o"],
    ["원고 넣기 (교정 화면, 원고가 없는 회)", "o", "o", "o", "o"],                // 교정 화면에서 누구나 보이고 서버도 역할 안 봄
    ["원고 다시 넣기 (원고가 있는 회를 새 원고로 — 고친 것은 기록만 남음)", "-", "책", "-", "o"],   // 12/7 PM 만 + 확인 창 (serve_parts/api.py · header-addon.js)
    ["교정 고치기 (바로 반영)", "o", "o", "o", "o"],
    ["메모 남기기", "o", "o", "o", "o"],
    ["남의 메모 확인 (내 작업 · 서버는 디자이너 · PM — 조판 화면 메모 칸에서는 누구나)", "-", "o", "o", "o"],   // serve_parts/collab.py 메모확인 = 디자이너 · PM
    ["반영 안 함 · 다시 반영", "-", "책", "-", "o"],
    ["교정용 PDF · 대화형 PDF", "o", "o", "o", "o"],
    ["디자인 미리 보기 (적용 전)", "-", "o", "o", "o"],                          // design-system.html 편집하기 잠금 (관리자 · 디자이너만) · 편집자는 교재 시스템 탭 없음
    ["교 확정 (1 · 2 · 3교 · 최종)", "-", "책", "-", "o"],
    ["인쇄용 출고 (최종 확정 뒤)", "-", "책", "-", "o"],                         // 인쇄소 최종본 = 책임자 한 명 (베타 뒤 다시 봄)
    ["디자인 값 반영 · 되돌리기 · 피그마 판", "-", "o", "o", "o"],                // 화면이 관리자 + 디자이너 허용
    ["사람 추가 · 역할 보기", "-", "책", "-", "o"],                               // 12/8 [사용자 추가] (admin-users.html)
    ["활동 기록 보기", "-", "o", "-", "o"],                                       // 모든 책
    ["보관 기록 보기 (옛 교정 기록 — 보기만)", "-", "o", "-", "o"],                // 12/10 /archive · 서버 /api/archive-* 도 PM · 최고관리자만 (POL-AUTH-06)
  ];
  const taskKinds = {확정: "confirmed", 출고: "progress", 디자인: "gold", 원고: "new-item", 권한: "caution", 로그인: "ink"};   // 활동 기록 일 → 배지 꼴 (ne.css .badge.*)
  const esc = t => String(t ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const J = u => fetch(u, {cache: "no-store"}).then(r => r.ok ? r.json() : null);
  const colors = ["#E60012", "#2F6FDE", "#1E9E62", "#7B4FD6", "#C3A15A", "#0E7490", "#B45309"];
  const color = s => colors[[...String(s)].reduce((a, c) => a + c.charCodeAt(0), 0) % colors.length];

  async function bookCatalog(){                                                // 분류표 (교재 조판 화면과 같은 곳) → [{권, 이름}]
    const category = (await J("../포맷/분류표.json") || {}).영어 || {}, out = [];
    for(const o of Object.values(category)) for(const v of Object.values(o || {})) for(const [n, s] of Object.entries((v && v.시리즈) || {})){
      if(n.startsWith("_")) continue;
      for(const b of s.권 || []) out.push({권: b.권 || b.이름, 이름: b.이름 || b.권, 시리즈: n});
    }
    return out;
  }
  // 보는 사람 (시연): 이름 칩 사용자 → mock 계정. 화면 비교용으로 ?view=superadmin|pm 로 바꿔 볼 수 있음
  function viewer(accounts){
    const nameText = (window.currentUser || {}).이름, q = {superadmin: "최고관리자", pm: "PM"}[new URLSearchParams(location.search).get("view")];   // 12/7 주소 값 영문 (superadmin · pm) → 판정은 한글 그대로
    let me = accounts.find(a => a.이름 === nameText) || accounts[0];
    if(q === "최고관리자") me = accounts.find(a => a.최고관리자) || me;
    if(q === "PM") me = accounts.find(a => !a.최고관리자 && a.역할 === "PM/팀장") || me;
    return me;
  }
  // 12/10 한 사람 = 역할 하나 (POL-AUTH-01 규칙 2) — 시안 계정도 '역할' 칸 하나. PM 이 맡은 교재로 묶기는 OPEN-13 (지금은 모든 책)
  const canManage = a => a && (a.최고관리자 || a.역할 === "PM/팀장");
  const pmBooks = a => a && (a.최고관리자 || a.역할 === "PM/팀장") ? ["전체"] : [];

  // 관리 2depth 탭 (띠머리 아래) — on = 사용자 · 권한 | 활동 기록 (12/2: '설정' 탭 뺌 — 사용자 요청)
  function tab(on, me){
    const tabs = [["사용자 · 권한", "/admin/users"], ["활동 기록", "/admin/activity"], ["보관 기록", "/admin/archive"]];   // 12/10 보관 기록 (보기만 — PM · 최고관리자)
    const q = new URLSearchParams(location.search).get("view"), suffixQuery = q ? `?view=${encodeURIComponent(q)}` : "";
    return `<nav class="admin-tab" aria-label="관리">${tabs.map(([t, u]) => `<a href="${u}${suffixQuery}"${t === on ? ' class="on" aria-current="page"' : ""}>${t}</a>`).join("")}</nav>`;
  }
  // 보는 사람 바꾸기 (시연 · 화면 비교용) — 최고관리자 화면 / PM 화면
  function switchView(me){
    return "";   // 12/2: 화면에서 뺌 (사용자 요청). 주소 ?view=superadmin|pm 은 그대로 됨
    const current = me.최고관리자 ? "최고관리자" : "PM";
    return `<div class="view-switch"><span>시연 — 이 화면을</span><div class="node" role="radiogroup" aria-label="보는 사람">${[["최고관리자", "최고관리자로"], ["PM", "PM/팀장으로"]].map(([v, t]) =>
      `<button role="radio" aria-checked="${v === current}" class="${v === current ? "on" : ""}" data-view="${v}">${t}</button>`).join("")}</div><span>보기</span></div>`;
  }
  function viewBtn(root){
    root.querySelectorAll("[data-view]").forEach(b => b.onclick = () => { const u = new URL(location.href); u.searchParams.set("view", {최고관리자: "superadmin", PM: "pm"}[b.dataset.view] || b.dataset.view); location.href = u; });
  }
  function guard(screenKey, need){                                              // 권한 없음 안내로
    location.replace(`/no-access?screen=${encodeURIComponent(screenKey)}&need=${encodeURIComponent(need)}&back=${encodeURIComponent(location.pathname)}`);
  }
  const draftNotice = t => (window.toast ? window.toast(t + " — 화면 시안이라 저장되지 않아요") : alert(t));

  window.adminKit = {역할들: roles, 권한표: permTable, 일종류: taskKinds, esc, J, 색: color, 책목록: bookCatalog, 보는사람: viewer, 관리가능: canManage, PM책: pmBooks, 탭: tab, 보기바꿈: switchView, 보기단추: viewBtn, 막기: guard, 시안알림: draftNotice};
})();
