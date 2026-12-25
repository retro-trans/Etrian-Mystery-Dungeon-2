#!/usr/bin/env python3
"""fontfix.py - tighten the small font (sy12) by one pixel, put its raised
letters on the baseline and add Latin to the card font (db24).

  python tools/fontfix.py ROMFS_OUT     write font/sy12.dic and font/db24.* there (build.py does this)

The original spaces Latin letters unevenly (one to three pixels), so every letter and
punctuation mark gets a fixed gap (GAPS). Digits and other signs keep their width, so columns of numbers stay aligned. Letter cells also
lose their blank columns on the right, because the game drops a glyph whose cell crosses the edge
of its window. i, j and l are redrawn, and letters that are a row too short are stretched (STRETCH).
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import images

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work/source/content0/romfs/font/sy12')
# The small font squeezes letters with tails above the baseline, so they look raised. Pixels to move
# them down; j also gets a tail (see ligature).
LOWER = dict([(ord(c), 2) for c in 'gjpqy'] + [(ord(c), 1) for c in 'LQ.,:;!'])
J_ROWS = [1, 2, 4, 5, 6, 7, 8, 9, 10, 10, 10, 11, 12]
# blank pixels left and right of each letter. `tools/spacing.py 1.8` gives one on the left for all
# (it asks for two before b, which looked no better)
GAPS = {c: '10' for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,:;!?\'"/'}
LETTERS = {ord(c) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'}


# These letters are one row shorter than their neighbours: the straight row of the cell to repeat, which
# moves everything above it up by one.
STRETCH = {'b': 8, 'd': 8, 'o': 8, 'm': 9, 'n': 9, 'r': 9, 't': 4, 'g': 6, 'p': 6, 'q': 6, 'y': 4}
FAINT_TOP = 'Y2345'                              # a pale row sticks out above the other capitals and digits
FAINT_FOOT = 'A4'                                # the bottom row is too pale to see

INK = 246                                        # texture value from which a pixel counts as ink


def redrawn(a, ent):
    """draw i, j and l again: the originals have a smeared dot and stems of different strength.
    a = alpha of the sheet; stems get the same two columns as the other letters"""
    x, y = ent[ord('j')][1:3]
    a[y:y + 13, x:x + 13] = a[y:y + 13, x:x + 13][J_ROWS]
    S, H, E = 255, 247, 240                      # full, soft edge, empty
    for c, rows in (('i', (2, 3) + tuple(range(5, 13))), ('l', range(2, 13))):
        x, y, w = ent[ord(c)][1:4]
        cell = a[y:y + 13, x:x + 13]
        col = int(np.nonzero((cell > INK).any(0))[0].min())
        cell[:] = E
        for r in rows:
            cell[r, col:col + 2] = S, H
    x, y = ent[ord('j')][1:3]
    cell = a[y:y + 13, x:x + 13]
    col = int(cell[5:8].max(0).argmax())
    cell[:4] = E
    cell[0:2, col - 1:col + 1] = H, S            # j's cell is lowered by two: same height as i's dot
    for c, k in STRETCH.items():
        x, y, w, h = ent[ord(c)][1:5]
        cell = a[y:y + h, x:x + w]
        assert (cell[0] <= INK).all(), c
        cell[:k] = cell[1:k + 1].copy()
    for c in FAINT_TOP:
        x, y, w = ent[ord(c)][1:4]
        a[y:y + 2, x:x + w] = E
    for c in FAINT_FOOT:
        x, y, w = ent[ord(c)][1:4]
        foot = a[y + 12, x:x + w]
        foot[:] = np.minimum(S, E + (np.maximum(foot, E) - E) * 5 // 2)
    return a


def entries(b):
    return {e[0]: e for e in (struct.unpack_from('<HHHHHhhH', b, 16 + i * 20)
                              for i in range(struct.unpack_from('<I', b, 8)[0]))}


def shapes():
    """letter -> ink coverage 0..1 (15 rows from the line's top), cut to the ink's width"""
    b = open(SRC + '.dic', 'rb').read()
    ent = entries(b)
    im = redrawn(np.asarray(images.decode(SRC + '.img')).astype(int)[..., 3].copy(), ent)
    out = {}
    for c in sorted(LETTERS):
        _, x, y, w, h, dx, dy, adv = ent[c]
        g = np.clip((im[y:y + h, x:x + w] - 240) / 15, 0, 1)
        k = np.nonzero((g > .4).any(0))[0]
        m = np.zeros((16, k.max() - k.min() + 1))
        t = dy - 1 + LOWER.get(c, 0)
        m[t:t + h] = g[:, k.min():k.max() + 1]
        out[chr(c)] = m
    return out


def tightened():
    b = bytearray(open(SRC + '.dic', 'rb').read())
    ent = entries(b)
    im = redrawn(np.asarray(images.decode(SRC + '.img')).astype(int)[..., 3].copy(), ent)
    changed = {}
    for i in range(struct.unpack_from('<I', b, 8)[0]):
        p = 16 + i * 20
        c, x, y, w, h, dx, dy, adv = struct.unpack_from('<HHHHHhhH', b, p)
        if c in LOWER:
            struct.pack_into('<h', b, p + 12, dy + LOWER[c])
        if chr(c) not in GAPS:
            continue
        ink = np.nonzero((im[y:y + h, x:x + w] > INK).any(0))[0]
        # the game drops a glyph whose cell crosses the window edge, so cut blank columns on the right
        left, right = map(int, GAPS[chr(c)])
        n = int(ink.max() - ink.min()) + 1
        struct.pack_into('<H', b, p + 6, min(w, int(ink.max()) + 2))
        struct.pack_into('<h', b, p + 10, left - int(ink.min()))
        struct.pack_into('<H', b, p + 14, left + n + right)
        changed[c] = left + n + right
    return bytes(b), changed


LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-.,:!?'&+/()"
CARD = os.path.join(ROOT, 'work/source/content0/romfs/font/db24')


def card_font(face='palab.ttf', cap=16, base=22):
    """db24, the font of the floor-name card, has only the signs of the Japanese names: add Latin.
    Cells are 21x28; 128 = empty, 255 = letter, 0 = its shadow. Free rows start at y=140."""
    from PIL import Image, ImageDraw, ImageFont
    d = bytearray(open(CARD + '.dic', 'rb').read())
    a = np.asarray(images.decode(CARD + '.img')).copy()
    f = ImageFont.truetype('C:/Windows/Fonts/' + face, 400)
    x0, y0, x1, y1 = f.getbbox('H')
    f = ImageFont.truetype('C:/Windows/Fonts/' + face, round(400 * cap * 8 / (y1 - y0)))
    foot = f.getbbox('H')[3]
    new = {}
    for i, c in enumerate(LATIN):
        cx, cy = i % 24 * 21, 140 + i // 24 * 28
        l, _, r, _ = f.getbbox(c)
        big = Image.new('L', (r - l, 28 * 8), 0)
        ImageDraw.Draw(big).text((-l, base * 8 - foot), c, font=f, fill=255)
        w = min(18, max(2, round((r - l) / 8)))
        m = np.zeros((28, 21))
        m[:, 1:1 + w] = np.asarray(big.resize((w, 28), Image.BOX), float) / 255
        s = np.zeros_like(m)
        s[1:, 1:] = m[:-1, :-1]
        s[2:, 2:] = np.maximum(s[2:, 2:], m[:-2, :-2] * .8)
        a[cy:cy + 28, cx:cx + 21, 3] = np.round(128 * (1 - s) * (1 - m) + 255 * m)
        new[ord(c)] = struct.pack('<HHHHHhhHHH', ord(c), cx, cy, w + 3, 28, 0, 0, w + 1, 0, 0)
    n = struct.unpack_from('<I', d, 8)[0]
    struct.pack_into('<I', d, 8, n + len(new))
    # entries are sorted by code, and every Latin code is lower than the first Japanese one
    d[16:16] = b''.join(new[c] for c in sorted(new))
    return bytes(d), images.encode(CARD + '.img', Image.fromarray(a, 'RGBA')), a


# The status header shows 10 characters of a class name and "Landsknecht" has 11. This rare kanji,
# in no text and not on the name keyboard, is drawn as "ht", so the name counts as 10.
HT = '\u90f5'
SP = '\u9f3b'                                      # drawn blank, 6 px: a space for text inside scripts
FONT = os.path.join(ROOT, 'work/source/content0/romfs/font')


def ligature(font, b):
    """(dic, img) of FONT with the glyph HT drawn from the font's own h and t; b = dic to start from"""
    from PIL import Image
    b = bytearray(b)
    img = os.path.join(FONT, font + '.img')
    a = np.asarray(images.decode(img)).copy()
    ent = {}
    for i in range(struct.unpack_from('<I', b, 8)[0]):
        e = struct.unpack_from('<HHHHHhhH', b, 16 + i * 20)
        ent[e[0]] = (16 + i * 20,) + e[1:]
    if font == 'sy12':
        a[..., 3] = redrawn(a[..., 3].astype(int), {k: (k,) + v[1:] for k, v in ent.items()})
    empty = 240                              # inside a cell; 0 is the space between cells
    p, x, y, w, h, dx, dy, adv = ent[ord(HT)]
    out = np.zeros((h, w, 4), a.dtype)
    out[..., 3], out[..., :3] = empty, a[y, x, :3]
    pen = 0
    for c in 'ht':
        _, gx, gy, gw, gh, gdx, gdy, gadv = ent[ord(c)]
        cell = a[gy:gy + gh, gx:gx + gw]
        cols = np.nonzero((cell[..., 3] != empty).any(0))[0]
        g = cell[:, cols.min():cols.max() + 1]
        n = min(g.shape[1], w - pen)
        assert g.shape[1] - n <= 1, (font, c, g.shape, pen)
        out[:gh, pen:pen + n] = g[:h, :n]
        pen += n
        if c == 'h':
            top = gdy
            left = cols.min() + gdx
    a[y:y + h, x:x + w] = out
    struct.pack_into('<hhH', b, p + 10, left, top, pen + left + 1)
    return bytes(b), images.encode(img, Image.fromarray(a, 'RGBA')), out


def letter_groups(b, img):
    """draw the letter groups of squeeze.py in the blank space under the glyphs of a font sheet and
    point their kanji there. b = dic, img = encoded sheet; the sheet's size stays the same"""
    import squeeze
    from PIL import Image
    b = bytearray(b)
    tmp = os.path.join(ROOT, 'work/source/_sheet.img')
    with open(tmp, 'wb') as f:
        f.write(img)
    a = np.asarray(images.decode(tmp)).copy()
    ent = entries(b)
    where = {struct.unpack_from('<H', b, 16 + i * 20)[0]: 16 + i * 20 for i in range(struct.unpack_from('<I', b, 8)[0])}
    x, y = 1, max(e[2] + e[4] for e in ent.values()) + 1
    assert (a[y - 1:, :, 3] == 0).all()
    for text, kanji in squeeze.plan()[0].items():
        cells, pen = [], 0
        for c in text:
            if c == ' ':
                pen += 6
                continue
            _, gx, gy, gw, gh, dx, dy, adv = ent[ord(c)]
            g = a[gy:gy + gh, gx:gx + gw, 3]
            k = np.nonzero((g > 240).any(0))[0]
            cells.append((pen + dx + int(k.min()), dy, g[:, k.min():k.max() + 1]))
            pen += adv
        left = min(c[0] for c in cells)
        top = min(c[1] for c in cells)
        w = max(c[0] + c[2].shape[1] for c in cells) - left
        h = max(c[1] + c[2].shape[0] for c in cells) - top
        if x + w + 1 > a.shape[1]:
            x, y = 1, y + 20
        assert y + h < a.shape[0], 'font sheet is full'
        cell = np.full((h, w), 240, a.dtype)
        for cx, cy, g in cells:
            part = cell[cy - top:cy - top + g.shape[0], cx - left:cx - left + g.shape[1]]
            np.maximum(part, g, out=part)
        a[y:y + h, x:x + w, 3] = cell
        struct.pack_into('<HHHHhhH', b, where[ord(kanji)] + 2, x, y, w, h, left, top, pen)
        x += w + 1
    if x + 5 > a.shape[1]:
        x, y = 1, y + 20
    a[y:y + 4, x:x + 4, 3] = 240                     # the blank glyph SP
    struct.pack_into('<HHHHhhH', b, where[ord(SP)] + 2, x, y, 4, 4, 0, 4, 6)
    out = images.encode(tmp, Image.fromarray(a, 'RGBA'))
    os.remove(tmp)
    assert len(out) == len(img)
    return bytes(b), out


def write(romfs):
    b, ch = tightened()
    os.makedirs(os.path.join(romfs, 'font'), exist_ok=True)
    for font, dic in (('sy12', b), ('sy16', open(os.path.join(FONT, 'sy16.dic'), 'rb').read())):
        dic, img, _ = ligature(font, dic)
        dic, img = letter_groups(dic, img)
        for ext, data in (('dic', dic), ('img', img)):
            with open(os.path.join(romfs, 'font/%s.%s' % (font, ext)), 'wb') as f:
                f.write(data)
    d, i, _ = card_font()
    for ext, data in (('dic', d), ('img', i)):
        with open(os.path.join(romfs, 'font/db24.' + ext), 'wb') as f:
            f.write(data)
    return len(ch)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(write(sys.argv[1]), 'letters tightened')
