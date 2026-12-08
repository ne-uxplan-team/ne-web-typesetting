#!/usr/bin/env python3
"""서체 목록 — 서체명 하나 = 굵기마다 파일. 시스템 설정 › 서체에서 '서체 역할마다 서체명 고르기' 의 고를 거리.

쓰는 법: python3 도구/seoche_mokrok.py
쓰는 것: 포맷/기본_SYNC/서체세트/_서체목록.json
- 어느 파일이 어느 굵기인지 = 아래 FAMILIES 한 곳 (세트 A · B · C 와 같은 짝).
- 글자 범위 (라틴 · 한글 · 원문자) · 라이선스 이름표 = 파일에서 잼 (fontTools). 파일이 없는 서체는 '파일 없음' 으로 남김.
- 새 서체를 받으면 FAMILIES 에 한 줄 더하고 다시 돌린다.
"""
import os, json
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 저장소 뿌리 (tools/checks/ 로 옮김 — 한 칸 더 위, 2026-12-07 dev-mj 반영)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))), 'pipeline'))
import ne_paths                                                  # 경로 한 곳 (만들기/ne_paths.py)
OUT = ne_paths.at('포맷/기본_SYNC/서체세트/_서체목록.json')
DIRS = [ne_paths.at('_work/받은서체')] + [ne_paths.at('자료/디자인틀_1차/서체', d) for d in ('Nanum_네이버', 'Nanum_받음', 'Tinos', 'Noto_Serif_KR/static', 'Noto_Sans_KR/static', 'Gothic_A1', 'STIX_Two_Text/static', 'Inter/static')] + [   # 디자인틀 1차와 함께 받은 서체 (2026-11-17, 모두 OFL · 트루타입)
         ne_paths.at('자료/SYNC_원본/독해15회/내지/Document fonts'),
        os.path.expanduser('~/Desktop/내신백신_웹조판_v2/편집기/포맷/내신백신/fonts'),   # 읽기만 (윤고딕100)
        os.path.expanduser('~/Library/Fonts'), '/Library/Fonts', ne_paths.at('편집기/포맷/기본_SYNC/fonts')]   # 마지막 = 만든 파일에 남은 사본

