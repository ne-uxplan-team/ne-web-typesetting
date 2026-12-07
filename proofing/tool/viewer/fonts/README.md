# 조판 디자인 글꼴

이 폴더는 수능 SYNC 파이널 시안(해설·학생용)에 쓰인 글꼴 파일입니다. `fonts.css`가 같은 폴더의 파일을 상대 경로로 불러옵니다. 툴은 `/fonts/…`로 이 폴더를 제공하고, PDF를 만들 때 Edge가 글꼴을 PDF 안에 심습니다. 그래서 글꼴을 PC에 설치할 필요가 없습니다.

웹스택 조판에도 이 폴더를 통째로 넘기면 `fonts.css` 그대로 쓸 수 있습니다.

| 글꼴 | 파일 | 쓰는 곳 | 출처 (2026-11-25에 받음) | 라이선스 |
|---|---|---|---|---|
| Noto Sans KR | NotoSansKR-400/500/600/700.ttf | 해설 한글 본문 | Windows에 설치된 가변 글꼴(NotoSansKR-VF.ttf, Google Fonts 배포본)에서 굵기별 고정 글꼴로 뽑음 | SIL OFL 1.1 |
| Inter | Inter-400/500/600/700.ttf, Inter-Italic-400/700.ttf | 해설 영어 | github.com/google/fonts `ofl/inter`의 `Inter[opsz,wght].ttf`에서 굵기별 + 광학 크기 18pt(시안의 Inter 18pt)로 뽑음 | OFL — licenses/Inter-OFL.txt |
| D-DIN | D-DIN.ttf, D-DIN-Bold.ttf | 문항 번호·숫자 | fontsquirrel.com/fonts/d-din (Datto)의 .otf를 TrueType으로 바꿈 | OFL — licenses/D-DIN-OFL.txt |
| Gothic A1 | GothicA1-Regular/Medium/SemiBold/Bold.ttf | 원문자 | github.com/google/fonts `ofl/gothica1` | OFL — licenses/GothicA1-OFL.txt |
| Tinos | Tinos-Regular/Bold/Italic/BoldItalic.ttf | 학생용 영어 | github.com/google/fonts `ofl/tinos` | OFL(저장소 ofl 폴더) |
| 나눔명조 | NanumMyeongjo-Regular/Bold/ExtraBold.ttf | 학생용 한글 | github.com/google/fonts `ofl/nanummyeongjo` | OFL — licenses/NanumMyeongjo-OFL.txt |
| Noto Serif KR | NotoSerifKR-400.ttf | 학생용 발문·선지 한글 | Windows에 설치된 가변 글꼴(NotoSerifKR-VF.ttf)에서 Regular 고정 글꼴로 뽑음 | SIL OFL 1.1 |
| 나눔고딕 | NanumGothic-Bold/ExtraBold.ttf | 학생용 머리글·표지 | github.com/google/fonts `ofl/nanumgothic` | OFL — licenses/NanumGothic-OFL.txt |

**아직 없는 글꼴**: Elice DX Neolli(꼬리말·회차 제목), PyeongChang 평창체(회차 번호). 공개 다운로드 링크가 없어서 디자이너에게 받아야 합니다. 받으면 이 폴더에 넣고 `fonts.css`에 `@font-face`를 추가하세요. 그 전에는 Noto Sans KR로 대신합니다.

**왜 고정 글꼴·TrueType으로 바꿨나**: Edge가 PDF를 만들 때 가변 글꼴(VF)과 CFF 방식 .otf는 Type3 글꼴로 박아 넣습니다. Type3는 인쇄소에서 문제가 될 수 있습니다. 그래서 쓰는 굵기만 고정 글꼴(TrueType)로 만들었습니다. 바꾼 방법은 fontTools의 `varLib.instancer`(굵기 고정)와 `cu2qu`(곡선 변환)이고, 글꼴 이름표(name table)도 굵기에 맞게 고쳤습니다. OFL은 이렇게 바꿔 쓰는 것을 허용합니다. 다만 바꾼 글꼴을 원래 이름으로 따로 배포하면 안 되니, 툴·교재 안에서만 쓰세요.

**나눔명조 원문자**: Google Fonts판 나눔명조에는 ①~⑤ 글자가 없어서, 문제지의 원문자는 Noto Serif KR 것이 찍힙니다. 시안은 네이버 배포판 나눔명조의 원문자를 썼습니다. 디자이너가 쓴 나눔명조 파일을 받으면 `NanumMyeongjo-Regular.ttf`만 바꿔 넣으면 됩니다.

OFL 조건: 글꼴 파일만 따로 팔 수는 없습니다. 교재 PDF에 심거나 툴과 함께 배포하는 것은 됩니다.
