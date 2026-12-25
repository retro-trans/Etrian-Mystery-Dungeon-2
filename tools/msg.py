#!/usr/bin/env python3
"""msg.py - reader / writer for the game's romfs/message/*.bin string files.

Format (little endian)
  0x00  'SIR0', u32 sub-header offset, u32 relocation list offset, u32 0
  0x10  UTF-16LE strings, each ending in U+0000
        table: 12 bytes per string {u32 string offset, u32 id hash, u32 flags},
               sorted by hash
        sub-header: u32 string count, u32 table offset
        relocation list: SIR0 delta-coded positions of every pointer, 0-ended
  Strings have no length limit: every reference is a pointer.
  Code units U+A000..U+F8FF and U+FB00..U+FDFF are control codes, not letters. They
  are written as {CODE}, or {CODE:PARAM} for the families that take a parameter.

Commands
  baseline SRC_DIR            rebuild every file unchanged and compare bytes
  export   SRC_DIR OUT_JSON   write all strings (contains Japanese: keep local)
  stats    SRC_DIR            code units outside plain text, and totals
"""
import collections
import glob
import json
import os
import re
import struct
import sys


# code families (high byte) followed by one parameter unit; the parameter's low
# byte is (code low byte + 1), checked while decoding; BDxx (a description's own
# index) takes any value
PARAM = {0xB6, 0xB8, 0xB9, 0xBD, 0xC5, 0xC6, 0xE1, 0xE5, 0xEC, 0xF2, 0xF5, 0xF6, 0xF7,
         0xF8, 0xFD}
TOKEN = re.compile(r'\{([0-9A-F]{4})(?::([0-9A-F]{4}))?\}')


def is_ctrl(u):
    return (0xA000 <= u <= 0xF8FF) or (0xFB00 <= u <= 0xFDFF) or (u < 0x20 and u != 0x0A)


def decode(units):
    """UTF-16 units -> text with {CODE} and {CODE:PARAM} tokens."""
    out, i = [], 0
    while i < len(units):
        u = units[i]
        if is_ctrl(u) or u in (0x7B, 0x7D):
            nxt = units[i + 1] if i + 1 < len(units) else None
            if u >> 8 in PARAM and nxt is not None and (
                    u >> 8 == 0xBD or nxt & 0xFF == (u + 1) & 0xFF):
                out.append('{%04X:%04X}' % (u, nxt))
                i += 1
            else:
                out.append('{%04X}' % u)
        else:
            out.append(chr(u))
        i += 1
    return ''.join(out)


def encode(text):
    out, i = [], 0
    while i < len(text):
        m = TOKEN.match(text, i)
        if m:
            out.append(int(m.group(1), 16))
            if m.group(2):
                out.append(int(m.group(2), 16))
            i = m.end()
            continue
        c = ord(text[i])
        if c > 0xFFFF or text[i] in '{}' or is_ctrl(c):
            raise ValueError('cannot encode %r at %d in %r' % (text[i], i, text))
        out.append(c)
        i += 1
    return out


def align(n, a):
    return (n + a - 1) & ~(a - 1)


