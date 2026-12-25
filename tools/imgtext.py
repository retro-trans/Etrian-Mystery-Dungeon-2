#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""imgtext.py - redraw the Japanese labels inside the game's textures in English.

  python tools/imgtext.py preview OUT.png [REGEX]   before and after, side by side
  python tools/imgtext.py write DIR                 write the changed .img files to DIR

Every label is a box (x0, y0, x1, y1) in texture pixels. The box is cleared row by row from
the colours at its left and right edges, then the English is drawn in the old text colour,
squeezed to fit. Only pixels inside the boxes change; format and size stay the same.
"""
import os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import images

FONTS = os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts')
FACE = {'n': 'ARIALNB.TTF', 'b': 'arialbd.ttf', 'o': 'candarab.ttf', 'i': 'ARIALNBI.TTF', 'r': 'arial.ttf'}
SS = 8


def mask(text, w, h, size, face, align):
    """coverage 0..1 of TEXT in a w x h box, squeezed when too wide"""
    f = ImageFont.truetype(os.path.join(FONTS, FACE[face]), size * SS)
    lines = text.split('\n')
    lh = h / len(lines)
    out = Image.new('L', (w * SS, h * SS), 0)
    asc = f.getbbox('H')[3]
    cap = asc - f.getbbox('H')[1]
    for i, t in enumerate(lines):
        x0, _, x1, _ = f.getbbox(t)
        im = Image.new('L', (x1 - x0 + 2 * SS, size * SS * 2), 0)
        ImageDraw.Draw(im).text((SS - x0, 0), t, font=f, fill=255)
        if im.width > w * SS:
            im = im.resize((w * SS, im.height), Image.LANCZOS)
        x = {'l': 0, 'c': (w * SS - im.width) // 2, 'r': w * SS - im.width}[align]
        y = int((lh * i + lh / 2) * SS + cap / 2 - asc)
        y = round(y / SS) * SS
        out.paste(im, (x, y), im)
    return np.asarray(out.resize((w, h), Image.BOX), np.float32) / 255


def clear(a, box, bg=None, ref=0):
    """bg: None = blend the two edges; 'flat' = the box's commonest colour; 'none' = transparent.
    ref: take the edges from REF rows higher, where the same background has less text"""
    x0, y0, x1, y1 = box
    if bg == 'none':
        a[y0:y1, x0:x1] = 0
        return
    if bg == 'flat':
        v, n = np.unique(a[y0:y1, x0:x1].reshape(-1, 4), axis=0, return_counts=True)
        a[y0:y1, x0:x1] = v[n.argmax()]
        return
    if ref:
        a[y0:y1, x0:x1] = a[y0 - ref:y1 - ref, x0:x1]
    l, r = a[y0:y1, x0].astype(np.float32), a[y0:y1, x1 - 1].astype(np.float32)
    t = np.linspace(0, 1, x1 - x0)[None, :, None]
    a[y0:y1, x0:x1] = l[:, None] * (1 - t) + r[:, None] * t


def ink(old, new):
    d = np.abs(old[..., :3].astype(int) - new[..., :3].astype(int)).sum(2)
    d[old[..., 3] < new[..., 3] * .9] = 0       # rounded corners are not text
    if d.max() < 30:
        return None
    return np.median(old[d >= d.max() * .85], axis=0)


def blend(a, box, m, colour):
    x0, y0, x1, y1 = box
    p = a[y0:y1, x0:x1].astype(np.float32)
    ca = colour[3] / 255 * m
    pa = p[..., 3] / 255
    oa = ca + pa * (1 - ca)
    rgb = (np.asarray(colour[:3])[None, None] * ca[..., None] + p[..., :3] * (pa * (1 - ca))[..., None])
    p[..., :3] = np.where(oa[..., None] > 0, rgb / np.maximum(oa, 1e-6)[..., None], p[..., :3])
    p[..., 3] = oa * 255
    a[y0:y1, x0:x1] = np.clip(p + .5, 0, 255)


def grow(m):
    p = np.pad(m, 1)
    return np.max([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx]
                   for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)


def label(a, box, text, size=12, align='c', face='n', colour=None, edge=None, erase=True,
          bg=None, ref=0, cells=0):
    old = a[box[1]:box[3], box[0]:box[2]].copy()
    if erase:
        clear(a, box, bg, ref)
    if not text:
        return
    c = colour if colour is not None else ink(old, a[box[1]:box[3], box[0]:box[2]])
    if c is None:
        raise ValueError('no text found in %s for %r' % (box, text))
    if cells:                                   # one letter per CELLS pixels
        m = np.zeros((box[3] - box[1], box[2] - box[0]), np.float32)
        for i, t in enumerate(text):
            m[:, i * cells:(i + 1) * cells] = mask(t, cells, box[3] - box[1], size, face, 'c')
    else:
        m = mask(text, box[2] - box[0], box[3] - box[1], size, face, align)
    if edge is not None:
        blend(a, box, grow(m), edge)
    blend(a, box, m, c)


CLASSES = ['Landsknecht', 'Protector', 'Gunner', 'Runemaster', 'Medic', 'Dancer', 'Hexer', 'Ninja',
           'Sovereign', 'Sovereign', 'Wanderer', 'Alchemist', 'Monk', 'Pirate', 'Farmer', 'Kenkaku']
S = {}                                          # texture -> [(box, text, options)]


def add(n, x0, y0, x1, y1, text, **k):
    if n.startswith('tab_'):
        k.setdefault('bg', 'flat')
    S.setdefault(n, []).append(((x0, y0, x1, y1), text, k))


def rows(n, x0, x1, y0, h, texts, step=None, **k):
    for i, t in enumerate(texts):
        if t is not None:
            add(n, x0, y0 + i * (step or h), x1, y0 + i * (step or h) + h, t, **k)


rows('bt_decision', 12, 84, 4, 16, ['OK', 'OK', 'Cancel', 'Cancel'], 24, size=13)
rows('bt_manual', 10, 86, 4, 16, ['Manual'] * 4, 24, size=13)
rows('bt_manual', 106, 182, 4, 16, ['View Skill'] * 4, 24, size=13)
rows('bt_manual', 202, 278, 4, 16, ['Semi-Auto'] * 4, 24, size=13)
rows('bt_manual', 298, 337, 4, 16, ['Auto'] * 2, 24, size=13)
rows('bt_manual', 298, 374, 52, 16, ['Register'] * 3, 24, size=13)
rows('bt_manual', 394, 433, 4, 16, ['Auto'] * 2, 24, size=13)
rows('bt_manual', 394, 470, 52, 16, ['Finish'] * 2, 24, size=13)
rows('bt_reward', 12, 84, 4, 16, ['Receive', 'Receive', 'Sell', 'Sell'], 24, size=13)
for x in (0, 64):
    add('bt_status', x + 5, 20, x + 59, 34, 'Status', size=13)
    add('bt_status', x + 5, 60, x + 59, 74, 'Back', size=13)
add('cit_capa', 6, 1, 58, 17, 'Forts')
add('cit_capa', 6, 31, 58, 47, 'Sent')
add('cit_floor', 31, 15, 63, 32, 'Switch')
for x in (0,):
    add('tab_all', 6, 2, 138, 17, 'Equipment & Items')
    add('tab_all', 6, 34, 138, 49, 'Equipment & Items')
    add('tab_all', 147, 2, 173, 17, 'Feet')
    add('tab_all', 147, 34, 173, 49, 'Feet')
    for y in (18, 50):
        add('tab_all', 127, y, 141, y + 13, '')
        add('tab_all', 160, y, 173, y + 13, '')
for x in (0, 128):
    add('tab_bar01', x + 2, 18, x + 52, 32, 'Requests')
    add('tab_bar01', x + 66, 18, x + 116, 32, 'Done')
    for i, t in enumerate(['Wpn', 'Armor', 'Acc.', 'Use']):
        add('tab_dic_i', x + 2 + 32 * i, 18, x + 30 + 32 * i, 32, t)
    add('tab_dic_i', x + 2, 50, x + 28, 64, 'Mat.')
    add('tab_dun', x + 2, 2, x + 69, 16, 'Mystery -')
    add('tab_dun', x + 74, 2, x + 126, 16, 'Mystery')
    add('tab_dun', x + 2, 18, x + 62, 32, 'Mystery +')
    add('tab_sk', x + 2, 2, x + 37, 16, 'Skill')
    add('tab_sk', x + 42, 2, x + 116, 16, 'Shortcut')
    add('tab_sk', x + 2, 18, x + 45, 32, 'Blast')
    add('tab_status', x + 2, 2, x + 61, 16, 'Ailments')
    add('tab_status', x + 66, 2, x + 125, 16, 'Buffs')
    add('tab_status', x + 2, 18, x + 37, 32, 'Other')
    for i, (t, w, s) in enumerate([('Items', 52, 'I'), ('Mat.', 37, 'M'), ('Key Items', 52, 'K'), ('Feet', 28, 'F')]):
        add('tab_list01', x + 2, 2 + 16 * i, x + w, 16 + 16 * i, t)
        add('tab_list01', x + 114, 2 + 16 * i, x + 126, 16 + 16 * i, s)
    add('tab_list01', x + 2, 66, x + 53, 80, 'Items')
    add('tab_list01', x + 41, 81, x + 53, 95, '')
    add('tab_list01', x + 66, 66, x + 108, 80, 'Key')
    add('tab_list01', x + 95, 81, x + 109, 95, '')
    add('tab_list01', x + 2, 98, x + 37, 112, 'Mat.')
    add('tab_list01', x + 25, 113, x + 38, 127, '')
    add('tab_list01', x + 66, 98, x + 92, 112, 'Feet')
    add('tab_list01', x + 81, 113, x + 93, 127, '')
    for i, (t, w, s) in enumerate([('Weapon', 36, 'W'), ('Armor', 36, 'A'), ('Accessory', 61, 'Ac'),
                                   ('Items', 45, 'It'), ('Gear', 45, 'G'), ('Shd', 21, 'Sh'),
                                   ('Stock', 30, 'St'), ('Bag', 45, 'B')]):
        add('tab_shop01', x + 2, 1 + 16 * i, x + w, 15 + 16 * i, t)
        add('tab_shop01', x + 65, 1 + 16 * i, x + 77, 15 + 16 * i, s)
for x in (0, 64):
    for y, t in ((50, 'Basic'), (82, 'Explorer'), (114, 'Search')):
        add('tab_guild', x + 2, y, x + 37, y + 13, t)
    for y, t in ((34, 'Symbol'), (50, 'Kanji'), (66, 'Dict.')):
        add('tab_name_e', x + 4, y, x + 49, y + 13, t)
add('tab_labo_r', 66, 18, 116, 32, 'List')
add('tab_labo_r', 194, 18, 244, 32, 'List')
for i, c in enumerate(CLASSES):
    add('sk_cus_cl', 1, 1 + 16 * i, 86, 16 + 16 * i, c, face='i', size=13, align='l', bg='none',
        colour=(255, 255, 255, 255))
add('win_cap_item3', 2, 1, 77, 16, 'Usable by', edge=(0, 0, 0, 255), colour=(255, 255, 255, 255), align='l',
    bg='none')
add('win_cap_item3', 2, 17, 77, 32, 'Item info', edge=(0, 0, 0, 255), colour=(255, 255, 255, 255), align='l',
    bg='none')
for y in (72, 88):
    add('win_caption01', 0, y, 120, y + 14, 'LPGRMDHNSW', size=12, face='b', bg='flat', cells=12)
add('win_cap_blast', 156, 4, 224, 21, 'COST', size=14)
add('win_cap_sk', 177, 4, 226, 21, 'TP cost', size=14)
add('win_cap_word_sk', 177, 4, 226, 21, 'TP cost', size=14)
add('win_mat_bank', 55, 5, 118, 21, 'Materials', size=14)
add('win_mat_bank02', 11, 4, 73, 21, 'Materials', size=14)
add('win_mat_bank02', 86, 4, 148, 21, 'Sources', size=14)
add('win_mat_bank03', 48, 5, 112, 21, 'Sources', size=14)


def found(n, a='Found at', b='Dropped by', w=104, y=0):
    add(n, 5, 23 - y, 84, 39 - y, a, align='l', face='n', size=12)
    add(n, 125, 51 - y, 154, 66 - y, 'etc.', face='n', size=12)
    add(n, 5, 65 - y, w, 80 - y, b, align='l', face='n', size=12)


found('win_mat_bank03')
found('win_mat_cost21')
found('win_skill_item03', 'Defeated at', 'Type', 44)
for n in ('01', '02', '03'):
    add('win_mat_cost' + n, 21, 5, 67, 21, 'To Buy', size=14)
    add('win_mat_cost' + n, 74, 5, 120, 21, 'To Forge', size=14)
    add('win_mat_cost' + n, 126, 5, 155, 21, 'Price', size=14)
for n, t in (('11', 'To Buy'), ('12', 'To Buy'), ('21', 'Sources'), ('22', 'Sources')):
    add('win_mat_cost' + n, 21, 5, 67, 21, t, size=14)
    add('win_mat_cost' + n, 74, 5, 101, 21, 'Price', size=14)
for n in ('03', '12', '22'):
    add('win_mat_cost' + n, 8, 39, 42, 56, 'Price', face='n', align='l')
add('win_member', 46, 1, 126, 17, 'Party', size=14)
add('win_member02', 46, 1, 126, 17, 'Party', size=14)
add('win_quest', 30, 5, 96, 21, 'Conditions', size=14)
add('win_st_atk_def', 3, 1, 46, 15, 'Attack')
add('win_st_atk_def', 3, 17, 46, 31, 'Defense')
add('win_st_eqab', 11, 1, 125, 16, 'Equip Sets')

W, B = (232, 232, 232, 255), (0, 0, 0, 220)
G1 = [
    ['OK', 'Enter', 'List', 'Play/Stop', 'Attack', 'Send', 'Return', 'Build', 'Dismantle', 'Cancel', 'Back',
     'End', 'Change', 'Finish', 'Arrange', 'Sections'],
    ['Rename', 'All at once', 'Fort List', 'Delete', 'All', 'Best Gear', 'Move', 'Same as last', 'Tidy',
     'Sort', 'Skills', 'Info', 'Grid', 'Get', 'Set Skills', ('Set', 42)],
    ['Select', 'Select', 'Page', 'Move', 'Cursor', ('Switch', 33), 'Chg. Leader', 'Chg. Leader', ('Store', 29),
     ('Buy', 29), ('Sell', 29), ('Report', 29), ('Help', 28), ('Fort', 28), None, None],
    ['Next Set', 'Seals', 'Switch', 'Move', ('Tabs', 28), ('Rotate', 34), 'Remove', 'Fort Gear', ('Quest', 29),
     ('Ask', 29), ('Mission', 29), ('Touch', 29), 'Scroll', 'Shortcut', None, None]]
for c, col in enumerate(G1):
    for i, t in enumerate(col):
        if t:
            t, x = t if isinstance(t, tuple) else (t, 18)
            add('guide01', c % 2 * 64 + x, i * 16 + (256 if c > 1 else 0) + 1, c % 2 * 64 + 64,
                i * 16 + (256 if c > 1 else 0) + 16, t, guide=1)
add('guide01', 28, 481, 84, 496, 'Menu', guide=1)
add('guide01', 27, 497, 88, 512, 'Submenu', guide=1)
G2 = [
    ['Diagonal', 'Turn', 'Look Around', 'Msg. Log', 'March', 'Dash', 'Chg. Leader', 'Spread Out'],
    ['Show Guide', 'Next Guide', 'Next Guide', 'Set Skill', None, None, None, 'Turn Page']]
for c, col in enumerate(G2):
    for i, t in enumerate(col):
        if t:
            add('guide01', 128 + c * 64 + 4, i * 32 + 16, 192 + c * 64, i * 32 + 32, t, guide=1)
for i, (t, u) in {4: ('Tap:', 'Item'), 5: ('Edit', 'Message'), 6: ('Welcome', 'Explorer')}.items():
    add('guide01', 210, i * 32 + 1, 256, i * 32 + 16, t, guide=1)
    add('guide01', 196, i * 32 + 16, 256, i * 32 + 32, u, guide=1)
for i, t in enumerate(['Character', 'Change Floor', 'Change Card']):
    add('guide01', 132, 272 + i * 32, 192, 288 + i * 32, t, guide=1)
add('guide01', 196, 272, 256, 288, 'Turn Page', guide=1)
add('guide01', 210, 289, 256, 304, 'Change', guide=1)
add('guide01', 196, 304, 256, 320, 'Auto Mode', guide=1)
add('guide01', 156, 353, 214, 368, 'Subclass', guide=1)
add('guide01', 156, 368, 214, 384, 'Skill List', guide=1)
for i, t in enumerate(['Set Char.', 'Action', 'Place', 'View', 'Add Card']):
    add('guide01', 146, 385 + 16 * i, 192, 400 + 16 * i, t, guide=1)
for i, t in enumerate(['Reset', 'Chg. List', 'Auto Fill', 'Options', 'Turn Off', 'Skill List', 'Effects']):
    add('guide01', 210, 385 + 16 * i, 256, 400 + 16 * i, t, guide=1)
add('guide01', 156, 497, 206, 512, 'Status', guide=1)
for i, (t, x) in enumerate([('Add New Cards', 20), ('Next Menu', 35), ('Change Leader', 35), ('Spread ON/OFF', 35),
                            ('Enter Name', 67), ('Enter', 94), ('Tabs', 82), ('Rotate', 82), ('Action', 67),
                            ('Switch Class', 31)]):
    add('guide02', x, 16 * i + 1, 127, 16 * i + 16, t, guide=1)
add('guide02', 53, 236, 127, 253, 'Message Link', guide=1)
rows('guide03', 19, 63, 1, 15, ['Retake', 'Accepted', 'Received', 'Achieved', 'Reported'], 16, guide=1,
     colour=(90, 200, 255, 255))
for r, ts in enumerate([['Buy'] * 3 + ['Delete'], ['Down-\nload'] * 3 + ['Delete'], ['Add\nFunds'] * 3 + ['Delete'],
                        ['Close'] * 3]):
    for c, t in enumerate(ts):
        add('dlc_menu', 260 + 56 * c, 64 * r + (20 if r == 3 else 22), 308 + 56 * c, 64 * r + (40 if r == 3 else 60),
            t, size=14, **({'late': 64 * r} if c < 3 else {}))
add('dlc_menu', 6, 196, 38, 212, 'Price')
add('dlc_menu', 16, 220, 80, 236, 'Bought')
add('dlc_menu', 16, 244, 80, 260, 'Received')
add('dlc_menu', 160, 193, 208, 208, 'Price')
add('dlc_menu', 131, 233, 235, 248, 'Blocks Needed')
add('dlc_menu', 270, 260, 306, 277, 'Funds')
add('dlc_menu', 270, 284, 306, 301, 'Funds')
add('key_board000', 328, 112, 372, 130, 'Conv.', size=13)
add('key_board000', 328, 272, 372, 290, 'Conv.', size=13)

for i, t in enumerate(['Cut', 'Bash', 'Stab']):
    add('icon', 16 * i + 1, 97, 16 * i + 15, 111, t, size=11)
add('icon', 65, 129, 79, 143, 'Fort', size=11, bg='flat')
add('icon', 98, 130, 110, 142, 'S', size=14, bg='flat', face='b')
add('icon', 226, 146, 238, 158, 'C', size=14, bg='flat', face='b')
add('icon', 208, 128, 256, 144, 'Cursor', size=13, bg='none', colour=(0, 130, 255, 255), edge=(5, 20, 50, 255))
for i, t in enumerate('TUD'):                # developer markers: temporary, unused, debug
    add('icon', 210 + 16 * i, 243, 220 + 16 * i, 252, t, size=11, bg='flat', face='b')
add('icon', 163, 306, 175, 318, 'St', size=12, bg='flat')
add('icon', 0, 289, 73, 303, 'Usable by', edge=(0, 0, 0, 255), colour=(200, 200, 200, 255), align='l', bg='none')
add('icon', 0, 305, 73, 319, 'Item info', edge=(0, 0, 0, 255), colour=(200, 200, 200, 255), align='l', bg='none')
for n in 'lms':
    add('sequ_' + n, 147, 71, 183, 86, 'Turns', size=12)
for x in (0, 128):
    for x0, y0, x1, t in ((3, 2, 60, 'Sound'), (66, 2, 117, 'Explore'), (2, 18, 53, 'Battle'), (66, 18, 109, 'Other')):
        add('win_option', x + x0, y0, x + x1, y0 + 13, t, bg='flat')
add('win_sk_cap', 178, 9, 226, 26, 'TP cost', size=14)
add('cit_mem_slot', 43, 33, 65, 44, 'ATK', size=11)
add('cit_mem_slot', 87, 33, 111, 44, 'DEF', size=11)
for y in (0, 192):
    for x in (112, 144, 176, 208):
        add('cit_status', x + 1, y + 8, x + 22, y + 22, 'Sent', size=11, bg='flat')
        add('cit_status', x + 7, y + 22, x + 22, y + 38, '', bg='flat')
add('cit_status', 126, 152, 230, 182, 'Labyrinth Map', size=17, bg='none', face='b', colour=(0, 170, 255, 255),
    edge=(0, 80, 160, 200))


def guide_base(a, name):
    """clean guide rows: at each place in a row type, the least covered pixel among all rows"""
    def least(cells):
        c = np.stack(cells)
        i = c[..., 3].argmin(0)
        return np.take_along_axis(c, i[None, ..., None], 0)[0]
    out = a.copy()

    def put(places, w, h):
        base = least([a[y:y + h, x:x + w] for x, y in places])
        for x, y in places:
            out[y:y + h, x:x + w] = base
        return base
    if name == 'guide02':
        put([(0, 16 * i) for i in range(10)], 128, 16)
        out[236:253, 40:128] = np.where(a[236:253, 40:128, 3:] > 0, out[4:5, 40:128], 0)
    elif name == 'guide03':
        put([(0, 16 * i) for i in range(5)], 64, 16)
    else:
        return guide01_base(a)
    return out


def guide01_base(a):
    """guide01 rows are black, 191 or 143 strong on alternate lines, times a fade that depends only on x"""
    out = a.copy()
    cells = ([(x, y, 64, 16) for x in (0, 64) for y in range(0, 480, 16)] +
             [(x, y, 64, 32) for x in (128, 192) for y in range(0, 352, 32)] +
             [(x, y, 64, 16) for x in (128, 192) for y in range(384, 512, 16)] +
             [(0, 480, 128, 16), (0, 496, 128, 16), (128, 352, 128, 16), (128, 368, 128, 16), (128, 496, 64, 16)])
    for x, y, w, h in cells:
        fade = np.minimum(1, np.min([a[j, x:x + w, 3] / (191. if j % 2 else 143.) for j in range(y + 1, y + h)], axis=0))
        for j in range(y + 1, y + h):
            out[j, x:x + w] = 0
            out[j, x:x + w, 3] = np.clip(fade * (191 if j % 2 else 143), 0, 255).round()
    return out


def erase_strokes(a, clean, box):
    """erase the old strokes in and just around the box; button icons (blue) and their outline stay"""
    x0, y0, x1, y1 = box
    v = a.astype(int)
    icon = np.pad((v[..., 2] - v[..., 0] > 40) & (v[..., 3] > 60), 2)
    icon = np.max([np.roll(icon, (i, j), (0, 1)) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)
                   if abs(i) + abs(j) < 4], axis=0)[2:-2, 2:-2]
    up = 0 if x0 > 192 and y0 in (48, 80) else 4 if (y1 - y0) == 16 and y0 % 32 == 16 and x0 > 128 and y0 < 352 else 0
    x0, x1, y0 = max(0, x0 - 5), min(a.shape[1], x1 + 4) if x1 % 64 else x1, y0 - up
    gone = ~icon[y0:y1, x0:x1]
    a[y0:y1, x0:x1][gone] = clean[y0:y1, x0:x1][gone]


def class_bars():
    """banners: rebuild the leaves behind the names from the banners whose name leaves them free"""
    n = ['bar_cl%03d' % (10 * i) for i in range(1, 16)]
    ims = np.stack([np.asarray(images.decode(os.path.join(images.DIR, x + '.img'))) for x in n])
    v = ims.astype(int)
    fill = (v[..., 2] > 200) & (v[..., 3] > 200)
    fill[:, :, :56] = fill[:, :, 376:] = False
    near = np.zeros_like(fill)
    for dy in range(-6, 7):
        for dx in range(-6, 7):
            near |= np.roll(fill, (dy, dx), (1, 2))
    m = np.ma.masked_array(ims.astype(np.float32), np.repeat(near[..., None], 4, 3))
    base = np.ma.median(m, axis=0)
    hole = np.ma.getmaskarray(base)[..., 0]
    base = base.filled(0)
    good = [np.nonzero(~hole[:, x])[0] for x in range(hole.shape[1])]
    for y, x in zip(*np.nonzero(hole)):
        c = [(abs(x - q) + abs(y - p), p, q) for q in range(max(0, x - 8), min(hole.shape[1], x + 9))
             for p in good[q][np.abs(good[q] - y).argsort()[:1]]] if good else []
        if c:
            base[y, x] = base[min(c)[1], min(c)[2]]
    print('banner pixels never free of text:', int(hole.sum()))
    ramp = np.zeros((ims.shape[2], 3), np.float32)
    seen = [x for x in range(ims.shape[2]) if fill[:, :, x].any()]
    for x in seen:
        ramp[x] = np.median(v[..., x, :3][fill[:, :, x]], axis=0)
    for c in range(3):
        ramp[:, c] = np.interp(np.arange(len(ramp)), seen, ramp[seen, c])
    names = CLASSES[:5] + ['Dancer', 'Hexer', 'Ninja', 'Sovereign'] + CLASSES[10:]
    for x, t in zip(n, names):
        a = base.astype(np.uint8)
        box = (56, 8, 376, 40)
        k = mask(' '.join(t.upper()), 320, 32, 29, 'o', 'c')
        g = grow(grow(k))
        blend(a, box, g * .8, (10, 25, 50, 255))
        p = a[8:40, 56:376].astype(np.float32)
        p[..., :3] = p[..., :3] * (1 - k[..., None]) + ramp[None, 56:376] * k[..., None]
        p[..., 3] = np.maximum(p[..., 3], k * 255)
        a[8:40, 56:376] = p
        yield x, a


CAUTION = ('Thank you for your purchase.', ['<Notice>', 'Distributing or sharing game software over the internet',
           'without the permission of its rights holders,', '', 'and downloading it while knowing that it was',
           'shared illegally, are strictly prohibited by law.', '', 'Thank you for your understanding and cooperation.'])


def caution():
    im = np.asarray(images.decode(os.path.join(images.DIR, 'sys10_caution.img')))
    a = im.copy()
    a[..., :3] = 0
    h, w = a.shape[:2]
    k = w / 512
    f = lambda y0, y1, t, s, c: label(a, (int(20 * k), int(y0 * k), int(492 * k), int(y1 * k)), t, int(s * k),
                                      face='b', colour=c, erase=False)
    f(38, 60, CAUTION[0], 16, (0, 160, 255, 255))
    for i, t in enumerate(CAUTION[1]):
        if t:
            f(78 + 18 * i, 96 + 18 * i, t, 12, (255, 255, 255, 255))
    return a


LOGOS = ['Jungle Ruins', 'Emerald Hollow', 'Wyrmwind Pass', 'Viridescent Sea', 'Ravenous Ergs', 'Phantasmal Ivory',
         'Macabre Inselberg', 'Aqueous Passage', 'Ancient Circuitry', 'Crystal Crag', 'Valley of Lament',
         'Hyperspatial Sea']


def blur(a, r):
    from PIL import ImageFilter
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(float) / 255


def logo(name, text, size, face, glow):
    """a title: the old lettering's colours (spread sideways) inside the new letters, same outline or glow"""
    a = np.asarray(images.decode(os.path.join(images.DIR, name + '.img'))).astype(float)
    h, w = a.shape[:2]
    lum = a[..., :3].mean(2)
    # glow titles: translucent coloured letters on an opaque white glow
    core = (a[..., 3] > 60) & (a[..., 3] < 235) & (lum < 200) if glow else (a[..., 3] > 240) & (lum > 90)
    yy, xx = np.nonzero(core)
    top, bot = yy.min(), yy.max()
    col = a[core]
    out = np.zeros_like(a)
    m = np.zeros((h, w))
    pad = 6
    mid = (top + bot + 1) // 2
    box = (pad, max(0, mid - 22), w - pad, min(h, mid + 22))
    m[box[1]:box[3], box[0]:box[2]] = np.minimum(mask(text, box[2] - box[0], box[3] - box[1], size, face, 'c'), 1)
    used = np.nonzero(m.max(0) > 0)[0]
    lo, hi = used.min(), used.max()
    for x in range(w):                               # the colour at the same relative place in the old title
        sx = xx.min() + (min(max(x, lo), hi) - lo) / max(1, hi - lo) * (xx.max() - xx.min())
        for y in range(h):
            k = np.exp(-((xx - sx) / 14.0) ** 2 - ((yy - y) / 2.5) ** 2) + 1e-9 * np.exp(-abs(yy - y) / 4.0)
            out[y, x] = (col * k[:, None]).sum(0) / k.sum()
    halo = np.clip(blur(m, 2.2 if glow else 1.3) * (3.2 if glow else 3.5), 0, 1)
    back = np.array([255, 255, 255.] if glow else [0, 10, 30.])
    out[..., :3] = out[..., :3] * m[..., None] + back * (1 - m[..., None])
    out[..., 3] = out[..., 3] * m + halo * 255 * (1 - m)
    return np.clip(out, 0, 255).round().astype(np.uint8)


