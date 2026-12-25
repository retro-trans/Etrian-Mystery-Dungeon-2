#!/usr/bin/env python3
"""manual.py - electronic manual (content 1, romfs/Manual.bcma).

  roundtrip       unpack and repack the untouched manual, compare the decoded contents
  check           lay out the English text and list what does not fit
  build VERSION   write work/output/EMD2-English-VERSION/manual/: the English Manual.bcma, a
                  rebuilt content 1 (NCCH) and a copy of the source CIA with that content
  preview PAGE OUT.png   rough picture of a page (estimated font, no artwork)

Manual.bcma is a darc archive holding five LZ-compressed darc archives. Page text sits in
the txt1 panes of the .bclyt layouts, one pane per printed line, in a large and a small
version of each page. Texts come from work/translation/en/manual.json.
"""
import hashlib
import json
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NCCH = os.path.join(ROOT, 'work/source/decrypt/bin/emd2.1.ncch')
CIA = os.path.join(ROOT, 'Sekaiju to Fushigi no Dungeon 2 (Japan).cia')
SRC = os.path.join(ROOT, 'work/source/content1/romfs/Manual.bcma')


# ---- LZ10 / LZ11 -------------------------------------------------------------------
def unlz(b):
    kind, n, p = b[0], b[1] | b[2] << 8 | b[3] << 16, 4
    if n == 0:
        n, p = struct.unpack_from('<I', b, 4)[0], 8
    o = bytearray()
    while len(o) < n:
        f = b[p]
        p += 1
        for i in range(7, -1, -1):
            if len(o) >= n:
                break
            if not f >> i & 1:
                o.append(b[p])
                p += 1
                continue
            h = b[p] >> 4
            if kind == 0x10 or h > 1:
                ln, d, k = h + (3 if kind == 0x10 else 1), ((b[p] & 15) << 8 | b[p + 1]) + 1, 2
            elif h == 0:
                ln = ((b[p] & 15) << 4 | b[p + 1] >> 4) + 0x11
                d, k = ((b[p + 1] & 15) << 8 | b[p + 2]) + 1, 3
            else:
                ln = ((b[p] & 15) << 12 | b[p + 1] << 4 | b[p + 2] >> 4) + 0x111
                d, k = ((b[p + 2] & 15) << 8 | b[p + 3]) + 1, 4
            p += k
            for _ in range(ln):
                o.append(o[-d])
    return bytes(o)


def lz(b, kind):
    """Greedy compressor. Distances of 1 are avoided (unsafe for decoders writing 16 bits)."""
    n, top = len(b), 0x12 if kind == 0x10 else 0x1000
    out = bytearray(struct.pack('<I', n << 8 | kind))
    seen, p = {}, 0
    while p < n:
        flag, body = 0, bytearray()
        for i in range(8):
            if p >= n:
                break
            best, dist = 0, 0
            for q in reversed(seen.get(b[p:p + 3], ())[-24:] if p + 3 <= n else ()):
                if p - q > 0x1000:
                    break
                if p - q < 2:
                    continue
                m, lim = 3, min(top, n - p)
                while m < lim and b[q + m] == b[p + m]:
                    m += 1
                if m > best:
                    best, dist = m, p - q
                    if m == lim:
                        break
            if best >= 3:
                flag |= 0x80 >> i
                d, ln = dist - 1, best
                if kind == 0x10:
                    body += bytes([(ln - 3) << 4 | d >> 8, d & 255])
                elif ln <= 0x10:
                    body += bytes([(ln - 1) << 4 | d >> 8, d & 255])
                elif ln <= 0x110:
                    v = ln - 0x11
                    body += bytes([v >> 4, (v & 15) << 4 | d >> 8, d & 255])
                else:
                    v = ln - 0x111
                    body += bytes([0x10 | v >> 12, v >> 4 & 255, (v & 15) << 4 | d >> 8, d & 255])
            else:
                best = 1
                body.append(b[p])
            for q in range(p, p + best):
                seen.setdefault(b[q:q + 3], []).append(q)
            p += best
        out.append(flag)
        out += body
    while len(out) % 4:
        out.append(0)
    return bytes(out)


