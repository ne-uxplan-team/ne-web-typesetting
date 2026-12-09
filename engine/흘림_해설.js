/* 흘리기 · 해설 쪽 — 한 회를 글 하나로 2단 · 쪽 이어 흘림 — heullim.js 를 넷으로 나눔 (2026-11-20 정리 · 내용 그대로). 읽는 순서: 흘림_공통 → 흘림_문항 → 흘림_문제지 → 흘림_해설 (typeset.html) */
(function(){
const NB = window.NB, 흘림 = NB.흘림 = NB.흘림 || {s: {BOX: null, CHECK: null, 지금문항: null, 단폭: 0}}, 상태 = 흘림.s;   // S = 파일끼리 같이 쓰는 값 (상자 값 · 체크 모양 · 지금 문항 · 단 폭)
const {CIRC, HANGUL, P, PT, blank, check, measure, plain, runs, 간격맞추기, 글, 글꼴, 잣대, 정답자리, 한줄, boxStyle, choiceParas, choiceParas0, footParas, groupHead, headPara, itemBlock, longParas, passageParas, 꾸밈풀기, 둘째탭, 배점, 줄이기, 짝선지, 화살표칸, 화살표칸0} = 흘림;
/* ---------- 해설 쪽 ---------- */
function label(t){
  return {종류: "TextFrame", 고정: "InlinePosition", w: null, h: null, 안여백: [0.45, 1.3, 0.35, 1.3], 채움: "해설:강조_주",
          문단: [{스타일: "해설 칸 제목", 덮어씀: {색: "Paper", 앞: 0, 뒤: 0}, 글조각: [{글: t}]}]};
}
NB.흘리기_해설 = function(BB, J, opt){
  NB.컴포넌트 = opt.컴포넌트;
  const H = J.해설, warns = [], colW = H.단.폭, gap = H.단.간격;
  const paras = [], 분량 = [], 코너 = ((opt.컴포넌트.해설_칸_제목 || {}).코너) || {기본: {제목: "해설 칸 제목", 본문: "해설 본문"}};
  for(const o of BB.items){
    const ex = o.explanation;
    if(!ex || ex._같이) continue;
    const qs = BB.items.filter(x => x === o || (x.explanation && x.explanation._같이 === o.q_number));
    const head = [];
    qs.forEach((q, k) => {
      if(k) head.push({글: "   "});
      head.push({글: String(q.q_number), 덮어씀: {...글꼴("해설 문항 번호"), 문항: q.q_number}}, {글: " " + (CIRC[(q.answer || 1) - 1] || "")});
    });
    head.push({글: "   "}, {글: o.type_tag || "", 덮어씀: 글꼴("해설 유형 꼬리표")});
    const 칸 = {}, 머리0 = paras.length;                                 // 분량 재기 (해설_분량.md) — 문항마다 · 칸마다 문단 자리
    paras.push(P("해설 문항 머리", head));
    for(const [sec, list] of Object.entries(ex)){
      const a = paras.length;
      const 코 = {...코너.기본, ...(코너[sec] || {})};                     // 코너 이름 → 칸 제목 · 본문 스타일 (디자인틀 컴포넌트/해설_칸_제목 › 코너)
      paras.push(P(코.제목, [{개체: label(sec)}]));
      for(const p of list) paras.push(P(코.본문, runs(p.runs, "해설", {굵게: true})));
      칸[sec] = [a, paras.length];
    }
    분량.push({문항: qs.map(q => q.q_number), 머리: [머리0, 머리0 + 1], 칸});
  }
  const start = opt.해설시작쪽 || 2, N = opt.해설쪽수 || 40, pages = [];   // 넉넉히 만들고 빈 쪽은 typeset.html 이 뒤에서 지움 (16 이면 샘플 1회 43~45 가 잘림 — 2026-11-16)
  for(let k = 0; k < N; k++){
    const no = start + k, left = no % 2 === 0, L = left ? H.여백.바깥 : H.여백.안쪽, W = colW * 2 + gap;
    const top = k === 0 ? 70 : H.본문_글상자_높이.위, h = H.본문_글상자_높이.아래 - top;
    const fr = [];
    if(k === 0){                                                       // 해설 회 머리 + 정답표 (임시 꼴 — 컴포넌트/해설_회_머리 · 해설_정답표)
      fr.push({종류: "Rectangle", x: L, y: H.여백.위, w: W, h: 13, 채움: "해설:별색_20", 순서: 1});
      fr.push({종류: "TextFrame", x: L + 3, y: H.여백.위 + 1.5, w: 120, h: 11, 안여백: [0,0,0,0], 순서: 2, 문단: [P("해설 회 머리 글", [
        {글: String(BB.set).padStart(2, "0"), 덮어씀: {...글꼴("해설 회 머리 번호", ["굵기", "크기"]), 색: "해설:강조_주"}}, {글: 글(opt.컴포넌트.해설_회_머리), 덮어씀: {색: "해설:강조_주"}}])]});
      const key = Object.entries(BB.answer_key).map(([q, a]) => `${q} ${CIRC[a - 1]}`);
      const rows = []; for(let r = 0; r < key.length; r += 6) rows.push(P("해설 정답표", [{글: key.slice(r, r + 6).join("\t")}], {탭: [1, 2, 3, 4, 5].map(i => ({자리: i * 15, 정렬: "LeftAlign"}))}));
      fr.push({종류: "TextFrame", x: L + 3, y: H.여백.위 + 17, w: W, h: 32, 안여백: [0,0,0,0], 순서: 2, 문단: rows});
    }
    fr.push({종류: "GraphicLine", 경로: `M${L + colW + gap / 2} ${top} L${L + colW + gap / 2} ${top + h}`, 선: "해설:회색_60", 선굵기: 0.25 * PT, 순서: 1});
    for(let c = 0; c < 2; c++){
      const f = {종류: "TextFrame", story: "해설", x: L + c * (colW + gap), y: top, w: colW, h, 안여백: [0,0,0,0], 세로맞춤: "TopAlign", 순서: 3 + c, 문단: []};
      if(k === 0 && c === 0) f.문단 = paras; else f.이어짐 = true;
      fr.push(f);
    }
    pages.push({쪽: no, 마스터: "해설", 글상자: fr});
  }
  const mm = r => +measure(paras.slice(r[0], r[1]), colW).toFixed(1);   // 단 폭으로 잰 높이 (문단 앞뒤 간격 포함)
  const 해설분량 = 분량.map(x => ({문항: x.문항, 머리: mm(x.머리), 칸: Object.fromEntries(Object.entries(x.칸).map(([k, r]) => [k, mm(r)]))}));
  return {pages, warns, 해설분량, 단높이: +(H.본문_글상자_높이.아래 - H.본문_글상자_높이.위).toFixed(1), 첫쪽높이: +(H.본문_글상자_높이.아래 - 70).toFixed(1)};
};
Object.assign(흘림, {label});
})();
