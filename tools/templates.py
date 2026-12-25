#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""templates.py - translate texts that differ only in numbers or elements once per pattern.

  show FILE [FIRST LAST]    print one line per untranslated pattern: seq (xCOUNT)|text
  import FILE TEXTFILE      read 'seq|English' lines, fill every text that has the same pattern

In English, <1> <2> ... are the numbers, <E1> ... the elements (fire/ice/volt),
<P1> ... the physical types (cut/stab/bash) and <L1> ... the Link skills, in the
order they appear in the Japanese. '#' lines are passed on to menu.py.
"""
import collections, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, menu

WORDS = {'炎': ('E', 'fire'), '氷': ('E', 'ice'), '雷': ('E', 'volt'),
         '斬': ('P', 'cut'), '突': ('P', 'stab'), '壊': ('P', 'bash'),
         'リンクフレイム': ('L', 'Blazing Link'), 'リンクフリーズ': ('L', 'Freezing Link'),
         'リンクサンダー': ('L', 'Electric Link')}
TOK = re.compile(r'\{[^}]*\}|[０-９0-9]+|リンク(?:フレイム|フリーズ|サンダー)|[炎氷雷]|(?:斬|壊|突(?!剣))')


def pattern(jp):
    vals = collections.defaultdict(list)

    def f(m):
        t = m.group()
        if t[0] == '{':
            return t
        k, v = WORDS.get(t) or ('', str(int(t)))
        vals[k].append(v)
        return '<%s>' % k
    return TOK.sub(f, jp), vals


def fill(en, vals):
    en = re.sub(r'<([EPL]?)(\d)>', lambda m: vals[m.group(1)][int(m.group(2)) - 1], en)
    en = re.sub(r'(?<![\d.])1 (turn|tile|time|stage|shot|hit)s\b', r'1 \1', en)
    en = re.sub(r'\ba (?=ice\b)', 'an ', en)
    return re.sub(r'(^|\\n|[.!?] )([a-z])', lambda m: m.group(1) + m.group(2).upper(), en)


def cmd_show(name, a=0, b=10**6):
    units = build.load(build.UNITS, {})
    first, count, seen = {}, collections.Counter(), set()
    for q, jp in enumerate(menu.items(name)):
        if units[jp]['status'] == 'todo' and int(a) <= q <= int(b) and jp not in seen:
            seen.add(jp)
            p = pattern(jp)[0]
            first.setdefault(p, (q, jp))
            count[p] += 1
    for p, (q, jp) in first.items():
        print('%d%s|%s' % (q, ' x%d' % count[p] if count[p] > 1 else '', menu.bare(jp)))


def cmd_import(name, path):
    texts = menu.items(name)
    units = build.load(build.UNITS, {})
    group = collections.defaultdict(dict)
    for q, jp in enumerate(texts):
        if units[jp]['status'] in ('todo', 'draft'):
            group[pattern(jp)[0]].setdefault(jp, q)
    out = []
    for l in open(path, encoding='utf-8'):
        l = l.rstrip('\n')
        if not l or l[0] == '#':
            out.append(l)
            continue
        q, en = l.split('|', 1)
        jp0 = texts[int(q)]
        for jp, k in group[pattern(jp0)[0]].items():
            if jp == jp0 or units[jp]['status'] == 'todo':
                out.append('%d|%s' % (k, fill(en, pattern(jp)[1])))
    f = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8')
    f.write('\n'.join(out) + '\n')
    f.close()
    menu.cmd_import(name, f.name)
    os.remove(f.name)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    c = {'show': cmd_show, 'import': cmd_import}
    if len(sys.argv) < 3 or sys.argv[1] not in c:
        sys.exit(__doc__)
    c[sys.argv[1]](*sys.argv[2:])
