#!/usr/bin/env python3
"""onefile.py - put a build's files into the decrypted game image, giving one patched .cxi

  python tools/onefile.py build VERSION OUT.cxi   original image + luma patch files of that build
  python tools/onefile.py baseline TEMP.cxi       rebuild with no changes; must equal the original
  python tools/onefile.py check VERSION FILE.cxi  every file and every hash of FILE

Only the RomFS (data offsets, sizes, hashes) and the NCCH size and RomFS hash fields change. The NCCH signature is
left as it was and no longer matches: emulators and custom firmware only.
"""
import filecmp, hashlib, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work/emulator/emd2.cxi')
TITLE = '00040000001B2500'
B = 0x1000


def up(n, a=B):
    return (n + a - 1) // a * a


def sha(b):
    return hashlib.sha256(b).digest()


class Image:
    """Reads from disk piece by piece: the image is larger than a 32-bit Python can hold twice."""

    def __init__(self, path):
        self.f = open(path, 'rb')
        self.length = os.path.getsize(path)
        h = self.at(0, 0x200)
        if h[0x100:0x104] != b'NCCH' or not h[0x18F] & 4:
            sys.exit('not a decrypted NCCH: ' + path)
        self.start, self.size, self.hashed = (x * 512 for x in struct.unpack('<3I', h[0x1B0:0x1BC]))
        self.head = self.at(0, self.start)                  # everything before the RomFS
        r = self.ivfc = self.at(self.start, 0x60)
        assert r[:4] == b'IVFC'
        self.master = struct.unpack('<I', r[8:12])[0]
        self.sizes = [struct.unpack('<Q', r[o + 8:o + 16])[0] for o in (0x0C, 0x24, 0x3C)]
        self.l3 = self.start + up(0x60 + self.master)
        t = struct.unpack('<10I', self.at(self.l3, 40))
        self.dirs, self.meta, self.data = t[3:5], t[7:9], t[9]
        self.table = self.at(self.l3, self.data)            # level 3 up to the file data
        self.files = {}                                     # path: (metadata position in level 3, offset, size)
        self.walk(0, '')

    def at(self, off, n):
        self.f.seek(off)
        return self.f.read(n)

    def walk(self, d, path):
        T = self.table
        while d != 0xFFFFFFFF:
            o = self.dirs[0] + d
            _, sib, child, f, _, n = struct.unpack('<6I', T[o:o + 24])
            here = path + T[o + 24:o + 24 + n].decode('utf-16le') + '/' if n else ''
            while f != 0xFFFFFFFF:
                q = self.meta[0] + f
                _, nxt, off, size, _, n = struct.unpack('<IIQQII', T[q:q + 32])
                self.files[here + T[q + 32:q + 32 + n].decode('utf-16le')] = (q, off, size)
                f = nxt
            if child != 0xFFFFFFFF:
                self.walk(child, here)
            d = sib

    def read(self, name):
        _, off, size = self.files[name]
        return self.at(self.l3 + self.data + off, size)


def patch_files(version):
    top = os.path.join(ROOT, 'work/output/EMD2-English-%s/luma/titles' % version, TITLE)
    if os.listdir(top) != ['romfs']:
        sys.exit('the patch holds more than romfs: ' + str(os.listdir(top)))
    out = {}
    for r, _, names in os.walk(os.path.join(top, 'romfs')):
        for n in names:
            p = os.path.join(r, n)
            with open(p, 'rb') as f:
                out[os.path.relpath(p, os.path.join(top, 'romfs')).replace('\\', '/')] = f.read()
    return out


def pad(b):
    return bytes(b) + bytes(up(len(b)) - len(b))


def level(data):
    data = pad(data)
    return b''.join(sha(data[i:i + B]) for i in range(0, len(data), B))


