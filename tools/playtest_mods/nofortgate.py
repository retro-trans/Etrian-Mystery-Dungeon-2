"""test-only: 2nd labyrinth stairs no longer insist on a fort under construction (run mkt.py first)"""
import sys,os;sys.path.insert(0,'tools/playtest_mods');import lua51
rel='romfs/script/dungeon/dungeon_base.lua';p='work/emulator/testmod/luma/titles/00040000001B2500/'+rel
b=open(p if os.path.exists(p) else 'work/source/content0/'+rel,'rb').read();f,n=lua51.load(b)
c=f['p'][8]['code'];assert c[67]&63==5
c[67]=22|(131071+103-68)<<14                 # JMP 67 -> 103, past the TutorialFortressBuildFlag test
os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b[:12]+lua51.dump(f,n));print('ok')
