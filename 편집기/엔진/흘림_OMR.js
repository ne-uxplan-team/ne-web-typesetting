/* 수능 파이널: OMR 답안지 — 디자인틀 › 본문 › 컴포넌트 › OMR (1차 피드백 T3-39 · 디자이너 master_v1_omr 12/2)
   바로 선 꼴 (가로 300 × 세로 225 mm) 로 그리고 쪽에 눕힘 (쪽 › 회전 — draw.js): 앞면 = 시계 방향 90° · 뒷면 = 반대 방향 90°.
   고정 (선 · 면 · 글 — 도구/pdf_omr_bupum.py 가 인쇄 PDF 에서 잰 값) + 규칙 (답란 덩어리 · 제목 글 — 책마다 값만 바꿈).
   엔진에 책 이름 · 문항 수 없음 — 모두 디자인틀 값 (부품 방식, 명진 12/2: 다른 책에도 씀) */
(function(){
const NB = window.NB, 흘림 = NB.흘림, MM = 25.4 / 72;
const {P} = 흘림;

NB.흘리기_OMR = function(J, opt){
  const C = ((opt.컴포넌트 || {}).OMR || {}).엔진값, warns = [];
  if(!C){ return {pages: [], warns: ["OMR 디자인틀 없음 (본문 › 컴포넌트 › OMR.json)"]}; }
  const 색 = t => t ? `문제지:${t}` : null;
  const 글값 = t => String(t || "").replace("{부제}", () => ((((opt.컴포넌트 || {}).쪽_머리 || {}).첫쪽글 || {}).부제) || (warns.push("OMR 제목 {부제} — 쪽 머리 부제 글 없음"), ""));
  const 기준글 = (역할, x, 기준선, w, 글, 정렬, 폭, 회전) => {              // 기준선 자리에 글 한 줄 (글상자 위 = 기준선 − 전각 위). 폭 = 디자이너 줄 길이 → 자간으로 맞춤 (인디자인 옵티컬 커닝 대신) · 회전 = 180 (거꾸로 읽는 글)
    const S = NB.paraStyle(역할), et = NB.emTop(NB.fontKey(S.서체, S.굵기));
    let 덮 = {};
    if(폭 && 글.trim().length > 3){ const A0 = NB.attrs(S, null, null, {}), 자연 = (NB.width(글, A0) - (A0.track || 0) / 1000 * A0.size * A0.scale) * MM, d = (폭 - 자연) / Math.max(1, [...글].length - 1);
      if(Math.abs(폭 - 자연) > 0.3) 덮 = {자간: (S.자간 || 0) + d / (S.크기 * MM) * 1000}; }   // 자연 = 끝 글자 뒤 자간 뺀 길이 (디자이너 폭 = 끝 글자 끝까지)
    return {종류: "TextFrame", x, y: 기준선 - et * S.크기 * MM, w, h: S.크기 * MM * 1.6, 안여백: [0, 0, 0, 0], 세로맞춤: "TopAlign", 순서: 3, ...(회전 ? {회전, 회전점: [x, 기준선]} : {}),
      문단: [P(역할, [{글, 덮어씀: 덮}], {정렬: 정렬 || "LeftAlign", 앞: 0, 뒤: 0, 행간: "Auto", 첫줄: 0, 왼쪽: 0})]};
  };
  const 고정 = list => (list || []).map(e => e.꼴 === "글" ? 기준글(e.역할, e.x, e.기준선, 300, e.글, null, e.폭, e.회전)
    : {종류: e.채움 ? "Polygon" : "GraphicLine", 경로: e.경로, 채움: 색(e.채움), 선: 색(e.선), 선굵기: (e.선pt || 0) * MM, ...(e.파선pt ? {파선: e.파선pt.map(v => v * MM)} : {}), ...(e.선끝 ? {선끝: e.선끝} : {}), 순서: 2});   // 고정 도형은 모두 같은 순서 = 디자이너 PDF 그린 차례 그대로 (흰 바탕이 자르는 선 점선을 가림 — 디자이너 주석 12/3)

  function 답란(A){                                                     // 답란 덩어리 — 머리 (문번 · 답란) + 줄 (문번 + 표기칸 선지 수)
    const fr = [], K = A.표기칸, 줄수 = Math.max(...A.덩어리.map(([a, b]) => b - a + 1));
    A.덩어리.forEach(([a, b], i) => {
      const x = A.덩어리x[i], y = A.위, n = b - a + 1, 몸 = y + A.머리, 아래 = 몸 + n * A.줄, r = A.모서리, w = A.폭, 칸 = A.문번폭;
      fr.push({종류: "Polygon", 경로: `M${x} ${몸} L${x} ${y + r} Q${x} ${y} ${x + r} ${y} L${x + w - r} ${y} Q${x + w} ${y} ${x + w} ${y + r} L${x + w} ${몸} Z`, 채움: 색(A.면), 순서: 1});   // 머리 칸 (위 두 모서리 둥글게)
      fr.push({종류: "Polygon", 경로: `M${x} ${몸} L${x + 칸} ${몸} L${x + 칸} ${아래} L${x + r} ${아래} Q${x} ${아래} ${x} ${아래 - r} Z`, 채움: 색(A.면), 순서: 1});   // 문번 칸 (왼쪽 아래 둥글게)
      const 듣 = A.듣기 && A.듣기[0] <= b && A.듣기[1] >= a ? [Math.max(a, A.듣기[0]), Math.min(b, A.듣기[1])] : null;          // 듣기 문항 답란 바탕
      if(듣) fr.push({종류: "Polygon", 경로: `M${x + 칸} ${몸 + (듣[0] - a) * A.줄} L${x + w} ${몸 + (듣[0] - a) * A.줄} L${x + w} ${몸 + (듣[1] - a + 1) * A.줄} L${x + 칸} ${몸 + (듣[1] - a + 1) * A.줄} Z`, 채움: 색(A.면), 순서: 1});
      const 칸선 = A.칸선pt * MM, 테 = A.테pt * MM;
      fr.push({종류: "GraphicLine", 경로: `M${x + 칸} ${y} L${x + 칸} ${아래}`, 선: 색("먹"), 선굵기: 칸선, 순서: 2});                    // 문번 | 답란 세로선
      fr.push({종류: "GraphicLine", 경로: `M${x} ${몸} L${x + w} ${몸}`, 선: 색("먹"), 선굵기: 칸선, 순서: 2});                         // 머리 아래 선
      for(let k = A.가로선마다; k < n; k += A.가로선마다) fr.push({종류: "GraphicLine", 경로: `M${x} ${몸 + k * A.줄} L${x + w} ${몸 + k * A.줄}`, 선: 색("먹"), 선굵기: 칸선, 순서: 2});
      const t = 테 / 2;                                                 // 바깥선 = 안쪽 정렬 (선 가운데가 테 반만큼 안)
      fr.push({종류: "GraphicLine", 경로: `M${x + t + r} ${y + t} L${x + w - t - r} ${y + t} Q${x + w - t} ${y + t} ${x + w - t} ${y + t + r} L${x + w - t} ${아래 - t - r} Q${x + w - t} ${아래 - t} ${x + w - t - r} ${아래 - t} L${x + t + r} ${아래 - t} Q${x + t} ${아래 - t} ${x + t} ${아래 - t - r} L${x + t} ${y + t + r} Q${x + t} ${y + t} ${x + t + r} ${y + t} Z`, 선: 색("먹"), 선굵기: 테, 순서: 2});
      fr.push(기준글("omr_문번", x, y + A.머리기준선, 칸, A.머리글[0], "CenterAlign"));
      const 답S = NB.paraStyle("omr_답란"), 덤 = (답S.자간 || 0) / 1000 * 답S.크기 * MM / 2;   // 가운데 맞춤 글의 끝 자간 — 인디자인은 끝 글자 뒤 자간까지 넣어 가운데 (디자이너 PDF 「답 란」 1.55 mm 오른쪽)
      fr.push(기준글("omr_답란", x + 칸 + 덤, y + A.머리기준선, w - 칸, A.머리글[1], "CenterAlign"));
      for(let q = a; q <= b; q++){
        const yy = 몸 + (q - a) * A.줄;
        fr.push(기준글(q % 5 === 0 ? "omr_문번_숫자볼드" : "omr_문번_숫자", x, yy + A.문번기준선, 칸, String(q), "CenterAlign"));
        for(let s = 0; s < A.선지; s++){
          const px = x + K.x[s], py = yy + K.위, rr = K.w / 2;
          fr.push({종류: "GraphicLine", 경로: `M${px} ${py + rr} A${rr} ${rr} 0 0 1 ${px + K.w} ${py + rr} L${px + K.w} ${py + K.h - rr} A${rr} ${rr} 0 0 1 ${px} ${py + K.h - rr} Z`, 선: 색("먹"), 선굵기: K.선pt * MM, 순서: 2});
          fr.push(기준글("omr_표기란_숫자", px, yy + K.숫자기준선, K.w, String(s + 1), "CenterAlign"));
        }
      }
    });
    if(줄수 > 40) warns.push("OMR 답란 한 덩어리 줄이 많음");
    return fr;
  }

  const 앞 = [...고정(C.앞면.고정), ...답란(C.앞면.답란)];
  for(const [역할, v] of Object.entries(C.앞면.제목 || {})) if(!역할.startsWith("_") && v.x != null) 앞.push(기준글(역할, v.x, v.기준선, 200, 글값(v.글)));
  const 뒤 = 고정(C.뒷면.고정);
  const 장 = Math.max(1, opt.장수 || 1), 시작 = opt.시작쪽 || 1, pages = [];
  let no = 시작 % 2 === 1 ? 시작 : 시작 + 1;                             // 앞면 = 늘 오른쪽 (홀수) 쪽
  if(no !== 시작) pages.push({쪽: 시작, 마스터: "빈", 글상자: []});      // 빈 쪽 (앞면을 오른쪽에 놓으려고)
  for(let k = 0; k < 장; k++){
    pages.push({쪽: no++, 마스터: "빈", 회전: 90, 부품: "OMR_답안지", 글상자: 앞});
    pages.push({쪽: no++, 마스터: "빈", 회전: -90, 부품: "OMR_답안지.준수사항", 글상자: 뒤});
  }
  return {pages, warns};
};
})();
