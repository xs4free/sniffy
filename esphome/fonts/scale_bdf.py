#!/usr/bin/env python3
"""Scale a BDF bitmap font by an integer factor (every font pixel becomes an n x n block): the "chunky pixel" look.
Usage: scale_bdf.py in.bdf out.bdf 2
Used to make the big CO2 digits from pixelfont_21x11_bold.bdf (PixelFonts, MIT, see LICENSE-PixelFonts.txt)."""
import sys


def scale_bitmap(rows, w, n):
    out = []
    for hexrow in rows:
        bits = bin(int(hexrow, 16))[2:].zfill(len(hexrow) * 4)[:w] if hexrow else ""
        wide = "".join(b * n for b in bits)
        wide = wide.ljust(((len(wide) + 7) // 8) * 8, "0")
        h = "%0*X" % (len(wide) // 4, int(wide, 2))
        out.extend([h] * n)
    return out


def main(src, dst, n):
    lines = open(src).read().split("\n")
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        t = ln.split()
        if not t:
            out.append(ln); i += 1; continue
        k = t[0]
        if k == "SIZE":
            out.append("SIZE %d %s %s" % (int(t[1]) * n, t[2], t[3]))
        elif k in ("PIXEL_SIZE", "FONT_ASCENT", "FONT_DESCENT", "DWIDTH", "SWIDTH"):
            out.append("%s %s" % (k, " ".join([str(int(t[1]) * n)] + t[2:])))
        elif k == "FONTBOUNDINGBOX":
            out.append("FONTBOUNDINGBOX %d %d %d %d" % tuple(int(v) * n for v in t[1:5]))
        elif k == "BBX":
            w, h, x, y = (int(v) for v in t[1:5])
            out.append("BBX %d %d %d %d" % (w * n, h * n, x * n, y * n))
            j = i + 1
            while lines[j].strip() != "BITMAP":
                out.append(lines[j]); j += 1
            out.append("BITMAP")
            j += 1
            rows = []
            while lines[j].strip() != "ENDCHAR":
                rows.append(lines[j].strip()); j += 1
            out.extend(scale_bitmap(rows, w, n))
            out.append("ENDCHAR")
            i = j + 1
            continue
        else:
            out.append(ln)
        i += 1
    open(dst, "w").write("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
