#!/usr/bin/env python3
"""Self-test for ctr3ds.py on a small synthetic NCCH (no game data, made-up keys).

Builds the same image twice, unencrypted and encrypted with the 7.x method
(flags[3] = 0x01), extracts both and compares every file with its input.
This proves the tool agrees with the documented format as written here; it does
not replace a run on a real image.

  python tools/test_ctr3ds.py
"""
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile

from Cryptodome.Cipher import AES
from Cryptodome.Util import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ctr3ds  # noqa: E402

MU = 0x200
NONE = 0xFFFFFFFF
PID = 0x0004000000ABCDEF
KEYS = {'slot0x2CKeyX': '11' * 16, 'slot0x25KeyX': '2A' * 16, 'generator': '37' * 16}


def pad(b, a):
    return b + bytes(-len(b) % a)


def sha(b):
    return hashlib.sha256(b).digest()


def blz_literal_and_match():
    """Hand-made BLZ stream: (compressed, expected)."""
    # Written back to front: 4 literals 'DCBA' (from the end), then one match that
    # copies 6 bytes from 4 bytes higher up, then the untouched prefix.
    prefix = b'PREFIX--'
    tail = b'ABCD'
    # output = prefix + 6 matched bytes + 'ABCD'
    out = bytearray(6) + bytearray(tail)
    for i in range(5, -1, -1):
        out[i] = out[i + 4]
    expected = prefix + bytes(out)
    seg = ((6 - 3) << 12) | (4 - 3)
    control = 0b00001000                       # L L L L M
    stream = struct.pack('<H', seg) + tail + bytes([control])
    body = prefix + stream
    footer = 8
    comp_len = len(stream) + footer
    extra = len(expected) - (len(body) + footer)
    # extra must not be negative: pad the match case by growing the footer maths
    return body, footer, comp_len, extra, expected


def make_blz():
    body, footer, comp_len, extra, expected = blz_literal_and_match()
    if extra < 0:
        # Use a longer match so the output is larger than the stream + footer.
        prefix, tail = b'PREFIX--', b'ABCD'
        n = 18
        out = bytearray(n) + bytearray(tail)
        for i in range(n - 1, -1, -1):
            out[i] = out[i + 4]
        expected = prefix + bytes(out)
        stream = struct.pack('<H', ((n - 3) << 12) | (4 - 3)) + tail + bytes([0b00001000])
        body = prefix + stream
        comp_len = len(stream) + footer
        extra = len(expected) - (len(body) + footer)
    assert extra >= 0
    return body + struct.pack('<II', (footer << 24) | comp_len, extra), expected


def make_romfs(tree):
    """tree: {dirname: {filename: bytes}} with '' as root."""
    dirs, files, data = bytearray(), bytearray(), bytearray()
    names = [''] + [d for d in tree if d]
    # directory entries are fixed up in a second pass
    offs, blobs = [], []
    pos = 0
    for d in names:
        nm = d.encode('utf-16le')
        offs.append(pos)
        blobs.append(nm)
        pos += 24 + len(pad(nm, 4))
    first = {}
    for di, d in enumerate(names):
        items = list(tree.get(d, {}).items())
        starts, p = [], len(files)
        for fn, _ in items:
            starts.append(p)
            p += 32 + len(pad(fn.encode('utf-16le'), 4))
        first[d] = starts[0] if starts else NONE
        for i, (fn, content) in enumerate(items):
            data += bytes(-len(data) % 16)
            nm = fn.encode('utf-16le')
            sib = starts[i + 1] if i + 1 < len(items) else NONE
            files += struct.pack('<IIQQII', offs[di], sib, len(data), len(content), NONE, len(nm))
            files += pad(nm, 4)
            data += content
    for di, d in enumerate(names):
        sib = NONE if di in (0, len(names) - 1) else offs[di + 1]
        child = offs[1] if di == 0 and len(names) > 1 else NONE
        dirs += struct.pack('<6I', 0, sib, child, first[d], NONE, len(blobs[di])) + pad(blobs[di], 4)
    dmo = 0x28
    fmo = dmo + len(dirs)
    data_off = ctr3ds.align(fmo + len(files), 16)
    hdr = struct.pack('<10I', 0x28, 0x28, 0, dmo, len(dirs), fmo, 0, fmo, len(files), data_off)
    l3 = pad(pad(hdr + dirs + files, 16) + data, 0x1000)
    master = bytes(0x20)
    ivfc = b'IVFC' + struct.pack('<II', 0x10000, len(master))
    ivfc += struct.pack('<QQII', 0, 0x20, 12, 0)
    ivfc += struct.pack('<QQII', 0x1000, 0x20, 12, 0)
    ivfc += struct.pack('<QQII', 0x2000, len(l3), 12, 0)
    ivfc += struct.pack('<II', 0x5C, 0)
    assert len(ivfc) == 0x5C, hex(len(ivfc))
    return pad(pad(ivfc, 0x60) + master, 0x1000) + l3


def rol(v, n):
    return ((v << n) | (v >> (128 - n))) & ((1 << 128) - 1)


def scramble(x, y):
    m = (1 << 128) - 1
    return rol(((rol(int(x, 16), 2) ^ int.from_bytes(y, 'big')) + int(KEYS['generator'], 16)) & m,
               87).to_bytes(16, 'big')


