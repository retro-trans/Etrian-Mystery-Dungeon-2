"""test-only: makes the first room of every labyrinth a fixed (boss) map, by formicary_fix_map.bin.
usage: bossfix.py MAP   (map numbers: bossfloor.py prints them as (row, map); run mkt.py first)"""
import struct,sys,os
m=int(sys.argv[1]);s='work/source/content0/romfs/formicary/formicary_fix_map'
b=bytearray(open(s+'.bin','rb').read());e=struct.unpack('<%dI'%(os.path.getsize(s+'.ent')//4),open(s+'.ent','rb').read())
for a in e[:-1]:
    for k in range(1,(992 if a<19840 else 36)//18):
        r=a+18*k
        if b[r+2]==1: b[r+12]=m
p='work/emulator/testmod/luma/titles/00040000001B2500/romfs/formicary/formicary_fix_map.bin'
os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b);print('map',m)