# ---- darc --------------------------------------------------------------------------
class Darc:
    def __init__(self, b):
        assert b[:4] == b'darc'
        self.raw = b
        self.to, self.tl, self.do = struct.unpack_from('<III', b, 16)
        self.n = struct.unpack_from('<I', b, self.to + 8)[0]
        self.files, path = [], []             # [table index, path, data]
        for i in range(self.n):
            no, off, ln = struct.unpack_from('<III', b, self.to + i * 12)
            while path and i >= path[-1][1]:
                path.pop()
            q = e = self.to + self.n * 12 + (no & 0xFFFFFF)
            while b[e:e + 2] != b'\0\0':
                e += 2
            nm = b[q:e].decode('utf-16le')
            if no >> 24:
                path.append((nm, ln))
            else:
                pre = [x[0] for x in path if x[0] not in ('', '.')]
                self.files.append([i, '/'.join(pre + [nm]), b[off:off + ln], off])

    def align(self, name):
        """Largest power of two (up to 128) shared by the original offsets of that file type."""
        ext, a = name.rsplit('.', 1)[-1], 128
        for _, nm, _, off in self.files:
            while nm.endswith(ext) and off % a:
                a //= 2
        return max(a, 4)

    def build(self):
        o = bytearray(self.raw[:self.do])
        for i, nm, data, _ in sorted(self.files, key=lambda f: f[3]):
            a = self.align(nm)
            while len(o) % a:
                o.append(0)
            struct.pack_into('<II', o, self.to + i * 12 + 4, len(o), len(data))
            o += data
        struct.pack_into('<I', o, 12, len(o))
        return bytes(o)


def load():
    with open(SRC, 'rb') as f:
        top = Darc(f.read())
    inner = {}
    for f in top.files:
        if f[2][:1] in (b'\x10', b'\x11') and f[1].endswith('.arc'):
            inner[f[1]] = Darc(unlz(f[2]))
    return top, inner


def store(top, inner, changed):
    for f in top.files:
        if f[1] in changed:
            raw = inner[f[1]].build()
            f[2] = lz(raw, f[2][0])
            assert unlz(f[2]) == raw, f[1]
    return top.build()


# ---- page text ---------------------------------------------------------------------
def sections(b):
    p = struct.unpack_from('<H', b, 6)[0]
    for _ in range(struct.unpack_from('<H', b, 16)[0]):
        ln = struct.unpack_from('<I', b, p + 4)[0]
        yield p, b[p:p + 4], ln
        p += ln


def panes(b):
    """txt1 panes: (name, x, y, w, h, alloc, length, font, (font w, font h), text); x and y
    include the parent panes."""
    out, stack, last = [], [(0, 0)], (0, 0)
    for p, tag, _ in sections(b):
        if tag == b'pas1':
            stack.append(last)
        elif tag == b'pae1':
            stack.pop()
        elif tag in (b'pan1', b'pic1', b'wnd1', b'bnd1', b'txt1'):
            q = struct.unpack_from('<ff', b, p + 0x24)
            last = (stack[-1][0] + q[0], stack[-1][1] + q[1])
        if tag == b'txt1':
            nm = b[p + 12:p + 28].split(b'\0')[0].decode('latin1')
            w, h = struct.unpack_from('<ff', b, p + 0x44)
            alloc, used, _, font = struct.unpack_from('<HHHH', b, p + 0x4C)
            off = struct.unpack_from('<I', b, p + 0x58)[0]
            s = b[p + off:p + off + used].decode('utf-16le').rstrip('\0')
            out.append((nm,) + last + (w, h, alloc, used, font, struct.unpack_from('<ff', b, p + 0x64), s))
    return out


def set_panes(b, new):
    """new: {pane index: (text, font width scale)}"""
    o, i, head = bytearray(), 0, struct.unpack_from('<H', b, 6)[0]
    for p, tag, ln in sections(b):
        s = bytearray(b[p:p + ln])
        if tag == b'txt1':
            if i in new:
                text, scale = new[i]
                off = struct.unpack_from('<I', s, 0x58)[0]
                assert off == 0x74, off
                raw = text.encode('utf-16le') + (b'\0\0' if text else b'')
                struct.pack_into('<HH', s, 0x4C, len(raw), len(raw))
                struct.pack_into('<f', s, 0x64, struct.unpack_from('<f', s, 0x64)[0] * scale)
                s = s[:off] + raw
                while len(s) % 4:
                    s.append(0)
                struct.pack_into('<I', s, 4, len(s))
            i += 1
        o += s
    h = bytearray(b[:head])
    struct.pack_into('<I', h, 12, head + len(o))
    return bytes(h + o)


