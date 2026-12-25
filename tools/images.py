#!/usr/bin/env python3
"""images.py - make contact sheets of the game's textures (romfs/image_2d/*.img).

  python tools/images.py sheet OUT.png REGEX [CELL]    textures whose names match, with labels
  python tools/images.py baseline                      re-encode unchanged and compare

.img: magic 00 'cte', u32 format, width, height, bits, 0, data offset; pixels in 8x8
Morton-order tiles, stored upside down. ETC1 textures (formats 4 and 5) are skipped.
"""
import os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'work/source/content0/romfs/image_2d')


def decode(path):
    r = open(path, 'rb').read()
    if r[:4] != b'\0cte':
        return None
    fm, w, h, _, _, off = struct.unpack('<6I', r[4:28])
    if fm not in (2, 3, 6, 7, 8, 9, 10):
        return None
    y, x = np.mgrid[0:h, 0:w]
    morton = sum((((x >> b) & 1) << (2 * b)) | (((y >> b) & 1) << (2 * b + 1)) for b in range(3))
    idx = ((y // 8) * (w // 8) + x // 8) * 64 + morton
    out = np.full((h, w, 4), 255, np.uint8)
    n = w * h
    if fm in (2, 3):
        c = 3 if fm == 2 else 4
        p = np.frombuffer(r, np.uint8, n * c, off).reshape(n, c)[:, ::-1]
        out[..., :c] = p[idx]
    elif fm in (7, 8):
        p = np.frombuffer(r, np.uint8, n, off)[idx]
        if fm == 7:
            out[..., :3] = p[..., None]
        else:
            out[..., 3] = p
    else:
        p = np.frombuffer(r, '<u2', n, off)[idx].astype(np.uint32)
        sh = {6: ((11, 5), (5, 6), (0, 5)), 9: ((12, 4), (8, 4), (4, 4), (0, 4)),
              10: ((11, 5), (6, 5), (1, 5), (0, 1))}[fm]
        for i, (s, b) in enumerate(sh):
            out[..., i] = ((p >> s) & ((1 << b) - 1)) * 255 // ((1 << b) - 1)
    return Image.fromarray(out[::-1], 'RGBA')   # stored upside down


MOD = ((2, 8), (5, 17), (9, 29), (13, 42), (18, 60), (24, 80), (33, 106), (47, 183))


def decode_etc1(path):
    """formats 4 (ETC1) and 5 (ETC1 with 4-bit alpha), for viewing only"""
    r = open(path, 'rb').read()
    fm, w, h, _, _, off = struct.unpack('<6I', r[4:28])
    out = np.full((h, w, 4), 255, np.uint8)
    pos = off
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            for by, bx in ((0, 0), (0, 4), (4, 0), (4, 4)):
                al = None
                if fm == 5:
                    al = struct.unpack_from('<Q', r, pos)[0]
                    pos += 8
                v = struct.unpack_from('<Q', r, pos)[0]
                pos += 8
                flip, diff = v >> 32 & 1, v >> 33 & 1
                tab = (v >> 37 & 7, v >> 34 & 7)
                base = [[], []]
                for s in (56, 48, 40):
                    b = v >> s & 255
                    if diff:
                        c, d = b >> 3, b & 7
                        e = c + (d - 8 if d > 3 else d)
                        base[0].append(c << 3 | c >> 2)
                        base[1].append((e << 3 | e >> 2) & 255)
                    else:
                        base[0].append((b >> 4) * 17)
                        base[1].append((b & 15) * 17)
                for x in range(4):
                    for y in range(4):
                        i = x * 4 + y
                        k = (y if flip else x) >> 1
                        m = MOD[tab[k]][v >> i & 1] * (-1 if v >> (i + 16) & 1 else 1)
                        q = out[ty + by + y, tx + bx + x]
                        q[:3] = [min(255, max(0, c + m)) for c in base[k]]
                        if al is not None:
                            q[3] = (al >> (i * 4) & 15) * 17
    return Image.fromarray(out[::-1], 'RGBA')


def encode(path, im):
    """the bytes of texture PATH with its pixels replaced by IM (same size and format)"""
    r = bytearray(open(path, 'rb').read())
    fm, w, h, _, _, off = struct.unpack('<6I', r[4:28])
    if im.size != (w, h):
        raise ValueError('size differs: %s' % path)
    a = np.asarray(im.convert('RGBA'))[::-1].astype(np.uint32)
    y, x = np.mgrid[0:h, 0:w]
    morton = sum((((x >> b) & 1) << (2 * b)) | (((y >> b) & 1) << (2 * b + 1)) for b in range(3))
    idx = ((y // 8) * (w // 8) + x // 8) * 64 + morton
    n = w * h
    if fm in (2, 3):
        c = 3 if fm == 2 else 4
        p = np.zeros((n, c), np.uint8)
        p[idx] = a[..., :c]
        raw = p[:, ::-1].tobytes()
    elif fm in (7, 8):
        p = np.zeros(n, np.uint8)
        p[idx] = a[..., 0 if fm == 7 else 3]
        raw = p.tobytes()
    else:
        sh = {6: ((11, 5), (5, 6), (0, 5)), 9: ((12, 4), (8, 4), (4, 4), (0, 4)),
              10: ((11, 5), (6, 5), (1, 5), (0, 1))}[fm]
        v = sum(((a[..., i] * ((1 << b) - 1) + 127) // 255) << s for i, (s, b) in enumerate(sh))
        p = np.zeros(n, '<u2')
        p[idx] = v
        raw = p.tobytes()
    r[off:off + len(raw)] = raw
    return bytes(r)


def baseline():
    """re-encode every texture unchanged and compare with the source bytes"""
    same = diff = skip = 0
    for f in sorted(os.listdir(DIR)):
        if f.endswith('.img'):
            q = os.path.join(DIR, f)
            im = decode(q)
            if im is None:
                skip += 1
            elif encode(q, im) == open(q, 'rb').read():
                same += 1
            else:
                diff += 1
                print('differs', f)
    print('%d identical, %d differ, %d skipped' % (same, diff, skip))


def sheet(dst, rx, cell='256'):
    cell, cols = int(cell), max(1, 1536 // int(cell))
    ims = []
    for f in sorted(os.listdir(DIR)):
        if f.endswith('.img') and re.search(rx, f[:-4]):
            im = decode(os.path.join(DIR, f))
            if im:
                ims.append((f[:-4], im))
            else:
                print('skipped', f)
    rows = (len(ims) + cols - 1) // cols
    s = Image.new('RGB', (cols * cell, rows * (cell + 12)), (70, 90, 110))
    d = ImageDraw.Draw(s)
    for i, (n, im) in enumerate(ims):
        x, y = i % cols * cell, i // cols * (cell + 12)
        im.thumbnail((cell, cell))
        s.paste(im, (x, y + 12), im)
        d.text((x + 2, y), n, fill=(255, 255, 0))
    s.save(dst)
    print(len(ims), s.size)


if __name__ == '__main__':
    if sys.argv[1:] == ['baseline']:
        baseline()
        sys.exit()
    if len(sys.argv) < 4 or sys.argv[1] != 'sheet':
        sys.exit(__doc__)
    sheet(*sys.argv[2:])
