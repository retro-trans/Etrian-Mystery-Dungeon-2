"""test-only: monsters get 1 HP and no level gains, explorers get very high stats (run mkt.py first). Never ship."""
import struct,os
S='work/source/content0/romfs/dungeon/';T='work/emulator/testmod/luma/titles/00040000001B2500/romfs/dungeon/'
os.makedirs(T,exist_ok=True)
b=bytearray(open(S+'monster_data_info.bin','rb').read())      # 140-byte records; HP at 4, then TP STR TEC VIT AGI LUC
print(struct.unpack_from('<8H',b,140+4))
for r in range(1,len(b)//140):
    o=r*140+4
    if r<=15: struct.pack_into('<7H',b,o,900,500,250,250,250,60,60)
    elif struct.unpack_from('<H',b,o)[0]: struct.pack_into('<H',b,o,1);struct.pack_into('<5H',b,o+4,1,1,1,1,1)
open(T+'monster_data_info.bin','wb').write(b)
l=bytearray(open(S+'level_data_info.bin','rb').read())        # 20-byte rows: u32 exp, then gains
for o in range(0,len(l)-19,1984):
    for k in range(99): l[o+20*k+4:o+20*k+20]=bytes(16)
open(T+'level_data_info.bin','wb').write(l)
