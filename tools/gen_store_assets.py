#!/usr/bin/env python3
"""Rasterize icon/icon-app.svg into Connect IQ store assets using only the stdlib.

No PIL / cairo / ImageMagick required. The SVG is simple (rounded rects, a
polygon with quadratic curves, and circles) so we rasterize it directly with
supersampled anti-aliasing and encode PNG ourselves.

Outputs (per Garmin Connect IQ brand guidelines):
  icon/store/app-icon-500.png    500x500 sRGB  - store listing app icon
  icon/store/device-icon-128.png 128x128 sRGB  - in-store device icon (AMOLED)
  icon/store/hero-1440x720.png   1440x720      - store hero image
"""
import zlib
import struct
import os

BLUE = (0, 124, 195)     # #007CC3 from icon-app.svg
WHITE = (255, 255, 255)
HERO_BG = (18, 68, 136)  # deep blue, matches project theme


def point_in_round_rect(x, y, x0, y0, x1, y1, r):
    if x < x0 or x > x1 or y < y0 or y > y1:
        return False
    cl, cr, ct, cb = x0 + r, x1 - r, y0 + r, y1 - r
    if x < cl and y < ct:
        return (x - cl) ** 2 + (y - ct) ** 2 <= r * r
    if x > cr and y < ct:
        return (x - cr) ** 2 + (y - ct) ** 2 <= r * r
    if x < cl and y > cb:
        return (x - cl) ** 2 + (y - cb) ** 2 <= r * r
    if x > cr and y > cb:
        return (x - cr) ** 2 + (y - cb) ** 2 <= r * r
    return True


def point_in_poly(x, y, pts):
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y):
            xint = (xj - xi) * (y - yi) / (yj - yi) + xi
            if x < xint:
                inside = not inside
        j = i
    return inside


def bezier2(p0, p1, p2, n=16):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


# Camera lens shape: M304 224 L400 176 Q416 168 416 188 L416 324 Q416 344 400 336 L304 288 Z
LENS = ([(304, 224), (400, 176)]
        + bezier2((400, 176), (416, 168), (416, 188))[1:]
        + [(416, 324)]
        + bezier2((416, 324), (416, 344), (400, 336))[1:]
        + [(304, 288)])


def icon_color(x, y):
    """Paint order identical to icon-app.svg (512x512 viewBox)."""
    col = None
    if point_in_round_rect(x, y, 0, 0, 512, 512, 112):
        col = BLUE
    if 88 <= x <= 304 and 184 <= y <= 328 and point_in_round_rect(x, y, 88, 184, 304, 328, 30):
        col = WHITE
    if 304 <= x <= 416 and 168 <= y <= 344 and point_in_poly(x, y, LENS):
        col = WHITE
    if (x - 152) ** 2 + (y - 256) ** 2 <= 34 ** 2:
        col = BLUE
    if (x - 266) ** 2 + (y - 256) ** 2 <= 24 ** 2:
        col = BLUE
    return col


def write_png(path, rows):
    """rows: list of bytearray rows, each RGBA, length = width*4."""
    h = len(rows)
    w = len(rows[0]) // 4
    raw = bytearray()
    for row in rows:
        raw.append(0)  # filter type: none
        raw.extend(row)
    def chunk(tag, data):
        c = tag + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', ihdr)
           + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    print('OK', path, '%dx%d' % (w, h), len(png), 'bytes')


def render_icon(size, bg, pad=0, ss=3):
    """Render the 512 icon into size x size, optionally padded, with SSAA."""
    rows = []
    scale = 512.0 / (size - 2 * pad)
    for py in range(size):
        row = bytearray()
        for px in range(size):
            ar = ag = ab = 0
            for sy in range(ss):
                for sx in range(ss):
                    dx = px + (sx + 0.5) / ss - pad
                    dy = py + (sy + 0.5) / ss - pad
                    if 0 <= dx < size - 2 * pad and 0 <= dy < size - 2 * pad:
                        c = icon_color(dx * scale, dy * scale) or bg
                    else:
                        c = bg
                    ar += c[0]; ag += c[1]; ab += c[2]
            n = ss * ss
            row.extend((ar // n, ag // n, ab // n, 255))
        rows.append(row)
    return rows


def render_hero(w, h, ss=2):
    """Simple hero: deep-blue field with the icon centered as a square."""
    icon_size = min(560, h - 80)
    ox = (w - icon_size) // 2
    oy = (h - icon_size) // 2
    scale = 512.0 / icon_size
    rows = []
    for py in range(h):
        row = bytearray()
        for px in range(w):
            ar = ag = ab = 0
            for sy in range(ss):
                for sx in range(ss):
                    fx = px + (sx + 0.5) / ss
                    fy = py + (sy + 0.5) / ss
                    dx, dy = fx - ox, fy - oy
                    if 0 <= dx < icon_size and 0 <= dy < icon_size:
                        c = icon_color(dx * scale, dy * scale) or HERO_BG
                    else:
                        c = HERO_BG
                    ar += c[0]; ag += c[1]; ab += c[2]
            n = ss * ss
            row.extend((ar // n, ag // n, ab // n, 255))
        rows.append(row)
    return rows


if __name__ == '__main__':
    # NOTE: Store assets are now generated by dedicated scripts:
    #   - app-icon-500.png + device-icon-128.png -> tools/gen_store_icon.py
    #   - hero-1440x720.png                      -> tools/gen_store_hero.py
    # This stdlib-only renderer is kept as a fallback and intentionally does
    # NOT overwrite the nicer icons/hero produced by those scripts.
    #
    # Original stdlib rendering (uncomment only to regenerate the plain icons):
    # write_png('icon/store/app-icon-500.png', render_icon(500, WHITE, pad=24))
    # write_png('icon/store/device-icon-128.png', render_icon(128, WHITE, pad=6))
    # write_png('icon/store/hero-1440x720.png', render_hero(1440, 720))