def crypt(data, key, section, offset=0):
    iv = int.from_bytes(struct.pack('>QB', PID, section) + bytes(7), 'big') + offset // 16
    return AES.new(key, AES.MODE_CTR, counter=Counter.new(128, initial_value=iv)).encrypt(data)


def make_ncch(encrypted):
    comp, code = make_blz()
    icon = bytes(range(256)) * 3
    ex = bytearray(0x800)
    ex[:8] = b'SELFTEST'
    ex[0x0D] = 1
    exefs_hdr = bytearray(0x200)
    parts, pos = [], 0
    for i, (nm, blob) in enumerate([(b'.code', comp), (b'icon', icon)]):
        exefs_hdr[i * 16:i * 16 + 16] = nm.ljust(8, b'\0') + struct.pack('<II', pos, len(blob))
        exefs_hdr[0x200 - (i + 1) * 0x20:0x200 - i * 0x20] = sha(blob)
        parts.append((nm, pos, blob))
        pos += len(pad(blob, MU))
    exefs = bytearray(exefs_hdr) + bytearray(pos)
    for nm, off, blob in parts:
        exefs[0x200 + off:0x200 + off + len(blob)] = blob
    tree = {'': {'root.bin': b'root file', 'empty.bin': b''},
            'msg': {'a.bin': bytes(range(251)) * 40, 'b.txt': 'テスト'.encode('utf-8')},
            'font': {'f.bcfnt': b'CFNT' + bytes(33)}}
    romfs = make_romfs(tree)
    ex_off, exefs_off = 0x200, 0xA00
    romfs_off = ctr3ds.align(exefs_off + len(exefs), 0x1000)
    total = ctr3ds.align(romfs_off + len(romfs), MU)
    key_y = bytes(range(16))
    h = bytearray(0x200)
    h[:16] = key_y
    h[0x100:0x104] = b'NCCH'
    struct.pack_into('<IQ', h, 0x104, total // MU, PID)
    struct.pack_into('<H', h, 0x112, 2)
    struct.pack_into('<Q', h, 0x118, PID)
    h[0x150:0x15A] = b'CTR-P-TEST'
    h[0x160:0x180] = sha(bytes(ex[:0x400]))
    struct.pack_into('<I', h, 0x180, 0x400)
    h[0x188:0x190] = bytes([0, 0, 0, 1 if encrypted else 0, 1, 3, 0, 0 if encrypted else 4])
    struct.pack_into('<III', h, 0x1A0, exefs_off // MU, len(exefs) // MU, 1)
    struct.pack_into('<III', h, 0x1B0, romfs_off // MU, len(romfs) // MU, 1)
    h[0x1C0:0x1E0] = sha(bytes(exefs[:0x200]))
    h[0x1E0:0x200] = sha(romfs[:0x200])
    ex, exefs = bytes(ex), bytes(exefs)
    if encrypted:
        k1, k2 = scramble(KEYS['slot0x2CKeyX'], key_y), scramble(KEYS['slot0x25KeyX'], key_y)
        ex = crypt(ex, k1, 1)
        prim, sec = bytearray(crypt(exefs, k1, 2)), crypt(exefs, k2, 2)
        code_len = len(pad(comp, MU))
        prim[0x200:0x200 + code_len] = sec[0x200:0x200 + code_len]
        exefs = bytes(prim)
        romfs = crypt(romfs, k2, 3)
    img = bytearray(total)
    img[:0x200] = h
    img[ex_off:ex_off + len(ex)] = ex
    img[exefs_off:exefs_off + len(exefs)] = exefs
    img[romfs_off:romfs_off + len(romfs)] = romfs
    return bytes(img), code, icon, tree


def run(img, out, keyfile):
    return subprocess.run([sys.executable, os.path.join(HERE, 'ctr3ds.py'), 'extract', img,
                           '--out', out, '--keys', keyfile],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)


def rd(*p):
    with open(os.path.join(*p), 'rb') as f:
        return f.read()


def main():
    with tempfile.TemporaryDirectory() as t:
        good, bad = os.path.join(t, 'good.txt'), os.path.join(t, 'bad.txt')
        with open(good, 'w') as f:
            f.write('\n'.join('%s=%s' % kv for kv in KEYS.items()))
        with open(bad, 'w') as f:
            f.write('\n'.join('%s=%s' % (k, 'AB' * 16) for k in KEYS))
        for enc in (False, True):
            image, code, icon, tree = make_ncch(enc)
            img, out = os.path.join(t, 'i%d.cxi' % enc), os.path.join(t, 'o%d' % enc)
            with open(img, 'wb') as f:
                f.write(image)
            r = run(img, out, good)
            assert r.returncode == 0, r.stderr or r.stdout
            assert rd(out, 'exefs', 'code.dec.bin') == code, 'BLZ output differs'
            assert rd(out, 'exefs', 'icon.bin') == icon
            n = 0
            for d, fs in tree.items():
                for fn, blob in fs.items():
                    assert rd(out, 'romfs', d, fn) == blob, (d, fn)
                    n += 1
            with open(os.path.join(out, 'manifest.json'), encoding='utf-8') as f:
                m = json.load(f)
            assert m['romfs']['file_count'] == n
            print('%s image: code, icon and %d romfs files match' %
                  ('encrypted' if enc else 'plain', n))
        r = run(img, os.path.join(t, 'x'), bad)
        assert r.returncode != 0 and 'mismatch' in r.stderr, 'wrong key not detected'
        print('wrong key: rejected')


if __name__ == '__main__':
    main()
