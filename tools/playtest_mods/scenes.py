"""test-only: New Game plays the given later scenes instead of the three opening ones.
usage: scenes.py list | scenes.py FUNC FUNC FUNC"""
import sys,shutil,os,glob;sys.path.insert(0,'tools/playtest_mods');from sel import *
rec={}
for t in (n0,n1):
    pass
for o in range(0x10,h[2]-12,4):
    a,f,g=w(o,3)
    if all(0x7000<x<len(b) and b[x-1]==0 for x in(a,f,g)):
        n=s(g)
        if n[:1] in'mst' and n not in rec: rec[n]=(o,f,s(a),b[f:f+44].split(b'\0\0')[0])
if sys.argv[1]=='list':
    for n,r in rec.items(): print(n,hex(r[0]),r[2],r[3])
    sys.exit()
c=bytearray(b)
for old,new in zip(('m01_opening01','m01_opening02','m01_opening03'),sys.argv[1:]):
    o,_,_,_=rec[old];q=rec[new];c[o+4:o+8]=struct.pack('<I',q[1]);c[o+8:o+12]=b[q[0]+8:q[0]+12]
src=os.environ.get('SCENE_BUILD') or sorted(glob.glob('work/output/EMD2-English-*/luma'),key=lambda x:int(x.split('.')[-1].split(os.sep)[0].split('/')[0]))[-1]
dst='work/emulator/scenemod'
shutil.copytree(src,dst+'/luma',dirs_exist_ok=True)
p=dst+'/luma/titles/00040000001B2500/romfs/script/script_entry_list.bin';os.makedirs(os.path.dirname(p),exist_ok=True)
open(p,'wb').write(c);print('ok',src)