# (서체명, 갈래, {굵기: 파일}, 메모)
FAMILIES = [
    ('Times New Roman', '영문 바탕', {'보통': 'Times New Roman.ttf', '굵게': 'Times New Roman Bold.ttf', '기울임': 'Times New Roman Italic.ttf', '굵은기울임': 'Times New Roman Bold.ttf'}, 'SYNC 원본 영어 본문'),
    ('Tinos', '영문 바탕', {'보통': 'Tinos-Regular.ttf', '굵게': 'Tinos-Bold.ttf', '기울임': 'Tinos-Italic.ttf', '굵은기울임': 'Tinos-BoldItalic.ttf'}, 'Times New Roman 과 글자 폭이 같음'),
    ('Roboto', '영문 고딕', {'보통': 'Roboto-Regular.ttf', '가늘게': 'Roboto-Light.ttf', '굵게': 'Roboto-Bold.ttf', '기울임': 'Roboto-Italic.ttf', '굵은기울임': 'Roboto-BoldItalic.ttf'}, ''),
    ('Univers', '영문 고딕', {'보통': 'UniversLTStd.otf', '가늘게': 'UniversLTStd-Light.otf', '굵게': 'HelveticaNeueLTStd-Bd.otf', '기울임': 'UniversLTStd.otf', '굵은기울임': 'UniversLTStd-BoldObl.otf'}, 'SYNC 원본 영문 고딕 (굵게 = Helvetica Neue)'),
    ('DIN Pro', '숫자', {'보통': 'DINPro.otf', '굵게': 'DINPro-Bold.otf'}, 'SYNC 원본 번호'),
    ('Pretendard', '한글 고딕', {'보통': 'Pretendard-Regular.otf', '가늘게': 'Pretendard-Light.otf', '굵게': 'Pretendard-Bold.otf'}, ''),
    ('Noto Sans KR', '한글 고딕', {'보통': 'NotoSansKR-Medium.otf', '가늘게': 'NotoSansKR-DemiLight.otf', '굵게': 'NotoSansKR-Bold.otf'}, '보통 = Medium (SYNC 윤고딕 500 굵기에 맞춤)'),
    ('윤고딕 500', '한글 고딕', {'보통': 'B19F6C37-423A-1C0B-21FE-6727A830D1CC.OTF', '가늘게': 'YoonGothic120.otf', '굵게': '84DCD72A-493C-0575-C574-6D7824D7EBB9.OTF'}, 'SYNC 원본 한글 고딕'),
    ('Paperlogy', '한글 제목', {'보통': 'Paperlogy-4Regular.ttf', '가늘게': 'Paperlogy-3Light.ttf', '굵게': 'Paperlogy-7Bold.ttf'}, ''),
    ('a타이틀고딕', '한글 제목', {'보통': 'a타이틀고딕3.otf', '가늘게': '0d16b295eff7b2968e4430c39e0f8617.otf', '굵게': 'C9E87D85-15CA-F209-7DDC-DAC5160BE2BD.OTF'}, 'SYNC 원본 제목'),
    ('Noto Serif KR', '한글 명조', {'보통': 'NotoSerifKR-Regular.ttf', '가늘게': 'NotoSerifKR-Light.ttf', '굵게': 'NotoSerifKR-Bold.ttf'}, '트루타입 (디자인틀 1차와 받음) — 전에는 OTF (PDF 에 Type3)'),
    ('나눔명조', '한글 명조', {'보통': 'NanumMyeongjo.ttf', '굵게': 'NanumMyeongjoExtraBold.ttf'}, '디자인틀 1차 서체 — 네이버 공식 배포판 3.011 트루타입 (hangeul.naver.com · SIL OFL 1.1 · ①~⑤ · ⓐ~ⓔ 있음). Google Fonts 판 2.032 는 ①~⑤ 없음'),
    ('나눔고딕', '한글 고딕', {'보통': 'NanumGothic-Regular.ttf', '굵게': 'NanumGothic-Bold.ttf'}, '디자인틀 1차 서체 — Google Fonts 판 트루타입 (OFL). 네이버 공식 판 3.021 은 크롬 PDF 에서 Type 3 가 되어 안 씀 (2026-11-17 시험) — 쓰는 글자 (영어 영역 · 부제 · 제 1 회) 는 두 판 모두 있음'),
    ('나눔고딕 ExtraBold', '한글 고딕', {'보통': 'NanumGothic-ExtraBold.ttf'}, '도비라 과목 · 회 (IDML section_영어영역 · section_tag_right) — Google Fonts 판 트루타입 (OFL)'),
    ('Gothic A1 Bold', '한글 고딕', {'보통': 'GothicA1-Bold.ttf'}, '도비라 안내 기호 ◯ (IDML section_안내문구_기호) — OFL'),
    ('Gothic A1 ExtraBold', '한글 고딕', {'보통': 'GothicA1-ExtraBold.ttf'}, 'OMR 답안지 5의 배수 문번 (omr_문번_숫자볼드, 디자이너 master_v1_omr 12/2) — OFL'),
    ('Noto Sans KR 트루타입', '한글 고딕', {'보통': 'NotoSansKR-Regular.ttf', '굵게': 'NotoSansKR-Bold.ttf'}, '도비라 안내문 · 확인 문구 (IDML section_안내문구_내용 · section_확인문구) — 디자이너와 같은 Google TTF 판 (OFL)'),
    ('Gothic A1', '한글 고딕', {'보통': 'GothicA1-Regular.ttf', '가늘게': 'GothicA1-Light.ttf', '굵게': 'GothicA1-SemiBold.ttf'}, '디자인틀 1차 묶음 발문 (굵게 = SemiBold)'),
    ('Inter', '영문 고딕', {'보통': 'Inter_18pt-Regular.ttf', '굵게': 'Inter_18pt-Black.ttf'}, '디자인틀 1차 안내문 제목 (굵게 = 18pt Black)'),
    # 해설 디자인틀 1차 (master_v1_ans, 2026-11-20) — 굵기 이름이 '보통 · 가늘게 · 굵게' 셋뿐이라 Medium · SemiBold 는 따로 줄
    ('Noto Sans KR 트루타입 Medium', '한글 고딕', {'보통': 'NotoSansKR-Medium.ttf'}, '해설 N행 라벨 「행」 (answer_행수_행) — Google TTF (OFL)'),
    ('Noto Sans KR 트루타입 SemiBold', '한글 고딕', {'보통': 'NotoSansKR-SemiBold.ttf'}, '해설 라벨 (answer_라벨) — Google TTF (OFL)'),
    ('Inter 18pt', '영문 고딕', {'보통': 'Inter_18pt-Regular.ttf', '굵게': 'Inter_18pt-Bold.ttf', '기울임': 'Inter_18pt-Italic.ttf'}, '해설 영어 · 숫자 (answer_본문_영어숫자 · _영어B · _이탤릭) — OFL'),
    ('Inter 18pt Medium', '영문 고딕', {'보통': 'Inter_18pt-Medium.ttf'}, '해설 N행 숫자 (answer_행수_숫자) — OFL'),
    ('Inter 18pt SemiBold', '영문 고딕', {'보통': 'Inter_18pt-SemiBold.ttf'}, '해설 여러 문항 (answer_여러문제_* · 본문번호) — OFL'),
    ('Gothic A1 Medium', '한글 고딕', {'보통': 'GothicA1-Medium.ttf'}, '해설 문항 머리 정답 (answer_문제헤드_답) — OFL'),
    ('D-DIN', '번호', {'보통': 'D-DIN.ttf', '굵게': 'D-DIN-Bold.ttf'}, '해설 문항 번호 · 정답표 번호 · 쪽 번호 · p.6 — OFL (고친 서체에 D-DIN 이름 못 씀)'),
    ('엘리스 DX널리체', '제목', {'가늘게': 'EliceDXNeolli-Light.ttf', '보통': 'EliceDXNeolli-Medium.ttf'}, '해설 회 머리 「파이널 모의고사」 · 하시라 책 이름 — 라이선스 확인 필요 (zip 에 문서 없음, 문서/서체_라이선스_해설.md)'),
    ('평창체', '제목', {'보통': 'PyeongChang-Regular.ttf', '굵게': 'PyeongChang-Bold.ttf'}, '해설 회 머리 「01회」 — 웹은 TTF (디자이너 답). 라이선스 확인 필요 (평창군 · zip 에 문서 없음). SYNC 원본 OTF 와 PostScript 이름이 같아 파일 이름으로 고름'),
    ('STIX Two Text', '영문 바탕', {'보통': 'STIXTwoText-Regular.ttf', '굵게': 'STIXTwoText-Bold.ttf', '기울임': 'STIXTwoText-Italic.ttf', '굵은기울임': 'STIXTwoText-BoldItalic.ttf'}, '디자인틀 1차 지문 기울임'),
    ('마루부리', '한글 명조', {'보통': 'MaruBuri-Regular.otf', '가늘게': 'MaruBuri-Light.otf', '굵게': 'MaruBuri-Bold.otf'}, ''),
    ('윤명조 500', '한글 명조', {'보통': '6CD58DA1-1E71-6088-C298-A924ECB21A65.OTF', '가늘게': 'FD997F5D-1F54-91ED-20E7-D7CDD0490B7F.OTF'}, 'SYNC 원본 한글 명조 · 원문자'),
]
FREE = ('OFL', 'Open Font License', 'Apache')