def level_of_file(f, off, size):
    """hashes of the blocks of a stretch of an open file"""
    f.seek(off)
    return b''.join(sha(f.read(B)) for _ in range(up(size) // B))


def rebuild(img, new, path):
    lost = set(new) - set(img.files)
    if lost:
        sys.exit('not in the game: ' + ', '.join(sorted(lost)))
    table, pos, plan = bytearray(img.table), 0, []
    for name, (p, off, size) in sorted(img.files.items(), key=lambda x: (x[1][1], x[1][2])):
        n = len(new[name]) if name in new else size
        if not size and not n:
            continue                                        # empty files keep their entry
        pos = up(pos, 16)
        struct.pack_into('<QQ', table, p + 8, pos, n)
        plan.append((name, pos))
        pos += n
    n3 = img.data + pos
    # the hash tables' sizes follow from the size of level 3
    s2 = up(n3) // B * 32
    s1 = up(s2) // B * 32
    s0 = up(s1) // B * 32
    l3 = img.start + up(0x60 + s0)
    h = bytearray(img.ivfc)
    struct.pack_into('<I', h, 8, s0)
    for at, off, size in ((0x0C, 0, s1), (0x24, up(s1), s2), (0x3C, up(s1) + up(s2), n3)):
        struct.pack_into('<QQ', h, at, off, size)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w+b') as f:
        f.seek(l3)
        f.write(table)
        for name, o in plan:
            f.seek(l3 + img.data + o)                       # gaps read back as zeros
            f.write(new[name] if name in new else img.read(name))
        f.truncate(l3 + up(n3))
        l2 = level_of_file(f, l3, n3)
        l1 = level(l2)
        top = level(l1)
        assert (len(l2), len(l1), len(top)) == (s2, s1, s0)
        f.seek(l3 + up(n3))
        f.write(pad(l1) + pad(l2))
        end = f.tell()
        head = bytearray(img.head)
        struct.pack_into('<I', head, 0x104, end // 512)
        struct.pack_into('<I', head, 0x1B4, (end - img.start) // 512)
        first = pad(bytes(h) + top)
        head[0x1E0:0x200] = sha(first[:img.hashed])
        f.seek(0)
        f.write(bytes(head) + first)
    return end


def check(path, new):
    a, b = Image(SRC), Image(path)
    bad = []
    if list(a.files) != list(b.files):
        bad.append('file list')
    for n in a.files:
        if b.read(n) != (new[n] if n in new else a.read(n)):
            bad.append(n)
    s1, s2, s3 = b.sizes
    p1 = b.l3 + up(s3)
    p2 = p1 + up(s1)
    for what, hashes, off, size in (('master', b.at(b.start + 0x60, b.master), p1, s1),
                                    ('level 1', b.at(p1, s1), p2, s2),
                                    ('level 2', b.at(p2, s2), b.l3, s3)):
        if level_of_file(b.f, off, size) != hashes:
            bad.append(what + ' hashes')
    if sha(b.at(b.start, b.hashed)) != b.head[0x1E0:0x200]:
        bad.append('superblock hash')
    if struct.unpack('<I', b.head[0x104:0x108])[0] * 512 != b.length or b.start + b.size != b.length:
        bad.append('image size')
    x, y = bytearray(a.head), bytearray(b.head)
    for lo, hi in ((0x104, 0x108), (0x1B4, 0x1B8), (0x1E0, 0x200)):
        x[lo:hi] = y[lo:hi] = bytes(hi - lo)
    if x != y:
        bad.append('something outside the RomFS')
    print('%d files, %d from the patch, %d problems %s' % (len(b.files), len(new), len(bad), bad[:10]))
    return bad


def main():
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'baseline':
        rebuild(Image(SRC), {}, a[1])
        same = filecmp.cmp(SRC, a[1], shallow=False)
        print('unchanged rebuild identical:', same)
        sys.exit(not same)
    if len(a) != 3 or a[0] not in ('build', 'check'):
        sys.exit(__doc__)
    new = patch_files(a[1])
    if a[0] == 'build':
        if os.path.exists(a[2]):
            sys.exit(a[2] + ' already exists')
        print('written', rebuild(Image(SRC), new, a[2]), 'bytes')
    sys.exit(1 if check(a[2], new) else 0)


if __name__ == '__main__':
    main()
