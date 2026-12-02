#!/usr/bin/env python3
"""Собирает палитру игры: assets/palette.hex, assets/palette.gpl, assets/palette_preview.png.
Цвета подобраны по скриншотам Rubinite (тёмные, приглушённые; тени холодные сине-фиолетовые, свет тёплый;
красный — акцент, фиолетовый — магия). Менять цвета здесь, затем запускать: python3 tools/make_palette.py
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAMPS = [
    ("камень",   "1f1d24 36323a 504a4a 6e6350 948568 c1b393"),
    ("земля",    "1c1612 33261d 4f3a29 6f5339 937650 bf9d6c"),
    ("мох",      "1c190c 2e2a14 463f1f 635c2a 85803b b0ab63"),
    ("ночь",     "17171f 26252f 3a3a47 515163 6f7088 9c9db0"),
    ("багрянец", "2a0f10 55201a 8f2623 bc3a2c df5d3c f1946a"),
    ("золото",   "3a2810 6c4818 9d6a22 cc9534 eec45a fbe597"),
    ("магия",    "241532 41286a 6e45a3 9a66d4 c18ae6 e8bef7"),
    ("кость",    "3a3a38 676762 94948c b4b4ac d2d0c2 ece8d8"),
]
cols = [c for _, r in RAMPS for c in r.split()]
open(os.path.join(ROOT, "assets", "palette.hex"), "w").write("\n".join(cols) + "\n")
gpl = "GIMP Palette\nName: NewRPG\nColumns: 6\n#\n"
for name, r in RAMPS:
    for i, c in enumerate(r.split()):
        gpl += "%3d %3d %3d  %s %d\n" % (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), name, i + 1)
open(os.path.join(ROOT, "assets", "palette.gpl"), "w").write(gpl)
sw = 48
img = Image.new("RGB", (6 * sw, len(RAMPS) * sw))
d = ImageDraw.Draw(img)
for y, (_, r) in enumerate(RAMPS):
    for x, c in enumerate(r.split()):
        d.rectangle([x * sw, y * sw, x * sw + sw - 1, y * sw + sw - 1], fill="#" + c)
img.save(os.path.join(ROOT, "assets", "palette_preview.png"))
print(len(cols), "цветов")
