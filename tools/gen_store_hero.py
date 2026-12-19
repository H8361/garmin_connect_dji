#!/usr/bin/env python3
"""Generate a professional 1440x720 Connect IQ store hero image for DJI AutoRec.

Requires Pillow. Rendered at 2x then downsampled with LANCZOS for smooth edges.
All layout math is done in LOGICAL (1440x720) coordinates; the helper text
functions convert textbbox pixel sizes back to logical via /SS.

Usage:
    /d/Software/Anaconda/python.exe tools/gen_store_hero.py
Output:
    icon/store/hero-1440x720.png   (1440x720, < 2048 KB)
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1440, 720
SS = 2
FW, FH = W * SS, H * SS

FD = "C:/Windows/Fonts"
MSYH = os.path.join(FD, "msyh.ttc")
MSYHBD = os.path.join(FD, "msyhbd.ttc")
ARIAL = os.path.join(FD, "arial.ttf")
ARIALBD = os.path.join(FD, "arialbd.ttf")


def font(path, size):
    return ImageFont.truetype(path, int(size * SS))


def P(x, y):
    return (int(round(x * SS)), int(round(y * SS)))


def text_left(dr, x, y, s, fnt, fill):
    """Draw text with its visual top-left at logical (x, y)."""
    bb = dr.textbbox((0, 0), s, font=fnt)
    dr.text(P(x, y - bb[1] / SS), s, font=fnt, fill=fill)


def text_center(dr, cx, y, s, fnt, fill):
    """Draw text horizontally centered at cx, visual top at y (logical)."""
    bb = dr.textbbox((0, 0), s, font=fnt)
    w = (bb[2] - bb[0]) / SS
    dr.text(P(cx - w / 2, y - bb[1] / SS), s, font=fnt, fill=fill)


def tw(dr, s, fnt):
    """Logical text width."""
    bb = dr.textbbox((0, 0), s, font=fnt)
    return (bb[2] - bb[0]) / SS


def th(dr, s, fnt):
    bb = dr.textbbox((0, 0), s, font=fnt)
    return (bb[3] - bb[1]) / SS


# ---- palette -------------------------------------------------------------
BG_TOP = (10, 30, 60)
BG_BOT = (8, 20, 44)
CYAN = (56, 200, 240)
CYAN_DIM = (40, 140, 180)
WHITE = (255, 255, 255)
GRAY = (166, 196, 224)
REC = (255, 76, 90)
WATCH_BODY = (38, 48, 62)
WATCH_RIM = (90, 108, 132)


def gradient_bg(dr):
    for y in range(FH):
        t = y / FH
        c = tuple(int(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3))
        dr.line([(0, y), (FW, y)], fill=c + (255,))


def glow(img, cx, cy, r, color, alpha):
    layer = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([P(cx - r, cy - r), P(cx + r, cy + r)], fill=color + (alpha,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(70 * SS)))


def draw_grid(dr):
    for x in range(0, W, 60):
        dr.line([P(x, 0), P(x, H)], fill=(255, 255, 255, 9), width=1)
    for y in range(0, H, 60):
        dr.line([P(0, y), P(W, y)], fill=(255, 255, 255, 9), width=1)


def rounded(dr, box, radius, fill, outline=None, width=1):
    x0, y0, x1, y1 = box
    dr.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=int(radius * SS),
                         fill=fill, outline=outline, width=int(width * SS))


def draw_pill(dr, x, y, s, fnt, fg, bg):
    w, h = tw(dr, s, fnt), th(dr, s, fnt)
    pad = 14
    bh = h + pad * 1.6
    rounded(dr, (x, y, x + w + pad * 2, y + bh), bh / 2,
            bg + (255,), outline=CYAN_DIM + (255,), width=1)
    text_left(dr, x + pad, y + (bh - h) / 2, s, fnt, fg + (255,))


def draw_check(dr, cx, cy, color):
    r = 22
    dr.ellipse([P(cx - r, cy - r), P(cx + r, cy + r)], fill=(18, 52, 96, 255),
               outline=color + (255,), width=2 * SS)
    dr.line([P(cx - 9, cy), P(cx - 2, cy + 8), P(cx + 11, cy - 9)],
            fill=color + (255,), width=4 * SS, joint="curve")


def draw_watch(img, dr, cx, cy, R):
    dr.ellipse([P(cx - R, cy - R), P(cx + R, cy + R)], fill=WATCH_BODY + (255,),
               outline=WATCH_RIM + (255,), width=5 * SS)
    dr.ellipse([P(cx - R + 10, cy - R + 10), P(cx + R - 10, cy + R - 10)],
               fill=(12, 20, 32, 255), outline=(0, 0, 0, 255), width=2 * SS)
    sr = R - 26
    dr.ellipse([P(cx - sr, cy - sr), P(cx + sr, cy + sr)], fill=(6, 10, 18, 255),
               outline=(40, 60, 90, 255), width=2 * SS)

    f_rec = font(ARIALBD, 72)
    f_time = font(ARIALBD, 52)
    f_small = font(MSYH, 19)

    # Faithful to DJIControlField.mc recording state:
    # RED square + RED "Rec" + RED elapsed time, on ONE centered line, no model prefix.
    sq = 26
    gap1, gap2 = 16, 20
    w_rec = tw(dr, "Rec", f_rec)
    w_t = tw(dr, "0:15", f_time)
    total = sq + gap1 + w_rec + gap2 + w_t
    sx = cx - total / 2
    cy_rec = cy - 20
    dr.rectangle([P(sx, cy_rec + 24), P(sx + sq, cy_rec + 24 + sq)], fill=REC + (255,))
    text_left(dr, sx + sq + gap1, cy_rec, "Rec", f_rec, REC + (255,))
    text_left(dr, sx + sq + gap1 + w_rec + gap2, cy_rec + 10, "0:15", f_time, REC + (255,))

    text_center(dr, cx, cy + 150, "AUTO RECORDING", f_small, CYAN + (255,))


def draw_camera(dr, x, y, w, h):
    rounded(dr, (x, y, x + w, y + h), 24, (30, 40, 54, 255),
            outline=(110, 130, 155, 255), width=2)
    rounded(dr, (x + 12, y + 14, x + w - 12, y + h - 14), 16, (8, 14, 24, 255))
    lx, ly, lr = x + w * 0.66, y + h / 2, h * 0.30
    dr.ellipse([P(lx - lr, ly - lr), P(lx + lr, ly + lr)],
               fill=(16, 24, 38, 255), outline=(120, 140, 165, 255), width=3 * SS)
    dr.ellipse([P(lx - lr * 0.62, ly - lr * 0.62), P(lx + lr * 0.62, ly + lr * 0.62)],
               fill=(10, 26, 46, 255), outline=CYAN_DIM + (255,), width=2 * SS)
    dr.ellipse([P(lx - lr * 0.28, ly - lr * 0.28), P(lx + lr * 0.28, ly + lr * 0.28)],
               fill=(4, 10, 20, 255))
    dr.ellipse([P(x + 32, y + h / 2 - 8), P(x + 48, y + h / 2 + 8)], fill=REC + (255,))
    text_left(dr, x + 56, y + h / 2 - 14, "REC", font(ARIALBD, 20), WHITE + (255,))


def draw_ble(dr, x0, y):
    for i in range(3):
        r = 26 + i * 32
        dr.arc([P(x0 - r, y - r), P(x0 + r, y + r)], start=-58, end=58,
               fill=CYAN + (255,), width=3 * SS)


def build():
    img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    gradient_bg(dr)
    glow(img, 1180, 200, 420, (30, 120, 200), 90)
    glow(img, 300, 620, 360, (20, 90, 170), 70)
    draw_grid(dr)
    dr.rectangle([P(0, 0), P(10, H)], fill=CYAN + (255,))

    # ---- left: brand + copy ----
    x = 92
    draw_pill(dr, x, 92, "CONNECT IQ  \u00b7  DATA FIELD", font(ARIALBD, 18), CYAN, (16, 46, 86))
    text_left(dr, x - 3, 150, "DJI AutoRec", font(ARIALBD, 80), WHITE + (255,))
    text_left(dr, x, 258, "\u624b\u8868\u76f4\u8fde DJI \u76f8\u673a \u00b7 \u8fd0\u52a8\u81ea\u52a8\u5f55\u50cf",
              font(MSYHBD, 34), WHITE + (255,))
    text_left(dr, x, 314, "Hands-free recording, right from your wrist",
              font(MSYH, 23), GRAY + (255,))
    dr.line([P(x, 372), P(x + 470, 372)], fill=CYAN_DIM + (255,), width=2 * SS)

    points = [
        ("\u5f00\u59cb\u8fd0\u52a8\u5373\u5f00\u5f55\uff0c\u7ed3\u675f\u81ea\u52a8\u505c\u5f55",
         "Auto-start on activity, auto-stop on finish", CYAN),
        ("BLE \u76f4\u8fde\u76f8\u673a\uff0c\u5168\u7a0b\u65e0\u9700\u624b\u673a",
         "Direct BLE link - no phone required", (120, 210, 245)),
        ("\u5b9e\u65f6\u663e\u793a\u673a\u578b\u3001\u72b6\u6001\u4e0e\u5f55\u5236\u65f6\u957f",
         "Live model, status and elapsed time", (150, 230, 200)),
    ]
    f_cn, f_en = font(MSYHBD, 26), font(ARIAL, 19)
    for i, (cn, en, col) in enumerate(points):
        py = 410 + i * 92
        draw_check(dr, x + 22, py + 14, col)
        text_left(dr, x + 62, py - 4, cn, f_cn, WHITE + (255,))
        text_left(dr, x + 62, py + 34, en, f_en, GRAY + (255,))

    # ---- right: watch + camera ----
    draw_watch(img, dr, 1030, 372, 214)
    draw_ble(dr, 1228, 258)
    draw_camera(dr, 1268, 210, 150, 150)

    f_badge = font(MSYH, 19)
    badge = "FR255  +  Osmo Action 4"
    bw = tw(dr, badge, f_badge)
    rounded(dr, (1030 - bw / 2 - 18, 624, 1030 + bw / 2 + 18, 668), 22,
            (16, 46, 86, 255), outline=CYAN_DIM + (255,), width=1)
    text_center(dr, 1030, 634, badge, f_badge, GRAY + (255,))

    # ---- footer ----
    f_foot = font(ARIAL, 16)
    foot = "Auto recording control for DJI Osmo Action  |  Compatible with 39+ Garmin watches"
    text_center(dr, W / 2, 688, foot, f_foot, (110, 145, 185, 255))

    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    os.makedirs("icon/store", exist_ok=True)
    path = "icon/store/hero-1440x720.png"
    out.save(path, "PNG", optimize=True)
    print("OK", path, out.size, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    build()
