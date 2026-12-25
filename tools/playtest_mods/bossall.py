"""test-only: puts one labyrinth's boss floor on table rows A to B of EVERY floor table (run mkt.py first).
usage: bossall.py [LAB, default 1] [A, default 1] [B, default 100]"""
import struct,sys,os
lab,A,B=[int(x) for x in (sys.argv[1:]+['1','1','100'][len(sys.argv)-1:])]
s='work/source/content0/romfs/dungeon/random_formicary'
b=bytearray(open(s+'.bin','rb').read());n=len(b)//2432
row=next(bytes(b[lab*2432+24*k:lab*2432+24*k+24]) for k in range(2,100) if b[lab*2432+24*k+12]==100)
for d in range(n):
    for k in range(A,B+1): b[d*2432+24*k:d*2432+24*k+24]=row
p='work/emulator/testmod/luma/titles/00040000001B2500/romfs/dungeon/random_formicary.bin'
os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b);print(n,'tables, boss row',row.hex())
