#!/usr/bin/env python3
"""shot2png.py IN.pgm OUT.png [SCALE]: a raw screenshot from emu/cpce (SHOTRAW=1: the gate array's hardware colour
numbers, the border repainted as &1F) as a PNG in the CPC's true palette, cropped to the display, each scan line
doubled so that MODE 1 pixels are square (the emulator's frame has two dots a MODE 1 pixel across, one a line down).
SCALE (default 1) multiplies both.  Needs Pillow."""
import sys
from PIL import Image

# the 32 hardware colour numbers (&00-&1F) as RGB: each gun off, half or full
HW = ['808080', '808080', '00FF80', 'FFFF80', '000080', 'FF0080', '008080', 'FF8080',
      'FF0080', 'FFFF80', 'FFFF00', 'FFFFFF', 'FF0000', 'FF00FF', 'FF8000', 'FF80FF',
      '000080', '00FF80', '00FF00', '00FFFF', '000000', '0000FF', '008000', '0080FF',
      '800080', '80FF80', '80FF00', '80FFFF', '800000', '8000FF', '808000', '8080FF']
BORDER = 0x1F


def convert(src, dst, scale=1):
    im = Image.open(src)
    w, h = im.size
    px = im.load()
    xs = [x for x in range(w) if any(px[x, y] != BORDER for y in range(0, h, 2))]
    ys = [y for y in range(h) if any(px[x, y] != BORDER for x in range(0, w, 2))]
    x0, x1, y0, y1 = xs[0], xs[-1] + 1, ys[0], ys[-1] + 1
    out = Image.new('RGB', (x1 - x0, 2 * (y1 - y0)))
    o = out.load()
    rgb = [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in HW]
    for y in range(y0, y1):
        for x in range(x0, x1):
            v = px[x, y]
            c = (0, 0, 0) if v == BORDER else rgb[v & 31]
            o[x - x0, 2 * (y - y0)] = c
            o[x - x0, 2 * (y - y0) + 1] = c
    if scale != 1:
        out = out.resize((out.width * scale, out.height * scale), Image.NEAREST)
    out.save(dst)
    return out.size


if __name__ == '__main__':
    print(convert(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1))
