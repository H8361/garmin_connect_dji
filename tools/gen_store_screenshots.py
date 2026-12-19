#!/usr/bin/env python3
"""Generate Connect IQ store detail-page screenshots for DJI AutoRec.

Faithfully reproduces what the data field actually draws on a round
FR255-style watch screen (per datafield/source/DJIControlField.mc):
  - recording: RED square + "Rec" + elapsed time "0:15" (all RED, no model prefix)
  - connected: white "A4 \u00b7 connected", centered, model in smaller font
  - connecting / retry states

Requirements: JPG/GIF/PNG, <= 150 KB each. Output PNG at 600x600.

Requires Pillow. Usage:
    /d/Software/Anaconda/python.exe tools/gen_store_screenshots.py
Outputs:
    icon/store/screenshot-recording.png
    icon/store/screenshot-connected.png
    icon/store/screenshot-connecting.png
"""
import os
from PIL import Image, ImageDraw, ImageFont

SIZE = 600
SS = 2
S = SIZE * SS
FD = "C:/Windows/Fonts"

WHITE = (255, 255, 255)
DKGRAY = (110, 118, 128)
RED = (255, 76, 90)
CYAN = (56, 200, 240)


def font(name, sz):
    return ImageFont.truetype(os.path.join(FD, name), int(sz * SS))


def P(x, y):
    return (int(round(x * SS)), int(round(y * SS)))


def tw(dr, s, fnt):
    bb = dr.textbbox((0, 0), s, font=fnt)
    return (bb[2] - bb[0]) / SS


def th(dr, s, fnt):
    bb = dr.textbbox((0, 0), s, font=fnt)
    return (bb[3] - bb[1]) / SS


def text_topleft(dr, x, y, s, fnt, fill):
    bb = dr.textbbox((0, 0), s, font=fnt)
    dr.text(P(x, y - bb[1] / SS), s, font=fnt, fill=fill)


def text_center(dr, cx, y, s, fnt, fill):
    bb = dr.textbbox((0, 0), s, font=fnt)
    w = (bb[2] - bb[0]) / SS
    dr.text(P(cx - w / 2, y - bb[1] / SS), s, font=fnt, fill=fill)


def canvas():
    """Black square with a subtle round AMOLED screen boundary."""
    img = Image.new("RGBA", (S, S), (0, 0, 0, 255))
    dr = ImageDraw.Draw(img)
    dr.ellipse([P(14, 14), P(SIZE - 14, SIZE - 14)],
               fill=(6, 8, 12, 255), outline=(34, 40, 52, 255), width=2 * SS)
    return img, dr


def finish(img, path):
    out = img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path, "PNG", optimize=True)
    sz = os.path.getsize(path)
    print("OK", path, out.size, sz, "bytes", "<=150KB:", sz <= 150 * 1024)


def screenshot_recording():
    """Red square + Rec + 0:15, all red, horizontally centered (matches code)."""
    img, dr = canvas()
    f_rec = font("arialbd.ttf", 60)
    f_time = font("arial.ttf", 46)
    y = 300
    sq = 26
    gap1, gap2 = 16, 22
    w_rec = tw(dr, "Rec", f_rec)
    w_t = tw(dr, "0:15", f_time)
    total = sq + gap1 + w_rec + gap2 + w_t
    x = 300 - total / 2
    dr.rectangle([P(x, y + 26), P(x + sq, y + 26 + sq)], fill=RED + (255,))
    text_topleft(dr, x + sq + gap1, y, "Rec", f_rec, RED + (255,))
    text_topleft(dr, x + sq + gap1 + w_rec + gap2, y + 8, "0:15", f_time, RED + (255,))
    finish(img, "icon/store/screenshot-recording.png")


def screenshot_connected():
    """A4 (smaller) + ' \u00b7 ' + connected (white), centered."""
    img, dr = canvas()
    f_pre = font("arialbd.ttf", 40)
    f_state = font("arialbd.ttf", 58)
    pre = "A4 \u00b7 "
    state = "connected"
    wp, ws = tw(dr, pre, f_pre), tw(dr, state, f_state)
    total = wp + ws
    x = 300 - total / 2
    text_topleft(dr, x, 300 + 6, pre, f_pre, (198, 214, 230, 255))
    text_topleft(dr, x + wp, 300, state, f_state, WHITE + (255,))
    finish(img, "icon/store/screenshot-connected.png")


def screenshot_connecting():
    """Dim 'A4 \u00b7 connecting' (dark gray) - the pre-connect state."""
    img, dr = canvas()
    f_pre = font("arialbd.ttf", 40)
    f_state = font("arialbd.ttf", 58)
    pre, state = "A4 \u00b7 ", "connecting"
    wp, ws = tw(dr, pre, f_pre), tw(dr, state, f_state)
    total = wp + ws
    x = 300 - total / 2
    text_topleft(dr, x, 300 + 6, pre, f_pre, (110, 118, 128, 255))
    text_topleft(dr, x + wp, 300, state, f_state, DKGRAY + (255,))
    finish(img, "icon/store/screenshot-connecting.png")


if __name__ == "__main__":
    screenshot_recording()
    screenshot_connected()
    screenshot_connecting()
