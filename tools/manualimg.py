#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""manualimg.py - English labels inside the 39 manual screenshots that show Japanese text.

  preview OUTDIR   write the relabelled pictures as PNG
manual.py calls relabel(name, image). Pixels of the 240 x 144 / 192 x 144 pictures.

Bar label:   (x0, y0, x1, y1, text, colour, size, align, side): the box is wiped row by row
             with the colour next to its left ('l') or right ('r') edge, or a blend ('b').
Scene label: (x0, y0, x1, y1, text, hint, size, align): only letters near the hint colour (or
             grey letters with a black edge for S) are filled from around, the rest stays.
DRAW: labels drawn after all wiping, with their own box.
"""
import os
import sys
import numpy as np
from PIL import Image

import imgtext
import tutotext

S = 'grey'
W, Y, G = (240, 240, 240), (235, 225, 70), (140, 145, 145)
T_, SEL, NAVY = (30, 85, 105), (55, 50, 95), (20, 60, 130)          # bar text, selected bar, box text
BLUE, CY, GREEN = (45, 110, 215), (120, 220, 245), (40, 165, 50)
PARTY = ['Katia', 'Azusa', 'Anato', 'Sanira']
MENU = [(16, 15, 41, 24, 'Menu', W, 9, 'l')]


def low(names=PARTY, lead=0, l=Y, w=W):
    r = []
    for i, n in enumerate(names):
        x = 13 + 60 * i
        r.append((x, 130 if i == lead else 136, x + 37, 139 if i == lead else 144, n, l if i == lead else w, 9, 'l'))
    return r


def high(classes=('Landsknecht', 'Wanderer', 'Pirate', 'Monk')):
    r = [(13 + 60 * i, 121, 50 + 60 * i, 130, n, W if i else Y, 9, 'l') for i, n in enumerate(PARTY)]
    return r + [(5 + 60 * i, 136, 55 + 60 * i, 144, c, BLUE, 8, 'c') for i, c in enumerate(classes)]


def rows(x0, x1, ys, texts, sel=None, h=9, size=9, colour=T_, align='l', side='r'):
    return [(x0, y, x1, y + h, t, SEL if i == sel else colour, size, align, side)
            for i, (y, t) in enumerate(zip(ys, texts))]


def head(*lines):
    return [(56, 2 + 10 * i, x1, 12 + 10 * i, t, W, 9, 'l', 'r') for i, (x1, t) in enumerate(lines)]


def side(*items):
    """button guide at the right edge: (y, text) with an icon, (y, text, x0) without"""
    return [(q[2] if len(q) > 2 else 164, q[0], 191, q[0] + 9, q[1], S, 8, 'l') for q in items]


STATUS = [(3, 77, 26, 85, 'Attack', CY, 8, 'l', 'r'), (3, 86, 27, 95, 'Defense', CY, 8, 'l', 'r')]
STATS = ['Highest level', 'Monster Tome', 'Item Almanac', 'Labyrinth visits', 'Monsters slain', 'D.O.E.s slain',
         "Leader's steps", 'Total en earned']


def card(names):
    return ([(37, 17 + int(19.3 * i), 76, 26 + int(19.3 * i), n, W, 9, 'l', 'r') for i, n in enumerate(names)]
            + [(90, 17 + int(9.65 * i), 166, 26 + int(9.65 * i), t, W, 9, 'l', 'b') for i, t in enumerate(STATS)]
            + [(64, 132, 152, 142, 'Nice to meet you!', W, 9, 'l', 'r')])


ITEM_YS = (20, 29, 39, 48, 58, 68, 77, 87)
GEAR_YS = (105, 115, 125, 134)
T = {
 'p06_02_option': side((1, 'Reset'), (10, 'Cancel'))
    + [(12, 11, 46, 19, 'Sound', BLUE, 8, 'c', 'r'), (54, 11, 78, 19, 'Explore', BLUE, 8, 'c', 'r'),
       (88, 11, 112, 19, 'Battle', BLUE, 8, 'c', 'r'), (117, 11, 142, 19, 'Other', BLUE, 8, 'c', 'r'),
       (12, 20, 82, 28, 'BGM Volume', SEL, 9, 'l', 'r'), (12, 30, 82, 38, 'SE Volume', T_, 9, 'l', 'r'),
       (10, 101, 90, 112, 'BGM Volume', Y, 11, 'l', 'r'), (12, 114, 104, 123, 'Sets the BGM volume', NAVY, 9, 'l', 'r')],
 'p07_01_save': MENU + head((166, 'Put items and money in storage'))
    + rows(14, 85, (44, 55, 66, 77, 88, 99), ['Store', 'Take Out', 'Save', 'Lounge', 'Facility Lv.', 'Leave'], 0, 10, 10)
    + [(1, 119, 52, 129, 'Storage:', (100, 180, 250), 9, 'l', 'r'), (111, 119, 120, 129, '', W, 9, 'l', 'r'),
       (1, 133, 52, 142, 'Money stored:', (100, 180, 250), 9, 'l', 'r')],
 'p09_01_town': MENU + head((168, 'A small inn with a pleasant air.'), (218, 'Store items and money, save and more'))
    + rows(13, 85, (62, 73, 84, 95, 106), ['Hot Spring', 'Studio', 'Alehouse', 'Guild', 'Wharf'], 0, 9, 9),
 'p09_02_dungeon': MENU + low(['Nora', 'Sanira', 'Anato', 'Ichi'], 3),
 'p10_01_bs': [(56, 2, 143, 12, 'Add forging effects.', W, 9, 'l', 'r'), (153, 2, 219, 12, 'Button: forging list', W, 9, 'l', 'r'),
       (66, 12, 212, 22, "Button: check the gear's effect slots", W, 9, 'l', 'r'),
       (15, 40, 42, 48, 'Gear', W, 8, 'c', 'r'), (45, 40, 71, 48, 'Bag', BLUE, 8, 'c'), (73, 40, 91, 48, 'Store', BLUE, 8, 'c'),
       (195, 38, 232, 48, 'Needed', CY, 9, 'l', 'r'), (181, 49, 221, 59, 'Rainbow Shard', W, 9, 'l', 'r'),
       (180, 58, 220, 67, '1 (Stock:', W, 9, 'l', 'r'),
       (10, 101, 40, 112, 'Rod', Y, 11, 'l', 'r'), (135, 103, 179, 112, 'Usable by', W, 8, 'l', 'r'),
       (13, 114, 118, 123, 'A staff sturdy enough for battle', NAVY, 9, 'l', 'r'), (9, 132, 26, 142, 'BashA', W, 8, 'l', 'r')]
    + rows(22, 122, (48, 58, 67, 77), ['Rod', 'Spiked Bandages', 'Fleuret', 'Koshinata'], 0),
 'p11_01_job': head((132, 'Choose a class')) + [(16, 15, 47, 24, 'Status', W, 9, 'l'),
       (98, 20, 148, 32, 'Landsknecht', Y, 11, 'l', 'r'), (178, 20, 229, 32, 'Melee', GREEN, 11, 'r', 'l')]
    + [(100, 39 + int(9.7 * i), 228, 48 + int(9.7 * i), t, NAVY, 9, 'l', 'r') for i, t in enumerate(
       ['A classic physical attacker.', 'Good at close range, with fine', 'balance. Best for new players', 'and anyone unsure whom to pick.'])]
    + [(x, 92 + int(9.6 * r), x + 62, 101 + int(9.6 * r), t, SEL if not r + c else T_, 9, 'c', 'l')
       for r, q in enumerate(['Landsknecht Protector Runemaster', 'Medic Pirate Alchemist', 'Kenkaku Monk Gunner',
                              'Wanderer Ninja Farmer', 'Dancer Sovereign Hexer'])
       for c, (x, t) in enumerate(zip((22, 89, 155), q.split()))],
 'p11_02_name': side((0, 'Auto Fill'), (10, 'Cancel'))
    + [(79, 35, 98, 43, 'Symbol', BLUE, 8, 'c', 'b'), (110, 35, 131, 43, 'Kanji', BLUE, 8, 'c', 'b'),
       (44, 129, 76, 141, 'OK', BLUE, 10, 'c', 'b'), (111, 129, 154, 141, 'Cancel', BLUE, 10, 'c', 'b')],
 'p13_01_attack': MENU + low() + [(46, 1, 112, 11, 'Katia attacks!', W, 10, 'l')],
 'p13_02_skill': high() + [(192, 32, 237, 41, 'Set Leader', W, 9, 'l', 'r'), (178, 46, 237, 56, 'Raging Edge', W, 9, 'l', 'r'),
       (2, 46, 62, 56, 'Solid Spike', G, 9, 'l', 'r'), (3, 80, 47, 89, 'BLAST', W, 9, 'l', 'r'),
       (192, 80, 237, 89, 'Check Feet', G, 9, 'l', 'r'), (199, 89, 237, 99, 'Map', W, 9, 'l', 'r')],
 'p13_03_blast': MENU + low() + [(46, 1, 155, 12, 'Katia used Disperse!', W, 10, 'l')],
 'p13_04_kessyo': MENU + low(), 'p13_05_tenkai': MENU + low(),
 'p14_01_menu': high() + rows(12, 55, (38, 48), ['Items', ''], 0) + rows(12, 34, (48,), ['Skills'])
    + rows(12, 41, (58,), ['Party']) + rows(12, 49, (67, 77), ['Notes', 'System']) + rows(12, 55, (87,), ['Map']),
 'p14_02_item': [(17, 1, 45, 10, 'Items', T_, 8, 'c', 'r'), (51, 1, 69, 10, 'Mat.', BLUE, 8, 'c', 'r'),
       (74, 1, 98, 10, 'Key', BLUE, 8, 'c', 'r'), (41, 11, 46, 19, '', W, 8, 'l', 'l'), (65, 11, 69, 19, '', W, 8, 'l', 'l'),
       (94, 11, 98, 19, '', W, 8, 'l', 'l')]
    + side((9, 'Turn Page', 157), (20, 'Sort'), (30, 'Cancel'))
    + rows(21, 112, ITEM_YS, ['Short Sword', 'Leather Vest', 'Medica', 'Nectar', 'Bravant', 'Poison Potion',
                              'Ariadne Thread', 'Light Scroll'], 0)
    + [(10, 101, 80, 112, 'Short Sword', Y, 11, 'l', 'r'), (135, 103, 179, 112, 'Usable by', W, 8, 'l', 'r'),
       (14, 114, 132, 123, 'A one-handed sword of a handy length', NAVY, 9, 'l', 'r'), (9, 132, 26, 142, 'Cut A', W, 8, 'l', 'r')],
 'p14_03_iteminfo': rows(20, 170, (1, 17, 33), ['Broadsword', 'Life Belt', 'Large Loaf'], None, 13, 13)
    + [(3, 18, 14, 29, 'C', (190, 190, 190), 12, 'c', 'l')],
 'p14_04_skill': [(20, 0, 44, 8, 'Azusa', Y, 8, 'l'), (17, 30, 36, 38, 'Skill', BLUE, 8, 'c', 'r'),
       (40, 30, 65, 38, 'Blast', BLUE, 8, 'c', 'r'), (68, 30, 113, 38, 'Shortcut', BLUE, 8, 'c', 'r'),
       (12, 39, 81, 48, 'Rock Toss', SEL, 9, 'l', 'r'), (12, 49, 81, 57, 'Binding Strike', T_, 9, 'l', 'r'),
       (9, 99, 78, 111, 'Rock Toss', Y, 11, 'l', 'r'), (145, 100, 173, 111, 'TP cost', BLUE, 9, 'l', 'r'),
       (9, 114, 162, 123, 'Throws a stone to damage 1 foe in a fan', NAVY, 9, 'l', 'r'), (9, 124, 162, 134, 'in front.', NAVY, 9, 'l', 'r')]
    + side((9, 'Turn Page', 157), (20, 'Set Skill'), (30, 'Turn Off'), (39, 'Cancel')),
 'p14_05_skillset': [(30, 17, 70, 25, 'Sovereign', W, 9, 'l', 'r'), (15, 17, 27, 25, 'MAIN', W, 7, 'c', 'l'),
       (13, 31, 78, 40, 'Nobility Proof', Y, 9, 'l', 'r'), (13, 45, 78, 54, 'Attack Order', (205, 50, 60), 9, 'l', 'r'),
       (13, 88, 78, 97, 'Guard Order', Y, 9, 'l', 'r'), (128, 88, 193, 97, 'Reinforce', (165, 165, 165), 9, 'l', 'r'),
       (13, 117, 78, 126, 'Dendrology', Y, 9, 'l', 'r'), (184, 132, 208, 142, 'Auto', BLUE, 9, 'l', 'r')],
 'p15_01_status': [(18, 0, 65, 8, 'Nando', W, 8, 'c'), (18, 22, 58, 31, 'Landsknecht', W, 8, 'c')] + STATUS + side((1, 'Cancel'))
    + rows(21, 113, GEAR_YS[:3], ['Knife', 'Tweed', 'Leaf Sandals'])
    + rows(20, 113, GEAR_YS[3:], ['<------  Armor  ------>'], align='c'),
 'p16_01_kyoukati': rows(20, 170, (1, 17), ['Broadsword +6', 'Round Shield +2'], None, 13, 13),
 'p17_01_window_down': [(4, 29, 114, 39, '1st Branch Jungle Ruins B2F-4', Y, 9, 'l', 'r')]
    + side((39, 'Show Guide', 156), (49, 'Shortcut')),
 'p17_01_window_up': MENU + low() + [(46, 1, 91, 11, 'Katia used', W, 10, 'l'), (99, 1, 158, 11, 'Medica', W, 10, 'l')],
 'p17_02_window_down': [(4, 29, 120, 39, '4th Branch Viridescent Sea B11F-5', Y, 9, 'l', 'r')]
    + side((39, 'Show Guide', 156), (49, 'Shortcut')),
 'p17_03_step': MENU + low(), 'p17_04_takara': MENU + low(), 'p17_04_trap': MENU + low(),
 'p17_05_other': [(20, 104, 207, 117, '...(I am Bengt. A Medic.', NAVY, 11, 'l', 'r'),
       (20, 117, 166, 129, 'Surprised? I am speaking to you by', NAVY, 11, 'l', 'r'), (20, 129, 112, 141, 'telepathy.)', NAVY, 11, 'l', 'r')],
 'p17_06_result': [(72, 48, 168, 61, '1st Branch Jungle Ruins', W, 10, 'c'), (46, 76, 125, 88, '', (190, 90, 30), 10, 'c'),
       (125, 76, 193, 88, '', W, 10, 'c'), (74, 91, 166, 103, '', W, 10, 'c'), (74, 105, 166, 117, '', W, 10, 'c')],
 'p17_07_crystal': MENU + low(['Edda', 'Cindy', 'Milfan', 'Isabel'], 1), 'p17_08_dshop': MENU + low(),
 'p18_03_fort_up': [(46, 59, 192, 71, 'On the lower screen, choose a floor', NAVY, 10, 'c', 'b'),
       (46, 70, 192, 82, 'to build on or a fort to use', NAVY, 10, 'c', 'b'),
       (8, 103, 36, 112, 'Forts', BLUE, 9, 'c', 'r'), (8, 122, 36, 132, 'Sent', BLUE, 9, 'c', 'r')],
 'p18_04_fort_down': [(7, 14, 47, 25, 'Attack Fort', W, 9, 'l', 'r'), (4, 29, 116, 39, '4th Branch Viridescent Sea B8F-6', Y, 9, 'l', 'r'),
       (172, 69, 190, 79, 'Switch', W, 9, 'l', 'b')]
    + side((9, 'Chg. Floor', 159), (19, 'Fort', 171), (29, 'Fort List'), (39, 'Cancel')),
 'p18_05_fort_buy': side((1, 'Cancel')) + [(10, 32, 48, 43, 'Basic Fort', Y, 10, 'l', 'r'), (86, 32, 117, 43, 'Cost:', W, 10, 'r', 'l'),
       (10, 46, 130, 55, 'A basic fort with no special function', NAVY, 9, 'l', 'r'), (10, 56, 70, 65, 'Function: None', NAVY, 9, 'l', 'r'),
       (10, 65, 102, 75, 'Floor search: 1 area around', NAVY, 9, 'l', 'r'), (10, 75, 52, 84, 'Fort gear', NAVY, 9, 'l', 'r')]
    + rows(20, 72, (105, 114, 124, 133), ['Knife', 'Tweed', 'Buckler', 'Hide Boots'], colour=W)
    + rows(96, 110, (105, 114, 124, 133), ['Atk', 'Def', 'Def', 'Def'], colour=W),
 'p18_06_fort_axis': high() + rows(19, 126, (44, 55, 66), ['Force Time Forward', 'Go to Another Fort', 'To Town'], 0, 10, 10),
 'p18_07_defence': [(7, 14, 47, 25, 'Search Fort', W, 9, 'l', 'r'), (18, 30, 58, 39, 'Landsknecht', W, 8, 'c')] + STATUS
    + side((1, 'Fort Gear'), (10, 'Cancel'))
    + rows(21, 113, GEAR_YS, ['Broadsword', 'Spiked Leather', 'Targe', 'Strap Shoes'], colour=(150, 160, 160)),
 'p18_08_victory': [(16, 15, 41, 24, 'Menu', (215, 160, 175), 9, 'l')] + low(l=(225, 150, 70), w=(225, 175, 185)),
 'p19_01_help': MENU + head((181, 'Form a rescue party to save a party'), (152, 'that fell in a labyrinth'))
    + rows(14, 86, (44, 55, 66, 77, 88, 98, 109), ['Manage Guild', 'Rescue Party', 'Register', 'Learn Subclass', 'Advice',
                                                 'Facility Lv.', 'Leave'], 1, 10, 10)
    + [(129, 56, 218, 65, 'Please form a party', T_, 9, 'l', 'r'), (147, 118, 201, 128, 'Explorers:', (100, 180, 250), 9, 'l', 'r'),
       (229, 118, 238, 128, '', W, 9, 'l', 'r'), (147, 131, 201, 141, 'Guild Cards:', (100, 180, 250), 9, 'l', 'r'),
       (230, 131, 238, 141, '', W, 9, 'l', 'r')],
 'p20_01_card_up': card(['Edda', 'Cindy', 'Milfan', 'Isabel']) + [(123, 5, 183, 15, 'Team Sekaiju', W, 9, 'c', 'b'),
       (52, 104, 92, 114, 'Razim Rescue', GREEN, 9, 'l', 'r'), (52, 113, 128, 124, 'Proof that you conquered', W, 9, 'l', 'r')],
 'p20_02_card_down': [(18, 0, 52, 8, 'Cindy', W, 8, 'c'), (18, 22, 58, 31, 'Protector', W, 8, 'c')] + STATUS
    + side((9, 'Chg. Card', 156), (20, 'Skill List'), (30, 'Cancel'))
    + rows(21, 112, GEAR_YS, ['Beagalltach +1', 'Round Shield +4', 'Ring Mail', 'Ivy Anklets']),
 'p20_03_othercard': card(['Suigen', 'Bruno', 'Kaki', 'Isabel']) + [(123, 5, 184, 15, 'Midgard Scouts', W, 9, 'c', 'b'),
       (52, 104, 126, 114, "Oberfay's Handyman", GREEN, 9, 'l', 'r'), (52, 113, 169, 123, 'Proof that you completed some of the', W, 9, 'l', 'r'),
       (52, 123, 169, 132, "Alehouse Golden-Barley's quests", W, 9, 'l', 'r')],
}
# keep the picture's own row under a two-line text that needs no second line in Japanese
DRAW = {
 'p17_06_result': [(40, 76, 200, 88, 'Team Sekaiju was felled by an iron ball', W, 10, 'c'), (40, 91, 200, 103, 'on B5F,', W, 10, 'c'),
                   (40, 105, 200, 117, 'and this adventure came to an end', W, 10, 'c')],
 'p20_01_card_up': [(52, 122, 160, 132, 'the 1st labyrinth', W, 9, 'l')],
}


def wipe(a, x0, y0, x1, y1, how):
    l, r = a[y0:y1, x0 - 1].copy(), a[y0:y1, min(x1, a.shape[1] - 1)].copy()
    if how != 'b':
        l = r = l if how == 'l' else r
    t = np.linspace(0, 1, x1 - x0)[None, :, None]
    a[y0:y1, x0:x1] = l[:, None] * (1 - t) + r[:, None] * t


def relabel(n, im):
    a = np.asarray(im.convert('RGB')).astype(np.float32).copy()
    hole, todo = np.zeros(a.shape[:2], bool), []
    for q in T.get(n, ()):
        x0, y0, x1, y1, t, c, size, al = q[:8]
        if len(q) == 9:
            wipe(a, x0, y0, x1, y1, q[8])
        else:
            p = a[y0:y1, x0:x1]
            if c is S:
                hit = p.max(2) - p.min(2) < 45
                c = (215, 215, 215)
            else:
                d = np.abs(p - np.array(c)).sum(2)
                hit = d < (260 if sum(c) > 500 and n != 'p18_08_victory' else 200)
            m = np.zeros_like(hole)
            m[y0:y1, x0:x1] = hit
            m = tutotext.dilate(m, 1)
            k = np.zeros_like(hole)
            k[y0:y1, x0:x1] = True
            hole |= m & k
        todo.append(((x0, y0, x1, y1), t, c, size, al))
    if not todo:
        return im
    b = tutotext.fill(a.clip(0, 255).astype(np.uint8), hole)
    rgba = np.dstack([b, np.full(b.shape[:2], 255, np.uint8)])
    for box, t, c, size, al in todo + [(q[:4], *q[4:]) for q in DRAW.get(n, ())]:
        if t:
            imgtext.label(rgba, box, t, size, al, erase=False, colour=(*c, 255))
    return Image.fromarray(rgba[..., :3], 'RGB')


def apply(inner):
    """relabel the pictures inside the unpacked texture archive; returns how many"""
    import etc1
    n = 0
    for f in inner['JPN_ja_texture.arc'].files:
        k = f[1].rsplit('/', 1)[-1][:-6]
        if k in T:
            f[2] = etc1.encode(f[2], relabel(k, etc1.decode(f[2])))
            n += 1
    assert n == len(T), n
    return n


if __name__ == '__main__':
    import etc1
    import manual
    _, inner = manual.load()
    os.makedirs(sys.argv[2], exist_ok=True)
    for f in inner['JPN_ja_texture.arc'].files:
        k = f[1].rsplit('/', 1)[-1][:-6]
        if k in T:
            relabel(k, etc1.decode(f[2])).save(os.path.join(sys.argv[2], k + '.png'))
