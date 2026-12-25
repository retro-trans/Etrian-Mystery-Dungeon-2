#!/usr/bin/env python3
"""squeeze.py - make long monster and effect names fit where the game copies only 10 characters.

  python tools/squeeze.py      list the letter groups and the names that use them

The battle log, the status header and the effect window cut a name after 10 characters (an icon
counts as one). Groups of 2 to 5 letters are drawn as one glyph each, in the slots of rare kanji
that no text of the game uses, so the full name counts as 10 or less. build.py applies this to
the name table of common.bin only; fontfix.py draws the glyphs in blank space of the font sheets.
"""
import collections, functools, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, msg

FIRST, EFFECTS, LAST, LIMIT = 2385, 2684, 2904, 10   # places in the order table of common.bin
ROW = 128                                            # width of a line in the effect list (sy12)
LONGEST = 5


def segments(text, groups):
    """fewest pieces: list of single characters and groups"""
    best = [(0, [])]
    for i in range(1, len(text) + 1):
        c = [(best[i - 1][0] + 1, best[i - 1][1] + [text[i - 1]])]
        for n in range(2, min(LONGEST, i) + 1):
            if text[i - n:i] in groups:
                c.append((best[i - n][0] + 1, best[i - n][1] + [text[i - n:i]]))
        best.append(min(c, key=lambda x: x[0]))
    return best[-1][1]


@functools.lru_cache(None)
def free():
    """kanji of both fonts that are in no text, original or English; HT and SP of fontfix.py are taken"""
    import fontfix
    used = set(fontfix.HT + fontfix.SP)
    for _, f in build.records():
        for s in f.strings:
            used |= set(msg.TOKEN.sub('', msg.decode(s['units'])))
    for v in build.load(build.UNITS, {}).values():
        used |= set(v['en'])
    both = set.intersection(*[set(fontfix.entries(open(os.path.join(fontfix.FONT, f + '.dic'), 'rb').read()))
                              for f in ('sy12', 'sy16')])
    return [chr(c) for c in sorted(both) if 0x4e00 <= c < 0xa000 and chr(c) not in used]


@functools.lru_cache(None)
def plan():
    """({group: kanji}, {hash: name for the build}, [(name, pieces)])"""
    units, over = build.load(build.UNITS, {}), build.load(build.OVER, {})
    m = dict(build.records())['common']
    w = build.widths('sy12')
    todo = {}
    for i in range(FIRST, LAST + 1):
        s = m.strings[m.order[i]]
        pre, jp = build.split(msg.decode(s['units']))
        en = units.get(jp, {}).get('en', '')
        plain = msg.TOKEN.sub('', en)
        if not plain or re.match(r'Spare|Demon King skill|.*\(for D', plain):
            continue
        if i >= EFFECTS and build.measure(plain, w) > ROW:
            continue                                 # keeps its short name from effects.py
        room = LIMIT - len(msg.TOKEN.findall(pre + en))
        if len(plain) > room:
            todo[s['hash']] = (en, plain, room, i)
    slots, groups = free(), []

    def fill(names):
        names = sorted({(p, r) for p, r in names})
        while len(groups) < len(slots):
            short = [(p, r, len(segments(p, groups))) for p, r in names]
            short = [x for x in short if x[2] > x[1]]
            if not short:
                return
            gain = collections.Counter()
            for p, r, n in short:
                for g in {p[a:a + k] for k in range(2, LONGEST + 1) for a in range(len(p) - k + 1)}:
                    if g not in groups and g == g.strip():
                        gain[g] += min(n - r, n - len(segments(p, groups + [g])))
            groups.append(min(gain, key=lambda g: (-gain[g], len(g), g)))
    fill([(p, r) for _, p, r, i in todo.values() if i < EFFECTS])
    fill([(p, r) for _, p, r, i in todo.values() if i >= EFFECTS])
    code = dict(zip(groups, slots))
    out, shown = {}, []
    for h, (en, p, r, i) in todo.items():
        seg = segments(p, groups)
        if len(seg) <= r:
            out[h] = en.replace(p, ''.join(code.get(x, x) for x in seg))
            shown.append((p, seg))
        else:
            assert i >= EFFECTS or 'common/%08X' % h in over, p
    return code, out, shown


if __name__ == '__main__':
    code, out, shown = plan()
    print(len(free()), 'free glyphs,', len(code), 'groups,', len(out), 'names')
    print(' '.join('[%s]' % g for g in code))
    for p, seg in shown:
        print(len(seg), '|'.join(seg))
