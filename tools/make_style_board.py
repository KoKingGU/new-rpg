#!/usr/bin/env python3
"""Рисует графику «доски стиля» в духе Rubinite: каменные плиты в перспективе (земля сплющена до 0,55),
мох и трава, стволы деревьев, поваленное бревно, камни, руина-стена с видимой передней гранью, мягкие тени.
Все цвета берутся из assets/palette.hex (запускать tools/make_palette.py, если палитру меняли).
Запуск из корня репозитория:  python3 tools/make_style_board.py
Результат: assets/style_board/*.png. Зависимости: numpy, scipy, Pillow.
"""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "style_board")
os.makedirs(OUT, exist_ok=True)

HEX = [l.strip() for l in open(os.path.join(ROOT, "assets", "palette.hex")) if l.strip()]
STONE, EARTH, MOSS, NIGHT, CRIMSON, GOLD, MAGIC, BONE = 0, 6, 12, 18, 24, 30, 36, 42
SQUASH = 0.55  # во сколько раз земля сплющена по вертикали (угол камеры около 33° над горизонтом)


def col(ramp, step):
    h = HEX[ramp + int(np.clip(step, 0, 5))]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def bayer(w, h):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def field(w, h, sigma, seed):
    """гладкое случайное поле, примерно -1..1 (sigma — число или пара (по y, по x))"""
    rng = np.random.default_rng(seed)
    f = gaussian_filter(rng.standard_normal((h, w)), sigma, mode="wrap")
    return f / (np.abs(f).max() + 1e-9) * 1.6


def paint(a, mask, ramp, steps):
    """закрасить пиксели маски тонами рампы (steps — массив номеров тонов)"""
    for s in range(6):
        m = mask & (steps == s)
        if m.any():
            a[m, :3] = col(ramp, s)
            a[m, 3] = 255


