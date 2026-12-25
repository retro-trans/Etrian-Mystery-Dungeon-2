#!/usr/bin/env python3
"""ctr3ds.py - read-only reader for 3DS game images (CIA / NCSD / NCCH).

Commands
  info    <image>                     print the image layout and crypto state
  extract <image> --out DIR [--keys FILE] [--content N]
                                      write exheader.bin, exefs/, romfs/ and
                                      a manifest.json with per-file SHA-1

The source image is opened read-only and never modified.

Crypto
  An NCCH whose flags[7] has NoCrypto (0x04) set is read as-is.
  An encrypted NCCH needs the console keys of the person who dumped it, in a
  Citra/GodMode9 style text file (default: incoming/keys/aes_keys.txt):
      slot0x2CKeyX=<32 hex>
      slot0x25KeyX=<32 hex>     (only for 7.x crypto, flags[3] == 0x01)
      slot0x18KeyX=<32 hex>     (only for flags[3] == 0x0A)
      slot0x1BKeyX=<32 hex>     (only for flags[3] == 0x0B)
      generator=<32 hex>        (key scrambler constant)
  No key is stored in this project. Every decrypted section is checked against
  the SHA-256 in the NCCH / ExeFS header, so a wrong key is reported, not used.
"""
import argparse
import hashlib
import json
import os
import struct
import sys

MEDIA_UNIT = 0x200
CHUNK = 1 << 22


def align(x, a):
    return (x + a - 1) & ~(a - 1)


# --------------------------------------------------------------------------
# container layer: find the NCCH partitions inside a CIA / NCSD / bare NCCH
# --------------------------------------------------------------------------

def find_contents(f):
    """Return (kind, info, [content dict]) - content has offset, size, label."""
    f.seek(0)
    head = f.read(0x200)
    if head[0x100:0x104] == b'NCCH':
        size = struct.unpack('<I', head[0x104:0x108])[0] * MEDIA_UNIT
        return 'NCCH', {}, [dict(index=0, offset=0, size=size, label='ncch')]
    if head[0x100:0x104] == b'NCSD':
        contents = []
        for i in range(8):
            off, size = struct.unpack('<II', head[0x120 + i * 8:0x128 + i * 8])
            if size:
                contents.append(dict(index=i, offset=off * MEDIA_UNIT,
                                     size=size * MEDIA_UNIT,
                                     label='partition%d' % i))
        return 'NCSD', dict(media_id=head[0x108:0x110][::-1].hex()), contents
    hs, typ, ver, ccs, tks, tms, ms, cs = struct.unpack('<IHHIIIIQ', head[:0x20])
    if hs != 0x2020:
        raise SystemExit('not a CIA, NCSD or NCCH image')
    tik = align(align(hs, 64) + ccs, 64)
    tmd = align(tik + tks, 64)
    cont = align(tmd + tms, 64)
    f.seek(tmd)
    m = f.read(tms)
    sig = struct.unpack('>I', m[:4])[0]
    sig_len = {0x10003: 0x240, 0x10004: 0x140, 0x10005: 0x80}[sig]
    b = sig_len
    title_id = m[b + 0x4C:b + 0x54].hex()
    title_ver = struct.unpack('>H', m[b + 0x9C:b + 0x9E])[0]
    count = struct.unpack('>H', m[b + 0x9E:b + 0xA0])[0]
    rec = b + 0xC4 + 64 * 0x24
    contents = []
    off = cont
    for i in range(count):
        cid, idx, ty, size = struct.unpack('>IHHQ', m[rec + i * 0x30:rec + i * 0x30 + 16])
        contents.append(dict(index=idx, offset=off, size=size, content_id=cid,
                             cia_encrypted=bool(ty & 1),
                             sha256=m[rec + i * 0x30 + 16:rec + i * 0x30 + 48].hex(),
                             label='content%d' % idx))
        off += align(size, 64)
    info = dict(title_id=title_id, title_version=title_ver,
                tmd_offset=tmd, content_offset=cont, meta_size=ms)
    return 'CIA', info, contents


# --------------------------------------------------------------------------
# NCCH
# --------------------------------------------------------------------------

