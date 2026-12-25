#!/usr/bin/env python3
"""playtest.py - play scripted input in Azahar, muted, and save timed screenshots.

  python tools/playtest.py run SCRIPT OUTDIR [--from STATE] [--save STATE] [--build DIR] [--game FILE]
  python tools/playtest.py sheet OUTDIR SHEET.png FROM TO [STEP] [COLUMNS]
  python tools/playtest.py screens OUTDIR SHEET.png FROM TO [COLUMNS]   settled screens only

Input goes in as an emulator movie file, so the window needs no focus. SCRIPT has one step a line:
  wait 2.5          let game time pass (seconds)
  a / b / x / y / l / r / start / select / up / down / left / right [HOLD]    press (0.1 s)
  touch X Y [HOLD]  lower screen, 320 x 240
  a*20 0.4          press 20 times, once every 0.4 s
  # comment
Every step is followed by a 0.25 s pause. The timeline of each step is written to
OUTDIR/steps.txt and one frame per half second to OUTDIR/NNNNNN.png (half-second number).
STATE is a copy of the emulator's user folder (saves), work/emulator/state_NAME.
"""
import glob, os, re, shutil, struct, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMU = os.path.join(ROOT, 'work/emulator')
AZ = os.path.join(EMU, 'azahar/azahar-windows-msvc-2127.1.1')
POLL = 234.0
KEYS = {k: 1 << i for i, k in enumerate('a b select start right left up down r l x y'.split())}


def parse(path):
    t, ev, log = 0.0, [], []
    for line in open(path, encoding='utf-8'):
        w = line.split('#')[0].split()
        if not w:
            continue
        log.append('%8.2f  %s' % (t, ' '.join(w)))
        if w[0] == 'wait':
            t += float(w[1])
            continue
        if w[0] == 'touch':
            d = float(w[3]) if len(w) > 3 else 0.1
            ev.append((t, d, 0, (int(w[1]), int(w[2]))))
            t += d + 0.25
            continue
        m = re.match(r'^(\w+)\*(\d+)$', w[0])
        if m:
            gap = float(w[1]) if len(w) > 1 else 0.4
            for _ in range(int(m.group(2))):
                ev.append((t, 0.1, KEYS[m.group(1)], None))
                t += gap
            continue
        d = float(w[1]) if len(w) > 1 else 0.1
        ev.append((t, d, sum(KEYS[k] for k in w[0].split('+')), None))
        t += d + 0.25
    return t, ev, log


def movie(ev, end, out):
    """one button record and one touch record per poll; needs the sensor patch in run()"""
    need = int(end * POLL)
    pads = {}
    for t, d, keys, touch in ev:
        for i in range(int(t * POLL), int((t + d) * POLL)):
            k, h = pads.get(i, (0, None))
            pads[i] = (k | keys, touch or h)
    head = bytearray(open(os.path.join(EMU, 'movies/long.ctm'), 'rb').read(256))
    struct.pack_into('<Q', head, 80, need)
    b = bytearray()
    for i in range(need):
        k, h = pads.get(i, (0, None))
        b += struct.pack('<BHhh', 0, k, 0, 0) + struct.pack('<BHHBx', 1, *((h[0], h[1], 1) if h else (0, 0, 0)))
    open(out, 'wb').write(head + b)


