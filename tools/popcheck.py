#!/usr/bin/env python3
"""popcheck.py - list popup lines wider than their box (limits measured on screen with ruler text).

Popups with a height code ({C615:0016} one line, {C60B:000C} two, {C602:0003} three), {F288:} or a
doubled {C200} count as the small box: 262 px (seen to clip from about 270). Some of them use a box
that holds 351 px; when the Japanese itself is wider than 266 px, or the popup is in SEEN, it does.
{F27B:} boxes are on the lower screen: 285 px. Screen narration of 366 px has the whole screen. {F...} values count as 3 digits.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build

SMALL, LARGE, LOWER = 262, 366, 285
SEEN = 'A new labyrinth is open!',


def main():
    w, bad, n = build.widths('sy16'), 0, 0
    wide = lambda s: max(build.measure(re.sub(r'\{[^}]*\}', '', l), w) for l in s.split('\n'))
    for jp, v in build.load(build.UNITS, {}).items():
        e = v['en']
        if '{C200}' not in e:
            continue
        small = re.search(r'\{F288:|\{C6(?:02:0003|0B:000C|15:0016)\}|\{C200\}\{C200\}', e)
        if small and not e.count('{C200}{C200}') and '{F288' not in e:
            small = wide(jp) <= 266 and not any(s in e for s in SEEN)
        limit = SMALL if small else LARGE
        if '{F27B:' in e:                                                # box on the lower screen
            limit = LOWER
        for line in re.split(r"\n|\{EE00\}", e):
            t = re.sub(r'\{F(?!2)[^}]*\}', '000', line)
            x = build.measure(re.sub(r'\{[^}]*\}', '', t), w)
            n += 1
            if x > limit:
                bad += 1
                print(x, '>', limit, v['where'], line)
    print(n, 'popup lines,', bad, 'too wide')
    return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
