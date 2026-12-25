"""test-only: every labyrinth floor starts with its boss introduction (run mkt.py first)"""
import sys,os;sys.path.insert(0,'tools/playtest_mods');import lua51
rel='romfs/script/dungeon/dungeon_base.lua';b=open('work/source/content0/'+rel,'rb').read();f,n=lua51.load(b)
c=f['p'][10]['code'];assert lua51.OPS[c[7]&63]=='JMP';c[7]=22|131071<<14
p='work/emulator/testmod/luma/titles/00040000001B2500/'+rel;os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b[:12]+lua51.dump(f,n));print('ok')