class MsgFile:
    """strings: list of dict(hash, flags, units) in table order;
    order: indices into strings in string-pool order."""

    def __init__(self, data):
        if data[:4] != b'SIR0':
            raise ValueError('not SIR0')
        sub, rel = struct.unpack_from('<II', data, 4)
        count, table = struct.unpack_from('<II', data, sub)
        self.strings = []
        for i in range(count):
            off, h, fl = struct.unpack_from('<III', data, table + i * 12)
            units, p = [], off
            while True:
                u = struct.unpack_from('<H', data, p)[0]
                p += 2
                if u == 0:
                    break
                units.append(u)
            self.strings.append(dict(hash=h, flags=fl, units=units, off=off))
        self.order = sorted(range(count), key=lambda i: (self.strings[i]['off'], i))

    def build(self, share=False):
        """share: store equal strings, and strings that end another one, only once"""
        out = bytearray(b'SIR0' + bytes(12))
        pos, by_src = {}, {}
        if share:
            prev, at = (), 0
            for r in sorted({tuple(reversed(s['units'])) for s in self.strings}, reverse=True):
                if prev[:len(r)] == r and prev:
                    by_src[r] = at + 2 * (len(prev) - len(r))
                else:
                    prev, at = r, len(out)
                    by_src[r] = at
                    out += struct.pack('<%dH' % (len(r) + 1), *reversed(r), 0)
            pos = {i: by_src[tuple(reversed(s['units']))] for i, s in enumerate(self.strings)}
        for i in [] if share else self.order:
            s = self.strings[i]
            key = (s['off'], tuple(s['units']))      # keep pointers the original shared
            if key not in by_src:
                by_src[key] = len(out)
                out += struct.pack('<%dH' % (len(s['units']) + 1), *s['units'], 0)
            pos[i] = by_src[key]
        out += bytes(align(len(out), 4) - len(out))
        table = len(out)
        ptrs = [4, 8]
        for i, s in enumerate(self.strings):
            ptrs.append(len(out))
            out += struct.pack('<III', pos[i], s['hash'], s['flags'])
        sub = len(out)
        ptrs.append(sub + 4)
        out += struct.pack('<II', len(self.strings), table)
        out += bytes(align(len(out), 16) - len(out))
        rel = len(out)
        last = 0
        for p in ptrs:
            d, last = p - last, p
            chunk = [d & 0x7F]
            d >>= 7
            while d:
                chunk.append((d & 0x7F) | 0x80)
                d >>= 7
            out += bytes(reversed(chunk))
        out += b'\0'
        out += bytes(align(len(out), 16) - len(out))
        struct.pack_into('<II', out, 4, sub, rel)
        return bytes(out)


NOT_TEXT = {'name_sort.bin'}     # kana sort-key table with its own layout


def files(src):
    return [p for p in sorted(glob.glob(os.path.join(src, '*.bin')))
            if os.path.basename(p) not in NOT_TEXT]


def cmd_baseline(src):
    bad = 0
    for p in files(src):
        with open(p, 'rb') as f:
            data = f.read()
        new = MsgFile(data).build()
        if new != data:
            bad += 1
            d = next((i for i in range(min(len(new), len(data))) if new[i] != data[i]), -1)
            print('DIFF %s size %d/%d first 0x%X' % (os.path.basename(p), len(data), len(new), d))
    print('%d files, %d differ' % (len(files(src)), bad))
    return bad


def cmd_export(src, out):
    recs = []
    for p in files(src):
        with open(p, 'rb') as f:
            m = MsgFile(f.read())
        for n, i in enumerate(m.order):
            s = m.strings[i]
            t = decode(s['units'])
            assert encode(t) == s['units']
            recs.append(dict(file=os.path.basename(p)[:-4], hash='%08X' % s['hash'], seq=n,
                             flags='%08X' % s['flags'], jp=t))
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(recs, f, ensure_ascii=False, indent=0)
    print(len(recs), 'strings ->', out)


def cmd_stats(src):
    c, eg, n, ch = collections.Counter(), {}, 0, 0
    for p in files(src):
        with open(p, 'rb') as f:
            m = MsgFile(f.read())
        for s in m.strings:
            n += 1
            ch += len(s['units'])
            for u in s['units']:
                if is_ctrl(u):
                    c[u] += 1
                    eg.setdefault(u, (os.path.basename(p), decode(s['units'])[:70].replace('\n', '\\n')))
    print(n, 'strings', ch, 'units', len(c), 'control codes')
    for u, k in sorted(c.items()):
        print('%04X %6d  %s' % (u, k, eg[u]))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    sys.exit(dict(baseline=cmd_baseline, export=cmd_export, stats=cmd_stats)[sys.argv[1]](*sys.argv[2:]))
