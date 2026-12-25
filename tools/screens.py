#!/usr/bin/env python3
"""screens.py - keep one picture of each different screen seen in the playtest runs.

  python tools/screens.py OUTDIR LISTFILE

LISTFILE: one "RUN FOLDER" pair per line, newest build first (the first picture of a screen is the one kept).
Pictures with the BLAST gauge from folders 0 and 1 go to "3 Labyrinths and forts", unless FOLDER ends in "!" (town-only runs).
Messages are typed letter by letter, so of each stretch the frame with the most text is taken. It is a new screen when its text or
its picture differs from every picture kept so far. Files are named FOLDER/RUN_SECONDS.png.
"""
import os, shutil, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image

RUNS = 'work/emulator/runs/'


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.int16)


def look(a):
    """small picture (what the screen looks like) and edge map (where the text is)"""
    g = a.mean(2)
    small = a[:480, :400].reshape(24, 20, 20, 20, 3).mean((1, 3)).ravel()
    e = np.zeros(g.shape, bool)
    e[:, 1:] = abs(np.diff(g, axis=1)) > 90
    return small, e


def cells(e):
    return e[:480, :400].reshape(48, 10, 40, 10).sum((1, 3))


def kind(a, c):
    """scene: the lower screen is black; field: walking in a labyrinth with nothing open; menu: the rest"""
    if a[250:470].max() < 60:
        return 'scene'
    h = a[20:38, 328:376]
    hud = ((h[..., 0] > 200) & (h[..., 1] < 150) & (h[..., 2] < 90)).sum()
    band, above = a[150:195, 20:380], np.median(a[60:100, 20:380])
    if labyrinth(a) and (band.min(2) > 190).mean() > 0.004 and (above < 45 or np.median(band) < 0.75 * above):
        return 'talk'
    box = a[90:160, 60:340]                                            # light blue popup
    if hud > 25 and ((box[..., 2] > 190) & (box[..., 0] < 130)).mean() < 0.35 and a[260:300, 330:356].mean() < 175 \
            and a[312:322, 90:300].sum(2).max() > 450:
        return 'field'
    return 'menu'


def labyrinth(a):
    """the word BLAST at the upper right, also when dimmed"""
    h = a[20:38, 328:376]
    return ((h[..., 0] > 40) & (h[..., 0] > 1.7 * h[..., 1]) & (h[..., 0] > 2.2 * h[..., 2])).sum() > 40


class Seen:
    def __init__(self, size):
        self.k = {q: [np.zeros((size, 1440), np.float32), np.zeros((size, 1920), np.float32), 0] for q in ('scene', 'talk', 'field', 'menu')}

    def new(self, small, cell, kind='menu'):
        c = cell.ravel().astype(np.float32)
        s, t, n = self.k[kind]
        if n:
            ds = abs(s[:n] - small).mean(1)
            if kind == 'scene':                                          # any changed letters in the text area
                same = (ds < 14) & ((abs(t[:n, 360:] - c[360:]) > 5).sum(1) < 7)
            elif kind == 'talk':                                         # words in the dark band over a labyrinth
                same = (abs(t[:n].reshape(-1, 48, 40)[:, 15:20] - cell[15:20]) > 5).sum((1, 2)) < 6
            elif kind == 'field':                                        # same place, same messages at the top
                m = (abs(t[:n].reshape(-1, 48, 40)[:, :3, 9:32] - cell[:3, 9:32]) > 5).sum((1, 2))
                same = (abs(s[:n].reshape(-1, 24, 60)[:, 3:10] - small.reshape(24, 60)[3:10]).mean((1, 2)) < 45) & (m < 7)
            else:
                dc = abs(t[:n] - c).sum(1) / (np.maximum(t[:n].sum(1), c.sum()) + 60)
                changed = (abs(t[:n] - c) > 6).sum(1)                    # one other line is another screen
                same = (ds < 14) & (dc < TEXT) & (changed < 9)
            if same.any():
                return False
        s[n], t[n] = small, c
        self.k[kind][2] += 1
        return True


TEXT = 0.22


def scan(job):
    """one frame of each stretch in which text only stays or grows: the one with the most text"""
    run, folder = job
    d, seen, got, prev, best, length = RUNS + run + '/', Seen(3000), [], None, None, 0
    names = sorted(n for n in os.listdir(d) if n.endswith('.png') and n[:-4].isdigit())

    def close():
        if best and length > 1 and seen.new(best[1], best[2], best[4]):
            got.append((best[0], best[1], best[2], best[4], best[5]))
    for n in names:
        try:
            a = load(d + n)
        except OSError:
            continue
        small, e = look(a)
        c = cells(e)
        q = kind(a, c)
        if prev is not None:
            lost = np.maximum(prev[1] - c, 0).sum() / (prev[1].sum() + 60)
            if (q == 'talk') != (prev[3] == 'talk') or lost > 0.08 or abs(prev[0] - small).mean() > 5 or \
                    (prev[2] and np.maximum(prev[1][9:24] - c[9:24], 0).sum() > 45):
                close()
                best, length = None, 0
        prev = (small, c, q in ('scene', 'talk'), q)
        amount = c[9:24].sum() if q in ('scene', 'talk') else c.sum()
        if small.reshape(24, 20, 3)[:12].std() < 4 or c.sum() < 40:      # nothing on the upper screen
            continue
        length += 1
        if best is None or amount >= best[3]:
            best = (n, small, c, amount, q, labyrinth(a))
    close()
    return run, folder, len(names), got


def main(out, lst):
    seen, total = Seen(20000), 0
    jobs = [tuple(x.strip() for x in l.split(None, 1)) for l in open(lst, encoding='utf-8') if l.strip() and l[0] != '#']
    with Pool(int(os.environ.get('SCREENS_JOBS', '6'))) as pool:
        for run, folder0, frames, got in pool.imap(scan, jobs):
            kept = 0
            for n, small, c, q, lab in got:
                if seen.new(small, c, q):
                    folder = '3 Labyrinths and forts' if lab and folder0[0] in '01' and folder0[-1] != '!' else folder0.rstrip('!')
                    os.makedirs(os.path.join(out, folder), exist_ok=True)
                    shutil.copy(RUNS + run + '/' + n, os.path.join(out, folder, '%s_%04ds.png' % (run, int(n[:-4]) // 2)))
                    kept += 1
            total += kept
            print(run, folder0, frames, 'frames', len(got), 'different', kept, 'kept', flush=True)
    print('total', total)


if __name__ == '__main__':
    main(*sys.argv[1:3])