class Ncch:
    def __init__(self, f, base):
        self.f = f
        self.base = base
        f.seek(base)
        h = self.h = f.read(0x200)
        if h[0x100:0x104] != b'NCCH':
            raise ValueError('no NCCH magic at 0x%X (CIA-level encryption?)' % base)
        self.key_y = h[0:16]
        self.size = struct.unpack('<I', h[0x104:0x108])[0] * MEDIA_UNIT
        self.partition_id = struct.unpack('<Q', h[0x108:0x110])[0]
        self.version = struct.unpack('<H', h[0x112:0x114])[0]
        self.program_id = struct.unpack('<Q', h[0x118:0x120])[0]
        self.product_code = h[0x150:0x160].rstrip(b'\0').decode('ascii', 'replace')
        self.exheader_size = struct.unpack('<I', h[0x180:0x184])[0]
        self.flags = h[0x188:0x190]
        self.crypto_method = self.flags[3]
        self.no_crypto = bool(self.flags[7] & 0x04)
        self.fixed_key = bool(self.flags[7] & 0x01)
        self.seed_crypto = bool(self.flags[7] & 0x20)
        self.form_type = self.flags[5] & 3
        self.content_type = self.flags[5] >> 2

        def region(o):
            a, b = struct.unpack('<II', h[o:o + 8])
            return a * MEDIA_UNIT, b * MEDIA_UNIT
        self.plain = region(0x190)
        self.logo = region(0x198)
        self.exefs = region(0x1A0)
        self.exefs_hash_size = struct.unpack('<I', h[0x1A8:0x1AC])[0] * MEDIA_UNIT
        self.romfs = region(0x1B0)
        self.romfs_hash_size = struct.unpack('<I', h[0x1B8:0x1BC])[0] * MEDIA_UNIT
        self.exheader_hash = h[0x160:0x180]
        self.logo_hash = h[0x130:0x150]
        self.exefs_hash = h[0x1C0:0x1E0]
        self.romfs_hash = h[0x1E0:0x200]
        self.keys = None  # (primary, secondary) normal keys

    def describe(self):
        kinds = {0: 'application', 1: 'system update', 2: 'manual',
                 3: 'download play child', 4: 'trial', 5: 'extended system update'}
        return dict(
            product_code=self.product_code,
            partition_id='%016x' % self.partition_id,
            program_id='%016x' % self.program_id,
            ncch_version=self.version,
            size=self.size,
            flags=self.flags.hex(),
            content=kinds.get(self.content_type, '?'),
            executable=bool(self.form_type & 2),
            encrypted=not self.no_crypto,
            crypto_method='0x%02X' % self.crypto_method,
            fixed_key=self.fixed_key,
            seed_crypto=self.seed_crypto,
            exheader_size=self.exheader_size,
            plain=self.plain, logo=self.logo, exefs=self.exefs, romfs=self.romfs,
        )

    # ---- crypto -----------------------------------------------------------
    def setup_keys(self, keyfile):
        if self.no_crypto:
            return
        if self.fixed_key:
            # zero key for application titles; system titles use a fixed system key
            if (self.program_id >> 32) & 0x10:
                raise SystemExit('fixed system key NCCH is not supported')
            self.keys = (bytes(16), bytes(16))
            return
        if self.seed_crypto:
            raise SystemExit('seed crypto (flags[7] & 0x20) is not supported yet')
        if not keyfile or not os.path.isfile(keyfile):
            raise SystemExit(
                'This NCCH is encrypted (flags=%s) and no key file was found at %r.\n'
                'Supply a decrypted dump, or your own console keys (see --help).'
                % (self.flags.hex(), keyfile))
        k = {}
        for line in open(keyfile, 'r', encoding='utf-8', errors='replace'):
            line = line.split('#')[0].strip()
            if '=' in line:
                a, b = line.split('=', 1)
                k[a.strip().lower()] = b.strip()
        gen = k.get('generator') or k.get('generatorconstant')
        slot2 = {0x00: 0x2C, 0x01: 0x25, 0x0A: 0x18, 0x0B: 0x1B}[self.crypto_method]

        def keyx(slot):
            v = k.get('slot0x%02xkeyx' % slot)
            if not v:
                raise SystemExit('key file lacks slot0x%02XKeyX' % slot)
            return int(v, 16)
        if not gen:
            raise SystemExit('key file lacks generator=')
        c = int(gen, 16)
        y = int.from_bytes(self.key_y, 'big')
        m = (1 << 128) - 1

        def rol(v, n):
            return ((v << n) | (v >> (128 - n))) & m

        def normal(x):
            return rol(((rol(x, 2) ^ y) + c) & m, 87).to_bytes(16, 'big')
        self.keys = (normal(keyx(0x2C)), normal(keyx(slot2)))

    def _ctr(self, section, offset=0):
        """Initial counter (int) for a section: 1 exheader, 2 exefs, 3 romfs."""
        if self.version in (0, 2):
            iv = struct.pack('>Q', self.partition_id) + bytes([section]) + bytes(7)
        else:
            start = {1: 0x200, 2: self.exefs[0], 3: self.romfs[0]}[section]
            iv = struct.pack('<Q', self.partition_id) + bytes(4) + struct.pack('>I', start)
        return int.from_bytes(iv, 'big') + offset // 16

    def read(self, section, start, offset, size, secondary=False):
        """Read `size` plaintext bytes at `offset` (multiple of 16) of a section
        that starts at NCCH-relative `start`."""
        self.f.seek(self.base + start + offset)
        data = self.f.read(size)
        if self.no_crypto:
            return data
        from Cryptodome.Cipher import AES
        from Cryptodome.Util import Counter
        assert offset % 16 == 0
        key = self.keys[1 if secondary else 0]
        ctr = Counter.new(128, initial_value=self._ctr(section, offset))
        return AES.new(key, AES.MODE_CTR, counter=ctr).decrypt(data)


