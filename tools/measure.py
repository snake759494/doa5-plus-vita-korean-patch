"""Compare core-ink bbox of original vs rendered Korean for every images.json entry."""
import sys,os,json,io
sys.path.insert(0,os.path.dirname(__file__))
import numpy as np
from lang import read_lnk
from spr import ttnl,gxt_list,decode
import img
W=os.path.normpath(os.path.join(os.path.dirname(__file__),'..'))
IMG=json.load(open(W+'/tex/images.json',encoding='utf-8'))
F={'pc':'patch_02_catalog','sc':'sprite_common','si':'sprite_ingame','coX':'common','rtX':'rtm_common'}
def core(im):
    a=np.array(im.convert('RGBA')).astype(int); al=a[...,3]; lum=a[...,:3].mean(2)
    m=(al>180)&(lum>110)
    if m.sum()<5: m=al>180
    ys,xs=np.where(m)
    if len(xs)==0: return None
    return xs.min(),xs.max(),ys.min(),ys.max()
def orig_of(key):
    p,i,k=key.split('_'); f=F[p]
    if f not in C: C[f]=read_lnk(W+'/orig/'+f+'.lnk')[1]
    e=C[f]; s=e[int(i)]; tid,offs=ttnl(s); g=gxt_list(s)[int(k)]
    import struct; tb=struct.pack('<I',tid)
    for x in e:
        if len(x)>16 and x[8:12]==tb and x[:7]!=b'sprpack' and x[:4]!=b'TNF\0':
            return decode(g,x[offs[int(k)]:offs[int(k)]+g['size']]).convert('RGBA')
C={}
if __name__=='__main__':
    out=io.open(sys.argv[1],'w',encoding='utf-8'); bad=0
    for key,t in IMG.items():
        if isinstance(t,dict) and 'caption' in t or isinstance(t,list): continue
        try: o=orig_of(key)
        except Exception: continue
        if o is None: continue
        r=img.render(o,t); a=core(o); b=core(r)
        if not a or not b: continue
        dh=(b[3]-b[2])-(a[3]-a[2]); dy=b[2]-a[2]
        ow=a[1]-a[0]; flag = abs(dh)>1 or abs(dy)>1
        bad+=flag
        out.write(f"{'X' if flag else ' '} {key}\t{o.size}\torig{a}\tko{b}\tdh={dh} dy={dy}\t{t}\n")
    print('flagged',bad,'/',len(IMG))
