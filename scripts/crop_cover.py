"""Crop the cover image to the paper header: journal or venue line, title, authors and affiliations.

The crop stops just above the abstract, so the abstract and body text are left out.

Usage:
    python crop_cover.py <pdf_path> <page_number_1_based> <output_png> [--dpi 200] [--margin 12]

The script finds the first text block starting with "Abstract" (any case) on the page, or failing that
"Keywords", "Introduction" or "1 Introduction", and crops from the top of the page content to just above it.
If none is found it keeps the top 45% of the page and says so, so the result can be checked by eye.
"""
import argparse
import re
import sys

import fitz  # PyMuPDF

STOP = re.compile(r"^\s*(a\s*b\s*s\s*t\s*r\s*a\s*c\s*t|summary|key\s*words|keywords|1\.?\s+introduction|introduction)\b", re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("page", type=int)
    ap.add_argument("out")
    ap.add_argument("--dpi", type=int, default=200)
    ap.add_argument("--margin", type=float, default=12.0, help="points of white space kept around the crop")
    a = ap.parse_args()

    doc = fitz.open(a.pdf)
    page = doc[a.page - 1]
    # Skip vertical side stamps such as the rotated arXiv identifier in the margin.
    def is_stamp(b):
        return (b[2] - b[0]) < 40 and (b[3] - b[1]) > 60

    raw = [b for b in page.get_text("blocks") if b[4].strip()]
    stamps = [fitz.Rect(b[:4]) for b in raw if is_stamp(b)]
    blocks = sorted((b for b in raw if not is_stamp(b)), key=lambda b: b[1])
    if not blocks:
        sys.exit("no text on this page")

    top = min(b[1] for b in blocks)
    stop_y = None
    for b in blocks:
        if STOP.match(b[4]):
            stop_y = b[1]
            break
    # Layouts such as ACM put the abstract paragraph right under the authors with no heading, and a later
    # "Introduction" heading would let the whole abstract in. Also find the first long paragraph that is not
    # an affiliation or contact block, and stop at whichever comes first.
    aff = re.compile(r"universit|institut|college|school|department|laborator|academy|@|corresponding", re.I)
    for i, b in enumerate(blocks):
        if i >= 2 and len(b[4]) > 350 and not aff.search(b[4]):
            if stop_y is None or b[1] < stop_y:
                stop_y = b[1]
                print("note: stopped above the first long non-affiliation paragraph (abstract without heading)")
            break
    if stop_y is None:
        stop_y = page.rect.height * 0.45
        print("warning: no Abstract/Keywords/Introduction block found, kept the top 45% of the page")

    # The bottom edge sits just below the last block that ends above the stop line.
    above = [b for b in blocks if b[3] <= stop_y + 1]
    bottom = max(b[3] for b in above) if above else stop_y
    # Keep images such as journal logos that sit in the header.
    for img in page.get_image_info():
        x0, y0, x1, y1 = img["bbox"]
        if y1 <= stop_y:
            top = min(top, y0)
    left = min(b[0] for b in above) if above else page.rect.x0
    right = max(b[2] for b in above) if above else page.rect.x1
    for img in page.get_image_info():
        x0, y0, x1, y1 = img["bbox"]
        if y1 <= stop_y:
            left, right = min(left, x0), max(right, x1)

    m = a.margin
    limit = stop_y - 2
    # Stop above any shaded box or rule that frames the abstract, such as a gray background panel.
    for d in page.get_drawings():
        r = d["rect"]
        if bottom - 1 < r.y0 < stop_y:
            limit = min(limit, r.y0 - 1)
    clip = fitz.Rect(max(0, left - m), max(0, top - m), min(page.rect.width, right + m), min(limit, bottom + m))
    pix = page.get_pixmap(dpi=a.dpi, clip=clip)
    # Paint side stamps white inside the crop instead of moving the crop edge, so logos beside them stay whole.
    scale = a.dpi / 72
    for s in stamps:
        r = s & clip
        if r.is_empty:
            continue
        # Pixmap coordinates are absolute page pixels (pix.irect starts at the clip origin, not 0).
        ir = fitz.IRect(
            int(r.x0 * scale) - 2, int(r.y0 * scale) - 2,
            int(r.x1 * scale) + 2, int(r.y1 * scale) + 2,
        )
        pix.set_rect(ir & pix.irect, (255, 255, 255) if pix.n < 4 else (255, 255, 255, 255))
    with open(a.out, "wb") as f:  # write bytes directly so non-ASCII paths work on Windows
        f.write(pix.tobytes("png"))
    print(f"cover cropped: page {a.page}, clip {tuple(round(v) for v in clip)}, {pix.width}x{pix.height}px -> {a.out}")


if __name__ == "__main__":
    main()
