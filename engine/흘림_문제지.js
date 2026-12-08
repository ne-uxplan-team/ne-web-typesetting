/* 흘리기 · 문제지 쪽 — 쪽 틀대로 단에 문항 · 문항 사이 (G14) · 이어 흐름 · 맞춤 사다리 — heullim.js 를 넷으로 나눔 (2026-11-20 정리 · 내용 그대로). 읽는 순서: 흘림_공통 → 흘림_문항 → 흘림_문제지 → 흘림_해설 (typeset.html) */
(function(){
const NB = window.NB, 흘림 = NB.흘림 = NB.흘림 || {s: {BOX: null, CHECK: null, 지금문항: null, 단폭: 0}}, 상태 = 흘림.s;   // S = 파일끼리 같이 쓰는 값 (상자 값 · 체크 모양 · 지금 문항 · 단 폭)
const {CIRC, HANGUL, P, PT, blank, check, measure, plain, runs, 간격맞추기, 글, 글꼴, 잣대, 정답자리, 한줄, boxStyle, choiceParas, choiceParas0, footParas, groupHead, headPara, itemBlock, longParas, passageParas, 꾸밈풀기, 둘째탭, 배점, 줄이기, 짝선지, 화살표칸, 화살표칸0} = 흘림;
/* ---------- 문제지 쪽 ---------- */
/* 쪽 나눔은 회 틀(책조립틀 — 원고/파이널/조립표_회.json)이 정본. 넘치면 경고만 — 고치기는 원고 쪽(원고팀 · 편집자)에서 (2026-11-16: 손보기 없앰) */
NB.흘리기_문제지 = function(BB, J, opt){
  NB.체크기록 = []; NB.컴포넌트 = opt.컴포넌트;                       // 디자인틀 컴포넌트 (글 · 엔진값) — NB.부품 (모양 SVG) 과 다름
  상태.BOX = opt.컴포넌트.지문_상자.엔진값;
  상태.안내문차례 = new Map();                                          // 안내문 꼴 차례 — 회마다 새로 (흘림_문항.js boxStyle)
  상태.회 = +BB.set || 1;                                                 // 회 번호 — 편지 꼴 회마다 돌려 쓰기 (흘림_문항.js boxStyle, T3-12)
  상태.CHECK = (opt.컴포넌트.교사용_체크 || {}).엔진값 || null;
  const G = J.문제지, warns = [], plan = JSON.parse(JSON.stringify(J["1회_쪽틀"])), 문항쪽 = {}, 채움 = [], 맞춤 = [];   // 맞춤 = 넘침 맞춤 사다리를 쓴 쪽 · 단계 · 채움 = 쪽마다 단 높이 쓴 양 (회 틀 버티기 시험 — F)
  const 책 = J.책_쪽 || null;                                          // 책 쪽 번호 (차례용): 앞부속 + 회당 쪽수 × (회 − 1) + 1 — 권 설정 › 책_쪽 (파이널 1회 표지 = 8, 2026-11-17). 시험지 쪽 번호(1~13)는 회안쪽
  const startPage = opt.시작쪽 || (책 ? 책.앞부속_쪽수 + 1 + 책.회당_쪽수 * ((BB.set || 1) - 1) : 6), colW = G.단.폭, gap = G.단.간격;
  const byQ = {}; for(const o of BB.items) byQ[o.q_number] = o;
  const 묶음들 = [...BB.groups];                                        // 회 틀 › 묶음 ('31~34 왼단 위') 인데 원고에 묶음이 없고 그 문항들 발문이 모두 같으면 = 공통 지시 묶음 — 지시문은 묶음 첫 문항 위에 한 번 '[31~34] …', 문항은 번호만 · [3점] 은 지문 끝 (회 틀 _묶음규칙 · 1차 수정 피드백 T4-10 · T4-11, 12/8)
  for(const sp of plan.쪽) for(const e of sp.묶음 || []){
    const m = String(e).match(/^(\d+)~(\d+)/); if(!m) continue;
    const a = +m[1], b = +m[2], qs = []; for(let n = a; n <= b; n++) qs.push(byQ[n]);
    if(묶음들.some(g => g.from === a && g.to === b) || qs.some(o => !o)) continue;
    const 발문 = plain(qs[0].stem || []).trim(); if(!발문 || qs.some(o => plain(o.stem || []).trim() !== 발문)) continue;
    묶음들.push({id: `${BB.set || ""}-G${a}-${b}`, from: a, to: b, stem: qs[0].stem, passage: [], footnotes: [], _공통지시: true});
    for(const o of qs) byQ[o.q_number] = {...o, stem: []};
  }
  const groupAt = {}; for(const g of 묶음들) groupAt[g.from] = g;
  const used = new Set();
  const pages = [];
  const rules = (no, 첫) => {                                          // 머리선 · 가운데 선 — 첫 = 회 첫 시험지 쪽 (지면 › 본문_글상자_높이 › 첫쪽 이 있으면)
    const left = no % 2 === 0, L = left ? G.여백.바깥 : G.여백.안쪽, x0 = L, x1 = L + colW * 2 + gap;
    const hd = G.쪽머리_자리.선, mid = x0 + colW + gap / 2, 높 = 첫 || G.본문_글상자_높이.일반쪽, hy = 첫 ? 첫.선y : hd.y;
    const 위 = G.가운데_세로선.위 === "머리선" ? hy : 높.위 + 0.09;           // 디자인틀 1차: 가운데 선이 머리선에서 시작
    return [{종류: "GraphicLine", 경로: `M${x0} ${hy} L${x1} ${hy}`, 선: "문제지:강조_주", 선굵기: hd.굵기_pt * PT, 순서: 1},
            {종류: "GraphicLine", 경로: `M${mid} ${위} L${mid} ${높.아래 - 0.09}`, 선: "문제지:강조_주", 선굵기: G.가운데_세로선.굵기_pt * PT, 순서: 1}];
  };
  const 머리 = ((opt.컴포넌트.쪽_머리 || {}).엔진값) || {};                // 쪽 머리 자리 (디자인틀 컴포넌트/쪽_머리 › 엔진값 — 없으면 이전 자리)
  const 머리글 = 머리.글 || {y: 8.2, h: 7}, 머리번호 = 머리.쪽번호 || {y: 6.5, h: 9, w: 12};
  const textFrame = (x, y, w, h, paras, 순서) => ({종류: "TextFrame", x, y, w, h, 안여백: [0,0,0,0], 세로맞춤: "TopAlign", 문단: paras, 순서: 순서 || 2});
  // 회 표지 (임시 — 컴포넌트/회_표지.json, 디자인 받을 자리)
  const 표지 = opt.컴포넌트.회_표지;
  const 표지요소 = ((표지 || {}).엔진값 || {}).요소;
  if(plan.회표지쪽 && !opt.문항만 && 표지요소){                           // 회 표지 = 도비라 (디자인틀 › 회_표지 › 엔진값 › 요소 — 사각형 · 선 · 글 (기준선) · 글상자 (너비 = 글))
    const no = startPage, E = 표지.엔진값, dx = (no % 2 === 0) === (E.기준쪽 === "오른쪽") ? (E.왼쪽쪽_옮김 || 0) : 0;
    const 글값 = k => String(((표지.글 || {})[k] ?? k)).replace("{회}", BB.set).replace("{확인문구}", () => (J.회정보 || {}).확인문구 || (NB.경고.push(`${BB.set}회 확인 문구 없음 (권 설정 › 회 › 확인문구)`), "(확인 문구 — 정해지지 않음)"));
    const 글틀 = (e, t) => { const S = NB.paraStyle(e.역할), et = NB.emTop(NB.fontKey(S.서체, S.굵기)), y = e.기준선 - et * S.크기 * PT;
      return {...textFrame(e.x + dx, y, e.w, S.크기 * PT * 1.5, [P(e.역할, [{글: t}], {정렬: {가운데: "CenterAlign", 오른쪽: "RightAlign"}[e.정렬] || "LeftAlign", 앞: 0, 뒤: 0})]), 순서: 2}; };
    const frs = [];
    for(const e of E.요소){
      if(e.종류 === "사각형") frs.push({종류: "Rectangle", x: e.x + dx, y: e.y, w: e.w, h: e.h, 선: "문제지:먹", 선굵기: e.선_pt * PT, 모서리: Math.min(e.모서리 || 0, e.h / 2), ...(e.면 ? {채움: e.면} : {}), 순서: 1});
      else if(e.종류 === "선") frs.push({종류: "GraphicLine", 경로: `M${e.x1 + dx} ${e.y1} L${e.x2 + dx} ${e.y2}`, 선: "문제지:먹", 선굵기: e.선_pt * PT, ...(e.점선 ? {파선: e.점선.map(v => v * PT), 선끝: "둥글게"} : {}), 순서: 1});
      else if(e.종류 === "글") frs.push(글틀(e, 글값(e.글)));
      else if(e.종류 === "글상자"){                                       // 너비 = 글 폭 + 좌우 안여백 (줄바꿈 없음)
        const t = 글값(e.글), S = NB.paraStyle(e.역할), w = NB.width(t, NB.attrs(S, null, null, {})) * PT + 2 * e.안여백;
        frs.push({종류: "Rectangle", x: e.x + dx, y: e.위, w, h: e.h, 선: "문제지:먹", 선굵기: e.선_pt * PT, 채움: e.면, 순서: 1});
        frs.push(글틀({...e, x: e.x + e.안여백, w: w - e.안여백, 정렬: "왼쪽"}, t));
      }
    }
    pages.push({쪽: no, 마스터: (G.회표지 || {}).쪽번호 === false ? "빈" : "문제지", 글상자: frs});
  } else if(plan.회표지쪽 && !opt.문항만){
    const no = startPage, L = no % 2 === 0 ? G.여백.바깥 : G.여백.안쪽, W = colW * 2 + gap;
    pages.push({쪽: no, 마스터: (G.회표지 || {}).쪽번호 === false ? "빈" : "문제지", 글상자: [   // 회 표지 쪽 번호 — 디자인틀 › 지면 › 문제지 › 회표지
      {종류: "Rectangle", x: L, y: 60, w: W, h: 70, 선: "문제지:먹", 선굵기: 0.5 * PT, 순서: 1},
      textFrame(L, 68, W, 12, [P("회 표지 글", [{글: 글(표지, "제목").replace("{회}", BB.set)}], {정렬: "CenterAlign"})]),
      textFrame(L, 84, W, 14, [P("쪽 머리 글", [{글: 글(표지, "과목")}], {정렬: "CenterAlign", 크기: 글(표지, "과목크기")})]),
      textFrame(L + 6, 112, W - 12, 12, (글(표지, "배점안내") || []).map(t => P("배점 안내", [{글: t}]))),
      textFrame(L, 140, W, 8, [P("하시라 글", [{글: 글(표지, "임시")}], {정렬: "CenterAlign", 색: "문제지:회색_60"})]),
    ]});
  }
  const 끝쪽 = Math.max(...plan.쪽.map(x => x.회안쪽));                    // 회 마지막 시험지 쪽 (확인 사항 상자 자리)
  for(const sp of plan.쪽){
    const no = startPage + (plan.회표지쪽 ? 1 : 0) + sp.회안쪽 - 1;
    for(const e of [...sp.왼, ...sp.오른]){ const m = String(e).match(/^(\d+)(?:~(\d+))?/); if(m) for(let n = +m[1]; n <= +(m[2] || m[1]); n++) 문항쪽[n] = 문항쪽[n] || no; }
    if(opt.문항만 && 문항쪽[opt.문항만] !== no) continue;                  // 미리 보기: 이 문항이 있는 쪽 하나만 (회 틀이 쪽을 정하니 앞쪽을 안 짜도 같음)
    const left = no % 2 === 0, L = left ? G.여백.바깥 : G.여백.안쪽;
    const 첫 = sp.회안쪽 === 1 && 머리.첫쪽 && G.본문_글상자_높이.첫쪽 ? G.본문_글상자_높이.첫쪽 : null;   // 회 첫 시험지 쪽 — 큰 머리 (디자인틀 1차 1쪽)
    const top = (첫 || G.본문_글상자_높이.일반쪽).위, bottom = (첫 || G.본문_글상자_높이.일반쪽).아래, colH = bottom - top;
    const 확인 = G.확인사항 && sp.회안쪽 === 끝쪽 && !opt.문항만 ? G.확인사항 : null, colH2 = 확인 ? colH - 확인.h - (확인.위간격 || 0) : colH;   // 오른단 높이 — 마지막 쪽은 확인 사항 상자만큼 짧음 (1차 피드백 T3-37, 지면 › 문제지 › 확인사항)
    const frames = [...rules(no, 첫)];
    const W = colW * 2 + gap;
    if(첫){
      const T = (opt.컴포넌트.쪽_머리 || {}).첫쪽글 || {};
      for(const g of 머리.첫쪽.글줄 || []) frames.push(textFrame(L, g.y, W, g.h, [P("쪽 머리 글", [{글: T[g.칸] || "", 덮어씀: g.덮어씀 || {}}], {정렬: "CenterAlign"})]));
      for(const t of 머리.첫쪽.꼬리표 || []){
        const x = t.오른쪽 != null ? L + W - t.오른쪽 - t.w : L + (t.x || 0);
        frames.push({종류: "Rectangle", x, y: t.y, w: t.w, h: t.h, 선: "문제지:강조_주", 선굵기: t.선굵기_pt * PT, 모서리: t.모서리, 순서: 1});
        frames.push(textFrame(x, t.글y ?? t.y, t.w, t.글h ?? t.h, [P(t.역할 || "쪽 머리 글", [{글: (T[t.칸] || "").replace("{회}", BB.set), 덮어씀: t.덮어씀 || {}}], {정렬: "CenterAlign"})]));   // 꼬리표 글 역할 = 디자인틀 (1차: 교시 = 쪽 번호 서체)
      }
    } else frames.push(textFrame(L, 머리글.y, W, 머리글.h, [P("쪽 머리 글", [{글: 글(opt.컴포넌트.쪽_머리)}], {정렬: "CenterAlign"})]));   // 시험지형 쪽 머리
    frames.push(textFrame(left ? L : L + W - 머리번호.w, 머리번호.y + (첫 && 머리번호.첫쪽_선따라 ? 첫.선y - G.쪽머리_자리.선.y : 0), 머리번호.w, 머리번호.h, [P("회 안 쪽 번호", [{글: String(sp.회안쪽)}], {정렬: left ? "LeftAlign" : "RightAlign"})]));
    const MS = (((opt.컴포넌트.간격 || {}).엔진값) || {}).문항사이 || {};  // 문항 사이 (G14) — 디자인틀 › 간격 › 문항사이: 잣대 '글자' = 앞 마지막 줄 기준선 → 다음 첫 줄 대문자 윗선 · '틀' = 글상자 사이
    const 덧 = (a, b) => MS.잣대 === "글자" ? 잣대(a[a.length - 1], true) + 잣대(b[0], false) : 0;
    const 사이최소 = MS.최소 || 0, 사이최대 = MS.최대 ?? Infinity;          // 문항 사이 (G14) — 보통 쪽 · 단을 넘어 흐르는 쪽이 같이 쓰는 한 곳 (2026-11-20 정리 — 전엔 두 곳에서 따로 셈)
    const 고르게 = (가용, n) => n > 0 ? Math.max(사이최소, Math.min(사이최대, 가용 / n)) : 0;   // 남는 높이 (가용) 를 n 사이에 고르게 · 최소 · 최대
    const 앞값 = (G, d) => Math.max(0, G - d);                          // 글자 기준 문항 사이 G → 다음 문항 첫 단락 '앞' (d = 덧 — 앞 줄 기준선 아래 · 다음 줄 대문자 윗선 위)
    상태.단폭 = colW;
    const 짜기 = () => [sp.왼, sp.오른].map(list => {
      const blocks = [];
      let 앞묶음 = null;                                                // 묶음 지문 바로 뒤 같은 단에 그 묶음 문항이 오면 한 덩이 (G12 상자 → 다음 문항 발문 = 간격 규칙)
      for(const [j, e] of list.entries()){
        if(typeof e === "string"){                                     // '41~42 지문' — 묶음 지시 + 묶음 지문
          const g = 묶음들.find(g => e.startsWith(`${g.from}~${g.to}`));
          if(!g){ warns.push(`쪽 틀 '${e}' 묶음 없음`); continue; }
          used.add(g.id);
          const gp = [groupHead(g), ...longParas(g.passage, colW), ...footParas(g.footnotes)];
          if(groupAt[list[j + 1]] === g) 앞묶음 = gp; else blocks.push(Object.assign(간격맞추기(gp), {_묶음: g.id}));   // _묶음 = 묶음 지문만 든 블록 (이어 흐름 쪽에서 다음 단 첫 문항과 한 덩이로)
          continue;
        }
        const o = byQ[e];
        if(!o){ warns.push(`${e}번 원고 없음`); continue; }
        const b = 앞묶음 || []; 앞묶음 = null;
        const g = groupAt[e];
        if(g && !used.has(g.id)){ used.add(g.id); b.push(groupHead(g), ...longParas(g.passage, colW), ...footParas(g.footnotes)); }
        b.push(...itemBlock(o, colW, BB));
        blocks.push(Object.assign(간격맞추기(b), {_묶음문항: g ? g.id : null}));
      }
      const hs = blocks.map(b => measure(b, colW)), 덧들 = blocks.slice(1).map((b, k) => 덧(blocks[k], b));
      return {list, blocks, hs, 덧들, sum: hs.reduce((a, b) => a + b, 0) + 덧들.reduce((a, d) => a + 앞값(사이최소, d), 0)};
    });
    /* 넘침 맞춤 사다리 (엔진 공통 — 순서 · 값 · 한도는 디자인틀 › 맞춤 › 엔진값 › 사다리). 쪽 · 단에 안 들어가면 단계마다 값을 하나씩 (한도까지만) 바꿔 다시 짜 봄.
       들어가면 그 단계를 기록 (맞춤 n단계), 끝까지 안 되면 원래대로 두고 지금처럼 경고 — 쪽은 넘기지 않음. 사다리가 없는 디자인틀은 경고만 */
    const 이어 = cs => { const bs = [...cs[0].blocks, ...cs[1].blocks]; return bs.map((b, k) => k ? [{...b[0], 덮어씀: {...b[0].덮어씀, 앞: 앞값(사이최소, 덧(bs[k - 1], b))}}, ...b.slice(1)] : b); };   // 이어 흐름 — 문항 사이 최소 (G14, 글자 기준)
    const 들어감 = cs => cs[0].sum <= colH ? cs[1].sum <= colH2 + 0.5
      : !NB.layFrame({w: colW, h: colH, 안여백: [0, 0, 0, 0], 문단: JSON.parse(JSON.stringify(이어(cs).flat())), 이음틀: [{x: colW + gap, y: 0, w: colW, h: colH2, 안여백: [0, 0, 0, 0]}]}, 0, 0, {학생: true}).over;
    const 그때 = {used: [...used], 체크: (NB.체크기록 || []).length, 경고: NB.경고.length, warns: warns.length};
    const 되돌림 = () => { used.clear(); 그때.used.forEach(x => used.add(x)); (NB.체크기록 || []).length = 그때.체크; NB.경고.length = 그때.경고; warns.length = 그때.warns; };
    let cols = 짜기();
    const 사다리 = (((opt.컴포넌트.맞춤 || {}).엔진값) || {}).사다리;
    if(사다리 && !들어감(cols)){
      const 원래 = NB.컴포넌트, 바꾼 = JSON.parse(JSON.stringify(원래));
      const 놓기 = (자리, v) => { const k = 자리.split("."), o = k.slice(0, -1).reduce((a, x) => a[x] = a[x] || {}, 바꾼); o[k[k.length - 1]] = v; };
      let 됨 = null;
      for(const [i, r] of 사다리.entries()){
        if(!r.자리) continue;                                             // 자리 없는 단계 (줄이기 — 늘 켜짐) 는 건너뜀
        for(const v of r.값){
          r.자리.forEach(x => 놓기(x, v)); NB.컴포넌트 = 바꾼; 상태.BOX = 바꾼.지문_상자.엔진값;
          되돌림(); const c = 짜기();
          if(들어감(c)){ cols = c; 됨 = {단계: i + 1, 이름: r.이름, 값: v,    // 앞 단계 값은 그대로 쌓임 — 기록에 같이 (11/20 명진)
            앞단계: 사다리.slice(0, i).map((x, j) => x.자리 ? {단계: j + 1, 이름: x.이름, 값: x.값[x.값.length - 1]} : null).filter(Boolean)}; break; }
        }
        if(됨) break;
      }
      NB.컴포넌트 = 원래; 상태.BOX = 원래.지문_상자.엔진값;
      if(됨) 맞춤.push({쪽: no, 회안쪽: sp.회안쪽, 문항: [...sp.왼, ...sp.오른], ...됨});
      else { 되돌림(); cols = 짜기(); }
    }
    if(cols[0].sum > colH){                                            // 왼단이 넘치면 SYNC 처럼 두 단을 한 흐름으로 (인디자인: 한 회 = 이야기 하나 — 학생 PDF 12쪽 31번 왼단 → 오른단)
      const 블록들 = [];                                                  // 묶음 지문 블록 + 그 묶음 첫 문항 = 한 덩이 (상자 → 발문 = G12, 남는 높이 안 받음 — 동료 시안 10쪽 (D) → 43번 3.6 mm)
      for(const b of [...cols[0].blocks, ...cols[1].blocks]){ const 앞 = 블록들[블록들.length - 1]; if(앞 && 앞._묶음 && 앞._묶음 === b._묶음문항) 블록들[블록들.length - 1] = 간격맞추기([...앞, ...b]); else 블록들.push(b); }
      const 덧들2 = 블록들.slice(1).map((b, k) => 덧(블록들[k], b));
      const 잇기 = 사이 => 블록들.map((b, k) => k ? [{...b[0], 덮어씀: {...b[0].덮어씀, 앞: 앞값(사이[k - 1], 덧들2[k - 1])}}, ...b.slice(1)] : b);   // 문항 사이 (G14, 글자 기준) − 덧 = 단락 앞
      const 짜보기 = all => NB.layFrame({w: colW, h: colH, 안여백: [0, 0, 0, 0], 문단: JSON.parse(JSON.stringify(all.flat())), 이음틀: [{x: colW + gap, y: 0, w: colW, h: colH2, 안여백: [0, 0, 0, 0]}]}, 0, 0, {학생: true});
      let 사이 = 덧들2.map(() => 사이최소);                         // 왼단 = 흐름이 단 끝까지 채움 → 문항 사이 최소 · 오른단 = 남는 높이를 그 단 문항 사이에 고르게 (G14 · 최대) — 동료 시안 1쪽 19 → 20 (2026-11-19 명진: 간격은 다 규칙으로)
      let all = 잇기(사이);
      if(MS.이어같게 && 덧들2.length){                                     // 문항 사이를 쪽 안에서 모두 같게 (디자인틀 › 간격 › 문항사이 › 이어같게 — 1차 피드백 T3-17: 18 → 19 · 19 → 20 이 달랐음) — 넘치지 않는 가장 큰 같은 값 (최소 · 최대 사이)
        const 됨 = G => !짜보기(잇기(덧들2.map(() => G))).over;
        let lo = 사이최소, hi = Math.min(사이최대, colH);
        if(됨(lo)){ for(let i = 0; i < 18; i++){ const m = (lo + hi) / 2; if(됨(m)) lo = m; else hi = m; } 사이 = 덧들2.map(() => lo); all = 잇기(사이); }
      } else
      { const r = 짜보기(all), 첫문단 = []; let i = 0; for(const b of all){ 첫문단.push(i); i += b.length; }
        const 단 = 첫문단.map(i => (r.paraCols || [])[i]), 오른 = [...단.keys()].filter(k => k && 단[k] === 1 && ((r.paraTops || [])[첫문단[k]] ?? 0) > 0.5);   // 오른단에서 시작하는 문항 (단 맨 위 제외 — 앞 문항이 왼단에서 넘어와도)
        const 남 = colH2 - r.bottom;
        if(오른.length && 남 > 0.5 && 단[단.length - 1] === 1){ const G = 고르게(사이최소 * 오른.length + 남, 오른.length); 오른.forEach(k => 사이[k - 1] = G); all = 잇기(사이); } }
      const story = "쪽" + no;
      frames.push({...textFrame(L, top, colW, colH, all.flat()), story});
      frames.push({...textFrame(L + colW + gap, top, colW, colH2, []), story, 이어짐: true});
      const tot = all.reduce((a, b) => a + measure(b, colW), 0) + 사이.reduce((a, g, k) => a + 앞값(g, 덧들2[k]), 0);
      if(tot > colH + colH2 + 0.5) warns.push(`${no}쪽 두 단 넘침 어림 ${(tot - colH - colH2).toFixed(1)} mm (${[...sp.왼, ...sp.오른].join(", ")})`);
      채움.push({쪽: no, 회안쪽: sp.회안쪽, 높이: +colH.toFixed(1), 이어흐름: true, 쓴: +tot.toFixed(1), 남음: +(colH * 2 - tot).toFixed(1), 문항: [...sp.왼, ...sp.오른]});
    } else {
      채움.push({쪽: no, 회안쪽: sp.회안쪽, 높이: +colH.toFixed(1), 왼: +cols[0].sum.toFixed(1), 오른: +cols[1].sum.toFixed(1),
                남음: +(colH * 2 - cols[0].sum - cols[1].sum).toFixed(1), 문항: [...sp.왼, ...sp.오른]});
      for(const [ci, C] of cols.entries()){
      const x = L + ci * (colW + gap), n = C.blocks.length;
      const raw = C.hs.reduce((a, b) => a + b, 0), 덧합 = C.덧들.reduce((a, d) => a + d, 0);
      const cH = ci ? colH2 : colH, G = n > 1 ? 고르게(cH - raw + 덧합, n - 1) : 0;   // 남는 높이를 문항 사이에 같게 (잣대 기준) — 최소 · 최대 사이
      const 사이 = C.덧들.map(d => 앞값(G, d)), 쓴 = raw + 사이.reduce((a, b) => a + b, 0);
      if(쓴 > cH + 0.5) warns.push(`${no}쪽 ${ci ? "오른" : "왼"}단 넘침 ${(쓴 - cH).toFixed(1)} mm (${C.list.join(", ")})`);
      let y = top;
      C.blocks.forEach((b, k) => { frames.push(textFrame(x, y, colW, C.hs[k] + 1, b)); y += C.hs[k] + (사이[k] || 0); });
      }
    }
    if(확인){                                                             // 확인 사항 상자 — 오른단 맨 아래 (판면 아래에 붙음)
      const x = L + colW + gap, y = bottom - 확인.h;
      frames.push({부품: "확인사항", 종류: "Rectangle", x, y, w: colW, h: 확인.h, 선: "문제지:먹", 선굵기: 확인.선굵기_pt * PT, 순서: 1});
      frames.push({...textFrame(x, y, colW, 확인.h, 확인.문단.map(rs => P("확인 사항", rs.map(([t, st, d]) => ({글: t, ...(st ? {문자스타일: st} : {}), ...(d ? {덮어씀: d} : {})})), {앞: 0}))), 부품: "확인사항", 안여백: 확인.안여백});
    }
    pages.push({쪽: no, 마스터: "문제지", 글상자: frames});
  }
  return {pages, warns, 문항쪽, 채움, 맞춤};
};

})();
