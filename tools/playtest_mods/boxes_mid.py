"""boxes_mid.py - collect every line shown mid-screen on black of the q_* scene runs into sheets, each distinct box once"""
import glob,os,sys
import numpy as np
from PIL import Image,ImageDraw
D='work/emulator/runs/'
seen=[];out=[];per={}
def ink(im):
    a=np.asarray(im).astype(int)
    if a[38:80,30:370,2].mean()>170 and a[70:76,40:360].std(axis=(0,1)).max()<45:   # blue speech box
        return a[:,20:380].sum(2)<300,True
    return a[:,20:380].min(2)>200,False
for d in sorted(glob.glob(D+'q_*')):
    n=os.path.basename(d)[2:];per[n]=0;fr=[]
    for f in sorted(glob.glob(d+'/[0-9]*.png')):
        k=int(os.path.basename(f)[:-4])
        if k<92: continue
        im=Image.open(f).convert('RGB').crop((0,90,400,180));m,b=ink(im)
        if np.asarray(im)[:,:12].max()>40 or b: m=m&False
        fr.append((k,im,m,b))
    for (k,im,m,b),(_,_,m2,b2) in zip(fr,fr[1:]):
        s=int(m.sum())
        if not 40<s<6000: continue
        if b==b2 and (m&m2).sum()>0.9*s: continue        # same text, or still being typed
        if any(b==q[1] and (m&q[0]).sum()>0.9*s for q in seen): continue
        seen.append((m,b));out.append((n,k,im,b));per[n]+=1
out=[o for o in out if o[3]] if 'box' in sys.argv else out
print(len(out),per)
C,R=5,17
for k in range(0,len(out),C*R):
    S=Image.new('RGB',(C*404,R*84),(60,0,60));dr=ImageDraw.Draw(S)
    for i,(n,f,im,b) in enumerate(out[k:k+C*R]):
        x,y=i%C*404,i//C*84;S.paste(im.crop((0,4,400,76)),(x,y+11));dr.text((x+2,y),'%s %d'%(n,f),fill=(255,255,0))
    S.save(D+'mid_%d.png'%(k//(C*R)))
print('sheets',-(-len(out)//(C*R)))
