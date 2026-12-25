#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tutotext.py - English captions for the tutorial pictures and the title logo (used by imgtext.py).

A caption line is (x0, y0, x1, y1, text, colour, size): the middle line of the old Japanese
caption from its left to its right end, in texture pixels. The old letters and their outline
are found by colour within 17 pixels of that line, filled from the picture around them, and
the English is drawn slanted on the same line.
"""
import math, os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import images

FONTS = os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts')
COL = {'w': [(255, 255, 255)], 'p': [(255, 60, 120)], 'g': [(20, 255, 20)], 'c': [(0, 215, 255)],
       'y': [(255, 240, 0), (255, 70, 60), (0, 190, 255), (190, 70, 255)],
       'm': [(255, 255, 255), (255, 50, 60), (90, 110, 255)], 'r': [(235, 20, 20), (255, 255, 255)],
       'b': [(20, 70, 230), (255, 255, 255)], 'n': [(0, 110, 40), (255, 255, 255)]}
T = {
 'tuto100': [(163, 105, 342, 65, '1. Defeat monsters', 'w', 21), (188, 214, 330, 182, '2. Step on Crystal Tiles', 'w', 21)],
 'tuto120': [(221, 72, 292, 54, 'Spread out!', 'p', 22)],
 'tuto130': [(228, 174, 342, 137, 'When a Spread Tile breaks,', 'w', 19), (228, 206, 408, 146, 'all members recover TP!', 'w', 19)],
 'tuto140': [(136, 207, 281, 180, 'The ant nest structure', 'w', 19), (190, 235, 390, 197, 'changes every time you enter', 'w', 19)],
 'tuto150': [(109, 208, 311, 169, 'Build even one fort, and', 'w', 19), (165, 236, 400, 189, 'the structure stays fixed', 'w', 19)],
 'tuto160': [(112, 67, 228, 37, '1. Pick a floor', 'w', 18), (143, 103, 238, 72, 'to build on', 'w', 18), (282, 190, 366, 162, '2. Buy a fort', 'w', 18)],
 'tuto180': [(196, 201, 404, 132, '3. Change floors to', 'w', 21), (300, 213, 386, 184, 'finish building', 'w', 19)],
 'tuto190': [(157, 196, 332, 138, '1. Choose a fort', 'w', 22)],
 'tuto200': [(265, 63, 400, 28, '2. Pick a member slot', 'w', 18), (108, 138, 260, 97, '3. Pick who to send', 'w', 18),
             (168, 160, 270, 132, 'from the list', 'w', 18), (312, 215, 402, 193, '4. All set!', 'w', 18)],
 'tuto210': [(100, 41, 184, 24, 'Use an empty fort', 'w', 18), (133, 61, 285, 28, 'to drive off a D.O.E.', 'w', 18),
             (233, 225, 386, 193, 'The D.O.E. destroys the fort', 'g', 17), (283, 237, 415, 208, 'and goes back down', 'g', 17)],
 'tuto220': [(100, 56, 267, 24, 'Leave the battle to the', 'w', 18), (182, 67, 300, 40, 'defense force you sent', 'w', 18),
             (202, 110, 245, 106, 'Win', 'r', 18), (202, 164, 245, 160, 'Lose', 'b', 18),
             (311, 102, 380, 86, 'Fort stands', 'g', 17), (295, 218, 396, 195, 'The fort is lost and', 'g', 16),
             (312, 236, 412, 213, 'your force returns', 'g', 16)],
 'tuto250': [(100, 21, 149, 21, 'Party', 'b', 14), (159, 21, 198, 21, 'Defense', 'n', 14),
             (246, 80, 343, 57, 'Up to 8 explorers', 'w', 20), (246, 109, 404, 75, 'can fight to defend!', 'w', 20)],
 'tuto260': [(110, 48, 231, 26, 'An ally is in trouble,', 'w', 16), (135, 69, 242, 47, 'surrounded by foes!', 'w', 16),
             (260, 42, 356, 21, 'Take control and', 'w', 16), (260, 65, 407, 37, 'swap in a class that', 'w', 16),
             (371, 68, 412, 57, 'is good up close!', 'w', 16), (208, 107, 290, 89, 'Change', 'g', 18), (242, 132, 290, 121, 'leaders!', 'g', 18)],
 'tuto290': [(106, 73, 294, 41, 'Once you defeat a monster,', 'w', 20), (145, 155, 407, 111, 'you can check its resistances and weaknesses!', 'm', 19)],
 'tuto350': [(119, 216, 354, 175, "Turn OFF skills you don't", 'w', 20), (310, 213, 366, 201, 'want used!', 'w', 20)],
 'tuto360': [(119, 62, 258, 36, 'Turn unneeded skills OFF', 'w', 19), (233, 69, 400, 36, 'to choose which', 'w', 19),
             (111, 221, 290, 189, 'skills you want', 'w', 19), (208, 232, 406, 196, 'your party to use', 'w', 19)],
 'tuto380': [(253, 214, 403, 185, 'Crystal Spot', 'c', 24)],
 'tuto390': [(148, 168, 246, 149, 'Crystal', 'c', 28), (178, 203, 270, 185, 'Hit it as many times as', 'w', 17), (177, 230, 355, 196, 'the number for treasure!', 'w', 17)],
 'tuto400': [(132, 64, 261, 40, 'Large Crystal', 'c', 27), (236, 207, 372, 179, 'Loads of treasure, too!?', 'w', 18)],
 'tuto410': [(107, 61, 329, 20, 'If a monster breaks a crystal...', 'y', 20), (219, 230, 407, 195, '...it powers up and goes wild!', 'y', 20)],
}
# where the English is wider than the old line, give it its own place: (x0, y0, x1, y1)
PLACE = {('tuto260', 4): (285, 80, 411, 56), ('tuto200', 1): (108, 134, 262, 97), ('tuto350', 1): (266, 219, 390, 199),
         ('tuto210', 0): (100, 43, 230, 20), ('tuto210', 1): (150, 62, 300, 34), ('tuto180', 1): (250, 226, 392, 180),
         ('tuto390', 1): (172, 206, 360, 172), ('tuto390', 2): (180, 231, 370, 196), ('tuto140', 0): (108, 210, 300, 176)}


def dilate(m, n):
    im = Image.fromarray((m * 255).astype(np.uint8))
    for _ in range(n):
        im = im.filter(ImageFilter.MaxFilter(3))
    return np.asarray(im) > 0


def fill(a, hole):
    """replace the pixels in HOLE by smoothing inward from the pixels around them"""
    f = a.astype(np.float32)
    known = ~hole
    w = known.astype(np.float32)
    levels = [(f * w[..., None], w)]
    while min(levels[-1][1].shape) > 4:
        v, k = levels[-1]
        h, l = v.shape[0] // 2 * 2, v.shape[1] // 2 * 2
        v = v[:h, :l].reshape(h // 2, 2, l // 2, 2, -1).sum((1, 3))
        k = k[:h, :l].reshape(h // 2, 2, l // 2, 2).sum((1, 3))
        s = np.maximum(k, 1)
        levels.append((v / s[..., None], k / s))
    cur = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)[..., None]
    for v, k in levels[-2::-1]:
        up = np.stack([np.asarray(Image.fromarray(cur[..., c]).resize((k.shape[1], k.shape[0]), Image.BILINEAR))
                       for c in range(cur.shape[2])], -1)
        cur = v + up * (1 - k)[..., None]
    out = a.copy()
    out[hole] = np.clip(cur[hole] + .5, 0, 255)
    return out


def band(shape, x0, y0, x1, y1, half):
    y, x = np.mgrid[0:shape[0], 0:shape[1]]
    t = (x - x0) / max(1, x1 - x0)
    return (np.abs(y - (y0 + (y1 - y0) * t)) <= half) & (x >= x0 - 7) & (x <= x1 + 7)


def draw(im, x0, y0, x1, y1, text, colour, edge, size, slant=.2, face='ARIALNB.TTF', left=96, right=416):
    ss = 4
    f = ImageFont.truetype(os.path.join(FONTS, face), size * ss)
    bx = f.getbbox(text)
    pad = 8 * ss
    m = Image.new('L', (bx[2] - bx[0] + 2 * pad, bx[3] - bx[1] + 2 * pad), 0)
    ImageDraw.Draw(m).text((pad - bx[0], pad - bx[1]), text, font=f, fill=255)
    room = min(math.hypot(x1 - x0, y1 - y0) * 1.25, right - left - 12) * ss
    if m.width - 2 * pad > room:
        m = m.resize((int(room) + 2 * pad, m.height), Image.LANCZOS)
    ang = math.atan2(y0 - y1, x1 - x0)
    # local axes: x runs along the slope, y stays upright apart from the slant
    ca, sa = math.cos(ang), math.sin(ang)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    half = (m.width / ss / 2 - 8) * ca
    cx = min(max(cx, left + 6 + half), right - 6 - half)
    # texture(x, y) = centre + u*(ca, -sa) + v*(-slant, 1);   solve for (u, v)
    det = ca - slant * sa
    W, H = im.width * ss, im.height * ss
    A = (1 / det, slant / det, 0, sa / det, ca / det, 0)
    X, Y = cx * ss, cy * ss
    data = (A[0], A[1], m.width / 2 - A[0] * X - A[1] * Y, A[3], A[4], m.height / 2 - A[3] * X - A[4] * Y)
    big = m.transform((W, H), Image.AFFINE, data, Image.BICUBIC)
    line = big.resize((W // 2, H // 2), Image.BOX).filter(ImageFilter.MaxFilter(5)).resize(im.size, Image.BOX)
    line = ImageChops.lighter(line, ImageChops.offset(line, 1, 1))
    core = big.resize(im.size, Image.BOX)
    im.paste(edge, (0, 0), line)
    im.paste(colour, (0, 0), core)


def captions():
    import tutoui
    for n in sorted(set(T) | set(tutoui.T)):
        lines = T.get(n, ())
        a = np.asarray(images.decode(os.path.join(images.DIR, n + '.img')).convert('RGB')).copy()
        tutoui.relabel(a, n)
        v = a.astype(int)
        hole = np.zeros(a.shape[:2], bool)
        for x0, y0, x1, y1, t, c, size in lines:
            tol = 90 if c in 'wm' else 150
            hit = np.zeros_like(hole)
            for q in COL[c]:
                hit |= np.abs(v - np.array(q)).sum(2) < tol
            hole |= dilate(hit & band(hole.shape, x0, y0, x1, y1, 11 if c in 'bnr' else 17 if size < 24 else 21), 4)
        hole[:, :96] = hole[:, 416:] = False
        hole[:8] = hole[248:] = False
        inner = a[8:248, 96:416]
        a[8:248, 96:416] = fill(inner, hole[8:248, 96:416])
        im = Image.fromarray(a)
        for i, (x0, y0, x1, y1, t, c, size) in enumerate(lines):
            x0, y0, x1, y1 = PLACE.get((n, i), (x0, y0, x1, y1))
            edge = (255, 255, 255) if c in 'rbn' else (0, 0, 0)
            draw(im, x0, y0, x1, y1, t, COL['w' if c == 'm' else c][0], edge, size)
        if n == 'tuto260':
            d = ImageDraw.Draw(im)
            f = ImageFont.truetype(os.path.join(FONTS, 'ARIALNB.TTF'), 12)
            for x, y in ((155, 90), (315, 121)):
                d.rectangle((x, y, x + 41, y + 11), fill=(0, 0, 0))
                d.text((x + 20, y + 6), 'Leader', font=f, fill=(20, 255, 20), anchor='mm')
        yield n, np.dstack([np.asarray(im), np.full(a.shape[:2], 255, np.uint8)])


LOGO = os.path.join(images.ROOT, 'work/ui/branding/etrian-mystery-dungeon-2-logo-v1.png')
LOGO_W = 330                                    # the upper screen is 400 wide; the old logo was 309


def title(n):
    """the English logo artwork, centred where the Japanese logo was"""
    a = np.asarray(images.decode(os.path.join(images.DIR, n + '.img')))
    im = Image.open(LOGO).convert('RGBA')
    v = np.asarray(im, np.float32).copy()
    v[..., 3] = np.where(v[..., 3] >= 250, 255, np.where(v[..., 3] <= 5, 0, v[..., 3]))
    ys, xs = np.nonzero(v[..., 3])
    v = v[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    v[..., :3] *= v[..., 3:] / 255              # scale with premultiplied colour: no fringe
    size = LOGO_W, round(v.shape[0] * LOGO_W / v.shape[1])
    s = np.dstack([np.asarray(Image.fromarray(v[..., c], 'F').resize(size, Image.LANCZOS)) for c in range(4)])
    al = s[..., 3:].clip(0, 255)
    s = np.dstack([(s[..., :3] * 255 / np.maximum(al, 1)).clip(0, 255), al])
    s[al[..., 0] < 1] = 0
    out = np.zeros_like(a)
    cy, cx = 128, 256                           # centre of the old logo and of the screen
    y, x = cy - size[1] // 2, cx - size[0] // 2
    out[y:y + size[1], x:x + size[0]] = (s + .5).astype(np.uint8)
    return n, out


def results():
    yield from captions()
    yield title('title01')
    yield title('title01demo')
