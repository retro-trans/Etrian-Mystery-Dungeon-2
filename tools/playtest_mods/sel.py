import struct
b=open('work/source/content0/romfs/script/script_entry_list.bin','rb').read()
h=struct.unpack('<4I',b[:16]);R=h[1];n0,n1=struct.unpack('<2I',b[R:R+8])
def w(o,n=1): return struct.unpack('<%dI'%n,b[o:o+4*n])
def s(o):
    e=b.index(b'\0',o);return b[o:e].decode('latin1')
if __name__=='__main__':
    print(hex(R),hex(n0),hex(n1),[hex(x) for x in h])
    print([hex(x) for x in w(n0,6)],[hex(x) for x in w(n1,8)])
    tab=[x for x in w(R,(h[2]-R)//4)]
    for o in range(0x10,0x100,4):
        v=w(o)[0];print(hex(o),hex(v),repr(s(v)[:40]) if 0x10<=v<len(b) else '')
    i=b.index(b'm01_opening02');print('str',hex(i));
    q=struct.pack('<I',i);p=b.find(q);print('ref',hex(p),[ (hex(x),s(x)[:30] if 16<x<len(b) else '') for x in w(p-48,28)])
