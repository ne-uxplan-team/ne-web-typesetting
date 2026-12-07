#!/usr/bin/env python3
"""두 PDF 쪽마다 픽셀 차이 상자 (재단 안, mm). 쓰는 법: python3 도구/pdf_pixel_daejo.py <A.pdf> <B.pdf> [쪽범위 1-232] [그림폴더]"""
import sys, os
import fitz

PT2MM = 25.4 / 72


def diff_boxes(pa, pb, dpi=40):
    ma = pa.get_pixmap(dpi=dpi, clip=pa.trimbox, colorspace=fitz.csGRAY)
    mb = pb.get_pixmap(dpi=dpi, clip=pb.trimbox, colorspace=fitz.csGRAY)
    w, h = ma.width, ma.height
    A, B = ma.samples, mb.samples
    xs, ys = [], []
    for y in range(h):
        row = y * w
        for x in range(w):
            if abs(A[row + x] - B[row + x]) > 40:
                xs.append(x); ys.append(y)
    if not xs:
        return None, 0
    s = 72 / dpi * PT2MM
    return [round(min(xs) * s, 1), round(min(ys) * s, 1), round((max(xs) + 1) * s, 1), round((max(ys) + 1) * s, 1)], len(xs)


def main(a, b, rng='1-9999', outdir=None):
    A, B = fitz.open(a), fitz.open(b)
    lo, hi = (int(x) for x in rng.split('-'))
    for i in range(lo - 1, min(hi, len(A), len(B))):
        box, n = diff_boxes(A[i], B[i])
        if box:
            print(f'{i+1}\t{n}\t{box}')
            if outdir:
                os.makedirs(outdir, exist_ok=True)
                B[i].get_pixmap(dpi=60, clip=B[i].trimbox).save(os.path.join(outdir, f'교사_{i+1}.png'))


if __name__ == '__main__':
    main(*sys.argv[1:])
