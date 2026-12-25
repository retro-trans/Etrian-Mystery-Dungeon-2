"""test-only: puts the Nth fixed-map (boss) floor of every labyrinth on table rows 0 to F of work/emulator/testmod.
usage: bossfloor.py [N, default 0] [F, default 2]   (run mkt.py first)"""
import struct,sys,os
n=int(sys.argv[1]) if len(sys.argv)>1 else 0
F=int(sys.argv[2]) if len(sys.argv)>2 else 2
s='work/source/content0/romfs/dungeon/random_formicary'
b=bytearray(open(s+'.bin','rb').read());e=struct.unpack('<%dI'%(os.path.getsize(s+'.ent')//4),open(s+'.ent','rb').read())
for d in range(1,len(e)):
    if e[d]+2400>len(b): break
    R=lambda k:b[e[d]+24*k:e[d]+24*k+24]
    rows=[k for k in range(2,100) if R(k)[12]==100]
    if d<32: print(d,[(k,R(k)[13]) for k in rows][:8],end='; ')
    r=R(rows[n]) if len(rows)>n else None
    for k in range(F+1) if r else (): b[e[d]+24*k:e[d]+24*k+24]=r
p='work/emulator/testmod/luma/titles/00040000001B2500/romfs/dungeon/random_formicary.bin'
os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b);print()
