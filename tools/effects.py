#!/usr/bin/env python3
"""effects.py - short names for the effect list (ailments, buffs, meals): overrides.json entries.

  python tools/effects.py      check the names and write them to work/translation/en/overrides.json

The title of the effect window shows 10 characters (seen in the emulator), an icon counts as one.
Only the effect table is changed; skills and dishes keep their full names elsewhere, and the
description under the title starts with the full name of a dish.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, msg

FIRST, LAST, LIMIT = 2684, 2904, 10              # places in the order table of common.bin
SHORT = dict(line.split('=') for line in '''Sound Sleep=Slumber
Shared Pain=Pain Share
Blazing Link=Blaze Link
Freezing Link=FreezeLink
Electric Link=Elec. Link
Fire Attack=Fire Atk
Ice Attack=Ice Atk
Volt Attack=Volt Atk
Cut Attack Added=Cut Add
Bash Attack Added=Bash Add
Stab Attack Added=Stab Add
Accuracy Up=Accuracy↑
Evasion Up=Evasion↑
Accuracy Down=Accuracy↓
Evasion Down=Evasion↓
Improved Link=Link Boost
Intensive Care=Int. Care
BLAST Gain Up=BLAST↑
Water Walking=WaterWalk
Double Speed=2x Speed
Regen Waltz=RegenWaltz
Fresh Waltz=FreshWaltz
Attack Tango=Atk. Tango
Guard Tango=GuardTango
Counter Samba=Ctr. Samba
Chase Samba=ChaseSamba
Energy Tango=Eng. Tango
Trick Samba=TrickSamba
Victory Order=Vict.Order
Aegis Shield=Aegis
Provocation Up=Provoke↑
Clear Sight=ClearSight
Shadow Bind=Shdw Bind
All Resistance Up=All Res↑
All Resistance Down=All Res↓
Attention Down=Notice↓
Runic Gleam=RuneGleam
Attack Fish=AttackFish
Defense Chips=Def. Chips
Crystal Ginger Pork Set=GingerPork
Blazing Margherita=Margherita
Frozen Beer=FrozenBeer
Endurance Tart=Endur.Tart
Sleepy Champuru=Champuru
Confu-Rump Steak=Rump Steak
Fish & Chips=Fish&Chips
All-Barrier Sandwich=Sandwich
Material Zenzai=Zenzai
Lucky Hamburg Steak=LuckySteak
Keep-It-All Eggplant Stir-Fry=Stir-Fry
Rare Breed (Gold)=Rare (G)
Rare Breed (Silver)=Rare (S)
Rare Breed (Bronze)=Rare (B)
Action Speed Change=SpeedShift
Acting Leader=Sub-Leader
Direct Command=Command
Create D.O.E.=New DOE
Change Stance: Warrior=Warrior
Change Stance: Caster=Caster
Change Stance: Hunter=Hunter
Healing Stance=Healing
Ready to Unleash=Unleash OK
Monster Provocation Up=Taunt↑
Projectile Evasion=Shot Dodge
Devoured Ally=Ally Eaten
Forge Eating=Forge Eat
Physical Counter=Phys. Ctr.
Elemental Counter=Elem. Ctr.
Arms Chaser=ArmsChaser
Element Chaser=ElemChaser
Compression=Compress
Searing Formula=Searing
Freezing Formula=Freezing
Sparking Formula=Sparking
Blades Formula=Blades
Gravity Formula=Gravity
Piercing Formula=Piercing
Fire Weakness=Fire Weak
Ice Weakness=Ice Weak
Volt Weakness=Volt Weak
Cut Weakness=Cut Weak
Bash Weakness=Bash Weak
Stab Weakness=Stab Weak
Action cancel=Act Cancel
Sentinel Guard=Sentinel
Chikaeri no Kamae=Chikaeri
Rescue Mode=RescueMode
Flipped Over=Flipped
Energy Charge=Eng.Charge
Rotten Dragon=RottDragon
Battle Tango=BattlTango
Strengthened=Stronger
Wicked Form=WickedForm
Battou no Kata=Battou
Ranbu no Kata=Ranbu
D.O.E. Halted=DOE Halted
Underground=Burrowed'''.split('\n'))
for a, b in (('Physical', 'Phys'), ('Elemental', 'Elem'), ('Cut', 'Cut'), ('Bash', 'Bash'), ('Stab', 'Stab'),
             ('Fire', 'Fire'), ('Ice', 'Ice'), ('Volt', 'Volt')):
    for c, d in (('Attack', 'Atk'), ('Defense', 'Def')):
        for e, f in (('Up', '↑'), ('Down', '↓')):
            SHORT['%s %s %s' % (a, c, e)] = '%s %s%s' % (b, d, f)


def main():
    u = build.load(build.UNITS, {})
    over = build.load(build.OVER, {})
    m = dict(build.records())['common']
    seen, bad = {}, []
    for i in range(FIRST, LAST + 1):
        s = m.strings[m.order[i]]
        pre, jp = build.split(msg.decode(s['units']))
        en = u.get(jp, {}).get('en', '')
        plain = msg.TOKEN.sub('', en)
        new = en.replace(plain, SHORT.get(plain, plain)) if plain else en
        icons = len(msg.TOKEN.findall(pre + en))
        size = icons + len(msg.TOKEN.sub('', new))
        if size > LIMIT:
            bad.append((i, plain, size))
        if new != en:
            over['common/%08X' % s['hash']] = new
            seen.setdefault(new, set()).add(plain)
    print('too long:', bad)
    print('same short name:', {k: v for k, v in seen.items() if len(v) > 1})
    print('unused:', [k for k in SHORT if not any(k in v for v in seen.values())])
    if bad:
        sys.exit(1)
    build.save(build.OVER, over)
    print(len(over), 'overrides written')


if __name__ == '__main__':
    main()
