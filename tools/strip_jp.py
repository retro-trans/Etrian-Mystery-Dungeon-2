#!/usr/bin/env python3
"""strip_jp.py - write English-only copies of the translation that are safe to commit.

  python tools/strip_jp.py

Reads the game's text files and work/translation/en/units.json, and writes
work/translation/en/<file>.en.json: {string id: {"en", "status"}}. No Japanese script text
is written; an entry whose English still holds Japanese stops the run.
The electronic manual's text (manual.json) becomes manual.en.json: {page: [English, ...]}.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, fontfix, msg

# kanji whose slot in the font holds an English glyph are not Japanese text
JP = re.compile('(?![%s%s])[\u3041-\u30ff\u3400-\u9fff]' % (fontfix.HT, fontfix.SP))


def main():
    units = build.load(build.UNITS, {})
    folder = os.path.dirname(build.UNITS)
    files = strings = 0
    for name, m in build.records():
        out = {}
        for s in m.strings:
            u = units.get(build.split(msg.decode(s['units']))[1], {})
            if u.get('en'):
                if JP.search(u['en']):
                    sys.exit('%s/%08X still holds Japanese' % (name, s['hash']))
                out['%08X' % s['hash']] = {'en': u['en'], 'status': u['status']}
        if out:
            with open(os.path.join(folder, name + '.en.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
                f.write('\n')
            files += 1
            strings += len(out)
    manual = {}
    for e in build.load(os.path.join(folder, 'manual.json'), []):
        if JP.search(e['en']):
            sys.exit('manual page %s still holds Japanese' % e['page'])
        manual.setdefault('%02d' % e['page'], []).append(e['en'])
    if manual:
        with open(os.path.join(folder, 'manual.en.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(manual, f, ensure_ascii=False, indent=1)
            f.write('\n')
    print('%d files, %d strings, %d manual entries' % (files, strings, sum(map(len, manual.values()))))


if __name__ == '__main__':
    main()
