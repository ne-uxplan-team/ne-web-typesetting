#!/usr/bin/env python3
"""가짜 교정 주석 — 편집자가 아크로뱃에서 다는 주석(취소선 · 밑줄 · 메모)을 1교 교정지 사본에 달아 교정 목록 도구를 시험.

쓰는 법: python3 도구/gajja_jusuk.py _work/교정/1교   → 1교_교정지_학생용_주석.pdf · 1교_교정지_해설_주석.pdf
주석 5개: ① 지문 오탈자 (취소선) ② 선택지 고침 (밑줄) ③ 줄 넘김 요청 (메모) ④ 해설 질문 (메모) ⑤ 쪽 밖 위치 (메모)
"""
import os, sys, json
import fitz
MM = 72 / 25.4


def find(doc, word, page_hint=None):
    for i in ([page_hint] if page_hint is not None else range(len(doc))):
        hits = doc[i].search_for(word)                                 # 글자 찾기 (한글은 낱말 나누기가 달라서)
        if hits:
            return i, hits[0]
    raise SystemExit('못 찾음 ' + word)


def main(d):
    S = fitz.open(os.path.join(d, '1교_교정지_학생용.pdf'))
    i, r = find(S, 'thick')                                            # ① 19번 지문 오탈자
    pg = S[i]; a = pg.add_strikeout_annot(r); a.set_info(title='편집자 김', content='오탈자: thick → bushy 로 고쳐 주세요'); a.update()
    i, r = find(S, '끊었다')                                          # ② 45번 선택지 ② 고침
    pg = S[i]; a = pg.add_underline_annot(r); a.set_info(title='편집자 김', content="② '연락을 끊었다' → '연락을 끊어 버렸다' 로 바꿔 주세요"); a.update()
    i, r = find(S, 'deadline')                                         # ③ 31번 — 줄 넘김 요청 (조판)
    pg = S[i]; a = pg.add_text_annot(fitz.Point(r.x1 + 2, r.y0), '31번 마지막 줄을 다음 단으로 넘겨 주세요'); a.set_info(title='편집자 김'); a.update()
    pg = S[1]; a = pg.add_text_annot(fitz.Point(4 * MM, 4 * MM), '이 쪽 전체 한 번 더 봐 주세요'); a.set_info(title='편집자 김'); a.update()   # ⑤ 쪽 밖 (슬러그 자리)
    S.save(os.path.join(d, '1교_교정지_학생용_주석.pdf'))
    H = fitz.open(os.path.join(d, '1교_교정지_해설.pdf'))
    i, r = find(H, '소중한', None) if any('소중한' in p.get_text() for p in H) else find(H, 'Marcia')
    pg = H[i]; a = pg.add_text_annot(fitz.Point(r.x0, r.y0 - 2), "18번 해석 첫 줄 — 이 표현이 맞나요?"); a.set_info(title='편집자 이'); a.update()   # ④ 해설 질문
    H.save(os.path.join(d, '1교_교정지_해설_주석.pdf'))
    print('주석 5개 →', d)


if __name__ == '__main__':
    main(sys.argv[1])
