#!/usr/bin/env python3
"""readings.py - fill the kana sort readings in common.bin from the names they belong to.

The game keeps a kana reading at a fixed distance after each name. In English a name is
its own reading, so every reading gets the English of its name. A reading shared
by several names follows the one that is reviewed. Run again after changing names.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, menu

SPANS = [(7172, 11425, 4255), (13963, 14271, 11593), (14272, 15641, 13273)]  # first, last, distance
RANK = {'glossary': 0, 'reviewed': 1, 'reading': 2, 'draft': 3}  # names that are in use win
sys.stdout.reconfigure(encoding='utf-8')
t = menu.items('common')
u = build.load(build.UNITS, {})
code = re.compile(r'\{[^}]*\}')
votes, gone = {}, []
for a, b, off in SPANS:
    for i in range(a, b + 1):
        r = t[i]
        if not r or code.match(r):
            continue
        name = u[t[i - off]]
        if name['en'] and name['status'] in RANK:
            votes.setdefault(r, []).append((RANK[name['status']], len(votes.get(r, ())), code.sub('', name['en'])))
        else:
            gone.append((i, r, t[i - off], name['status']))
n = 0
for r, v in votes.items():
    if u[r]['status'] in ('todo', 'reading', 'unused?'):
        u[r].update(en=min(v)[2], status='reading')
        n += 1
        if len(set(x[2] for x in v)) > 1 and '-v' in sys.argv:
            print('several', r, min(v)[2])
left = 0
for i, r, base, st in gone:
    if r not in votes and u[r]['status'] == 'todo':
        if st in ('unused?', 'keep'):
            u[r]['status'] = 'unused?'
        else:
            left += 1
            print('no name', i, r, '<-', base, st)
build.save(build.UNITS, u)
print(n, 'readings filled,', left, 'without a name')
