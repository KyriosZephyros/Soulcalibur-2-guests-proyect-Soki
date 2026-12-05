import sys,struct; sys.path.insert(0,'/home/claude/sc2/repo/tools/guests'); sys.path.insert(0,'/home/claude/sc3')
from nube import parts
import ps2tex
from PIL import Image
def banco(m):
    return ps2tex.Bank(m, struct.unpack_from('<I',m,0x24)[0])
def hoja(k, n=20, lado=96):
    m=parts(open('/home/claude/sc3/sc3_grupo7/7_%d.bin'%k,'rb').read())[0]; B=banco(m)
    tx=[]
    for i in range(B.count):
        try:
            t=B.texture(i); tx.append((t.width*t.height,i,t))
        except Exception: pass
    tx.sort(reverse=True); ims=[]
    for _,i,t in tx[:n]:
        try:
            r=t.rows(); im=Image.new('RGBA',(t.width,t.height)); im.putdata([p for row in r for p in row]); ims.append(im.convert('RGB').resize((lado,lado)))
        except Exception: pass
    cols=10; H=Image.new('RGB',(cols*lado,((len(ims)+cols-1)//cols)*lado+18),'white')
    for j,im in enumerate(ims): H.paste(im,((j%cols)*lado,18+(j//cols)*lado))
    from PIL import ImageDraw; ImageDraw.Draw(H).text((4,3),'/7/%d'%k,fill='black')
    return H
if __name__=='__main__':
    hs=[hoja(k) for k in range(21)]
    W=max(h.width for h in hs); 
    for g in range(0,21,7):
        sub=hs[g:g+7]; S=Image.new('RGB',(W,sum(h.height for h in sub)),'white'); y=0
        for h in sub: S.paste(h,(0,y)); y+=h.height
        S.save('/home/claude/sc3/texturas_%d.png'%(g//7))