def logos():
    nth = lambda n: '%d%s' % (n, {1: 'st', 2: 'nd', 3: 'rd'}.get(n, 'th'))
    for i, t in enumerate(LOGOS):
        n = 'lg_dr%03d' % (10 * i + 10)
        yield n, logo(n, nth(i + 1) + ' Branch', 19, 'i', True)
        yield n + 'n', logo(n + 'n', t, 30, 'i', True)
    yield 'lg_tw01', logo_left('lg_tw01', 'Explorers Guild')
    for n in ('01', '02', '03', '04', '07'):        # the Japanese half of the facility cards
        a = np.asarray(images.decode(os.path.join(images.DIR, 'lg_tw%sj.img' % n))).copy()
        a[:] = 0
        yield 'lg_tw%sj' % n, a


def logo_left(name, text):
    a = logo(name, text, 21, 'o', False)
    x = np.nonzero(a[..., 3].max(0))[0].min()
    return np.roll(a, 6 - x, 1)


def class_tabs():
    """win_cap_item2: slanted class tabs of the fort screen, three stacked letters each"""
    a = np.asarray(images.decode(os.path.join(images.DIR, 'win_cap_item2.img'))).copy()
    names = 'Lnd Pro Gun Run Med Dan Hex Nin Sov Wan Alc Mnk Pir Far Ken'.split()
    for row, y0 in enumerate((0, 32)):
        for i, nm in enumerate(names):
            c = a[y0:y0 + 32, i * 32:i * 32 + 32]
            old, edge = c.copy(), {}
            v, n = np.unique(c[c[..., 3] > 200], axis=0, return_counts=True)
            fill = v[n.argmax()]
            ys = np.nonzero((c[..., 3] > 200).any(1))[0]
            for y in ys:
                xs = np.nonzero(c[y, :, 3] > 200)[0]
                edge[y] = (xs[0], xs[-1])
                if ys[0] + 2 <= y <= ys[-1] - 2:
                    c[y, xs[0] + 2:xs[-1] - 1] = fill
            ink_ = np.array([0, 40, 90, 255.]) if row == 0 else np.array([70, 150, 215, 255.])
            for j, ch in enumerate(nm):
                top = ys[0] + 2 + 8 * j + (j > 0) + (j > 1)
                mid = int(round(np.mean(edge[top + 4]) + .5))
                blend(c, (mid - 5, top, mid + 5, top + 9), mask(ch, 10, 9, 10, 'b', 'c'), ink_)
    return a


