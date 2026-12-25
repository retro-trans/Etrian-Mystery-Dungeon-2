"""test-only mod: opens town and story flags. usage: mkt.py SCENARIO [Flag=VALUE ...]"""
import sys,shutil,os;sys.path.insert(0,'tools/playtest_mods');import lua51,glob
src=sorted(glob.glob('work/output/EMD2-English-*/luma'))[-1];dst='work/emulator/testmod'
shutil.copytree(src,dst+'/luma',dirs_exist_ok=True)
T='FLAG_TRUE'
S=[('ScenarioFlag',sys.argv[1])]+[(x,T) for x in 'WarehouseEnableFlag WorkshopEnableFlag BarEnableFlag GuildEnableFlag GateEnableFlag BarOrderEnableFlag BarQuestEnableFlag WorkshopSmithEnableFlag WorkshopSynthEnableFlag FortressEnableFlag GateDungeonEnableFlag'.split()]+[tuple(x.split('=')) for x in sys.argv[2:]]
for rel,i in (('romfs/script/facility/fac_top.lua',0),('romfs/script/facility/fac_gate.lua',3)):
    b=open('work/source/content0/'+rel,'rb').read();f,n=lua51.load(b);lua51.inject(f['p'][i],S,90000 if i==0 else 0)
    p=dst+'/luma/titles/00040000001B2500/'+rel;os.makedirs(os.path.dirname(p),exist_ok=True);open(p,'wb').write(b[:12]+lua51.dump(f,n))