def run(script, out, state='clean', save=None, build=None, game=None):
    out = os.path.abspath(out)
    end, ev, log = parse(script)
    end += 3
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    open(os.path.join(out, 'steps.txt'), 'w').write('\n'.join(log) + '\n%8.2f  end\n' % (end - 3))
    user = os.path.join(AZ, 'user')
    src = os.path.join(EMU, 'user_clean' if state == 'clean' else 'state_' + state)
    shutil.rmtree(user, ignore_errors=True)
    shutil.copytree(src, user)
    if build:
        mod = os.path.join(user, 'load/mods/00040000001B2500')
        shutil.rmtree(mod)
        shutil.copytree(os.path.join(build, 'luma/titles/00040000001B2500'), mod)
    # Test setup only, never shipped: keep the motion sensors off, so input records stay in step.
    ex = os.path.join(user, 'load/mods/00040000001B2500/exefs')
    os.makedirs(ex, exist_ok=True)
    shutil.copy(os.path.join(EMU, 'test_only_sensors.ips'), os.path.join(ex, 'code.ips'))
    ini = open(os.path.join(user, 'config/qt-config.ini'), encoding='utf-8').read()
    assert re.search(r'(?m)^volume=0$', ini), 'volume must be zero'
    # A fixed speed keeps loading times in step with the input; unlimited speed does not.
    ini = re.sub(r'(?m)^frame_limit(\\default)?=.*\n', '', ini)
    ini = ini.replace('[Renderer]\n', '[Renderer]\nframe_limit\\default=false\nframe_limit=200\n', 1)
    open(os.path.join(user, 'config/qt-config.ini'), 'w', encoding='utf-8', newline='\n').write(ini)
    mv, vid = os.path.join(EMU, 'movies/play.ctm'), os.path.join(out, 'video.webm')
    movie(ev, end, mv)
    si = subprocess.STARTUPINFO()                # minimised, without taking the focus
    si.dwFlags, si.wShowWindow = subprocess.STARTF_USESHOWWINDOW, 7
    p = subprocess.Popen([os.path.join(AZ, 'azahar.exe'), '-w', '-p', mv, '-d', vid, game or os.path.join(EMU, 'emd2.cxi')],
                         cwd=AZ, startupinfo=si, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    logf, t0 = os.path.join(user, 'log/azahar_log.txt'), time.time()
    size, still = -1, 0
    # A plain black or white scene adds no data either: set PLAYTEST_STILL=60 for those.
    limit = int(os.environ.get('PLAYTEST_STILL', '6'))
    while time.time() - t0 < 90 + end * 2 and p.poll() is None and still < limit:
        time.sleep(1)                        # the video stops growing when the input runs out
        now = os.path.getsize(vid) if os.path.exists(vid) else 0
        still = still + 1 if now == size and now > 0 else 0
        size = now
    done = still >= limit
    if p.poll() is not None:
        print('EMULATOR CLOSED BY ITSELF, exit code', p.returncode)
    print('playback %s after %.0f s' % ('finished' if done else 'NOT finished', time.time() - t0))
    subprocess.call(['taskkill', '/PID', str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        p.wait(25)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    text = open(logf, encoding='utf-8', errors='replace').read()
    bad = [l for l in text.split('\n') if 'Critical' in l or 'out of sync' in l or 'Expected to read' in l]
    print(len(bad), 'critical or sync messages', *[l[:200] for l in bad[:3]], sep='\n')
    if save:
        dst = os.path.join(EMU, 'state_' + save)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(user, dst)
    subprocess.call(['ffmpeg', '-v', 'error', '-i', vid, '-vf', 'fps=2', '-start_number', '0',
                     os.path.join(out, '%06d.png')])
    print(len(glob.glob(out + '/*.png')), 'frames (2 a second),', 'game time %.0f s' % end)


def screens(out, png, a, b, cols=6):
    """only settled screens that differ from the one before"""
    import numpy as np
    from PIL import Image, ImageDraw
    prev, last, pick = None, [], []
    for i in range(int(a * 2), int(b * 2) + 1):
        p = os.path.join(out, '%06d.png' % i)
        if not os.path.exists(p):
            break
        f = Image.open(p).convert('RGB')
        v = np.asarray(f.convert('L')).astype(int)
        if v.max() < 40:
            continue
        diff = lambda q: (abs(v - q) > 60).sum()
        if prev is not None and diff(prev) < 700 and all(diff(q) > 500 for q in last):
            pick.append((i, f))
            last = (last + [v])[-4:]
        prev = v
    if not pick:
        return print('nothing settled')
    w, h = pick[0][1].size
    im = Image.new('RGB', (cols * (w + 4), -(-len(pick) // cols) * (h + 16)), (60, 0, 60))
    for j, (i, f) in enumerate(pick):
        x, y = j % cols * (w + 4), j // cols * (h + 16)
        im.paste(f, (x, y + 12))
        ImageDraw.Draw(im).text((x + 2, y), '%.1f' % (i / 2), fill=(255, 255, 0))
    im.save(png)
    print(im.size, len(pick), 'screens')


def sheet(out, png, a, b, step=1, cols=4):
    from PIL import Image, ImageDraw
    n = list(range(int(a * 2), int(b * 2) + 1, max(1, int(step * 2))))
    ims = [(i, os.path.join(out, '%06d.png' % i)) for i in n]
    ims = [(i, Image.open(p).convert('RGB')) for i, p in ims if os.path.exists(p)]
    w, h = ims[0][1].size
    im = Image.new('RGB', (cols * (w + 4), -(-len(ims) // cols) * (h + 16)), (60, 0, 60))
    for j, (i, f) in enumerate(ims):
        x, y = j % cols * (w + 4), j // cols * (h + 16)
        im.paste(f, (x, y + 12))
        ImageDraw.Draw(im).text((x + 2, y), '%.1f' % (i / 2), fill=(255, 255, 0))
    im.save(png)
    print(im.size, len(ims))


if __name__ == '__main__':
    v = sys.argv[1:]
    if v[:1] == ['run'] and len(v) >= 3:
        o = dict(zip(v[3::2], v[4::2]))
        run(v[1], v[2], o.get('--from', 'clean'), o.get('--save'), o.get('--build'), o.get('--game'))
    elif v[:1] == ['sheet'] and len(v) >= 5:
        sheet(v[1], v[2], float(v[3]), float(v[4]), *([float(v[5])] if len(v) > 5 else []),
              **({'cols': int(v[6])} if len(v) > 6 else {}))
    elif v[:1] == ['screens'] and len(v) >= 5:
        screens(v[1], v[2], float(v[3]), float(v[4]), *([int(v[5])] if len(v) > 5 else []))
    else:
        sys.exit(__doc__)
