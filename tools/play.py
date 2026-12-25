#!/usr/bin/env python3
"""play.py - a copy of Azahar for playing, separate from the test copy that playtest.py wipes.

  python tools/play.py setup [DIR]          create work/emulator/play, or DIR with its own copy of the game
                                            (stops if it already exists)
  python tools/play.py update VERSION [DIR] put another build into it; saves and settings stay
"""
import os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMU = os.path.join(ROOT, 'work/emulator')
PLAY = os.path.join(EMU, 'play')
TITLE = '00040000001B2500'
# Azahar's own default keys
KEYS = {'a': 65, 'b': 83, 'x': 90, 'y': 88, 'l': 81, 'r': 87, 'start': 77, 'select': 78}


def update(version):
    src = os.path.join(ROOT, 'work/output/EMD2-English-%s/luma/titles' % version, TITLE)
    if not os.path.isdir(src):
        sys.exit('no such build: ' + src)
    mod = os.path.join(PLAY, 'user/load/mods', TITLE)
    shutil.rmtree(mod, ignore_errors=True)
    shutil.copytree(src, mod)
    print('build', version, 'installed')


def setup():
    if os.path.exists(PLAY):
        sys.exit(PLAY + ' already exists; use update')
    shutil.copytree(os.path.join(EMU, 'azahar/azahar-windows-msvc-2127.1.1'), PLAY,
                    ignore=lambda d, n: ['user'] if 'azahar.exe' in n else [])
    shutil.copytree(os.path.join(EMU, 'user_clean'), os.path.join(PLAY, 'user'))
    p = os.path.join(PLAY, 'user/config/qt-config.ini')
    t = open(p, encoding='utf-8').read()

    def put(key, value):
        nonlocal t
        k = re.escape(key)
        t, a = re.subn(r'(?m)^%s\\default=.*$' % k, lambda m: key + r'\default=false', t)
        t, b = re.subn(r'(?m)^%s=.*$' % k, lambda m: key + '=' + value, t)
        assert a == b == 1, (key, a, b)

    user = os.path.join(PLAY, 'user').replace('\\', '/')
    put('nand_directory', user + '/nand/')
    put('sdmc_directory', user + '/sdmc/')
    put('volume', '1')
    put('frame_limit', '100')
    put('deterministic_async_operations', 'false')
    put('use_vsync', 'true')
    put('confirmClose', 'true')
    for k, c in KEYS.items():
        put('profiles\\1\\button_' + k, '"code:%d,engine:keyboard"' % c)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)
    game = '..\\emd2.cxi'
    if PLAY != os.path.join(EMU, 'play'):
        os.makedirs(os.path.join(PLAY, 'games'))
        shutil.copyfile(os.path.join(EMU, 'emd2.cxi'), os.path.join(PLAY, 'games/emd2.cxi'))
        game = 'games\\emd2.cxi'
    with open(os.path.join(PLAY, 'Play EMD2.bat'), 'w', newline='\r\n') as f:
        f.write('@echo off\ncd /d "%~dp0"\nstart "" azahar.exe "%~dp0' + game + '"\n')
    print('ready:', PLAY)


if __name__ == '__main__':
    if sys.argv[1:2] == ['setup'] and len(sys.argv) <= 3:
        PLAY = os.path.abspath(sys.argv[2]) if len(sys.argv) == 3 else PLAY
        setup()
    elif sys.argv[1:2] == ['update'] and len(sys.argv) in (3, 4):
        PLAY = os.path.abspath(sys.argv[3]) if len(sys.argv) == 4 else PLAY
        update(sys.argv[2])
    else:
        sys.exit(__doc__)