# Pages are joined back into paragraphs by position and pane number; panes are
# (sub page, pane index) + panes() tuple.
BUL='●◆※■❶❷❸❹❺❻❼【】-・ \u3000\n'
NOHEAD=('迷宮マップ','開けます。','追加コンテンツの購入(有料)','祝祭日を除く)','アトラス・ユーザーサポート')
bad=lambda u: not u[-1].strip(BUL) or u[-1].strip() in NOHEAD
def heads(ps):
    h=set()
    for b in ps:
        if b[-1].strip(BUL) or not b[-1].strip(): continue
        c=[u for u in ps if u[0]==b[0] and u is not b and u[-1].strip(BUL) and abs(u[4]-b[4])<b[10][1]*.5 and b[3]<u[3]<b[3]+60]
        if c: u=min(c,key=lambda u:u[3]);h.add((u[0],u[1]))
    return h
def paras(ps):
    H=heads(ps)
    used=set();out=[]
    key=lambda t:(t[0],t[1])
    num=lambda t:int((re.search(r'(\d+)$',t[2]) or [0,'9999'])[1])
    subs=sorted({t[0] for t in ps if t[0].isdigit()},key=int)
    def nxt(t):
        lh=t[10][1];c=[]
        for u in ps:
            if key(u) in used or abs(u[10][1]-lh)>=1.5 or abs(u[3]-t[3])>20: continue
            if u[0]==t[0] and abs((t[4]-u[4])-lh)<=lh*0.45: c.append((abs(num(u)-num(t)-1),0,u))
            elif t[0] in subs and u[0] in subs and int(u[0])==int(t[0])+1 and u[4]>-lh*1.5: c.append((abs(num(u)-num(t)-1),1,u))
        if c:
            m=min(c,key=lambda v:(v[0],v[1]))
            return m[2]
    order=sorted(ps,key=lambda t:(0 if t[0].isdigit() else 1,int(t[0]) if t[0].isdigit() else 0,t[0],num(t)))
    # strongest links first: number+1 and geometrically below
    byk={key(t):t for t in ps};link={};tgt=set()
    cand=[];stop=set()
    for t in ps:
        if not t[-1].endswith('\n'): continue
        lh=t[10][1]
        if any(key(u) in H and abs(u[3]-t[3])<=20 and ((u[0]==t[0] and abs((t[4]-u[4])-lh)<=lh*0.45) or (t[0] in subs and u[0] in subs and int(u[0])==int(t[0])+1 and u[4]>-lh*1.5 and 0<num(u)-num(t)<=6)) for u in ps): stop.add(key(t)); continue
        for u in ps:
            if u is t or bad(u) or key(u) in H or bad(t) or abs(u[10][1]-lh)>=1.5 or abs(u[3]-t[3])>20: continue
            if u[0]==t[0] and abs((t[4]-u[4])-lh)<=lh*0.45: g=0
            elif t[0] in subs and u[0] in subs and int(u[0])==int(t[0])+1 and u[4]>-lh*1.5: g=1
            else: continue
            d=num(u)-num(t)
            if t[-1].rstrip().endswith(('。',')','行為。')) and not 0<d<=8: continue
            cand.append((abs(d-1)+(50 if d<0 else 0),g,abs(u[3]-t[3]),key(t),key(u)))
    for c in sorted(cand):
        if c[3] in link or c[4] in tgt: continue
        link[c[3]]=c[4];tgt.add(c[4])
    for t in order:
        if not t[-1].endswith('\n') or key(t) in link: continue
        if bad(t) or key(t) in stop or t[-1].rstrip().endswith('。'): continue
        c=[u for u in ps if not bad(u) and key(u) not in H and key(u) not in tgt and u is not t and abs(u[10][1]-t[10][1])<1.5 and abs(u[3]-t[3])<=30 and 0<num(u)-num(t)<=60 and not (t[0] in subs and u[0] in subs and int(u[0])<int(t[0])) and u[-1].strip() and u[-1][0] not in '●◆≫※■-・']
        if c:
            u=min(c,key=lambda u:num(u)-num(t));link[key(t)]=key(u);tgt.add(key(u))
    for t in order:
        if key(t) in tgt: continue
        cur=[t]
        while key(cur[-1]) in link: cur.append(byk[link[key(cur[-1])]])
        out.append(cur)
    return [p for p in out if ''.join(x[-1] for x in p).strip()]
def join(q): return ''.join(x[-1].replace('\n','') for x in q)


def pages(d):
    r = {}
    for f in d.files:
        m = re.search(r'Page_(\d+)_(?:large|small)_(\w+)\.bclyt$', f[1])
        if m:
            for i, t in enumerate(panes(f[2])):
                r.setdefault(m.group(1), []).append((m.group(2), i) + t)
    return r


