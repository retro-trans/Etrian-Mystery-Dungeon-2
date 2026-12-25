#!/usr/bin/env python3
"""etc1.py - read and write ETC1 pictures inside BCLIM files (electronic manual).

decode(data) -> PIL image. encode(data, image) -> new data; 4x4 blocks whose pixels did not
change keep their original bytes, so untouched areas stay identical.
"""
import struct
import numpy as np
from PIL import Image

MOD = np.array([(2, 8), (5, 17), (9, 29), (13, 42), (18, 60), (24, 80), (33, 106), (47, 183)])
TAB = np.stack([MOD[:, 0], MOD[:, 1], -MOD[:, 0], -MOD[:, 1]], 1)   # index: sign bit * 2 + large bit


def info(b):
    w, h, fm = struct.unpack_from('<HHI', b, len(b) - 0x0c)
    assert b[-0x28:-0x24] == b'CLIM' and fm == 10
    p = lambda n: max(8, 1 << (n - 1).bit_length())
    return w, h, p(w), p(h)


def blocks(pw, ph):
    i = 0
    for ty in range(0, ph, 8):
        for tx in range(0, pw, 8):
            for by, bx in ((0, 0), (0, 4), (4, 0), (4, 4)):
                yield i, ty + by, tx + bx
                i += 8


def unblock(v):
    flip, diff, o = v >> 32 & 1, v >> 33 & 1, np.zeros((4, 4, 3), int)
    base = np.zeros((2, 3), int)
    for c, s in enumerate((56, 48, 40)):
        q = v >> s & 255
        if diff:
            a, d = q >> 3, q & 7
            e = (a + (d - 8 if d > 3 else d)) & 31
            base[:, c] = a << 3 | a >> 2, e << 3 | e >> 2
        else:
            base[:, c] = (q >> 4) * 17, (q & 15) * 17
    t = (v >> 37 & 7, v >> 34 & 7)
    for x in range(4):
        for y in range(4):
            i = x * 4 + y
            k = (y if flip else x) >> 1
            o[y, x] = base[k] + TAB[t[k]][(v >> (i + 16) & 1) * 2 + (v >> i & 1)]
    return np.clip(o, 0, 255)


def raw(b):
    w, h, pw, ph = info(b)
    o = np.zeros((ph, pw, 3), np.uint8)
    for i, y, x in blocks(pw, ph):
        o[y:y + 4, x:x + 4] = unblock(struct.unpack_from('<Q', b, i)[0])
    return o


def decode(b):
    w, h, _, _ = info(b)
    return Image.fromarray(raw(b)[:h, :w], 'RGB')


def half(px, cands):
    """best (error, colour, table, selectors) for 8 pixels among quantised colours"""
    best = None
    for q, col in cands:
        d = np.clip(col + TAB[:, :, None], 0, 255)[:, None] - px[None, :, None]     # 8,8,4,3
        e = (d * d).sum(3)
        s = e.argmin(2)
        t = e.min(2).sum(1)
        k = int(t.argmin())
        if best is None or t[k] < best[0]:
            best = (int(t[k]), q, k, s[k])
    return best


def near(px, bits):
    m, top = px.mean(0), (1 << bits) - 1
    ex = (lambda q: q * 17) if bits == 4 else (lambda q: q << 3 | q >> 2)
    c = np.clip(np.round(m * top / 255).astype(int), 0, top)
    out = {tuple(np.clip(c + d, 0, top)) for d in (-2, -1, 0, 1, 2)}
    for a in (px.max(0), px.min(0)):
        out.add(tuple(np.round((a + m) / 2 * top / 255).astype(int)))
    return [(q, ex(np.array(q))) for q in out]


def block(px):
    best = None
    for flip in (0, 1):
        idx = [[(x, y) for x in range(4) for y in range(4) if ((y if flip else x) >> 1) == k] for k in (0, 1)]
        P = [np.array([px[y, x] for x, y in I], float) for I in idx]
        a, b = (half(p, near(p, 4)) for p in P)
        opts = [(a[0] + b[0], 0, a, b)]
        a, c5 = half(P[0], near(P[0], 5)), near(P[1], 5)
        lo, hi = np.array(a[1]) - 4, np.array(a[1]) + 3
        c5 = [c for c in c5 if (np.array(c[0]) >= lo).all() and (np.array(c[0]) <= hi).all()]
        if c5:
            b = half(P[1], c5)
            opts.append((a[0] + b[0], 1, a, b))
        for err, diff, a, b in opts:
            if best is None or err < best[0]:
                best = (err, flip, diff, a, b, idx)
    _, flip, diff, a, b, idx = best
    v = flip << 32 | diff << 33 | a[2] << 37 | b[2] << 34
    for c, s in enumerate((56, 48, 40)):
        p, q = int(a[1][c]), int(b[1][c])
        v |= (p << 3 | (q - p) & 7 if diff else p << 4 | q) << s
    for I, r in ((idx[0], a), (idx[1], b)):
        for (x, y), s in zip(I, r[3]):
            v |= (int(s) & 1) << (x * 4 + y) | (int(s) >> 1) << (x * 4 + y + 16)
    return v


def encode(b, im):
    w, h, pw, ph = info(b)
    old = raw(b)
    new = old.copy()
    new[:h, :w] = np.asarray(im.convert('RGB'))
    out, n = bytearray(b), 0
    for i, y, x in blocks(pw, ph):
        p = new[y:y + 4, x:x + 4]
        if (p != old[y:y + 4, x:x + 4]).any():
            struct.pack_into('<Q', out, i, block(p.astype(float)))
            n += 1
    return bytes(out)
