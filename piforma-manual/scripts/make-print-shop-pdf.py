"""Print-shop files for one physical copy of the guide.

Reads the finished trim-size PDF (output/macintosh-piforma-layout-reviewed.pdf)
and writes, without touching the page layout:

  output/print-shop/piforma-guide-covers-letter.pdf    4 Letter pages, for card stock
  output/print-shop/piforma-guide-interior-letter.pdf  78 Letter pages, for text paper
  output/print-shop/piforma-guide-trim-with-bleed.pdf  80 pages at 6.25 x 7.5 in

Each Letter page carries one book page, centered, with crop marks at the
6 x 7.25 in trim. Centering keeps the front and back of every sheet in
register when printed double-sided. The four full-page chapter art pages are
enlarged about 4% so the picture runs 0.125 in past the trim (bleed); every
other page has white edges and is placed at 100%.

Cover card:   front cover / blank inside
Interior:     book pages 3-79 (contents to the last index page) plus one blank
Back card:    blank inside / back cover

Usage: python3 scripts/make-print-shop-pdf.py
"""
from pathlib import Path

import pymupdf as pdf

P = Path(__file__).resolve().parents[1]
SOURCE = P / 'output/macintosh-piforma-layout-reviewed.pdf'
OUT = P / 'output/print-shop'

W, H = 432, 522            # 6 x 7.25 in trim
BLEED = 9                  # 0.125 in
LETTER = (612, 792)
ART_PAGES = {7, 31, 41, 61}  # full-page chapter art (0-based)


def place(page, src, index, trim):
    """Put source page `index` into `trim`, bleeding art pages past it."""
    if index is None:
        return
    if index in ART_PAGES:
        s = max((W + 2 * BLEED) / W, (H + 2 * BLEED) / H)
        cx, cy = (trim.x0 + trim.x1) / 2, (trim.y0 + trim.y1) / 2
        target = pdf.Rect(cx - W * s / 2, cy - H * s / 2, cx + W * s / 2, cy + H * s / 2)
        page.show_pdf_page(target, src, index)
        # Clip anything beyond the bleed box back to white.
        bleed = pdf.Rect(trim.x0 - BLEED, trim.y0 - BLEED, trim.x1 + BLEED, trim.y1 + BLEED)
        for r in (
            pdf.Rect(page.rect.x0, page.rect.y0, page.rect.x1, bleed.y0),
            pdf.Rect(page.rect.x0, bleed.y1, page.rect.x1, page.rect.y1),
            pdf.Rect(page.rect.x0, page.rect.y0, bleed.x0, page.rect.y1),
            pdf.Rect(bleed.x1, page.rect.y0, page.rect.x1, page.rect.y1),
        ):
            if r.width > 0 and r.height > 0:
                page.draw_rect(r, color=None, fill=(1, 1, 1), width=0)
    else:
        page.show_pdf_page(trim, src, index)


def crop_marks(page, trim):
    gap, length = BLEED + 3, 18
    for cx, cy in [(trim.x0, trim.y0), (trim.x1, trim.y0), (trim.x0, trim.y1), (trim.x1, trim.y1)]:
        sx = -1 if cx == trim.x0 else 1
        sy = -1 if cy == trim.y0 else 1
        page.draw_line((cx + sx * gap, cy), (cx + sx * (gap + length), cy), color=(0, 0, 0), width=0.3)
        page.draw_line((cx, cy + sy * gap), (cx, cy + sy * (gap + length)), color=(0, 0, 0), width=0.3)


def letter_file(src, order, path, title):
    doc = pdf.open()
    x, y = (LETTER[0] - W) / 2, (LETTER[1] - H) / 2
    trim = pdf.Rect(x, y, x + W, y + H)
    for index in order:
        page = doc.new_page(width=LETTER[0], height=LETTER[1])
        place(page, src, index, trim)
        crop_marks(page, trim)
        page.set_trimbox(trim)
    doc.set_metadata({'title': title, 'author': 'Macintosh PiForma'})
    doc.save(path, garbage=4, deflate=True)
    return len(doc)


def bleed_file(src, path):
    doc = pdf.open()
    trim = pdf.Rect(BLEED, BLEED, BLEED + W, BLEED + H)
    for index in range(len(src)):
        page = doc.new_page(width=W + 2 * BLEED, height=H + 2 * BLEED)
        place(page, src, index, trim)
        page.set_trimbox(trim)
    doc.set_metadata({'title': 'Macintosh PiForma Owner’s Guide (6 x 7.25 in, 0.125 in bleed)',
                      'author': 'Macintosh PiForma'})
    doc.save(path, garbage=4, deflate=True)
    return len(doc)


def main():
    src = pdf.open(SOURCE)
    n = len(src)
    assert n == 80, f'expected 80 pages, found {n}'
    assert all(not src[i].get_text().strip() for i in (1, 79)), 'cover reverse / back cover moved'
    OUT.mkdir(parents=True, exist_ok=True)
    covers = [0, 1, None, n - 1]          # front, inside front, inside back, back
    interior = list(range(2, n - 1))      # contents .. last index page
    if len(interior) % 2:
        interior.append(None)             # blank verso before the back card
    a = letter_file(src, covers, OUT / 'piforma-guide-covers-letter.pdf',
                    'Macintosh PiForma Owner’s Guide — covers (Letter, card stock)')
    b = letter_file(src, interior, OUT / 'piforma-guide-interior-letter.pdf',
                    'Macintosh PiForma Owner’s Guide — interior (Letter, cut to crop marks)')
    c = bleed_file(src, OUT / 'piforma-guide-trim-with-bleed.pdf')
    print(f'covers: {a} pages, interior: {b} pages ({b // 2} sheets), trim+bleed: {c} pages')


if __name__ == '__main__':
    main()