# ---- English layout ----------------------------------------------------------------
# The manual is drawn with the console's system font, which is not in the game. Widths are
# estimated from Arial plus 10%; a full-width character is as wide as the pane's font width.
FULL = '\u25cf\u25c6\u226b\u25a0\u203b\u2776\u2777\u2778\u2779\u277a\u277b\u277c'
_font = None


def width(s):
    global _font
    if _font is None:
        from PIL import ImageFont
        _font = ImageFont.truetype('arial.ttf', 1000)
    return sum(1.0 if c in FULL or '\ue000' <= c <= '\uf8ff' else _font.getlength(c) / 1000 * 1.1 for c in s)


def flow(text, room, fw):
    """Wrap text into lines of the given widths; None if it does not fit."""
    out = []
    for part in text.split(' // '):
        cur = None
        for word in part.split(' '):
            t = word if cur is None else cur + ' ' + word
            if len(out) >= len(room):
                return None
            if width(t) * fw <= room[len(out)]:
                cur = t
                continue
            if cur is None:
                return None
            out.append(cur)
            if len(out) >= len(room) or width(word) * fw > room[len(out)]:
                return None
            cur = word
        out.append(cur)
    return out if len(out) <= len(room) else None


def fit(text, q):
    for k in range(100, 49, -2):
        r = flow(text, [min(x[5], 332 - max(0, x[3])) for x in q], q[0][10][0] * k / 100)
        if r is not None:
            return r + [''] * (len(q) - len(r)), k / 100
    return None, 0


def load_text():
    with open(os.path.join(ROOT, 'work/translation/en/manual.json'), encoding='utf-8') as f:
        return {(e['page'], e['jp']): e['en'] for e in json.load(f)}


JP = re.compile('[\u3041-\u3096\u30a1-\u30fa\u4e00-\u9fff]')


def translate(inner):
    tr, problems, squeezed, n = load_text(), [], [], 0
    for size in ('large', 'small'):
        d = inner['JPN_ja_%s.arc' % size]
        edits = {}
        for page, ps in pages(d).items():
            for q in paras(ps):
                jp = join(q)
                en = tr.get((int(page), jp))
                if en is None:
                    if JP.search(jp):
                        problems.append('no translation: %s %s %s' % (size, page, jp))
                    continue
                lines, k = fit(en, q)
                if lines is None:
                    problems.append('too long: %s %s %d lines: %s' % (size, page, len(q), en))
                    continue
                if k < 0.7:
                    squeezed.append('%d%% %s %s: %s' % (k * 100, size, page, en))
                for x, line in zip(q, lines):
                    edits.setdefault((page, x[0]), {})[x[1]] = (line + ('\n' if x[-1].endswith('\n') else ''), k)
                n += 1
        for f in d.files:
            m = re.search(r'Page_(\d+)_(?:large|small)_(\w+)\.bclyt$', f[1])
            if m and m.groups() in edits:
                f[2] = set_panes(f[2], edits[m.groups()])
    d = inner['JPN_ja_index.arc']
    for f in d.files:
        if f[1].endswith('Index.bclyt'):
            e = {}
            for i, t in enumerate(panes(f[2])):
                if t[-1] in INDEX:
                    e[i] = (INDEX[t[-1]], min(1, t[3] * 1.3 / (width(INDEX[t[-1]]) * t[8][0])))
                elif JP.search(t[-1]):
                    problems.append('no translation: index %s' % t[-1])
            f[2] = set_panes(f[2], e)
            n += len(e)
    for f in inner['BcmaInfo.arc'].files:
        if f[1].endswith('.bclyt'):
            f[2] = set_panes(f[2], {i: ('English', 1) for i, x in enumerate(panes(f[2])) if x[-1] == '日本語'})
    return n, problems, squeezed

