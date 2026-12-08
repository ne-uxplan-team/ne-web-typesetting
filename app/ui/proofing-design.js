/* 교정툴 '교재 디자인' ← 지금 조판 디자인 (2026-12-07 B안)
   교정툴 (proofing/tool/viewer, 포트 8780) 이 ?site= 로 열리면 이 파일을 웹조판 서버에서 불러옴: <script src="{site}/web/proofing-design.js?book=…">
   하는 일: 조판 엔진의 style.js 를 그대로 불러 (서체 · 색 고르는 규칙이 조판과 같게) 그 책의 지금 서체 세트 · 단락 스타일 · 색을 읽고,
           교정툴 카드 클래스 (design/sync_final_q.css · sync_final_exp.css 의 시안 값) 를 덮는 <style> 하나를 넣음.
   바뀌는 것: 서체 · 크기 · 행간 · 자간 · 색. 줄바꿈 · 쪽 나눔은 브라우저가 하므로 엔진과 다를 수 있음 (엔진 지면은 교정 화면 [조판 지면] 으로).
   조판 쪽 파일은 읽기만 함. 장평 (가로 비율) 은 CSS 로 못 옮겨서 뺌. */
(async () => {
  const me = document.currentScript, params = new URL(me.src), SITE = params.origin;
  const len = p => SITE + encodeURI(p);
  const json = p => fetch(len(p), {cache: "no-store"}).then(r => { if(!r.ok) throw new Error(`${p} ${r.status}`); return r.json(); });
  const msg = m => console.warn("[조판 디자인]", m);
  try {
    // 1) 엔진 스타일 읽기 (조판 화면과 같은 파일)
    await new Promise((ok, no) => { const s = document.createElement("script"); s.src = len("/editor/엔진/style.js"); s.onload = ok; s.onerror = () => no(new Error("엔진 style.js 를 못 읽음")); document.head.appendChild(s); });
    const NB = window.NB;

    // 2) 권 → 포맷 → 시리즈 → 서체 세트 (typeset.html 과 같은 셈)
    const bookName = params.searchParams.get("book") || (await json("/원고/목록.json")).권[0];
    const K = await json(`/원고/권_${bookName}.json`);
    const formats = (await json("/포맷/목록.json")).포맷;
    let series = K.포맷; for(let f = formats.find(x => x.id === K.포맷); f && f.물려받는곳;){ series = f.물려받는곳; f = formats.find(x => x.id === series); }
    const mergedDir = `/editor/포맷/${series}/권_${K.포맷}/`;
    const set = params.searchParams.get("set") || (await json(mergedDir + "세트.json")).고른세트;
    const base = len(`${mergedDir}세트_${set}/`);
    const isSplit = await fetch(len(`${mergedDir}본문/출처.json`), {method: "HEAD"}).then(r => r.ok).catch(() => false);   // 덩어리 (본문 · 해설) 로 나뉜 포맷

    // 3) 서체 세트 fonts.css — 영어 · 원문자만 크기를 바꿔 섞을 때 쓸 서체 파일 자리
    const fontText = await fetch(base + "fonts.css").then(r => r.text());
    const file = {};                                                    // family → 범위 없는 첫 서체 파일 (그 서체의 바탕)
    for(const m of fontText.matchAll(/@font-face\s*\{([^}]*)\}/g)){
      const b = m[1], fam = (b.match(/font-family:\s*"([^"]+)"/) || [])[1], src = (b.match(/url\("?([^")]+)"?\)/) || [])[1];
      if(fam && src && !/unicode-range/.test(b) && !file[fam]) file[fam] = new URL(src, base).href;
    }

    const weights = ["보통", "가늘게", "굵게", "기울임", "굵은기울임"];
    const roleKey = f => { const w = weights.find(x => f.endsWith(" " + x)); return w ? f.slice(0, -w.length - 1) : null; };
    const exists = f => !!file[f] || fontText.includes(`"${f}"`);
    const pairFont = (f, w) => { const r = roleKey(f); return r && exists(`${r} ${w}`) ? `${r} ${w}` : null; };   // 같은 역할의 굵게 · 기울임
    let fontSeq = 0;
    const faces = [];
    /* 섞은 서체: 한글 바탕 서체 + 영어 (다른 크기) + 원문자 (다른 크기). 영어 · 원문자는 size-adjust 로 바탕 크기에 맞춤 (교정툴 시안과 같은 방식) */
    function mixFonts(baseFont, en, orig){
      const nameText = `조판섞음${++fontSeq}`;
      if(en && file[en.font]) faces.push(`@font-face{font-family:"${nameText}";src:url("${file[en.font]}");unicode-range:U+0020-007E,U+00A0-024F,U+2013-2014,U+2018-201D,U+2026;size-adjust:${(en.size / baseFont.size * 100).toFixed(2)}%;}`);
      if(orig && file[orig.font]) faces.push(`@font-face{font-family:"${nameText}";src:url("${file[orig.font]}");unicode-range:U+2460-2473;size-adjust:${(orig.size / baseFont.size * 100).toFixed(2)}%;}`);
      return `"${nameText}","${baseFont.font}"`;
    }
    const val = (a, override = {}) => {                                         // 스타일 하나 → CSS 선언
      const family = override.가족 || `"${a.font}"`;
      return [`font-family:${family}`, `font-size:${a.size}pt`, override.행간 === false ? "" : `line-height:${a.lead}pt`, `letter-spacing:${(a.track / 1000).toFixed(3)}em`,
        override.색 === false || !a.fill ? "" : `color:${a.fill}`, "font-weight:normal", "font-style:normal"].filter(Boolean).join(";");
    };
    const boldText = (sel, a) => {                                         // 안쪽 <b> · <i> 는 같은 역할의 굵게 · 기울임 서체로 (없으면 브라우저 흉내)
      const b = pairFont(a.font, "굵게"), i = pairFont(a.font, "기울임");
      // 12/7 굵기 · 기울임은 그대로 두고 (700 · italic) 브라우저 흉내만 끔 (font-synthesis:none) — 서체 파일 모양 그대로 · 파일을 못 불러도 대신 서체가 굵게 ·
      //      브라우저가 굵은 글로 알아 교정툴 [B] 로 켜고 끄기가 됨 (전엔 font-weight:normal 이라 [B] 를 다시 눌러도 안 꺼지고, 서체를 못 불러오면 굵게 안 보였음)
      return (b ? `${sel} b,${sel} strong{font-family:"${b}";font-weight:700;font-synthesis:none;}` : "") + (i ? `${sel} i,${sel} em{font-family:"${i}";font-style:italic;font-synthesis:none;}` : "");
    };

    const rule = [];
    const color = n => NB.T.색 && NB.T.색[n] ? NB.color(n) : null;
    async function read(chunkName){ await NB.load(base, isSplit ? `template_${chunkName}.json` : "template.json"); }
    const S = n => { const P = NB.T.단락스타일[n] || NB.T.문자스타일[n]; if(!P){ msg(`스타일 없음: ${n}`); return null; } return NB.attrs(P); };
    const row = (sel, a, override) => { if(a) rule.push(`${sel}{${val(a, override)}}`); };

    // 4) 문제 (본문 덩어리) — 화면 '교재 디자인' (body.dz-q .col.q) + 인쇄 '문제만' (#qbook)
    await read("본문");
    {
      const passage = S("영어 본문"), stem = S("지시문"), num = S("문항 번호"), group = S("묶음 지시문"), groupNo = S("묶음 번호"),
            choiceKo = S("선택지 한글"), choiceEn = S("선택지 영어"), orig = S("원문자"), note = S("주석 영어"), noteKo = S("주석 한글");
      if(passage){
        const passageFamily = mixFonts(passage, null, orig);
        row("body.dz-q .col.q,body.dz-q .col.q p,body.dz-q .col.q .given", passage, {가족: passageFamily}); rule.push(boldText("body.dz-q .col.q p", passage));
        row("#qbook .qpass,#qmeasure .qpass,.qpages .qpass", passage, {가족: passageFamily});
        rule.push(`#qbook,#qmeasure,.qpages{--q-passage:${passageFamily};--q-ink:${passage.fill};}`);
      }
      if(stem){ const family = mixFonts(stem, passage, null); row("body.dz-q .col.q .stem", stem, {가족: family}); row("#qbook .qstem,#qmeasure .qstem,.qpages .qstem", stem, {가족: family}); rule.push(`#qbook,#qmeasure,.qpages{--q-stem:${family};}`); }
      if(num){ row("body.dz-q .col.q .qno", num, {행간: false}); row("#qbook .qstem .no,#qmeasure .qstem .no,.qpages .qstem .no,#qbook .qnumonly,#qmeasure .qnumonly", num, {행간: false}); rule.push(`#qbook,#qmeasure,.qpages{--q-num:"${num.font}";}`); }
      if(group) row("body.dz-q .col.q .stem:has(.qno.set),#qbook .qgroup,#qmeasure .qgroup", group);
      if(groupNo) row("body.dz-q .col.q .qno.set", groupNo, {행간: false});
      if(choiceKo){ const family = mixFonts(choiceKo, choiceEn, orig); row("body.dz-q .col.q .choices,body.dz-q .col.q .ab-head", choiceKo, {가족: family}); row("#qbook .qch,#qmeasure .qch,.qpages .qch", choiceKo, {가족: family}); rule.push(`#qbook,#qmeasure,.qpages{--q-choice:${family};}`); }
      if(note){ const family = mixFonts(noteKo || note, note, null); const baseFont = noteKo || note; row("body.dz-q .col.q .footnote,#qbook .qfn,#qmeasure .qfn", {...baseFont, lead: note.lead}, {가족: family}); }
    }

    // 5) 해설 (해설 덩어리) — 화면 '교재 디자인' (body.dz-a) + 인쇄 '정답·해설만' (body.pm-a)
    await read("해설");
    {
      const bodyText = S("해설 본문"), translation = S("해석"), syntax = S("구문"), syntaxEn = S("구문 영어"), lineNo = S("구문 행 번호"), vocab = S("어휘"), vocabEn = S("어휘 영어"),
            wrongExpl = S("오답 분석 설명"), wrongEn = S("오답 분석 영어"), header = S("해설 문항 머리"), itemNo = S("해설 문항 번호"), type = S("해설 유형 꼬리표"),
            cell = S("해설 칸 제목"), answerTable = S("해설 정답표"), roundNo = S("해설 회 머리 번호"), roundText = S("해설 회 머리 글");
      const cssVars = [];
      const accent = color("해설:강조_주"), tint20 = color("해설:별색_20"), gray = color("해설:회색_70"), ink = color("해설:먹");
      if(accent) cssVars.push(`--sp:${accent}`);
      if(tint20) cssVars.push(`--sp-mark:${tint20}`, `--sp-box:${tint20}`, `--sp-bg:${tint20}`, `--sp-th:${tint20}`);
      if(gray) cssVars.push(`--sp-gray:${gray}`);
      if(ink) cssVars.push(`--sp-ink:${ink}`);
      if(bodyText) cssVars.push(`--sp-ko:${mixFonts(bodyText, syntaxEn, null)}`);
      if(syntax) cssVars.push(`--sp-ko-s:${mixFonts(syntax, syntaxEn, null)}`);
      if(cssVars.length) rule.push(`body.dz-a,body.pm-a{${cssVars.join(";")}}@media print{body.pm-a{${cssVars.join(";")}}}`);
      const A = s => s.split(",").map(x => `body.dz-a ${x.trim()}`).join(",");
      if(bodyText){ row(A(".col.a,.answers"), bodyText, {가족: "var(--sp-ko)"}); row(A(".col.a .ordtab,.col.a .steptab"), bodyText, {가족: "var(--sp-ko)"}); rule.push(boldText("body.dz-a .col.a", bodyText)); }
      if(translation) row(A('.col.a [data-path=\'["interpretation"]\']'), translation, {가족: "var(--sp-ko)"});
      if(syntax) row(A(".col.a .syn"), syntax, {가족: "var(--sp-ko-s)"});
      if(lineNo) row(A(".col.a .syn .line"), lineNo, {행간: false, 색: false});
      if(vocab) row(A(".col.a .vocablist"), vocab, {가족: mixFonts(vocab, vocabEn, null)});
      if(wrongExpl) row(A(".col.a .oaitem"), wrongExpl, {가족: mixFonts(wrongExpl, wrongEn, null)});
      if(header){ row(A(".col.a .anum,.col.a .anssel"), header, {행간: false}); }
      if(itemNo) row(A(".col.a .anum .n"), itemNo, {행간: false});
      if(type) row(A(".col.a .atype"), type, {행간: false});
      if(cell) row(A(".col.a .pill"), cell, {행간: false});
      if(answerTable) row(A(".answers .ansgrid,.answers .ansgrid > span"), answerTable, {행간: false, 색: false});
      if(itemNo) rule.push(`${A(".answers .ansgrid .n")}{color:${itemNo.fill};}`);
      if(roundNo) row(A(".answers .ttl .rno"), roundNo, {행간: false, 색: false});
      if(roundText) row(A(".answers .ttl .rtitle"), roundText, {행간: false, 색: false});
    }

    // 6) 넣기 — 교정툴 시안 CSS 뒤에 (같은 선택자면 뒤가 이김)
    const frame = document.createElement("style"); frame.id = "typeset-design";
    frame.textContent = `/* 조판 디자인 — ${K.교재명 || bookName} · 포맷 ${K.포맷} · 세트 ${set} (웹조판 ${SITE}) */\n` + faces.join("\n") + "\n" + rule.join("\n");
    document.head.appendChild(frame);
    window.typesetDesign = {권: bookName, 포맷: K.포맷, 세트: set, 서체: base + "fonts.css"};
    document.dispatchEvent(new CustomEvent("조판디자인", {detail: window.typesetDesign}));
  } catch(e){ msg("조판 디자인을 못 읽어 교정툴 시안 그대로 둡니다: " + e.message); }
})();
