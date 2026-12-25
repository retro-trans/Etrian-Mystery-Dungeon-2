#!/usr/bin/env python3
"""spacing.py - work out even letter spacing for the small font (sy12).

  python tools/spacing.py [TARGET]     print the side gaps to paste into fontfix.py (GAPS)

For each pair of letters the white area between their shapes is measured row by row. Every letter
gets one left and one right gap (whole pixels), chosen so that the white area is as equal as
possible over the pairs in the English text, and so that no two letters touch.
"""
import collections, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, fontfix, msg

CAP = 3.0                                        # white deeper than this does not count


def pairs():
    n = collections.Counter()
    for v in build.load(build.UNITS, {}).values():
        for w in re.findall('[A-Za-z]+', msg.TOKEN.sub(' ', v['en'])):
            n.update(zip(w, w[1:]))
    return n


def main(target):
    g = fontfix.shapes()                         # letter -> coverage 0..1, rows on a common baseline
    n = pairs()
    pr = {}
    for c, m in g.items():
        solid = m > .4
        rows = solid.any(1)
        # white between the edge of the ink box and the ink, per row
        w = m.shape[1]
        l = np.where(rows, solid.argmax(1), 9)
        r = np.where(rows, solid[:, ::-1].argmax(1), 9)
        pr[c] = (l, r)
    need = {}
    for (a, b), k in n.items():
        ra, lb = pr[a][1], pr[b][0]
        x = np.arange(5, 13)                     # x-height rows
        best = None
        for s in np.arange(0, 4.01, .1):
            white = np.minimum(ra[x], CAP - .5) + np.minimum(lb[x], CAP - .5) + s
            area = np.minimum(white, CAP + 1).mean()
            if best is None or abs(area - target) < best[0]:
                best = (abs(area - target), s)
        near = 1 - min(np.minimum(ra, 20) + np.minimum(lb, 20))        # ink boxes may not touch
        need[a, b] = (k ** .75, max(best[1], near))
    L = {c: 1 for c in g}
    R = {c: 0 for c in g}

    def cost(c):
        t = 0
        for (a, b), (k, s) in need.items():
            if a == c or b == c:
                d = R[a] + L[b] - s
                t += k * (d * d + (4 if R[a] + L[b] < 1 else 0))
        return t
    for _ in range(12):
        moved = 0
        for c in g:
            best = min((cost_at(c, i, j, L, R, cost), abs(i - 1) + abs(j), i, j) for i in (0, 1, 2) for j in (0, 1, 2))
            if (L[c], R[c]) != best[2:]:
                L[c], R[c] = best[2:]
                moved += 1
        if not moved:
            break
    print('GAPS = dict(' + ', '.join("%s='%d%d'" % (c, L[c], R[c]) for c in sorted(g)) + ')')


def cost_at(c, i, j, L, R, cost):
    o = L[c], R[c]
    L[c], R[c] = i, j
    t = cost(c)
    L[c], R[c] = o
    return t


if __name__ == '__main__':
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 2.2)