def sha256(b):
    return hashlib.sha256(b).digest()


def blz_decompress(data):
    """Reverse LZ used for a compressed ExeFS .code."""
    top_bottom, extra = struct.unpack('<II', data[-8:])
    comp_len = top_bottom & 0xFFFFFF
    footer = top_bottom >> 24
    out = bytearray(data) + bytearray(extra)
    index = len(data) - footer
    outindex = len(out)
    stop = len(data) - comp_len
    while index > stop:
        index -= 1
        control = data[index]
        for _ in range(8):
            if index <= stop:
                break
            if control & 0x80:
                index -= 2
                seg = data[index] | (data[index + 1] << 8)
                seg_len = (seg >> 12) + 3
                seg_off = (seg & 0xFFF) + 3
                for _ in range(seg_len):
                    outindex -= 1
                    out[outindex] = out[outindex + seg_off]
            else:
                index -= 1
                outindex -= 1
                out[outindex] = data[index]
            control = (control << 1) & 0xFF
    return bytes(out)


# --------------------------------------------------------------------------
# extraction
# --------------------------------------------------------------------------

def extract_exefs(n, out, manifest, code_compressed):
    start, size = n.exefs
    hdr = n.read(2, start, 0, 0x200)
    ok = sha256(n.read(2, start, 0, n.exefs_hash_size)) == n.exefs_hash
    manifest['exefs_header_hash_ok'] = ok
    if not ok:
        raise SystemExit('ExeFS header hash mismatch: wrong key or damaged image')
    os.makedirs(os.path.join(out, 'exefs'), exist_ok=True)
    files = []
    for i in range(10):
        e = hdr[i * 16:i * 16 + 16]
        name = e[:8].rstrip(b'\0').decode('ascii', 'replace')
        off, fsize = struct.unpack('<II', e[8:16])
        if not name:
            continue
        secondary = name not in ('icon', 'banner')
        pos = 0x200 + off
        lead = pos % 16
        data = n.read(2, start, pos - lead, align(lead + fsize, 16), secondary)[lead:lead + fsize]
        good = sha256(data) == hdr[0x200 - (i + 1) * 0x20:0x200 - i * 0x20]
        fname = name.lstrip('.') + '.bin'
        open(os.path.join(out, 'exefs', fname), 'wb').write(data)
        entry = dict(name=name, file='exefs/' + fname, offset=off, size=fsize,
                     sha1=hashlib.sha1(data).hexdigest(), hash_ok=good)
        if not good:
            raise SystemExit('ExeFS file %s hash mismatch (secondary key wrong?)' % name)
        if name == '.code' and code_compressed:
            dec = blz_decompress(data)
            open(os.path.join(out, 'exefs', 'code.dec.bin'), 'wb').write(dec)
            entry.update(decompressed='exefs/code.dec.bin', decompressed_size=len(dec),
                         decompressed_sha1=hashlib.sha1(dec).hexdigest())
        files.append(entry)
    manifest['exefs'] = files