def fort_wall():
    """wp_cit01: faint numbered labels on the fort screen's wallpaper; the numbers stay"""
    a = np.asarray(images.decode(os.path.join(images.DIR, 'wp_cit01.img'))).copy()
    for y0 in (14, 73, 133, 193):
        x0, x1 = 146, 168
        r = a[y0:y0 + 32, x0:x1].astype(np.float32)
        colour = None
        for dy in range(32):
            b = r[dy].sum(1)
            t = b > np.percentile(b, 25) + 14
            t = t | np.roll(t, 1) | np.roll(t, -1)
            if t.all() or not t.any():
                continue
            xs = np.arange(x1 - x0)
            if colour is None and dy > 4:
                colour = r[dy][b.argmax()].copy()
            for k in range(3):
                r[dy, t, k] = np.interp(xs[t], xs[~t], r[dy, ~t, k])
        a[y0:y0 + 32, x0:x1] = r.round()
        colour[3] = 255
        label(a, (147, y0 + 2, 172, y0 + 15), 'Sent', 12, 'l', colour=colour, erase=False)
    return a


def results(rx='.'):
    for n, items in S.items():
        if not re.search(rx, n):
            continue
        a = np.asarray(images.decode(os.path.join(images.DIR, n + '.img'))).copy()
        clean = guide_base(a, n) if n.startswith('guide') else None
        if n == 'dlc_menu':                     # wide labels: use the Buy tile's background
            for box, t, k in items:
                if 'late' in k:
                    x0, y0, x1, y1 = box
                    d = k['late']
                    b = a.copy()
                    clear(b, (x0, y0 - d, x1, y1 - d))
                    k['paint'] = b[y0 - d:y1 - d, x0:x1].copy()
        for box, t, k in items if n == 'guide01' else ():
            erase_strokes(a, clean, box)
        for box, t, k in items:
            k = dict(k)
            k.pop('late', 0)
            paint = k.pop('paint', None)
            if paint is not None:
                x0, y0, x1, y1 = box
                k.update(colour=ink(a[y0 + 8:y1, x0:x1], paint[8:]), erase=False)
                a[y0:y1, x0:x1] = paint
            if k.pop('guide', 0):
                x0, y0, x1, y1 = box
                a[y0:y1, x0:x1] = clean[y0:y1, x0:x1]
                k.setdefault('colour', W)
                label(a, box, t, 12, 'l', erase=False, edge=B, colour=k['colour'])
            else:
                try:
                    label(a, box, t, **k)
                except ValueError as e:
                    print(n, e)
        yield n, a
    if re.search(rx, 'bar_cl'):
        yield from class_bars()
    if re.search(rx, 'lg_'):
        yield from logos()
    if re.search(rx, 'win_cap_item2'):
        yield 'win_cap_item2', class_tabs()
    if re.search(rx, 'wp_cit01'):
        yield 'wp_cit01', fort_wall()
    if re.search(rx, 'sys10_caution'):
        yield 'sys10_caution', caution()
    import tutotext
    for n, a in tutotext.results() if re.search(rx, 'tuto') or re.search(rx, 'title') else ():
        yield n, a


