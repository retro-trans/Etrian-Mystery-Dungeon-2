#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""luatext.py - translate the few lines written directly in the compiled scripts (Lua 5.1).

  python tools/luatext.py list         every string with Japanese letters, with its offset
  python tools/luatext.py write DIR    write the changed scripts to DIR (build.py calls this)

Only the string constants listed in LINES change (length field and text). Everything else in
the script, including the code, stays byte for byte the same.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fontfix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'work/source/content0/romfs/script')
JP = re.compile('[\u3041-\u30ff\u4e00-\u9fff]')
# script, offset of the string constant, English. Text in [brackets] at the start is a layout tag.
LINES = [
    ('dungeon/dungeon_base.lua', 13689, 'Take the stairs to the next floor?'),
    ('event/main06.lua', 24424, 'What will you do?'),
    ('event/sub01.lua', 7253, "To Traore's question, you..."),
    # developer menus, not reachable in the released game. (System) is not a layout tag.
    ('menu/menu_cec_debug.lua', 800, 'Set StreetPass send message'),
    ('menu/menu_cec_debug.lua', 893, 'Apply StreetPass received messages'),
    ('menu/menu_cec_debug.lua', 962, '(System) Reset to ready to communicate'),
    ('menu/menu_cec_debug.lua', 1037, 'Set Debug Mode in Config[R]to Enable.[W:10]'),
    ('menu/menu_cec_debug.lua', 1104, '(System) Delete StreetPass box'),
    ('menu/menu_cec_debug.lua', 1173, 'Deleting the system StreetPass box.[W:10]'),
    ('menu/menu_cec_debug.lua', 1239, '(System) Create StreetPass box'),
    ('menu/menu_cec_debug.lua', 1308, 'Creating a StreetPass box in the system.[W:10]'),
    ('menu/menu_cec_debug.lua', 1374, "Set random data for others' guild cards"),
    ('menu/menu_cec_debug.lua', 1452, 'Back'),
    ('menu/menu_ground_debug.lua', 561, 'Ground debug menu'),
    ('menu/menu_ground_debug.lua', 664, 'StreetPass'),
    ('menu/menu_ground_debug.lua', 706, 'Back'),
    ('menu/menu_main.lua', 1419, 'Too many arguments'),
    ('menu/menu_main.lua', 2479, '%s: cannot find %s'),
    ('test/user/nakamura/nakamura01.lua', 7142, 'Results'),
    ('test/user/nakamura/nakamura01.lua', 14900, 'Results caption'),
]


def constants(b):
    """(offset of the length field, bytes with the final 0) of every string constant"""
    if b[:5] != b'\x1bLua\x51' or b[6] != 1:
        raise ValueError('not little-endian Lua 5.1')
    isz, ssz, insz, nsz = b[7:11]
    if ssz != 4:
        raise ValueError('unexpected length field')
    pos, out = 12, []

    def rd(n):
        nonlocal pos
        pos += n
        return int.from_bytes(b[pos - n:pos], 'little')

    def skip(n):
        nonlocal pos
        pos += n

    def string():
        at = pos
        n = rd(ssz)
        skip(n)
        return at, b[pos - n:pos]

    def function():
        string()
        skip(2 * isz + 4)
        n = rd(isz)
        skip(n * insz)
        for _ in range(rd(isz)):
            t = rd(1)
            if t == 4:
                out.append(string())
            else:
                skip({0: 0, 1: 1, 3: nsz}[t])
        for _ in range(rd(isz)):
            function()
        n = rd(isz)
        skip(n * isz)
        for _ in range(rd(isz)):
            string()
            skip(2 * isz)
        for _ in range(rd(isz)):
            string()
    function()
    if pos != len(b):
        raise ValueError('did not end at the end of the file')
    return out


def write(out):
    done = {}
    # from the end of each file, so that the earlier offsets stay valid
    for name, at, en in sorted(LINES, key=lambda x: (x[0], -x[1])):
        if name not in done:
            with open(os.path.join(DIR, name), 'rb') as f:
                done[name] = f.read()
        b = done[name]
        old = dict(constants(b))[at]
        tag = re.match(rb'(?:\[[^\]]*\])*', old).group(0)
        if name.split('/')[0] in ('dungeon', 'event'):       # the reader of these lines drops plain spaces
            en = en.replace(' ', fontfix.SP)
        new = tag + en.encode('utf-8') + b'\0'
        data = b[:at] + len(new).to_bytes(4, 'little') + new + b[at + 4 + len(old):]
        assert [s for _, s in constants(data)] == [new if o == at else s for o, s in constants(b)], name
        done[name] = data
        p = os.path.join(out, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)
    print(len(LINES), 'script lines translated, scripts re-read and equal')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1:2] == ['list']:
        for r, _, fs in os.walk(DIR):
            for f in sorted(fs):
                if f.endswith('.lua'):
                    with open(os.path.join(r, f), 'rb') as h:
                        for at, s in constants(h.read()):
                            t = s[:-1].decode('utf-8', 'replace')
                            if JP.search(t):
                                print('%s %d %s' % (f, at, t))
    elif sys.argv[1:2] == ['write'] and len(sys.argv) == 3:
        write(sys.argv[2])
    else:
        sys.exit(__doc__)