def extract_romfs(n, out, manifest):
    start, size = n.romfs
    ok = sha256(n.read(3, start, 0, n.romfs_hash_size, True)) == n.romfs_hash
    manifest['romfs_superblock_hash_ok'] = ok
    if not ok:
        raise SystemExit('RomFS superblock hash mismatch: wrong key or damaged image')
    ivfc = n.read(3, start, 0, 0x60, True)
    if ivfc[:4] != b'IVFC':
        raise SystemExit('RomFS has no IVFC header')
    master_size = struct.unpack('<I', ivfc[8:12])[0]
    l3_block = 1 << struct.unpack('<I', ivfc[0x4C:0x50])[0]
    l3_size = struct.unpack('<Q', ivfc[0x44:0x4C])[0]
    l3 = align(0x60 + master_size, l3_block)

    def rd(off, length):
        lead = off % 16
        return n.read(3, start, off - lead, align(lead + length, 16), True)[lead:lead + length]

    h = rd(l3, 0x28)
    (hlen, dho, dhl, dmo, dml, fho, fhl, fmo, fml, data_off) = struct.unpack('<10I', h)
    dirs = rd(l3 + dmo, dml)
    fmeta = rd(l3 + fmo, fml)
    root = os.path.join(out, 'romfs')
    files = []

    def walk(doff, path):
        parent, sib, child, ffile, nxt, nlen = struct.unpack('<6I', dirs[doff:doff + 24])
        name = dirs[doff + 24:doff + 24 + nlen].decode('utf-16le')
        here = path + [name] if name else path
        os.makedirs(os.path.join(root, *here), exist_ok=True)
        fo = ffile
        while fo != 0xFFFFFFFF:
            fparent, fsib, doff2, dsize, fnxt, fnlen = struct.unpack('<IIQQII', fmeta[fo:fo + 32])
            fname = fmeta[fo + 32:fo + 32 + fnlen].decode('utf-16le')
            rel = '/'.join(here + [fname])
            sha = hashlib.sha1()
            with open(os.path.join(root, *here, fname), 'wb') as o:
                pos = 0
                while pos < dsize:
                    step = min(CHUNK, dsize - pos)
                    chunk = rd(l3 + data_off + doff2 + pos, step)
                    o.write(chunk)
                    sha.update(chunk)
                    pos += step
            files.append(dict(path=rel, offset=doff2, size=dsize, sha1=sha.hexdigest()))
            fo = fsib
        co = child
        while co != 0xFFFFFFFF:
            walk(co, here)
            co = struct.unpack('<I', dirs[co + 4:co + 8])[0]

    walk(0, [])
    manifest['romfs'] = dict(level3_offset=l3, level3_size=l3_size,
                             file_count=len(files),
                             total_bytes=sum(x['size'] for x in files), files=files)


def cmd_info(args):
    with open(args.image, 'rb') as f:
        kind, info, contents = find_contents(f)
        out = dict(file=os.path.basename(args.image), size=os.path.getsize(args.image),
                   container=kind, **info, contents=[])
        for c in contents:
            d = dict(c)
            try:
                d['ncch'] = Ncch(f, c['offset']).describe()
            except ValueError as e:
                d['error'] = str(e)
            out['contents'].append(d)
    print(json.dumps(out, indent=2))


def cmd_extract(args):
    with open(args.image, 'rb') as f:
        kind, info, contents = find_contents(f)
        c = [x for x in contents if x['index'] == args.content]
        if not c:
            raise SystemExit('no content %d in this image' % args.content)
        n = Ncch(f, c[0]['offset'])
        n.setup_keys(args.keys)
        os.makedirs(args.out, exist_ok=True)
        manifest = dict(source=os.path.basename(args.image), container=kind,
                        content=args.content, ncch=n.describe(), **info)
        code_compressed = False
        if n.exheader_size:
            ex = n.read(1, 0x200, 0, 0x800)
            ok = sha256(ex[:0x400]) == n.exheader_hash
            manifest['exheader_hash_ok'] = ok
            if not ok:
                raise SystemExit('ExHeader hash mismatch: wrong key or damaged image')
            open(os.path.join(args.out, 'exheader.bin'), 'wb').write(ex)
            code_compressed = bool(ex[0x0D] & 1)
            manifest['code_compressed'] = code_compressed
            manifest['title'] = ex[:8].rstrip(b'\0').decode('ascii', 'replace')
        if n.exefs[1]:
            extract_exefs(n, args.out, manifest, code_compressed)
        if n.romfs[1] and not args.no_romfs:
            extract_romfs(n, args.out, manifest)
        with open(os.path.join(args.out, 'manifest.json'), 'w', encoding='utf-8') as o:
            json.dump(manifest, o, indent=1)
        print('extracted to', args.out)
        print('exefs files:', len(manifest.get('exefs', [])),
              ' romfs files:', manifest.get('romfs', {}).get('file_count', 0))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('info')
    a.add_argument('image')
    a.set_defaults(func=cmd_info)
    a = sub.add_parser('extract')
    a.add_argument('image')
    a.add_argument('--out', required=True)
    a.add_argument('--keys', default=os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'incoming', 'keys', 'aes_keys.txt'))
    a.add_argument('--content', type=int, default=0)
    a.add_argument('--no-romfs', action='store_true')
    a.set_defaults(func=cmd_extract)
    args = p.parse_args()
    args.func(args)


if __name__ == '__main__':
    sys.exit(main())
