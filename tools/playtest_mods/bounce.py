"""bounce.py STATE N: go up and down the stairs next to the leader N times, saving state_bnA/bnB"""
import sys,subprocess,shutil,os
import numpy as np
from PIL import Image
D='work/emulator/runs/';st=sys.argv[1];N=int(sys.argv[2]);k0=int(sys.argv[3]) if len(sys.argv)>3 else 0
def walk(st,out,mv,save=None):
    subprocess.run([sys.executable,D+'walk.py',st,out,mv]+([save] if save else []),stdout=subprocess.DEVNULL)
    im=Image.open(D+'z.png');n=len(mv)-1
    return [im.crop((i%6*402,i//6*494+14,i%6*402+400,i//6*494+494)) for i in range(n+1)]
def stairs(im):
    a=np.asarray(im).astype(int);r,g,b=a[...,0],a[...,1],a[...,2]
    m=(abs(r-60)<30)&(abs(g-150)<35)&(abs(b-75)<30);best=(0,)
    for dy in range(-2,3):
        for dx in range(-3,4):
            if dx==dy==0: continue
            x=200+50*dx;y=138+40*dy;s=m[max(0,y-20):y+20,max(0,x-25):x+25].mean()
            best=max(best,(round(float(s),3),dx,dy))
    if best[0]<0.2 and best[2]==1:                 # half behind the status bar: two rows down
        x=200+50*best[1];r=m[150:225,max(0,x-25):x+25].mean(1)
        if r[:35].mean()<0.05 and r[45:65].mean()>0.15: return (0.2,best[1],2)
    return best
def field(im):                                     # the white "Menu" label is only there when nothing else is open
    a=np.asarray(im).astype(int)[25:39,28:60];return (a.min(2)>200).mean()
if __name__=='__main__':
    f=walk(st,'bn','w')[-1]
    for k in range(k0,k0+N):
        s=stairs(f);g=tuple(int(v) for v in np.asarray(f)[262:300,320:352].reshape(-1,3).mean(0));print(k,st,s,'gauge',g,flush=True)
        if field(f)<0.05: print('something is on screen',field(f));break
        if s[0]<0.12: print('no stairs seen');break
        dx,dy=s[1:];mv=('U'*-dy if dy<0 else 'D'*dy)+('L'*-dx if dx<0 else 'R'*dx)
        new='bn%d'%(k%2)
        walk(st,'bn',mv+'waww',new)
        shutil.copy(D+'z.png',D+'bn_go.png');f=walk(new,'bn2','w')[-1];f.save(D+'bn_%d.png'%k);st=new
    print('last',st)
