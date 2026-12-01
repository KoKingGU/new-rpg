#!/usr/bin/env python3
"""Рисует графику «доски стиля»: земля, деревья, кусты, камни, стена, тени.
Все цвета берутся из assets/palette.hex (8 рамп по 6 тонов). Запуск из корня репозитория:
    python3 tools/make_style_board.py
Результат: assets/style_board/*.png. Зависимости: numpy, scipy, Pillow.
"""
import math
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "style_board")
os.makedirs(OUT, exist_ok=True)

HEX = [l.strip() for l in open(os.path.join(ROOT, "assets", "palette.hex")) if l.strip()]
STONE, EARTH, MOSS, NIGHT, CRIMSON, GOLD, SKIN, ASH = 0, 6, 12, 18, 24, 30, 36, 42


def col(ramp, step):
    h = HEX[ramp + int(np.clip(step, 0, 5))]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def bayer(w, h):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def field(w, h, sigma, seed):
    """гладкое случайное поле в диапазоне примерно -1..1"""
    rng = np.random.default_rng(seed)
    f = gaussian_filter(rng.standard_normal((h, w)), sigma, mode="wrap")
    return f / (np.abs(f).max() + 1e-9) * 1.6


def put(img, mask, ramp, steps):
    """закрасить пиксели маски тонами рампы; steps — массив номеров тонов"""
    a = np.array(img)
    ys, xs = np.where(mask)
    for y, x in zip(ys, xs):
        a[y, x, :3] = col(ramp, steps[y, x])
        a[y, x, 3] = 255
    return Image.fromarray(a, "RGBA")


# ---------------------------------------------------------------- земля
def ground(w=800, h=450, seed=3):
    n1, n2, n3 = field(w, h, 38, seed), field(w, h, 6, seed + 1), field(w, h, 22, seed + 2)
    t = bayer(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    # трава: тона 1..4 мха, переходы с лёгким дизерингом
    v = 2.4 + n1 * 0.9 + n2 * 0.35
    ts = 0.2 + 0.6 * t  # мягче: дизеринг только на самих границах тонов
    grass = np.clip(np.floor(v + ts), 1, 4).astype(int)
    img = Image.new("RGBA", (w, h))
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 3] = 255
    for s in range(1, 5):
        a[grass == s, :3] = col(MOSS, s)
    # тропа из земли: извилистая полоса, края «перетекают» в траву
    cx = w * 0.46 + np.sin(yy * 0.021) * 60 + np.sin(yy * 0.007 + 1) * 50
    d = np.abs(xx - cx)
    amount = np.clip(1.0 - (d - 14) / 16.0, 0, 1)
    on_path = (amount > 0) & (amount + n2 * 0.1 > t * 0.999)
    ev = 2.5 + n3 * 0.8 + n2 * 0.4
    earth = np.clip(np.floor(ev + ts), 1, 4).astype(int)
    for s in range(1, 5):
        a[on_path & (earth == s), :3] = col(EARTH, s)
    # каменные проплешины
    stone_amount = np.clip((n3 - 5.0) * 4.0, 0, 1)
    on_stone = (stone_amount > t) & ~on_path
    sv = 2.0 + n2 * 0.7 + n1 * 0.3
    st = np.clip(np.floor(sv + ts), 1, 3).astype(int)
    for s in range(1, 4):
        a[on_stone & (st == s), :3] = col(STONE, s + 1)
    # травинки светлее фона и цветы-акценты
    rng = np.random.default_rng(seed + 9)
    for _ in range(900):
        x, y = rng.integers(2, w - 2), rng.integers(2, h - 2)
        if on_path[y, x] or on_stone[y, x]:
            continue
        base = grass[y, x]
        a[y, x, :3] = col(MOSS, min(5, base + 2))
        a[y - 1, x, :3] = col(MOSS, min(5, base + 1))
    for _ in range(36):
        x, y = rng.integers(3, w - 3), rng.integers(3, h - 3)
        if on_path[y, x] or on_stone[y, x]:
            continue
        c = col(GOLD, 4) if rng.random() < 0.55 else col(CRIMSON, 3)
        a[y, x, :3] = c
        a[y + 1, x, :3] = col(MOSS, 1)
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, "ground.png"))


