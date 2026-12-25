"""walk.py STATE OUT MOVES...  (u d l r = dash, U D L R = one step, a, w = wait, S = suspend+save as next arg)"""
import sys,subprocess,glob
from PIL import Image,ImageDraw
D='work/emulator/runs/';st,out=sys.argv[1:3];mv=sys.argv[3];save=sys.argv[4:]
N=dict(u='up',d='down',l='left',r='right');s='wait 12\na*5 1.8\nwait 9\n';t=30.0;T=[]
for m in mv:
    if m in N: s+='b+%s 1.7\nwait 0.6\n'%N[m]
    elif m.lower() in N: s+='%s 0.13\nwait 0.9\n'%N[m.lower()]
    elif m=='a': s+='a\nwait 1.6\n'
    elif m=='w': s+='wait 6\n'
if save: s+='x\nwait 2\nup 0.12\nwait 1\nup 0.12\nwait 1\na\nwait 2\ndown 0.12\nwait 0.8\ndown 0.12\nwait 0.8\ndown 0.12\nwait 0.8\na\nwait 3\nleft 0.12\nwait 1\na\nwait 12\n'
open(D+out+'.txt','w').write(s)
subprocess.run([sys.executable,'tools/playtest.py','run',D+out+'.txt',D+out,'--from',st,'--build','work/emulator/testmod']+(['--save',save[0]] if save else []),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
L=[l.split(None,1) for l in open(D+out+'/steps.txt')];ims=[]
L=[(float(a),b.strip()) for a,b in L];k=0
for i,(a,b) in enumerate(L[:-1]):
    if a<30 or b.startswith('wait') and not b.startswith('wait 6'): continue
    if b=='x': break
    f=int((L[i+1][0] if not b.startswith('wait') else a+5)*2)+1
    fs=glob.glob(D+out+'/%06d.png'%f) or glob.glob(D+out+'/*%d.png'%f)
    if fs: ims.append((b,Image.open(fs[0]).convert('RGB')))
W=6;S=Image.new('RGB',(W*402,(len(ims)+W-1)//W*494),(60,0,60))
for i,(b,im) in enumerate(ims):
    S.paste(im,(i%W*402,i//W*494+14));ImageDraw.Draw(S).text((i%W*402,i//W*494),'%d %s'%(i,b),fill=(255,255,0))
S.save(D+'z.png');print(len(ims),S.size)
