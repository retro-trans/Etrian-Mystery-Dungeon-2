"""Lua 5.1 bytecode (32-bit) reader/writer/disassembler. Test help only."""
import struct
OPS='MOVE LOADK LOADBOOL LOADNIL GETUPVAL GETGLOBAL GETTABLE SETGLOBAL SETUPVAL SETTABLE NEWTABLE SELF ADD SUB MUL DIV MOD POW UNM NOT LEN CONCAT JMP EQ LT LE TEST TESTSET CALL TAILCALL RETURN FORLOOP FORPREP TFORLOOP SETLIST CLOSE CLOSURE VARARG'.split()
class R:
    def __init__(s,b): s.b,s.p=b,0
    def u(s,f):
        n=struct.calcsize('<'+f);v=struct.unpack_from('<'+f,s.b,s.p);s.p+=n;return v if len(v)>1 else v[0]
    def st(s):
        n=s.u('I');v=s.b[s.p:s.p+n];s.p+=n;return v
def func(r,num):
    f={};f['src']=r.st();f['ln']=r.u('II');f['hd']=list(r.u('4B'));n=r.u('I');f['code']=[r.u('I') for _ in range(n)]
    k=[]
    for _ in range(r.u('I')):
        t=r.u('B');k.append((t,None if t==0 else r.u('B') if t==1 else r.u(num) if t==3 else r.st()))
    f['k']=k;f['p']=[func(r,num) for _ in range(r.u('I'))]
    f['lines']=[r.u('I') for _ in range(r.u('I'))];f['loc']=[(r.st(),r.u('II')) for _ in range(r.u('I'))];f['up']=[r.st() for _ in range(r.u('I'))]
    return f
def dump(f,num):
    s=lambda x:struct.pack('<I',len(x))+x
    o=s(f['src'])+struct.pack('<II4BI',*f['ln'],*f['hd'],len(f['code']))+struct.pack('<%dI'%len(f['code']),*f['code'])+struct.pack('<I',len(f['k']))
    for t,v in f['k']: o+=bytes([t])+(b'' if t==0 else bytes([v]) if t==1 else struct.pack('<'+num,v) if t==3 else s(v))
    o+=struct.pack('<I',len(f['p']))+b''.join(dump(q,num) for q in f['p'])
    o+=struct.pack('<I',len(f['lines']))+struct.pack('<%dI'%len(f['lines']),*f['lines'])+struct.pack('<I',len(f['loc']))+b''.join(s(a)+struct.pack('<II',*b) for a,b in f['loc'])
    return o+struct.pack('<I',len(f['up']))+b''.join(map(s,f['up']))
def load(b):
    num={4:'f',8:'d'}[b[10]];f=func(R(b[12:]),num);assert b[:12]+dump(f,num)==b;return f,num
def show(f,name='main',d=0):
    K=lambda i:repr(f['k'][i][1].rstrip(b'\0').decode('utf8','replace') if f['k'][i][0]==4 else f['k'][i][1]);RK=lambda x:K(x-256) if x>255 else 'r%d'%x
    print('FUNC',name,'params',f['hd'][1],'stack',f['hd'][3])
    for i,c in enumerate(f['code']):
        o=OPS[c&63];a=c>>6&255;C=c>>14&511;B=c>>23;bx=c>>14;sb=bx-131071
        x={'LOADK':lambda:K(bx),'GETGLOBAL':lambda:K(bx),'SETGLOBAL':lambda:K(bx),'CLOSURE':lambda:'F%d'%bx,'JMP':lambda:'->%d'%(i+1+sb),'FORLOOP':lambda:'->%d'%(i+1+sb),'FORPREP':lambda:'->%d'%(i+1+sb)}.get(o,lambda:RK(B)+' '+RK(C) if o in('GETTABLE','SETTABLE','EQ','LT','LE','SELF','ADD','SUB') else '%d %d'%(B,C))()
        print('  %3d %-9s r%d %s'%(i,o,a,x))
    for i,q in enumerate(f['p']): show(q,name+'.F%d'%i)
def inject(f,sets,money=0):
    """prepend FLAG.name = CONST.value for each pair"""
    r=max(f['hd'][1],0);f['hd'][3]=max(f['hd'][3],r+4);k=f['k']
    def kk(s):
        v=(4,s.encode()+b'\0')
        if v not in k: k.append(v)
        return k.index(v)
    c=[]
    for n,v in sets:
        c+=[5|r<<6|kk('FLAG')<<14,5|(r+1)<<6|kk('CONST')<<14,6|(r+1)<<6|(r+1)<<23|(kk(v)+256)<<14,9|r<<6|(kk(n)+256)<<23|(r+1)<<14]
    if money:
        k.append((3,float(money)));z=len(k)-1
        c+=[5|r<<6|kk('SYSTEM')<<14,11|r<<6|r<<23|(kk('AddPlayerMoney')+256)<<14,1|(r+2)<<6|z<<14,28|r<<6|3<<23|1<<14]
    assert len(k)<256
    f['code']=c+f['code'];f['lines']=[f['lines'][0]]*len(c)+f['lines'] if f['lines'] else []
    f['loc']=[(a,(s+len(c),e+len(c))) for a,(s,e) in f['loc']]
if __name__=='__main__':
    import sys;show(load(open(sys.argv[1],'rb').read())[0])
