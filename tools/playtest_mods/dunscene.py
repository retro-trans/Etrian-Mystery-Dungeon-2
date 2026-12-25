"""test-only: entering a labyrinth plays the given dungeon_base.lua scenes in a row (run mkt.py first)
usage: dunscene.py FUNC [FUNC ...]"""
import sys,os;sys.path.insert(0,'tools/playtest_mods');import lua51
rel='romfs/script/dungeon/dungeon_base.lua';b=open('work/source/content0/'+rel,'rb').read();f,n=lua51.load(b)
g=f['p'][10];c=g['code'];i=0
def put(x):
    global i
    c[i]=x;i+=1
for s in sys.argv[1:]:
    v=(4,s.encode()+b'\0')
    if v not in g['k']: g['k'].append(v)
    put(5|1<<6|g['k'].index(v)<<14);put(28|1<<6|1<<23|1<<14)
put(22|(131071+1067-(i+1))<<14)
p='work/emulator/testmod/luma/titles/00040000001B2500/'+rel;os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b[:12]+lua51.dump(f,n));print('ok',len(sys.argv)-1)
