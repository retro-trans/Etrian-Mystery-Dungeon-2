#!/usr/bin/env python3
"""show.py FILE... - print the untranslated strings of message files in story order."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, msg
sys.stdout.reconfigure(encoding='utf-8')
units = build.load(build.UNITS, {})
for name, m in build.records():
    if name in sys.argv[1:]:
        print('#', name)
        for q, i in enumerate(m.order):
            jp = build.split(msg.decode(m.strings[i]['units']))[1]
            if units.get(jp, {}).get('status') == 'todo':
                c = '~' if jp.startswith('{C200}') else ''
                print(q, c + jp.replace('{C200}', '').replace('\n', '/'))