INDEX = {
    'ご使用になる前に': 'Before You Begin', 'ユーザーコンテンツについて': 'About User Content',
    'インターネットでできること': 'Internet Features', '保護者の方へ': 'For Parents',
    'ストーリー': 'Story', 'ゲームの始め方': 'Starting the Game',
    'ゲームのセーブと中断': 'Saving & Suspending', '基本操作方法': 'Basic Controls',
    'ゲームの流れ': 'How the Game Works', '施設ガイド': 'Facility Guide',
    '冒険者の管理について': 'Managing Explorers', 'キャラクターの職業': 'Character Classes',
    'アクション': 'Actions', 'キャンプメニュー': 'Camp Menu', 'パラメータの見方': 'Reading Parameters',
    'アイテム活用法': 'Using Items', 'ダンジョンの探索': 'Exploring Dungeons',
    'D.O.Eと砦': 'D.O.E.s and Forts', '救助': 'Rescue', 'ギルドカードについて': 'About Guild Cards',
    '追加コンテンツ（有料）': 'Add-On Content (Paid)', 'お問い合わせ先': 'Contact',
    '準備する': 'Getting Ready', 'はじめに': 'Introduction', '遊び方': 'How to Play',
    '通信・ＱＲコード': 'Communication & QR', '困ったときは': 'Troubleshooting'}


def listing(b):
    out = {}
    for _, nm, data, _ in Darc(b).files:
        if data[:1] in (b'\x10', b'\x11') and nm.endswith('.arc'):
            out.update({nm + '/' + x[1]: x[2] for x in Darc(unlz(data)).files})
        else:
            out[nm] = data
    return out


def cmd_roundtrip():
    with open(SRC, 'rb') as f:
        src = f.read()
    top, inner = load()
    print('uncompressed parts rebuilt byte-identical:',
          {k: d.build() == d.raw for k, d in inner.items()}, 'outer:', top.build() == src)
    b = store(top, inner, set(inner))
    print('recompressed: %d -> %d bytes, contents equal: %s' % (len(src), len(b), listing(b) == listing(src)))


# ---- content 1 and CIA -------------------------------------------------------------
def pad(b, a):
    return b + bytes(-len(b) % a)


def hashes(b, size=0x1000):
    b = pad(b, size)
    return b''.join(hashlib.sha256(b[i:i + size]).digest() for i in range(0, len(b), size))


