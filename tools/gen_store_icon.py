#!/usr/bin/env python3
"""Generate the DJI AutoRec store app icon (500x500) and device icon (128x128).

Style matches tools/gen_store_hero.py: deep-blue gradient, cyan accents,
REC dot. Camera is a realistic dark-graphite action camera with a coated lens.
Rendered at 2x (500) / 4x (128) then downsampled with LANCZOS.

Requires Pillow (use /d/Software/Anaconda/python.exe on this machine).

Usage:
    /d/Software/Anaconda/python.exe tools/gen_store_icon.py
Outputs:
    icon/store/app-icon-500.png
    icon/store/device-icon-128.png
"""
import os
from PIL import Image, ImageDraw, ImageFilter

DESIGN = 500
BG_TOP = (13, 42, 82)
BG_BOT = (7, 19, 44)
CYAN = (56, 200, 240)
CYAN_DEEP = (24, 110, 165)
REC = (255, 76, 90)

# dark graphite body gradient (near-black matte, no white/silver)
BODY_TOP = (52, 58, 68)
BODY_BOT = (15, 19, 26)


def vgrad_round(base_obj, box, radius, top, bot, f, outline=None, ow=1):
    """Draw a vertical-gradient rounded rectangle onto base_obj (RGBA)."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    g = Image.new("RGB", (w, h))
    gd = ImageDraw.Draw(g)
    for yy in range(h):
        t = yy / h
        c = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
        gd.line([(0, yy), (w, yy)], fill=c)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer.paste(g, (0, 0), m)
    base_obj.alpha_composite(layer, (x0, y0))
    dr = ImageDraw.Draw(base_obj)
    if outline:
        dr.rounded_rectangle([x0, y0, x1, y1], radius=radius,
                             outline=outline, width=ow)


def render(target):
    scale = 4 if target <= 128 else 2
    S = DESIGN * scale
    f = lambda v: int(round(v * scale))

    # ---- gradient background clipped to rounded square ----
    grad = Image.new("RGB", (S, S))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / S
        c = tuple(int(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3))
        gd.line([(0, y), (S, y)], fill=c)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=f(112), fill=255)
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    base.paste(grad, (0, 0), mask)

    dr = ImageDraw.Draw(base)
    dr.rounded_rectangle([f(6), f(6), S - f(6), S - f(6)], radius=f(108),
                         outline=(90, 170, 220, 80), width=max(1, f(2)))

    # ---- drop shadow under camera ----
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        [f(112), f(170), f(404), f(356)], radius=f(48), fill=(0, 0, 0, 110))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(f(14))))

    # ---- action camera body: dark graphite gradient shell ----
    bx0, by0, bx1, by1 = f(106), f(158), f(394), f(344)
    vgrad_round(base, (bx0, by0, bx1, by1), f(46),
                BODY_TOP, BODY_BOT, f, outline=(150, 165, 182, 255), ow=max(1, f(3)))
    dr = ImageDraw.Draw(base)
    # top metal highlight strip
    dr.rounded_rectangle([f(126), f(170), f(374), f(186)], radius=f(8),
                         fill=(150, 162, 178, 255))
    dr.line([f(126), f(172), f(374), f(172)], fill=(205, 216, 228, 255), width=max(1, f(2)))
    # shutter button on top edge (metal)
    dr.rounded_rectangle([f(176), f(146), f(228), f(167)], radius=f(9),
                         fill=(120, 132, 148, 255),
                         outline=(190, 202, 216, 255), width=max(1, f(2)))
    # small mode button on right side
    dr.rounded_rectangle([f(392), f(232), f(404), f(270)], radius=f(5),
                         fill=(120, 132, 148, 255))

    # ---- big front lens: metal barrel + blue/violet coated glass ----
    lx, ly = f(196), f(256)
    lr = 82
    for r, col in [
        (lr,       (26, 30, 38, 255)),     # outer barrel dark
        (lr - 6,   (96, 106, 120, 255)),   # metal ring
        (lr - 14,  (48, 54, 64, 255)),     # inner step
        (lr - 20,  (18, 24, 34, 255)),     # lens rim
        (lr - 30,  (10, 20, 40, 255)),     # coated glass base
    ]:
        dr.ellipse([lx - f(r), ly - f(r), lx + f(r), ly + f(r)], fill=col)
    # coated glass radial: dark center
    gr = lr - 30
    dr.ellipse([lx - f(gr * 0.55), ly - f(gr * 0.55),
                lx + f(gr * 0.55), ly + f(gr * 0.55)], fill=(5, 10, 22, 255))
    # blue-violet coating reflections (arcs)
    dr.arc([lx - f(gr), ly - f(gr), lx + f(gr), ly + f(gr)],
           start=200, end=320, fill=(90, 150, 235, 220), width=max(1, f(9)))
    dr.arc([lx - f(gr - 8), ly - f(gr - 8), lx + f(gr - 8), ly + f(gr - 8)],
           start=210, end=300, fill=(150, 110, 220, 200), width=max(1, f(6)))
    # aperture blades hint
    dr.ellipse([lx - f(gr * 0.30), ly - f(gr * 0.30),
                lx + f(gr * 0.30), ly + f(gr * 0.30)],
               outline=(40, 70, 110, 255), width=max(1, f(3)))
    # glass specular highlight
    dr.ellipse([lx - f(26), ly - f(30), lx - f(8), ly - f(12)],
               fill=(170, 215, 255, 200))

    # ---- front screen with REC indicator ----
    sx0, sy0, sx1, sy1 = f(292), f(206), f(378), f(302)
    dr.rounded_rectangle([sx0, sy0, sx1, sy1], radius=f(16),
                         fill=(8, 13, 24, 255), outline=(96, 112, 132, 255),
                         width=max(1, f(3)))
    rx, ry, rr = f(330), f(240), f(15)
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(
        [rx - rr * 2, ry - rr * 2, rx + rr * 2, ry + rr * 2], fill=REC + (130,))
    base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(f(12))))
    dr = ImageDraw.Draw(base)
    dr.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], fill=REC + (255,))
    dr.ellipse([rx - f(6), ry - f(9), rx - f(1), ry - f(4)],
               fill=(255, 195, 200, 230))
    # faint timecode bars
    dr.rounded_rectangle([f(308), f(268), f(364), f(277)], radius=f(4),
                         fill=(110, 155, 190, 255))
    dr.rounded_rectangle([f(308), f(284), f(344), f(293)], radius=f(4),
                         fill=(70, 115, 155, 255))

    return base.convert("RGB").resize((target, target), Image.LANCZOS)


def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "PNG", optimize=True)
    print("OK", path, img.size, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    save(render(500), "icon/store/app-icon-500.png")
    save(render(128), "icon/store/device-icon-128.png")