# ---------------------------------------------------------------- шар из пятен (кроны, кусты, камни)
def blobs(w, h, circles, ramp, lo, hi, seed, light=(-0.55, -0.8), base=2.4, gain=1.5):
    """рисует объём из кругов: тон зависит от угла к свету; снизу тёмный край, сверху светлый блик"""
    t = bayer(w, h)
    noise = field(w, h, 2.5, seed) * 0.25
    mask = np.zeros((h, w), bool)
    shade = np.zeros((h, w))
    best = np.full((h, w), 9.0)
    yy, xx = np.mgrid[0:h, 0:w]
    for cx, cy, r in circles:
        nx, ny = (xx - cx) / r, (yy - cy) / r
        dist = np.sqrt(nx * nx + ny * ny)
        inside = dist < 1.0
        nz = np.sqrt(np.clip(1.0 - dist * dist, 0, 1))
        lit = nx * light[0] + ny * light[1] + nz * 0.6  # выше = светлее (свет сверху-слева)
        pick = inside & (dist < best)
        best[pick] = dist[pick]
        shade[pick] = lit[pick]
        mask |= inside
    # shade: больше = светлее
    v = base + shade * gain + noise
    step = np.clip(np.floor(v + t), lo, hi).astype(int)
    # нижний край темнее, верхний левый светлее
    below = np.zeros_like(mask)
    below[:-1] = mask[:-1] & ~mask[1:]
    step[below] = lo - 1 if lo > 0 else 0
    above = np.zeros_like(mask)
    above[1:] = mask[1:] & ~mask[:-1]
    sel = above & (t > 0.45)
    step[sel] = np.minimum(hi + 1, step[sel] + 1)
    img = Image.new("RGBA", (w, h))
    return put(img, mask, ramp, step), mask


def tree(variant):
    w, h = 56, 72
    rng = np.random.default_rng(100 + variant)
    cx = w // 2
    # крона из шести кругов
    circles = [(cx, 26, 17), (cx - 12, 33, 12), (cx + 12, 33, 12), (cx - 5, 15, 11), (cx + 7, 18, 11), (cx, 38, 12)]
    circles = [(c[0] + rng.integers(-2, 3), c[1] + rng.integers(-2, 3), c[2] + rng.integers(-1, 2)) for c in circles]
    crown, _ = blobs(w, h, circles, MOSS, 1, 4, 20 + variant)
    img = Image.new("RGBA", (w, h))
    a = np.array(img)
    # ствол: земля, слева темнее, справа светлее, расширяется у корней
    t = bayer(w, h)
    for y in range(40, 69):
        half = 3 + max(0, (y - 62)) // 1 + (1 if y > 56 else 0)
        for x in range(cx - half, cx + half + 1):
            u = (x - (cx - half)) / max(1, 2 * half)
            v = 1.0 + u * 2.2 + (rng.random() - 0.5) * 0.3
            s = int(np.clip(np.floor(v + t[y, x]), 1, 3))
            a[y, x, :3] = col(EARTH, s)
            a[y, x, 3] = 255
        a[y, cx - half, :3] = col(EARTH, 0)
    a[68, cx - 5:cx + 6, :3] = col(EARTH, 0)
    base = Image.fromarray(a, "RGBA")
    base.alpha_composite(crown)
    base.save(os.path.join(OUT, f"tree_{variant}.png"))