def preview(dst, rx='.'):
    ims = []
    for n, a in results(rx):
        o = images.decode(os.path.join(images.DIR, n + '.img'))
        b = o.getchannel('A').getbbox() or (0, 0) + o.size
        ims.append((n, o.crop(b), Image.fromarray(a, 'RGBA').crop(b)))
    put, x, y, rh, W0 = [], 0, 0, 0, 1500
    for n, o, m in ims:
        w = o.width * 2 + 14
        if x + w > W0 and x:
            x, y, rh = 0, y + rh + 16, 0
        put.append((n, o, m, x, y))
        x, rh = x + max(w, 100), max(rh, o.height)
    s = Image.new('RGB', (W0, y + rh + 16), (70, 90, 110))
    d = ImageDraw.Draw(s)
    for n, o, m, x, y in put:
        d.text((x, y), n, fill=(255, 255, 0))
        s.paste(o, (x, y + 12), o)
        s.paste(m, (x + o.width + 4, y + 12), m)
    s.save(dst)
    print(len(ims), s.size)


def write(dst):
    os.makedirs(dst, exist_ok=True)
    n = 0
    for name, a in results():
        src = os.path.join(images.DIR, name + '.img')
        data = images.encode(src, Image.fromarray(a, 'RGBA'))
        assert len(data) == os.path.getsize(src), name
        with open(os.path.join(dst, name + '.img'), 'wb') as f:
            f.write(data)
        n += 1
    print(n, 'textures written')


if __name__ == '__main__':
    c = {'preview': preview, 'write': write}
    if len(sys.argv) < 3 or sys.argv[1] not in c:
        sys.exit(__doc__)
    c[sys.argv[1]](*sys.argv[2:])
