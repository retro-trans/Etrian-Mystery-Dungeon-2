#!/usr/bin/env python3
"""build.py - translation database and patch builder.

  seed            create / refresh work/translation/en/units.json from the exported
                  text and fill names from work/glossary (never overwrites a
                  translation that is already there)
  restore         create units.json from the published *.en.json files and your own copy of the
                  game (the Japanese text is read from it); stops if units.json exists
  report          coverage by group
  import BATCH    store a batch of dialogue, wrapped to the measured box width
  build VERSION   check every translation, rebuild the message files, re-extract them and
                  write work/output/EMD2-English-VERSION/ in the LayeredFS layout
                  (luma/titles/<title id>/romfs/message/*.bin)

units.json: {"<jp>": {"en", "status", "group", "where"}}. The key is the string without
its {BDxx:....} index prefix, so every occurrence shares one translation; the prefix is
put back when building. It contains Japanese: never commit it (see AGENTS.md).
overrides.json: {"<file>/<hash>": "en"} for an occurrence that needs its own wording.
"""
import collections
import glob
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import msg  # noqa: E402

SRC = os.path.join(ROOT, 'work/source/content0/romfs/message')
TR = os.path.join(ROOT, 'work/translation/en')
UNITS = os.path.join(TR, 'units.json')
OVER = os.path.join(TR, 'overrides.json')
TITLE = '00040000001B2500'
PREFIX = re.compile(r'^\{BD[0-9A-F]{2}:[0-9A-F]{4}\}')
JP = re.compile('[\u3041-\u3096\u30a1-\u30fa\u4e00-\u9fff]')
# C200: line layout code repeated on every line. EB00: pause between text parts.
# D700 / D701: Japanese plural suffix after a name or pronoun, dropped in English.
FLOATING = {'C200', 'EB00', 'D700', 'D701'}
# dialogue box: widest source line is 352 px in the 16 px font, at most 3 lines.
# The font used on screen is inferred from the source, not confirmed in game yet.
WRAP_PX, MAX_LINES = 338, 3                 # usable dialogue width, measured on screen
NAME_PX = {  # widest text a name code can bring in; F2xx play sounds
    'F27B': 0, 'F288': 0, 'F286': 0, 'F287': 0, 'F285': 0, 'F26B': 0,'D400': 130}      # guild name: reserve for run-time text


def load(p, default):
    if not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def save(p, d):
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def split(t):
    m = PREFIX.match(t)
    return (m.group(0), t[m.end():]) if m else ('', t)


def records():
    for p in msg.files(SRC):
        with open(p, 'rb') as f:
            m = msg.MsgFile(f.read())
        name = os.path.basename(p)[:-4]
        yield name, m


def group(name, flags):
    if name == 'common':
        return {0x03E70009: 'names', 0x00F00001: 'descriptions'}.get(flags, 'menus')
    if name in ('nakamura01', 'menu_cec_debug', 'dummy_banner', 'dungeon_base', 'hanyou'):
        return 'debug?'
    return re.sub(r'(_script.*|\d.*|_.*)$', '', name)


def classify(jp):
    if not JP.search(msg.TOKEN.sub('', jp)):
        return 'keep'                        # no Japanese letters: nothing to translate
    if '{D114}' in jp or '{D115}' in jp:
        return 'unused?'                     # placeholder / debug marker
    return 'todo'


def tokens(t):
    # height of a popup's first line: 1, 2 or 3 lines; English may need another count
    t = re.sub(r'\{(?:C602:0003|C60B:000C|C615:0016)\}', '{C615:0016}', t)
    t = t.replace('{C529:002A}', '{C544:0045}')  # start position of the "fort is finished" popup
    # the big numbers sit one pixel above the small text: English lowers them with a height code
    t = re.sub(r'\{C6[0-9A-F]{2}:[0-9A-F]{4}\}\{B400\}', '{B400}', t)
    t = re.sub(r'\{B401\}\{C6[0-9A-F]{2}:[0-9A-F]{4}\}', '{B401}', t)
    return collections.Counter(m.group(0)[1:-1] for m in msg.TOKEN.finditer(t)
                               if m.group(1) not in FLOATING
                               and not m.group(1).startswith('CF'))  # furigana tags: not used in English