def bush(variant):
    w, h = 32, 22
    rng = np.random.default_rng(300 + variant)
    circles = [(10 + rng.integers(-1, 2), 12, 8), (21 + rng.integers(-1, 2), 12, 8), (16, 9, 8)]
    img, mask = blobs(w, h, circles, MOSS, 1, 4, 40 + variant, base=2.2)
    a = np.array(img)
    ys, xs = np.where(mask)
    for _ in range(5):
        i = rng.integers(0, len(ys))
        y, x = ys[i], xs[i]
        if y < h - 4:
            a[y, x, :3] = col(CRIMSON, 3)
            a[y, x, 3] = 255
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, f"bush_{variant}.png"))


def rock(variant):
    w, h = 32, 24
    rng = np.random.default_rng(500 + variant)
    circles = [(12 + rng.integers(-1, 2), 14, 9), (21, 15, 8), (16, 11, 8)]
    img, mask = blobs(w, h, circles, STONE, 1, 4, 60 + variant, base=2.6, gain=1.7)
    # мох на макушке
    a = np.array(img)
    for y in range(h):
        for x in range(w):
            if mask[y, x] and y < 9 and BAYER[y % 4, x % 4] > 0.5 and x < 22:
                a[y, x, :3] = col(MOSS, 3 if (x + y) % 3 else 4)
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, f"rock_{variant}.png"))


# ---------------------------------------------------------------- стена с видимой передней гранью
def wall(w=96, top=14, front=26):
    h = top + front
    rng = np.random.default_rng(900)
    t = bayer(w, h)
    a = np.zeros((h, w, 4), np.uint8)
    n = field(w, h, 3, 7) * 0.5
    # верхняя грань: светлая, чуть неровная
    for y in range(top):
        for x in range(w):
            v = 3.6 + n[y, x] + (y / top) * -0.6
            a[y, x, :3] = col(STONE, np.clip(np.floor(v + t[y, x]), 3, 5))
            a[y, x, 3] = 255
    # передняя грань: кладка со ступенчатым затемнением вниз
    for y in range(top, h):
        k = (y - top) / front
        for x in range(w):
            row = (y - top) // 8
            off = 8 if row % 2 else 0
            seam_h = (y - top) % 8 == 7
            seam_v = (x + off) % 16 == 15
            v = 3.0 - k * 1.5 + n[y, x] * 0.8
            s = np.clip(np.floor(v + t[y, x]), 1, 4)
            if seam_h or seam_v:
                s = max(1, s - 1)
            a[y, x, :3] = col(STONE, s)
            a[y, x, 3] = 255
    # светлая кромка верхней грани и тёмный низ
    a[top - 1, :, :3] = col(STONE, 5)
    a[top, :, :3] = col(STONE, 2)
    a[h - 1, :, :3] = col(STONE, 0)
    a[h - 2, :, :3] = col(STONE, 1)
    # мох внизу
    for x in range(w):
        for y in range(h - 7, h - 2):
            if bayer(w, h)[y, x] + (h - 2 - y) * 0.08 < n[y, x] + 0.55 and rng.random() < 0.9:
                a[y, x, :3] = col(MOSS, 2 + (x + y) % 2)
    # скругляем торцы
    for y in range(h):
        for x in (0, w - 1):
            if y in (0, top, h - 1):
                a[y, x, 3] = 0
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, "wall.png"))


# ---------------------------------------------------------------- тени: мягкое пятно из трёх ступеней прозрачности
def shadow(name, w, h):
    img = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - (w - 1) / 2) / (w / 2)) ** 2 + ((yy - (h - 1) / 2) / (h / 2)) ** 2)
    c = col(NIGHT, 0)
    for lim, alpha in ((1.0, 55), (0.78, 85), (0.5, 110)):
        m = d < lim
        img[m, :3] = c
        img[m, 3] = alpha
    Image.fromarray(img, "RGBA").save(os.path.join(OUT, name))


if __name__ == "__main__":
    ground()
    for i in range(3):
        tree(i)
    for i in range(2):
        bush(i)
        rock(i)
    wall()
    shadow("shadow_tree.png", 52, 18)
    shadow("shadow_small.png", 30, 10)
    shadow("shadow_wall.png", 100, 14)
    print("готово:", sorted(os.listdir(OUT)))