def voronoi(w, h, cw, ch, seed, jitter=0.38):
    """плиты: ближайшая и вторая ближайшая точки для каждого пикселя (сетка уже в сплющенных размерах)"""
    rng = np.random.default_rng(seed)
    pts = []
    for gy in range(-1, h // ch + 2):
        for gx in range(-1, w // cw + 2):
            off = (gx % 2) * 0.5 * cw if False else 0
            pts.append((gx * cw + cw / 2 + rng.uniform(-jitter, jitter) * cw + (cw * 0.5 if gy % 2 else 0),
                        gy * ch + ch / 2 + rng.uniform(-jitter, jitter) * ch))
    pts = np.array(pts)
    yy, xx = np.mgrid[0:h, 0:w]
    tree = cKDTree(pts)
    d, idx = tree.query(np.stack([xx.ravel(), yy.ravel()], 1), k=2)
    return (d[:, 0].reshape(h, w), d[:, 1].reshape(h, w), idx[:, 0].reshape(h, w), pts)


# ---------------------------------------------------------------- земля: плиты, мох, земля, травинки
def ground(w=1024, h=576, seed=5):
    """Спокойный пол как в Rubinite: ровная сетка крупных плит (≈120×92), тёмные ромбы на стыках,
    низкий контраст, редкие трещины и мягкие пятна мха. Мелкого шума почти нет."""
    t = bayer(w, h)
    ts = 0.2 + 0.6 * t
    yy, xx = np.mgrid[0:h, 0:w]
    SW, SH = 120, 92
    rng = np.random.default_rng(seed)
    gx, gy = xx // SW, yy // SH
    lx, ly = xx % SW, yy % SH                       # координаты внутри плиты
    n_big, n_mid, n_fine = field(w, h, 50, seed + 2), field(w, h, 12, seed + 3), field(w, h, 1.5, seed + 4)
    tone = rng.uniform(-0.45, 0.45, (h // SH + 2, w // SW + 2))[gy, gx]
    # расстояние до края плиты: слева/сверху — блик, справа/снизу — тень
    dl, dt, dr, db = lx, ly, SW - 1 - lx, SH - 1 - ly
    v = 2.6 + tone + n_big * 0.35 + n_mid * 0.18 - (ly / SH) * 0.35
    v += np.where(dt < 3, 0.6, 0) + np.where(dl < 3, 0.35, 0)
    v -= np.where(db < 4, 0.7, 0) + np.where(dr < 4, 0.45, 0)
    step = np.clip(np.floor(v + ts * 0.8), 1, 4).astype(int)
    a = np.zeros((h, w, 4), np.uint8)
    paint(a, np.ones((h, w), bool), STONE, step)
    # швы между плитами (2 px) и ромбы на стыках четырёх плит
    seam = (np.minimum(dl, dr) < 1) | (np.minimum(dt, db) < 1)
    a[seam, :3] = col(NIGHT, 0)
    ox, oy = (xx + SW // 2) % SW - SW // 2, (yy + SH // 2) % SH - SH // 2
    dia = np.abs(ox) / 26.0 + np.abs(oy) / 13.0
    inner = dia < 1.0
    k = np.where(oy < 0, 1, 2)
    for kk in (1, 2):
        m = inner & (k == kk)
        a[m, :3] = col(NIGHT, kk)
    a[(dia < 1.0) & (dia > 0.86), :3] = col(NIGHT, 0)
    # трещины: редкие тонкие линии на отдельных плитах
    crack = np.zeros((h, w), bool) & (n_big > 9) & (np.minimum(np.minimum(dl, dr), np.minimum(dt, db)) > 8)
    a[crack, :3] = col(STONE, 0)
    # земля и мох: только крупные мягкие пятна, не по всему полу
    ea = np.clip((n_big - 0.8) * 2.0, 0, 0.8)
    paint(a, (ea > t) & ~seam, EARTH, np.clip(np.floor(1.4 + n_mid * 0.6 + ts * 0.8), 1, 2).astype(int))
    ma = np.clip((-n_big - 0.75) * 2.0, 0, 0.8)
    paint(a, (ma > t) & ~seam, MOSS, np.clip(np.floor(1.2 + n_mid * 0.5 + ts * 0.8), 1, 3).astype(int))
    for _ in range(500):  # редкие травинки у швов
        x, y = rng.integers(3, w - 3), rng.integers(8, h - 3)
        if not (ma[y, x] > 0.2):
            continue
        hh = int(rng.integers(3, 6))
        for q in range(hh):
            a[y - q, x, :3] = col(MOSS, 3 if q < hh - 1 else 5)
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, "ground.png"))


# ---------------------------------------------------------------- объёмные пятна (камни)
def blobs(w, h, circles, ramp, lo, hi, seed, light=(-0.55, -0.8), base=2.4, gain=1.5):
    t = bayer(w, h)
    noise = field(w, h, 2.5, seed) * 0.25
    mask = np.zeros((h, w), bool)
    shade = np.zeros((h, w))
    best = np.full((h, w), 9.0)
    yy, xx = np.mgrid[0:h, 0:w]
    for cx, cy, r in circles:
        nx, ny = (xx - cx) / r, (yy - cy) / (r * 0.9)
        dist = np.sqrt(nx * nx + ny * ny)
        inside = dist < 1.0
        nz = np.sqrt(np.clip(1.0 - dist * dist, 0, 1))
        lit = nx * light[0] + ny * light[1] + nz * 0.6
        pick = inside & (dist < best)
        best[pick] = dist[pick]
        shade[pick] = lit[pick]
        mask |= inside
    step = np.clip(np.floor(base + shade * gain + noise + t), lo, hi).astype(int)
    below = np.zeros_like(mask)
    below[:-1] = mask[:-1] & ~mask[1:]
    step[below] = max(0, lo - 1)
    above = np.zeros_like(mask)
    above[1:] = mask[1:] & ~mask[:-1]
    sel = above & (t > 0.45)
    step[sel] = np.minimum(hi + 1, step[sel] + 1)
    a = np.zeros((h, w, 4), np.uint8)
    paint(a, mask, ramp, step)
    return a, mask


def rock(variant):
    w, h = 40, 28
    rng = np.random.default_rng(500 + variant)
    circles = [(14 + rng.integers(-1, 2), 17, 11), (26, 18, 10), (20, 12, 10)]
    a, mask = blobs(w, h, circles, STONE, 1, 4, 60 + variant, base=2.4, gain=1.6)
    for y in range(h):
        for x in range(w):
            if mask[y, x] and y < 12 and BAYER[y % 4, x % 4] > 0.45 and x < 28:
                a[y, x, :3] = col(MOSS, 2 + (x + y) % 2)
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, f"rock_{variant}.png"))


# ---------------------------------------------------------------- пучок травы
def grass(variant):
    w, h = 36, 26
    rng = np.random.default_rng(300 + variant)
    a = np.zeros((h, w, 4), np.uint8)
    for _ in range(26):
        x = int(rng.normal(w / 2, 6))
        x = int(np.clip(x, 2, w - 3))
        hh = int(rng.integers(8, 21))
        lean = rng.uniform(-0.25, 0.25)
        for k in range(hh):
            xx = int(round(x + lean * k))
            yy = h - 2 - k
            if 0 <= xx < w and yy >= 0:
                c = 5 if k > hh - 3 else (4 if k > hh * 0.6 else (3 if k > hh * 0.3 else 2))
                a[yy, xx, :3] = col(MOSS, c)
                a[yy, xx, 3] = 255
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, f"grass_{variant}.png"))


