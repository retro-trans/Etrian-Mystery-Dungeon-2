#!/usr/bin/env python3
"""menu.py - translate interface text whose lines start with layout codes.

  show FILE [FIRST LAST [GROUP]]   print untranslated strings: seq|text  (layout codes at line starts hidden)
  import FILE TEXTFILE     read 'seq|English' lines, put the layout codes back, check and store
  debug FILE FIRST LAST    mark untranslated strings in a range as debug-only (status 'unused?')

In TEXTFILE a line break is written \\n. A text without \\n is wrapped automatically.
Width limit: the widest Japanese line that uses the same layout codes in the same file
(measured with the game's own glyph widths), so English never needs more room than
Japanese already takes somewhere in the same kind of box.
"""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, msg

LEAD = re.compile(r'^((?:\{(?:C200|C300|C5[0-9A-F]{2}|C6[0-9A-F]{2}|F2[0-9A-F]{2}|D30[0-9A-F])(?::[0-9A-F]+)?\})+)')
PERLINE = ('C504', 'C502', 'C200')          # repeated on every line


def parts(jp):
    """[(lead, rest)] for each line"""
    r = []
    for l in jp.split('\n'):
        m = LEAD.match(l)
        r.append((m.group(1), l[m.end():]) if m else ('', l))
    return r


def sig(jp):
    return re.sub(r':[0-9A-F]+', '', parts(jp)[0][0])


def items(name):
    m = dict(build.records())[name]
    return [build.split(msg.decode(m.strings[i]['units']))[1] for i in m.order]


def width(line, w):
    """widest row; {C700} is a line break inside a string"""
    return max(build.measure(x, w) for x in re.split(r'\{C700\}|\{EE00\}', line))


def limits(texts, w):
    cap = collections.defaultdict(int)
    for t in texts:
        for lead, l in parts(t):
            cap[sig(t)] = max(cap[sig(t)], width(l, w))
    return cap


def own(jp, w):
    return max(width(l, w) for _, l in parts(jp))


def bare(jp):
    return '\\n'.join(l for _, l in parts(jp))


def cmd_show(name, a=0, b=10**6, group=None):
    units = build.load(build.UNITS, {})
    print('#', name)
    seen = set()
    for q, jp in enumerate(items(name)):
        if int(a) <= q <= int(b) and units[jp]['status'] == 'todo' and group in (None, units[jp]['group']):
            t = bare(jp)
            if t not in seen:
                print('%d|%s' % (q, t))
            seen.add(t)


def relead(jp, lines):
    ps = parts(jp)
    leads = [p[0] for p in ps]
    out = []
    for i, l in enumerate(lines):
        lead = leads[i] if i < len(leads) else ''
        if i >= len(leads) and leads[-1]:
            lead = ''.join(t for t in re.findall(r'\{[^}]*\}', leads[-1]) if t[1:5] in PERLINE)
        if i == len(lines) - 1 and i < len(leads) - 1:      # keep one-off codes of dropped lines
            rest = ''.join(leads[i + 1:])
            lead += ''.join(t for t in re.findall(r'\{[^}]*\}', rest) if t[1:5] not in PERLINE)
        out.append(lead + l)
    return '\n'.join(out)


def strip_perline(t):
    c = build.tokens(t)
    for k in list(c):
        if k[:4] in PERLINE:
            del c[k]
    return c


def flow(en, w, room, most):
    """wrap each written line; if that needs too many rows, run the lines together as sentences"""
    save, build.WRAP_PX = build.WRAP_PX, room
    ps = en.split('\\n')
    lines = [x for p in ps for x in build.wrap(p, w, '').split('\n')]
    if len(lines) > most and len(ps) > 1:
        t = ' '.join(p if re.search(r'[.!?"]$', p) else p + '.' for p in ps[:-1]) + ' ' + ps[-1]
        lines = build.wrap(t, w, '').split('\n')
    build.WRAP_PX = save
    return lines


def cmd_import(name, path):
    units, w = build.load(build.UNITS, {}), build.widths()
    texts = items(name)
    cap = limits(texts, w)
    n, bad, fixed, most = 0, 0, None, None
    same = collections.defaultdict(set)
    for t in texts:
        same[bare(t)].add(t)
    for l in open(path, encoding='utf-8'):
        l = l.rstrip('\n')
        if l.startswith('#room'):               # '#room 344' sets the width, '#room' resets it
            fixed = int(l[5:]) if l[5:].strip() else None
        if l.startswith('#rows'):               # '#rows 3' the box holds 3 rows, whatever the Japanese uses
            most = int(l[5:]) if l[5:].strip() else None
        if l.startswith('#font'):               # '#font sy12' measures with another game font
            w = build.widths(l[5:].strip())
            cap = limits(texts, w)
        if not l or l[0] == '#':
            continue
        q, en = l.split('|', 1)
        jp = texts[int(q)]
        room = cap[sig(jp)] if sig(jp) else own(jp, w)
        room = fixed or room
        rows = len(jp.split('\n'))
        brk = jp.count('{C700}')
        if fixed and most:
            lines = flow(en, w, room, most)
            if brk:                             # rows are {C700} breaks inside one string
                lines = ['{C700}'.join(lines + [''] * (brk + 1 - len(lines)))]
        elif '\\n' in en or (rows == 1 and not fixed):
            lines = en.split('\\n')
        else:
            save, build.WRAP_PX = build.WRAP_PX, room
            lines = build.wrap(en, w, '').split('\n')
            build.WRAP_PX = save
        t = relead(jp, lines)
        if strip_perline(t) != strip_perline(jp):
            print('TOKENS %s %s: %s | %s' % (name, q, dict(strip_perline(jp)), en))
            bad += 1
            continue
        px = max(width(x, w) for x in lines)
        if len(lines) > (most or (max(rows, 2) if fixed else rows)):
            print('ROWS   %s %s: %d > %d: %s' % (name, q, len(lines), rows, en))
        if px > max(room, 56 if not sig(jp) else 0) * (1.0 if sig(jp) or rows > 1 else 1.25):
            print('WIDE   %s %s: %d > %d: %s' % (name, q, px, room, en))
        units[jp].update(en=t, status='draft')
        n += 1
        for other in same[bare(jp)] - {jp}:     # same words, other layout codes
            if units[other]['status'] == 'todo':
                units[other].update(en=relead(other, lines), status='draft')
                n += 1
    build.save(build.UNITS, units)
    left = sum(units[t]['status'] == 'todo' for t in texts)
    print('%s: %d stored, %d refused, %d still todo' % (name, n, bad, left))


def cmd_debug(name, a, b):
    units = build.load(build.UNITS, {})
    n = 0
    for jp in items(name)[int(a):int(b) + 1]:
        if units[jp]['status'] == 'todo':
            units[jp]['status'] = 'unused?'
            n += 1
    build.save(build.UNITS, units)
    print(n, 'marked')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    c = {'show': cmd_show, 'import': cmd_import, 'debug': cmd_debug}
    if len(sys.argv) < 3 or sys.argv[1] not in c:
        sys.exit(__doc__)
    c[sys.argv[1]](*sys.argv[2:])
