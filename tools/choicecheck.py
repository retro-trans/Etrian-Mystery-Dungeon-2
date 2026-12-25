#!/usr/bin/env python3
"""choicecheck.py - list answers of script questions (SelectStart / SelectChain) that are too wide for one line (340 px)"""
import glob, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'tools/playtest_mods')]
import build, lua51, msg

LIMIT = 340


def functions(f):
    yield f
    for p in f['p']:
        yield from functions(p)


def choices():
    """{(file, japanese): scripts}"""
    text, out = {}, {}
    for n, f in build.records():
        for s in f.strings:
            text.setdefault(s['hash'] & 0xffffffff, (n, msg.decode(s['units'])))
    for p in glob.glob(os.path.join(ROOT, 'work/source/content0/romfs/script/**/*.lua'), recursive=True):
        with open(p, 'rb') as h:
            f, _ = lua51.load(h.read())
        for g in functions(f):
            k, regs = [x[1] if isinstance(x, tuple) else x for x in g['k']], {}
            for c in g['code']:
                op, a, cc = c & 63, c >> 6 & 255, c >> 14 & 511
                if op in (1, 5):                                   # LOADK, GETGLOBAL
                    regs[a] = k[c >> 14]
                elif op in (6, 11) and cc >= 256:                  # GETTABLE, SELF with a constant name
                    regs[a] = k[cc - 256]
                elif op == 28:                                     # CALL
                    fn = regs.get(a)
                    if isinstance(fn, bytes) and fn.startswith((b'SelectStart', b'SelectChain')):
                        for r in range(a + 1, a + (c >> 23)):
                            v = regs.get(r)
                            if isinstance(v, (int, float)) and int(v) & 0xffffffff in text:
                                out.setdefault(text[int(v) & 0xffffffff], set()).add(os.path.basename(p))
                    regs = {r: v for r, v in regs.items() if r <= a}   # a call uses up its arguments
    return out


def main():
    u, w, bad, all_ = build.load(build.UNITS, {}), build.widths('sy16'), 0, choices()
    for (n, j), where in sorted(all_.items()):
        _, jp = build.split(j)
        en = u.get(jp, {}).get('en') or jp
        x = max(build.measure(l, w) for l in en.split('\n'))
        if x > LIMIT or '\n' in en or '-v' in sys.argv:
            bad += x > LIMIT or '\n' in en
            print(x, n, sorted(where), u.get(jp, {}).get('where'), repr(en))
    print(len(all_), 'answers,', bad, 'too wide')
    return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