def cmd_seed():
    units = load(UNITS, {})
    nf = lambda s: re.sub(r'\s+', '', unicodedata.normalize('NFKC', s))
    gloss = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'work/glossary/*.json'))):
        for e in load(p, {})['entries']:
            if e['en']:
                gloss.setdefault(nf(e['jp']), (e['en'], e['status']))
    seen = set()
    for name, m in records():
        if name == 'sfd_dummy_all':
            continue
        for i in m.order:
            s = m.strings[i]
            jp = split(msg.decode(s['units']))[1]
            seen.add(jp)
            u = units.setdefault(jp, dict(en='', status=classify(jp), group=group(name, s['flags']),
                                          where='%s/%08X' % (name, s['hash'])))
            if u['status'] == 'todo' and u['group'] == 'names' and nf(jp) in gloss:
                en, st = gloss[nf(jp)]
                u.update(en=en.replace('\u2019', "'"), status='draft' if st == 'draft' else 'glossary')
    gone = [k for k in units if k not in seen]
    for k in gone:
        units[k]['status'] = 'source-gone'
    save(UNITS, units)
    print(len(units), 'units,', len(gone), 'no longer in source')
    cmd_report()


def cmd_restore():
    if os.path.exists(UNITS):
        sys.exit('units.json already exists')
    units, clash = {}, 0
    for name, m in records():
        en = load(os.path.join(TR, name + '.en.json'), {})
        for i in m.order:
            s = m.strings[i]
            jp = split(msg.decode(s['units']))[1]
            u = units.setdefault(jp, dict(en='', status=classify(jp), group=group(name, s['flags']),
                                          where='%s/%08X' % (name, s['hash'])))
            e = en.get('%08X' % s['hash'])
            if e:
                clash += bool(u['en']) and u['en'] != e['en']
                u.update(en=e['en'], status=e['status'])
    save(UNITS, units)
    print(len(units), 'units,', sum(1 for u in units.values() if u['en']), 'with English,', clash, 'clashes')


def cmd_report():
    t = collections.defaultdict(collections.Counter)
    for jp, u in load(UNITS, {}).items():
        t[u['group']][u['status']] += 1
        t['TOTAL'][u['status']] += 1
    for g, c in sorted(t.items(), key=lambda x: (x[0] == 'TOTAL', x[0])):
        print('%-14s %6d  %s' % (g, sum(c.values()), dict(c)))


# The game loads these into fixed buffers (sizes at 0x6C197C in the program: 0x14000 in a
# labyrinth, 0x16000 in town). A bigger file fails without a message and all its text is blank.
# Event files share one more buffer (0x40000 in town, 0x20000 in a labyrinth), so equal
# strings are stored once in every file but common.bin.
ROOM = {'dungeon': 0x13E00, 'ground': 0x15E00}


def cmd_build(version):
    if not re.match(r'^0\.\d+\.\d+$', version):
        sys.exit('version must be 0.x.y')
    units, over = load(UNITS, {}), load(OVER, {})
    out = os.path.join(ROOT, 'work/output/EMD2-English-%s' % version)
    dst = os.path.join(out, 'luma/titles', TITLE, 'romfs/message')
    if os.path.exists(out):
        sys.exit('%s already exists: use a new version number' % out)
    font = font_chars()
    import squeeze
    fits = squeeze.plan()[1]                 # names of more than 10 characters, with letter groups
    errors, plan, changed = [], [], 0
    for name, m in records():
        n = 0
        for s in m.strings:
            pre, jp = split(msg.decode(s['units']))
            u = units.get(jp, {})
            en = over.get('%s/%08X' % (name, s['hash']), u.get('en', ''))
            if name == 'common' and s['hash'] in fits:
                en = fits[s['hash']]
            if not en:
                continue
            where = '%s/%08X' % (name, s['hash'])
            if tokens(en) != tokens(jp):
                errors.append('%s token mismatch: %s' % (where, en[:60]))
            bad = {c for c in msg.TOKEN.sub('', en) if c != '\n' and ord(c) not in font}
            if bad:
                errors.append('%s no glyph for %s: %s' % (where, sorted(bad), en[:60]))
            try:
                s['units'] = msg.encode(pre + en)
            except ValueError as e:
                errors.append('%s %s' % (where, e))
            n += 1
        if n:
            plan.append((name, m))
            changed += n
    if errors:
        print('\n'.join(errors[:40]))
        sys.exit('%d errors, nothing written' % len(errors))
    os.makedirs(dst)
    for name, m in plan:
        data = m.build(share=name != 'common')
        if len(data) > ROOM.get(name, 1 << 30):
            sys.exit('%s.bin is %d bytes; the game loads it into a fixed buffer, limit %d' % (name, len(data), ROOM[name]))
        back = msg.MsgFile(data)
        assert [(s['hash'], s['flags'], s['units']) for s in back.strings] == \
               [(s['hash'], s['flags'], s['units']) for s in m.strings], name
        with open(os.path.join(dst, name + '.bin'), 'wb') as f:
            f.write(data)
    print('%s: %d files, %d strings replaced, re-extracted and equal' % (out, len(plan), changed))
    import imgtext
    imgtext.write(os.path.join(os.path.dirname(dst), 'image_2d'))
    import luatext
    luatext.write(os.path.join(os.path.dirname(dst), 'script'))
    import fontfix
    print(fontfix.write(os.path.dirname(dst)), 'small-font letters tightened')