# ---------------------------------------------------------------- ствол дерева, уходящий вверх в темноту
def trunk(variant, w=88, h=210):
    rng = np.random.default_rng(700 + variant)
    t = bayer(w, h)
    bark = field(w, h, (9, 1.1), 70 + variant) * 0.9
    n2 = field(w, h, 3, 80 + variant) * 0.3
    a = np.zeros((h, w, 4), np.uint8)
    cx = w // 2 + rng.integers(-1, 2)
    for y in range(h):
        # ствол слегка сужается кверху, у основания расходится корнями
        half = 7 + (h - 1 - y) * 0.0
        root = max(0.0, (y - (h - 40)) / 40.0)
        half = 15 + root * root * 20 + 0.5 * np.sin(y * 0.11 + variant)
        for x in range(w):
            u = (x - cx) / max(half, 1.0)
            if abs(u) > 1.0:
                continue
            light = -u * 0.9               # слева светлее, справа темнее
            v = 2.1 + light + bark[y, x] + n2[y, x]
            s = int(np.clip(np.floor(v + 0.2 + 0.6 * t[y, x]), 0, 4))
            if abs(u) > 0.88:
                s = max(0, s - 1)
            a[y, x, :3] = col(EARTH, s)
            a[y, x, 3] = 255
    # мох с одной стороны у основания
    for y in range(h - 110, h - 8):
        for x in range(w):
            if a[y, x, 3] and (x - cx) < 1 and t[y, x] + (h - 8 - y) / 110.0 < 0.55 + n2[y, x]:
                a[y, x, :3] = col(MOSS, 2 + ((x + y) % 3 == 0))
    # верх растворяется в темноте: дизеринговое исчезновение
    for y in range(0, 70):
        k = y / 70.0
        m = t[y] > k
        a[y, m, 3] = 0
    a[h - 1, :, 3] = np.where(a[h - 1, :, 3] > 0, 255, 0)
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, f"trunk_{variant}.png"))


# ---------------------------------------------------------------- поваленное бревно
def log(w=104, h=30):
    rng = np.random.default_rng(910)
    t = bayer(w, h)
    bark = field(w, h, (1.0, 7), 90) * 0.9
    a = np.zeros((h, w, 4), np.uint8)
    for y in range(4, h - 3):
        k = (y - 4) / (h - 7)                 # 0 сверху (светлее) .. 1 снизу (темнее)
        for x in range(10, w - 2):
            v = 3.2 - k * 2.6 + bark[y, x] * 0.7
            a[y, x, :3] = col(EARTH, np.clip(np.floor(v + 0.2 + 0.6 * t[y, x]), 0, 4))
            a[y, x, 3] = 255
    # торец-эллипс слева со светлым срезом и кольцами
    for y in range(2, h - 1):
        for x in range(0, 22):
            e = ((x - 11) / 11.0) ** 2 + ((y - h / 2 + 0.5) / (h / 2 - 1.5)) ** 2
            if e < 1.0:
                r = np.sqrt(e)
                s = 4 if (int(r * 5) % 2 == 0) else 3
                if e > 0.8:
                    s = 2
                a[y, x, :3] = col(EARTH, s)
                a[y, x, 3] = 255
    # мох сверху
    for x in range(14, w - 3):
        for y in range(3, 12):
            if a[y, x, 3] and t[y, x] + (y - 3) * 0.1 < 0.55 + bark[y, x] * 0.3 and rng.random() < 0.93:
                a[y, x, :3] = col(MOSS, 2 + ((x + y) % 3 == 0) + (y < 6))
    a[h - 3, 10:w - 2, :3] = col(EARTH, 0)
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, "log.png"))


