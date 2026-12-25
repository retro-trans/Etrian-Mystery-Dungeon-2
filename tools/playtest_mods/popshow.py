"""popshow.py FILE/HASH ... - test-only: shows popups on screen by putting each one in place of the stairs question
(common/AA069A3F) in work/emulator/testmod, one short run each. Values filled in by the game become sample text.
Buttons and position code are those of the popup itself, but YES / NO always appears. Sheet: runs/popshow_N.png.
Restores common.bin at the end. Needs a saved state with stairs one step to the right (doe6)."""
import sys,os,subprocess
sys.path.insert(0,'tools');import build,msg
from PIL import Image,ImageDraw
D='work/emulator/runs/';P='work/emulator/testmod/luma/titles/00040000001B2500/romfs/message/common.bin'
SAMPLE={'{B600:0001}':'12','{B601:0002}':'4','{F601:0002}':'Big Moth','{F800:0001}':'Storage Fort'}
orig=open(P,'rb').read();where={v['where']:v['en'] for v in build.load(build.UNITS,{}).values()}
ims=[]
try:
    for w in sys.argv[1:]:
        t=where[w]
        for a,b in SAMPLE.items(): t=t.replace(a,b)
        m=msg.MsgFile(orig)
        for s in m.strings:
            if s['hash']==0xAA069A3F: s['units']=msg.encode(build.split(msg.decode(s['units']))[0]+t)
        open(P,'wb').write(m.build())
        subprocess.run([sys.executable,'tools/playtest_mods/walk.py','doe6','ps','Rw'],stdout=subprocess.DEVNULL)
        ims.append((w,Image.open(D+'z.png').crop((402,14,802,254))));print(w,flush=True)
finally:
    open(P,'wb').write(orig)
    for k in range(0,len(ims),15):
        S=Image.new('RGB',(5*402,3*254));d=ImageDraw.Draw(S)
        for i,(w,im) in enumerate(ims[k:k+15]): S.paste(im,(i%5*402,i//5*254+14));d.text((i%5*402,i//5*254),w)
        S.save(D+'popshow_%d.png'%(k//15))