def widths(font='sy16'):
    import struct
    with open(os.path.join(ROOT, 'work/source/content0/romfs/font/%s.dic' % font), 'rb') as h:
        b = h.read()
    n = struct.unpack_from('<I', b, 8)[0]
    w = {}
    for i in range(n):
        e = struct.unpack_from('<HHHHHhhHHH', b, 16 + i * 20)
        w[e[0]] = e[7]
    if font == 'sy12':
        import fontfix
        w.update(fontfix.tightened()[1])
    w.setdefault(0x20, 6)                    # measured on screen
    return w


def measure(line, w):
    px = sum(NAME_PX.get(m.group(1), 90 if m.group(1)[0] in 'FE' and m.group(2) else
                         16 if m.group(1)[:2] in ('D1', 'D0') else 0)
             for m in msg.TOKEN.finditer(line))
    return px + sum(w.get(ord(c), 16) for c in msg.TOKEN.sub('', line))


def wrap(text, w, lead):
    out = []
    for para in text.split('\n'):
        cur = ''
        for word in para.split(' '):
            t = word if not cur else cur + ' ' + word
            if cur and measure(t, w) > WRAP_PX:
                out.append(cur)
                cur = word
            else:
                cur = t
        out.append(cur)
    return '\n'.join(lead + l for l in out)


def cmd_import(batch):
    """batch: {"file": name, "lines": {"seq": "English"}}; wraps and stores drafts."""
    b = load(batch, None)
    units, w = load(UNITS, {}), widths()
    m = dict(records())[b['file']]
    n, warn = 0, []
    for q, en in b['lines'].items():
        jp = split(msg.decode(m.strings[m.order[int(q)]]['units']))[1]
        lead = '{C200}' if jp.startswith('{C200}') else ''
        t = wrap(en, w, lead)
        if t.count('\n') + 1 > MAX_LINES:
            warn.append('%s %s: %d lines: %s' % (b['file'], q, t.count('\n') + 1, en))
        if tokens(t) != tokens(jp):
            warn.append('%s %s: tokens differ: %s | %s' % (b['file'], q, dict(tokens(jp)), en))
        units[jp].update(en=t, status='draft')
        n += 1
    todo = [i for i, k in enumerate(m.order)
            if units[split(msg.decode(m.strings[k]['units']))[1]]['status'] == 'todo']
    print('%d lines imported, %d still todo in %s %s' % (n, len(todo), b['file'], todo[:10]))
    print('\n'.join(warn) or 'no warnings')
    if any('tokens' in x for x in warn):
        sys.exit('not saved')
    save(UNITS, units)


def font_chars():
    """Characters present in both dialogue fonts."""
    import struct
    sets = []
    for f in ('sy12', 'sy16'):
        with open(os.path.join(ROOT, 'work/source/content0/romfs/font/%s.dic' % f), 'rb') as h:
            b = h.read()
        n = struct.unpack_from('<I', b, 8)[0]
        sets.append({struct.unpack_from('<H', b, 16 + i * 20)[0] for i in range(n)})
    return (sets[0] & sets[1]) | {0x20, 0x3000}


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cmds = {'seed': cmd_seed, 'restore': cmd_restore, 'report': cmd_report, 'build': cmd_build, 'import': cmd_import}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](*sys.argv[2:])