# ---------------------------------------------------------------- руина: стена из булыжника с видимой верхней и передней гранью
def wall(w=230, top=40, front=72):
    h = top + front
    t = bayer(w, h)
    a = np.zeros((h, w, 4), np.uint8)
    n = field(w, h, 2.5, 7) * 0.5
    nm = field(w, h, 7, 8)
    # верх: мелкие плиты в перспективе (сплющены), мох пятнами
    d1, d2, idx, pts = voronoi(w, top, 22, int(22 * SQUASH), 21)
    rng = np.random.default_rng(22)
    tone = rng.uniform(-0.6, 0.6, len(pts))[idx]
    dy = np.mgrid[0:top, 0:w][0] - pts[idx][..., 1]
    v = 3.3 + tone + n[:top] * 0.8 - dy / 12.0 * 0.4
    s = np.clip(np.floor(v + 0.2 + 0.6 * t[:top]), 2, 5).astype(int)
    seam = (d2 - d1) < 2.2
    s = np.where(seam, 1, s)
    mask = np.ones((top, w), bool)
    paint(a[:top], mask, STONE, s)
    mm = (nm[:top] + n[:top] * 0.5 > 0.35) & ~seam
    paint(a[:top], mm, MOSS, np.clip(np.floor(2.2 + n[:top] + 0.2 + 0.6 * t[:top]), 1, 4).astype(int))
    # передняя грань: булыжники без сплющивания, затемнение книзу
    fh = front
    d1f, d2f, idxf, ptsf = voronoi(w, fh, 24, 17, 31, jitter=0.3)
    rngf = np.random.default_rng(32)
    tonef = rngf.uniform(-0.6, 0.6, len(ptsf))[idxf]
    yy = np.mgrid[0:fh, 0:w][0]
    dyf = yy - ptsf[idxf][..., 1]
    k = yy / fh
    vf = 3.0 + tonef - k * 1.6 + n[top:] * 0.7 - dyf / 17.0 * 0.45
    sf = np.clip(np.floor(vf + 0.2 + 0.6 * t[top:]), 1, 4).astype(int)
    gapf = d2f - d1f
    bevel = (gapf < 6) & (gapf >= 2.2)
    sf = np.where(bevel & (dyf < 0), sf + 1, sf)
    sf = np.where(bevel & (dyf >= 0), sf - 1, sf)
    sf = np.where(gapf < 2.2, 0, sf)
    paint(a[top:], np.ones((fh, w), bool), STONE, np.clip(sf, 0, 5))
    # мох внизу и подтёки сверху
    low = (np.mgrid[0:fh, 0:w][0] > fh - 14) & (nm[top:] + (np.mgrid[0:fh, 0:w][0] - (fh - 14)) * 0.05 > 0.0) & (gapf >= 1)
    paint(a[top:], low, MOSS, np.clip(np.floor(2.0 + n[top:] + 0.2 + 0.6 * t[top:]), 1, 3).astype(int))
    # кромка: светлая линия на стыке верха и фронта, тёмный низ
    a[top - 1, :, :3] = col(STONE, 5)
    a[top, :, :3] = col(STONE, 1)
    a[h - 1, :, :3] = col(NIGHT, 0)
    a[h - 2, :, :3] = col(NIGHT, 1)
    # неровные торцы
    for y in range(h):
        c = int(abs(n[y, 0]) * 3)
        a[y, :c, 3] = 0
        c = int(abs(n[y, -1]) * 3)
        if c:
            a[y, w - c:, 3] = 0
    Image.fromarray(a, "RGBA").save(os.path.join(OUT, "wall.png"))


# ---------------------------------------------------------------- тени: мягкое пятно в три ступени прозрачности
def shadow(name, w, h):
    img = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - (w - 1) / 2) / (w / 2)) ** 2 + ((yy - (h - 1) / 2) / (h / 2)) ** 2)
    c = col(NIGHT, 0)
    for lim, alpha in ((1.0, 55), (0.78, 90), (0.5, 120)):
        m = d < lim
        img[m, :3] = c
        img[m, 3] = alpha
    Image.fromarray(img, "RGBA").save(os.path.join(OUT, name))


if __name__ == "__main__":
    for f in os.listdir(OUT):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT, f))
    ground()
    for i in range(3):
        trunk(i)
    for i in range(2):
        grass(i)
        rock(i)
    log()
    wall()
    shadow("shadow_trunk.png", 92, 26)
    shadow("shadow_small.png", 34, 11)
    shadow("shadow_wall.png", 234, 24)
    shadow("shadow_log.png", 104, 14)
    print("готово:", sorted(os.listdir(OUT)))
