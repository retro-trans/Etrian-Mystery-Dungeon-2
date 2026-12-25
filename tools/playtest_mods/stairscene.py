"""test-only: stepping on the stairs plays the given dungeon_base.lua functions first (run mkt.py first).
usage: stairscene.py FUNC [FUNC ...]   FUNC may be a tu_*_start scene: it is swapped into a working tutorial function"""
import sys,os;sys.path.insert(0,'tools/playtest_mods');import lua51
rel='romfs/script/dungeon/dungeon_base.lua';b=open('work/source/content0/'+rel,'rb').read();f,n=lua51.load(b)
g=f['p'][8];c=g['code'];i=0;print('stairs function: %d instructions, stack %s'%(len(c),g.get('stack')))
host=iter([(39,'event_encounter_doe'),(38,'event_step_disperse'),(37,'event_jijiku'),(36,'event_rescue_request'),(35,'event_step_gather'),(32,'event_hangry_notice'),(31,'event_blastgage_up')])
for s in sys.argv[1:]:
    if s.startswith('tu_'):
        h,name=next(host);K=f['p'][h]['k'];j=[q for q,k in enumerate(K) if k[0]==4 and k[1].startswith(b'tu_')];assert len(j)==1
        K[j[0]]=(4,s.encode()+b'\0');s=name
    v=(4,s.encode()+b'\0')
    if v not in g['k']: g['k'].append(v)
    for x in (5|1<<6|g['k'].index(v)<<14, 28|1<<6|1<<23|1<<14): c[i]=x;i+=1
c[i]=30|1<<23      # return: no stairs question afterwards
p='work/emulator/testmod/luma/titles/00040000001B2500/'+rel;open(p,'wb').write(b[:12]+lua51.dump(f,n));print('ok')
