#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""review.py - read drafts against the source and apply corrections.

  python tools/review.py dump REGEX OUT.txt     source and English side by side, in file order,
                                                 for text files matching REGEX (local file only)
  python tools/review.py fix FIXES.txt          lines "NUMBER|old text|new text" ("/" = line break)
  python tools/review.py mark REGEX             mark those files' drafts as reviewed
  python tools/review.py rewrap GROUPS          move words that stick out of the box to the next line
  python tools/review.py markrange FIRST LAST   mark drafts by entry number, both ends included

NUMBER is the entry's place in units.json order, shown by dump. A fix may not add, drop or
reorder control codes. Lines that grow past the box are listed so they can be re-wrapped.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, msg

WIDTH = build.WRAP_PX


def show(t):
    return re.sub(r'\{[^}]*\}', lambda m: '^' if m.group(0) == '{EB00}' else '', t).replace('\n', '/')


def pick(rx, units):
    seen = []
    for name, m in build.records():
        if re.search(rx, name):
            for s in m.strings:
                jp = build.split(msg.decode(s['units']))[1]
                if units.get(jp, {}).get('status') in ('draft', 'reviewed') and jp not in seen:
                    seen.append(jp)
                    yield name, jp


def dump(rx, out):
    units = build.load(build.UNITS, {})
    num = {k: i for i, k in enumerate(units)}
    last, n = '', 0
    with open(out, 'w', encoding='utf-8') as f:
        for name, jp in pick(rx, units):
            if name != last:
                f.write('## %s\n' % name)
                last = name
            f.write('%d %s\n  %s\n' % (num[jp], show(jp), show(units[jp]['en'])))
            n += 1
    print(n, 'entries')


def fix(path):
    units = build.load(build.UNITS, {})
    keys = list(units)
    w = build.widths()
    done, bad = 0, []
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line or line.startswith('#'):
            continue
        n, old, new = line.split('|')
        u = units[keys[int(n)]]
        old, new = old.replace('/', '\n'), new.replace('/', '\n')
        # let a line break in OLD/NEW match the break plus its {C200} lead
        lead = '\n{C200}' if '\n{C200}' in u['en'] else '\n'
        old, new = old.replace('\n', lead), new.replace('\n', lead)
        if u['en'].count(old) != 1:
            bad.append('%s: %d matches for %r' % (n, u['en'].count(old), old))
            continue
        en = u['en'].replace(old, new)
        if '\n' in old and old.count('\n') != new.count('\n') and lead != '\n':
            pass
        if [t for t in build.tokens(en) if t != '{C200}'] != [t for t in build.tokens(u['en']) if t != '{C200}']:
            bad.append('%s: control codes changed' % n)
            continue
        u['en'] = en
        done += 1
        for l in en.split('\n'):
            if build.measure(l, w) > WIDTH:
                bad.append('%s: too wide: %s' % (n, show(l)))
    build.save(build.UNITS, units)
    print(done, 'fixed')
    print('\n'.join(bad))


def rewrap(groups):
    """move the words that stick out of the dialogue box to the next line; list what needs a rewrite"""
    units = build.load(build.UNITS, {})
    w = build.widths()
    n, left = 0, []
    for i, (jp, u) in enumerate(units.items()):
        if u['group'] not in groups.split(',') or u['status'] == 'keep' or not u['en']:
            continue
        lines = u['en'].split('\n')
        if max(build.measure(l, w) for l in lines) <= WIDTH:
            continue
        lead = '{C200}' if all(l.startswith('{C200}') for l in lines) else ''
        lines = [l[len(lead):] for l in lines]
        limit, j = max(build.MAX_LINES, len(lines)), 0
        while j < len(lines):
            over = []
            while build.measure(lines[j], w) > WIDTH and ' ' in lines[j]:
                lines[j], word = lines[j].rsplit(' ', 1)
                over.insert(0, word)
            if over:
                if j + 1 == len(lines):
                    lines.append(' '.join(over))
                else:
                    lines[j + 1] = ' '.join(over) + ' ' + lines[j + 1]
            j += 1
        en = '\n'.join(lead + l for l in lines)
        if len(lines) > limit or re.search(r'\{[^}]*$', en.replace('\n', '')):
            left.append('%d|%s' % (i, show(u['en'])))
            continue
        u['en'] = en
        n += 1
    build.save(build.UNITS, units)
    print(n, 're-wrapped,', len(left), 'need shorter text')
    print('\n'.join(left))


def mark(rx):
    units = build.load(build.UNITS, {})
    n = 0
    for _, jp in list(pick(rx, units)):
        n += units[jp]['status'] == 'draft'
        units[jp]['status'] = 'reviewed'
    build.save(build.UNITS, units)
    print(n, 'marked reviewed')


def markrange(first, last):
    units = build.load(build.UNITS, {})
    n = 0
    for u in list(units.values())[int(first):int(last) + 1]:
        if u['status'] == 'draft':
            u['status'] = 'reviewed'
            n += 1
    build.save(build.UNITS, units)
    print(n, 'marked reviewed')


if __name__ == '__main__':
    c = {'dump': dump, 'fix': fix, 'mark': mark, 'rewrap': rewrap, 'markrange': markrange}
    if len(sys.argv) < 3 or sys.argv[1] not in c:
        sys.exit(__doc__)
    c[sys.argv[1]](*sys.argv[2:])
