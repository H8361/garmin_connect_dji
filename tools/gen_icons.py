#!/usr/bin/env python3
"""Generate the on-watch launcher icon from the store app icon.

The launcher icon shown in the watch's app/activity list is a 51x51 RGBA PNG
with transparent rounded corners. It is derived from the store app icon
(icon/store/app-icon-500.png) so the watch list and the Connect IQ Store
show the same artwork.

Requires Pillow. Usage:
    python tools/gen_icons.py
Outputs:
    datafield/resources/drawables/launcher.png
    testapp/resources/drawables/launcher.png
"""
import os
from PIL import Image, ImageDraw

SRC = 'icon/store/app-icon-500.png'
SIZE = 51
RADIUS = 10
TARGETS = [
    'datafield/resources/drawables/launcher.png',
    'testapp/resources/drawables/launcher.png',
]


def make_launcher():
    im = Image.open(SRC).convert('RGB').resize((SIZE, SIZE), Image.LANCZOS)
    mask = Image.new('L', (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, SIZE - 1, SIZE - 1], radius=RADIUS, fill=255)
    im.putalpha(mask)
    return im


if __name__ == '__main__':
    icon = make_launcher()
    for path in TARGETS:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        icon.save(path)
        print('OK', path, SIZE)