def where(fn):
    for d in DIRS:
        p = os.path.join(d, fn)
        if os.path.exists(p):
            return p


def main():
    out = {'_': '도구/seoche_mokrok.py 가 만듦 — 손으로 고치지 않는다 (서체 더하기 = 그 파일 FAMILIES). 시스템 설정 › 서체 › 서체 역할마다 고르는 목록',
           '_글자': '라틴 = A~z · 한글 = 가~힣 · 원문자 = ①~⑤ — 파일 cmap 에서 잼. 원문자 역할은 원문자 있는 서체만, 한글 역할은 한글 있는 서체만 고를 수 있음',
           '서체': {}}
    for name, kind, files, memo in FAMILIES:
        p = where(files['보통'])
        v = {'갈래': kind, '파일': files}
        if not p:
            v['_없음'] = '파일 없음'
        else:
            f = TTFont(p, lazy=True)
            cmap = f.getBestCmap() or {}
            v['글자'] = [n for n, cs in (('라틴', 'Az'), ('한글', '가힣'), ('원문자', '①②③④⑤')) if all(ord(c) in cmap for c in cs)]
            lic = ' '.join(filter(None, [f['name'].getDebugName(13), f['name'].getDebugName(14)]))
            ofl = [x for x in os.listdir(os.path.dirname(p)) if x.upper().startswith('OFL') and x.endswith('.txt')]   # 같이 받은 라이선스 글 (나눔 = 이름표엔 회사 이름뿐, Google Fonts 판 OFL.txt)
            if not any(k in lic for k in FREE) and ofl: lic += ' OFL'
            v['공유'] = any(k in lic for k in FREE)
            v['라이선스'] = ('무료 (' + next(k for k in FREE if k in lic) + ')') if v['공유'] else \
                '상용 · 공유 금지 (이름표에 무료 표시 없음)' if lic.strip() else '이름표 없음 — 확인 전 공유 금지'
            missing = [w for w, fn in files.items() if not where(fn)]
            if missing: v['_빠진굵기'] = missing
        if memo: v['메모'] = memo
        out['서체'][name] = v
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for n, v in out['서체'].items():
        print(f"{n:16} {v['갈래']:6} {','.join(v.get('글자', []))!s:14} {v.get('라이선스', v.get('_없음'))} {v.get('_빠진굵기', '')}")


if __name__ == '__main__':
    main()
