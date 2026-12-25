#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tutoui.py - English for the small menu text inside the tutorial pictures (used by tutotext.py).

Item: (x0, y0, x1, y1, text, hint, size, align). HINT is the rough colour of the old letters.
The real letter colour is measured near the hint, the letters are filled from the picture
around them and the English is drawn in the measured colour. Texture pixels.
"""
import numpy as np

S = 'grey'                                       # grey letters with a black outline on a coloured ground
Y, W, G, D, B = (225, 215, 40), (225, 225, 225), (150, 150, 150), (20, 70, 140), (80, 90, 190)
NAMES = ['Claudo', 'Agnes', 'Norbo', 'Diana']


def hud(menu=True, y=0, faded=False, names=(0, 1, 2, 3)):
    box = [(112, 204, 172, 219), (193, 212, 236, 226), (273, 212, 324, 226), (353, 212, 396, 226)]
    r = [(x0, y0 - (18 if y and i else 10 if y else 0), x1, y1 - (18 if y and i else 10 if y else 0),
          NAMES[i], Y if not i else W, 13, 'l') for i, (x0, y0, x1, y1) in enumerate(box) if i in names]
    return r + ([(117, 51, 152, 64, 'Menu', W, 12, 'l')] if menu else [])


def skills(name, rows, title, desc):
    r = [(157, 31, 217, 45, name, Y, 13, 'l'), (337, 45, 382, 58, 'Turn Page', S, 12, 'c'),
         (347, 58, 384, 71, 'Set Skill', S, 12, 'l'), (347, 70, 384, 82, 'Turn Off', S, 12, 'l'),
         (347, 84, 384, 97, 'Cancel', S, 12, 'l'),
         (149, 71, 181, 84, 'Skill', (20, 60, 130), 11, 'c'), (182, 71, 217, 84, 'Blast', (20, 90, 200), 11, 'c'),
         (219, 71, 280, 84, 'Shortcut', (20, 90, 200), 11, 'c'),
         (139, 163, 248, 179, title, Y, 15, 'l'), (320, 163, 341, 180, '', (0, 90, 170), 12, 'l')]
    r += [(146, y0, 226, y0 + 13, t, c, 12, 'l') for y0, t, c in rows]
    return r + [(140, 184 + 13 * i, 330, 198 + 13 * i, t, (10, 70, 150), 12, 'l') for i, t in enumerate(desc)]


def send(x, y, gap):
    """the two signs in an empty slot; its number stays"""
    x = int(round(x))
    return [(x - 1, y, x + 12, y + 14, '', (30, 70, 150), 11, 'l'),
            (x + 5 + gap, y + 13, x + 17 + gap, y + 30, '', (30, 70, 150), 11, 'l')]


def fort(title, switch=True):
    r = [(133, 70, 284, 84, title, Y, 13, 'l')]
    if switch:
        r += [(340, 44, 384, 58, 'Chg. Floor', S, 12, 'c'), (354, 58, 384, 71, 'Fort', S, 12, 'l'),
              (347, 71, 384, 84, 'Fort List', S, 12, 'l'), (347, 84, 384, 97, 'Cancel', S, 12, 'l'),
              (358, 124, 384, 138, 'Switch', (0, 70, 120), 12, 'l')]
    return r


RAGING = ('Claudo', [(84, 'Raging Edge', B), (96, 'Solid Spike', G)], 'Raging Edge',
          ['Sword: Cut attack to the front.', 'Stronger the more STR is above', 'normal.'])
TURN = [(371, 24, 407, 41, 'Turns', (20, 60, 150), 13, 'c')]
SEND = (20, 60, 140)
T = {n: TURN for n in ('tuto010', 'tuto020', 'tuto030', 'tuto040', 'tuto050', 'tuto060',
                       'tuto300', 'tuto310', 'tuto320', 'tuto330')}
T.update({
 'tuto070': skills(*RAGING), 'tuto370': skills(*RAGING),
 'tuto080': [(162, 45, 224, 59, 'Landsknecht', W, 14, 'l'), (136, 67, 233, 82, 'Raging Edge', Y, 14, 'l'),
             (136, 91, 233, 106, 'Solid Spike', (220, 40, 60), 14, 'l'),
             (209, 172, 274, 187, 'Landsknecht', W, 14, 'l'), (182, 195, 281, 210, 'Raging Edge', Y, 14, 'l'),
             (182, 219, 281, 234, 'Solid Spike', (220, 40, 60), 14, 'l')],
 'tuto090': hud(), 'tuto110': hud(), 'tuto130': hud(),
 'tuto160': [(194, 54, 342, 68, '2nd Branch Emerald Hollow B1F-4', Y, 13, 'l'), (402, 27, 416, 41, 'Ch', S, 12, 'l'),
             (403, 54, 416, 67, 'Fo', S, 12, 'l'), (403, 67, 416, 80, 'Ca', S, 12, 'l'),
             (347, 136, 384, 149, 'Cancel', S, 12, 'l'), (143, 180, 184, 195, 'Basic Fort', (110, 200, 40), 13, 'l'),
             (245, 180, 280, 195, 'Cost:', W, 13, 'r'),
             (142, 196, 300, 210, 'A basic fort with no special function', (10, 70, 150), 12, 'l'),
             (142, 209, 300, 223, 'Function: None', (10, 70, 150), 12, 'l'),
             (142, 222, 300, 235, 'Floor search: 1 area around', (10, 70, 150), 12, 'l'),
             (142, 235, 300, 241, '', (10, 50, 150), 12, 'l')],
 'tuto170': [(137, 51, 186, 65, 'Building...', Y, 13, 'l')] + fort('2nd Branch Emerald Hollow B1F-4'),
 'tuto180': fort('2nd Branch Emerald Hollow B1F-4', False),
 'tuto190': [(136, 50, 180, 65, 'Basic Fort', W, 13, 'l')] + fort('2nd Branch Emerald Hollow B2F-5')
            + sum([send(219 + 25.7 * i, 38, 0) for i in range(4)], []),
 'tuto200': [(305, 18, 349, 33, 'Cancel', S, 14, 'l'), (297, 103, 356, 118, 'Agnes', (60, 60, 160), 14, 'l'), (297, 119, 360, 134, 'Norbo', D, 14, 'l'),
             (297, 135, 356, 150, 'Diana', D, 14, 'l'), (297, 150, 352, 160, '', D, 14, 'l'),
             (305, 178, 349, 193, 'Fort Gear', S, 14, 'l'), (305, 193, 349, 208, 'Cancel', S, 14, 'l'),
             (96, 226, 126, 240, 'ctor', W, 14, 'l')]
            + sum([send(x, 23, 4) for x in (143, 175, 207, 239)], [])
            + sum([send(x, 183, 4) for x in (175, 207, 239)], []),
 'tuto270': hud(False, 1) + [(350, 73, 412, 88, 'Chg. Leader', W, 13, 'c'), (96, 137, 159, 152, 'BLAST', W, 13, 'r'),
             (359, 137, 411, 151, 'Feet', G, 13, 'r'), (359, 151, 411, 165, 'Map', W, 13, 'r'),
             (112, 212, 164, 226, 'Landsknecht', (20, 20, 140), 12, 'c'),
             (192, 212, 252, 226, 'Protector', (20, 20, 140), 12, 'c'),
             (263, 212, 344, 226, 'Runemaster', (20, 20, 140), 12, 'c'),
             (350, 212, 411, 226, 'Medic', (20, 20, 140), 12, 'c')],
 'tuto280': [(133, 70, 262, 84, '3rd Branch Wyrmwind Pass B1F-4', Y, 13, 'l'), (338, 83, 385, 97, 'Show Guide', S, 12, 'c'),
             (346, 97, 385, 110, 'Shortcut', S, 12, 'l')],
 'tuto290': [(354, 47, 382, 62, 'Back', (0, 70, 90), 14, 'c'), (143, 99, 210, 114, 'Sloth', (20, 60, 90), 13, 'l'),
             (271, 94, 352, 109, 'Beatdown', G, 13, 'l'), (139, 167, 226, 183, 'Sloth', (130, 130, 30), 14, 'l'),
             (144, 182, 366, 196, 'A beast that lives slowly in the forest.', (10, 60, 90), 12, 'l'),
             (144, 196, 342, 208, '', (10, 60, 90), 12, 'l')]
            + [(138 + 40 * i, 207, 150 + 40 * i, 221, t, W, 12, 'c') for i, t in enumerate('CSB')]
            + [(150 + 40 * i, 206, 172 + 40 * i, 221, t, c, 11, 'l') for i, (t, c) in enumerate(
                [('Norm.', W)] * 3 + [('Res.', (220, 30, 50)), ('Weak', (20, 50, 220)), ('Norm.', W)])],
 'tuto350': skills('Norbo', [(84, 'Fireball Rune', (70, 140, 180)), (96, 'Ice Lance Rune', B),
                             (109, 'Lightning Rune', (70, 140, 180))], 'Ice Lance Rune', ['', '']),
 'tuto360': [(112, 57, 170, 70, 'Fireball Rune', D, 12, 'r'), (112, 73, 170, 88, 'Ice Lance Rune', D, 12, 'r'),
             (112, 89, 170, 104, 'Lightning Rune', B, 12, 'r'), (113, 42, 147, 56, '', (20, 60, 130), 12, 'l'),
             (150, 42, 276, 56, '', (40, 110, 210), 12, 'l')],
 'tuto380': hud(names=(0, 1, 3)),
 'tuto390': [(96, 226, 152, 240, '', (170, 150, 30), 12, 'l')],
 'tuto450': [(220, 18, 330, 50, 'Labyrinth Map', (10, 60, 110), 17, 'c'), (362, 23, 416, 39, 'Change Floor', S, 13, 'l'),
             (368, 41, 414, 56, 'Cancel', S, 13, 'l'), (102, 56, 292, 73, '1st Branch Jungle Ruins B1F-4', Y, 14, 'l'),
             (384, 123, 414, 140, 'Switch', (0, 50, 70), 13, 'l')],
})

DIM = (45, 85, 165)
SENDS = {'tuto190': [((int(round(218 + 25.7 * i)), 43, int(round(240 + 25.7 * i)), 56), 'Send', DIM, 11, 'c') for i in range(4)],
         'tuto200': [((x, 27, x + 24, 41), 'Send', DIM, 12, 'c') for x in (143, 175, 207, 239)]
         + [((x, 187, x + 24, 201), 'Send', DIM, 12, 'c') for x in (175, 207, 239)]}


def relabel(a, n):
    """a: RGB texture, changed in place"""
    import imgtext
    import tutotext
    if n == 'tuto200':                          # lower edge of a cropped title line
        a[95:99, 160:354] = a[99:100, 160:354]
    v = a.astype(int)
    hole = np.zeros(a.shape[:2], bool)
    todo = []
    for x0, y0, x1, y1, t, hint, size, align in T.get(n, ()):
        p = v[y0:y1, x0:x1]
        if hint is S:
            hit = p.max(2) - p.min(2) < 45
            light = p.sum(2)
            best = np.median(p[hit & (light >= np.percentile(light[hit], 75))], axis=0) if hit.any() else np.array(G)
            m = np.zeros_like(hole)
            m[y0:y1, x0:x1] = tutotext.dilate(hit, 1)
            hole |= m
            todo.append(((x0, y0, x1, y1), t, best, size, align))
            continue
        d = np.abs(p - np.array(hint)).sum(2)
        best = np.median(p[d <= np.percentile(d, 6)], axis=0)
        back = np.median(p.reshape(-1, 3), axis=0)
        reach = np.abs(best - back).sum()
        hit = np.abs(p - best).sum(2) < np.clip(reach * .55, 30, 130)
        m = np.zeros_like(hole)
        m[y0:y1, x0:x1] = hit
        m = tutotext.dilate(m, 2)
        keep = np.zeros_like(hole)
        keep[y0:y1, x0:x1] = True
        hole |= m & keep
        todo.append(((x0, y0, x1, y1), t, best, size, align))
    if not todo:
        return
    grey = [q[2] for q, i in zip(todo, T[n]) if i[5] is S]
    for i, q in enumerate(todo):                # a label under a face or a glow: use its neighbours' colour
        if T[n][i][5] is S and q[2].sum() < np.median([g.sum() for g in grey]) * .85:
            todo[i] = (q[0], q[1], np.median(grey, axis=0), q[3], q[4])
    inner = a[8:, 96:416]
    a[8:, 96:416] = tutotext.fill(inner, hole[8:, 96:416])
    rgba = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    for box, t, c, size, align in todo + SENDS.get(n, []):
        if t:
            imgtext.label(rgba, box, t, size, align, erase=False, colour=(*c, 255))
    a[:] = rgba[..., :3]