def build_ncch(src, bcma):
    """Replace the only RomFS file of content 1 and redo every hash above it."""
    h = bytearray(src[:0x200])
    rom = struct.unpack_from('<I', h, 0x1B0)[0] * 0x200
    l3 = rom + 0x1000
    v = struct.unpack_from('<10I', src, l3)
    meta, data = v[7], v[9]
    off = struct.unpack_from('<Q', src, l3 + meta + 8)[0]
    assert v[8] == 32 + 24 and off == 0, 'content 1 holds more than one file'
    body = bytearray(src[l3:l3 + data])
    struct.pack_into('<Q', body, meta + 16, len(bcma))
    body = bytes(body) + bcma
    l2 = hashes(body)
    l1 = hashes(l2)
    master = hashes(l1)
    ivfc = bytearray(src[rom:rom + 0x60])
    l2_off = len(pad(l1, 0x1000))
    l3_off = l2_off + len(pad(l2, 0x1000))
    struct.pack_into('<I', ivfc, 8, len(master))
    struct.pack_into('<Q', ivfc, 0x14, len(l1))
    struct.pack_into('<QQ', ivfc, 0x24, l2_off, len(l2))
    struct.pack_into('<QQ', ivfc, 0x3C, l3_off, len(body))
    romfs = pad(bytes(ivfc) + master, 0x1000) + pad(body, 0x1000) + pad(l1, 0x1000) + pad(l2, 0x1000)
    struct.pack_into('<I', h, 0x1B4, len(romfs) // 0x200)
    hs = struct.unpack_from('<I', h, 0x1B8)[0] * 0x200
    h[0x1E0:0x200] = hashlib.sha256(romfs[:hs]).digest()
    struct.pack_into('<I', h, 0x104, (rom + len(romfs)) // 0x200)
    return bytes(h) + src[0x200:rom] + romfs


def build_cia(ncch, dst):
    """Copy the source CIA with a new content 1. The TMD signature no longer matches."""
    al = lambda x: (x + 63) & ~63
    with open(CIA, 'rb') as f:
        head = bytearray(f.read(0x2020))
        hs, _, _, cert, tik, tmd_n, meta_n, total = struct.unpack_from('<IHHIIIIQ', head, 0)
        tmd_at = al(al(al(hs) + cert) + tik)
        start = al(tmd_at + tmd_n)
        f.seek(0)
        front = bytearray(f.read(start))
        t = tmd_at + 4 + 0x13C                     # RSA-2048 signature block
        count = struct.unpack_from('>H', front, t + 0x9E)[0]
        rec = t + 0xC4 + 0x24 * 64
        assert struct.unpack_from('>I', front, tmd_at)[0] == 0x10004 and count == 2
        c1 = rec + 0x30
        assert struct.unpack_from('>H', front, c1 + 4)[0] == 1
        size0 = struct.unpack_from('>Q', front, rec + 8)[0]
        size1 = struct.unpack_from('>Q', front, c1 + 8)[0]
        recs = lambda: bytes(front[rec:rec + 0x30 * count])
        info = t + 0xC4
        assert bytes(front[info + 4:info + 0x24]) == hashlib.sha256(recs()).digest()
        assert bytes(front[t + 0xA4:t + 0xC4]) == hashlib.sha256(front[info:rec]).digest()
        assert size0 + size1 == total
        front[c1 + 8:c1 + 16] = struct.pack('>Q', len(ncch))
        front[c1 + 16:c1 + 48] = hashlib.sha256(ncch).digest()
        front[info + 4:info + 0x24] = hashlib.sha256(recs()).digest()
        front[t + 0xA4:t + 0xC4] = hashlib.sha256(front[info:rec]).digest()
        struct.pack_into('<Q', front, 0x18, size0 + len(ncch))
        f.seek(al(start + total))
        meta = f.read(meta_n)
        with open(dst, 'wb') as o:
            o.write(front)
            f.seek(start)
            left = size0
            while left:
                b = f.read(min(left, 1 << 24))
                o.write(b)
                left -= len(b)
            o.write(ncch)
            o.write(bytes(al(o.tell()) - o.tell()))
            o.write(meta)


def cmd_build(version, *opt):
    out = os.path.join(ROOT, 'work/output/EMD2-English-%s/manual' % version)
    if not os.path.isdir(os.path.dirname(out)):
        sys.exit('run tools/build.py build %s first' % version)
    top, inner = load()
    n, problems, _ = translate(inner)
    if problems:
        sys.exit('\n'.join(problems))
    import manualimg
    print(manualimg.apply(inner), 'screenshots relabelled')
    b = store(top, inner, {'BcmaInfo.arc', 'JPN_ja_index.arc', 'JPN_ja_large.arc', 'JPN_ja_small.arc',
                           'JPN_ja_texture.arc'})
    left = [t[-1] for k, d in listing(b).items() if k.endswith('.bclyt') for t in panes(d) if JP.search(t[-1])]
    if left:
        sys.exit('Japanese left: %s' % left)
    with open(NCCH, 'rb') as f:
        src = f.read()
    with open(SRC, 'rb') as f:
        same = build_ncch(src, f.read()) == src
    print('unchanged manual rebuilds content 1 byte-identical:', same)
    if not same:
        sys.exit('stopped')
    ncch = build_ncch(src, b)
    os.makedirs(out, exist_ok=True)
    for name, data in (('Manual.bcma', b), ('content1.en.ncch', ncch)):
        with open(os.path.join(out, name), 'wb') as f:
            f.write(data)
    print('%d paragraphs, manual %d bytes, content 1 %d bytes' % (n, len(b), len(ncch)))
    if 'nocia' not in opt:
        build_cia(ncch, os.path.join(out, 'EMD2-with-English-manual-%s.cia' % version))
        print('CIA written')


def cmd_preview(page, out, size='large'):
    from PIL import Image, ImageDraw, ImageFont
    _, inner = load()
    translate(inner)
    ps = [p for p in pages(inner['JPN_ja_%s.arc' % size])['%03d' % int(page)] if p[0].isdigit()]
    subs = sorted({p[0] for p in ps}, key=int)
    img = Image.new('RGB', (330 * len(subs), 1250 if size == 'small' else 520), 'white')
    dr = ImageDraw.Draw(img)
    for p in ps:
        x0, s = 330 * subs.index(p[0]), p[-1].rstrip('\n')
        dr.rectangle([x0 + p[3], -p[4], x0 + p[3] + p[5], -p[4] + p[10][1]], outline='#dde')
        f = ImageFont.truetype('arial.ttf', int(p[10][1] * .85))
        x = x0 + p[3]
        for c in s:
            w = width(c) * p[10][0]
            dr.text((x, -p[4] + 1), '#' if '\ue000' <= c <= '\uf8ff' else c, fill='black', font=f)
            x += w
    img.save(out)


def cmd_check():
    _, inner = load()
    n, problems, squeezed = translate(inner)
    print(n, 'paragraphs placed')
    print('\n'.join(problems + squeezed))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cmds = {'roundtrip': cmd_roundtrip, 'check': cmd_check, 'build': cmd_build, 'preview': cmd_preview}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
