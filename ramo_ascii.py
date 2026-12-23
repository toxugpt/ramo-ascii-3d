#!/usr/bin/env python3
"""Procedural 3D ASCII bouquet.  python ramo_ascii.py --gif ramo_ascii.gif
    python ramo_ascii.py --terminal   (ANSI truecolor, Ctrl+C to exit)
Dependencies: numpy, Pillow. No image assets or network access.
"""
import argparse, math, sys, time, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H=120,66
CW,CH=8,12
BG=(12,13,22)
TAU=2*np.pi
RNG=np.random.default_rng(42)
PARTS=[]

def unit(v):
    v=np.asarray(v,float); return v/(np.linalg.norm(v)+1e-12)

def basis(axis):
    a=unit(axis); b=unit(np.cross(a,[0,0,1] if abs(a[2])<.9 else [1,0,0])); c=np.cross(a,b)
    return b,a,c

def transform(x,y,z,center,axis):
    b,a,c=basis(axis)
    return np.asarray(center)+x[...,None]*b+y[...,None]*a+z[...,None]*c

def surface(p, color, word, phase=0, shade=True, gradient=None, dest=PARTS):
    p=np.asarray(p); base=np.asarray(color,float)
    if shade and p.ndim==3:
        n=np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1)); n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9)
        l=0.68+0.32*np.abs(n@unit([-0.5,0.9,1.0]))
    else: l=np.ones(p.shape[:-1])*.9
    if gradient is not None: l=l*gradient
    rgb=np.clip(l[...,None]*base,0,255).astype(np.uint8)
    # Each material is literally drawn with the letters of its name.
    if p.ndim==3:
        i,j=np.indices(p.shape[:-1]); k=(i//3+j//4+phase)%len(word)
    else: k=(np.arange(len(p))+phase)%len(word)
    glyph=np.array(list(word))[k]
    dest.append((p.reshape(-1,3),rgb.reshape(-1,3),glyph.reshape(-1)))

def tube(a,b,r,color,word='stem'):
    a,b=np.array(a),np.array(b); u,v=np.meshgrid(np.linspace(0,1,65),np.linspace(0,TAU,22),indexing='ij')
    p=transform(r*np.cos(v),u*np.linalg.norm(b-a),r*np.sin(v),a,b-a)
    surface(p,color,word)

def leaf(center,direction,length,width,phase=0):
    u,v=np.meshgrid(np.linspace(0,1,36),np.linspace(-1,1,24),indexing='ij')
    w=width*np.sin(np.pi*u)**.8
    p=transform(w*v,length*u,.16*np.sin(np.pi*u)*(1-v*v)+.14*u*u,center,direction)
    surface(p,(88,190,126),'leaf',phase,gradient=.8+.2*(1-np.abs(v)))
    p2=transform(w*v*.055,length*u,.17*np.sin(np.pi*u)+.14*u*u,center,direction)
    surface(p2,(167,218,139),'|',shade=False)

def rose(center,axis,size,palette,phase):
    # Overlapping, cupped, independently curved petal surfaces.
    for layer,(count,inner,outer,height,span) in enumerate([(5,.03,.35,.61,1.18),(6,.13,.58,.52,.85),(8,.25,.83,.37,.64),(10,.38,1.03,.22,.52)]):
        for k in range(count):
            u,v=np.meshgrid(np.linspace(0,1,34),np.linspace(-1,1,42),indexing='ij')
            a=k*TAU/count+layer*.47+phase
            ang=a+v*span*np.sin(np.pi*(.10+.80*u))+.18*u
            r=(inner+(outer-inner)*u)*(1-.18*v*v*u)
            h=-.19+(height+.19)*np.sin(u*np.pi*.60)+.13*v*v*u-.16*u**5+.055*np.cos(3*np.pi*v)*u**5
            p=transform(size*r*np.cos(ang),size*h,size*r*np.sin(ang),center,axis)
            color=np.array(palette[min(layer,len(palette)-1)])
            surface(p,color,'rose',k+layer,gradient=.62+.38*u+.33*np.exp(-((u-.97)/.045)**2))
    t,a=np.meshgrid(np.linspace(0,1,25),np.linspace(0,4*np.pi,75),indexing='ij')
    r=.12+.08*t; p=transform(size*r*np.cos(a),size*(.32+.25*t),size*r*np.sin(a),center,axis)
    surface(p,palette[0],'rose',gradient=.8+.2*t)

def lily(center,axis,size,phase):
    for k in range(6):
        u,v=np.meshgrid(np.linspace(0,1,45),np.linspace(-1,1,40),indexing='ij'); a=k*TAU/6+phase
        r=.09+.99*u; w=.36*np.sin(np.pi*u)**.72*v
        x=r*np.cos(a)-w*np.sin(a); z=r*np.sin(a)+w*np.cos(a)
        h=.02+.65*np.sin(u*np.pi*.72)-.32*u**4+.13*v*v*np.sin(np.pi*u)
        p=transform(size*x,size*h,size*z,center,axis)
        surface(p,(255,220,218) if k%2 else (255,239,222),'lily',k,gradient=.65+.35*u)
        # Pink center stripe, narrow and tapered.
        p=transform(size*(r*np.cos(a)-w*.10*np.sin(a)),size*(h+.009),size*(r*np.sin(a)+w*.10*np.cos(a)),center,axis)
        surface(p,(238,139,166),'bloom',k,gradient=.75+.25*u)
    for k in range(5):
        a=k*TAU/5; end=transform(np.array(.2*np.cos(a)*size),np.array(.79*size),np.array(.2*np.sin(a)*size),center,axis)
        tube(center,end,.022,(238,202,127),'|')
        s,t=np.meshgrid(np.linspace(0,np.pi,12),np.linspace(0,TAU,18),indexing='ij')
        p=end+np.stack([.09*np.sin(s)*np.cos(t),.075*np.cos(s),.09*np.sin(s)*np.sin(t)],axis=-1)*size
        surface(p,(255,175,79),'*')

# Wrapping: asymmetrical folded cone, rose-colored inside and ivory edges.
u,a=np.meshgrid(np.linspace(0,1,110),np.linspace(0,TAU,260),indexing='ij')
r=.27+1.91*u**1.15
fold=1+.13*np.cos(5*a+.65*u)+.065*np.cos(9*a-2*u)
y=-3.48+3.68*u + u**5*(.43*np.sin(3*a+.3)+.34*np.cos(a-.5))
p=np.stack([r*fold*np.cos(a),y,r*fold*np.sin(a)],axis=-1)
surface(p,(196,122,151),'paper',gradient=.69+.31*u)
# Folded top border, contrasting strips.
for angle in [0,.9,2.1,3.2,4.4,5.5]:
    uu,aa=np.meshgrid(np.linspace(.10,1,90),np.linspace(angle-.036,angle+.036,12),indexing='ij'); rr=(.27+1.91*uu**1.15)*(1+.13*np.cos(5*aa+.65*uu)+.065*np.cos(9*aa-2*uu))+.012
    yy=-3.48+3.68*uu+uu**5*(.43*np.sin(3*aa+.3)+.34*np.cos(aa-.5))
    surface(np.stack([rr*np.cos(aa),yy,rr*np.sin(aa)],axis=-1),(244,190,198),'paper')
for start in [0,.05]:
    u,a=np.meshgrid(np.linspace(.965+start*.1,1,8),np.linspace(0,TAU,350),indexing='ij'); r=(.27+1.91*u**1.15)*(1+.13*np.cos(5*a+.65*u)+.065*np.cos(9*a-2*u))+.018
    y=-3.48+3.68*u+u**5*(.43*np.sin(3*a+.3)+.34*np.cos(a-.5))
    surface(np.stack([r*np.cos(a),y,r*np.sin(a)],axis=-1),(251,205,206),'paper')

red=[(255,123,142),(239,72,109),(243,80,113),(225,67,103)]
pink=[(255,208,211),(255,155,185),(239,112,158),(231,105,154)]
flowers=[((-1.4,1.00,.28),(-.52,.83,.4),.84,'rose',red),((1.45,.98,.44),(.50,.80,.35),.86,'rose',pink),((-.1,2.27,.15),(.02,.96,.29),.91,'rose',red),((-.8,1.65,-1.03),(-.25,.84,-.45),.77,'rose',pink),((.95,1.66,-.95),(.35,.8,-.4),.79,'lily',None),((.1,.89,1.02),(.03,.72,.69),.83,'lily',None),((-1.60,.70,-.82),(-.72,.62,-.3),.69,'lily',None),((1.67,.67,-.63),(.76,.64,-.25),.67,'rose',red)]
for i,(c,ax,s,kind,pal) in enumerate(flowers):
    tube((.04*np.sin(i),-3.68,.04*np.cos(i)),c,.052,(65,139,89))
    if kind=='rose': rose(c,ax,s,pal,i*.7)
    else: lily(c,ax,s,i*.7)
for i in range(13):
    a=i*TAU/13; center=(.62*np.cos(a),-.25+.30*np.sin(i*2),.62*np.sin(a)); direction=(np.cos(a),.58+.46*np.sin(i*1.3),np.sin(a))
    leaf(center,direction,1.3+.44*(i%3),.30+.06*(i%2),i)
# Ribbon around the neck and stylized bow loops.
u,a=np.meshgrid(np.linspace(-.11,.11,15),np.linspace(0,TAU,160),indexing='ij'); rr=.56+u*.36
surface(np.stack([rr*np.cos(a),-2.85+u,rr*np.sin(a)],axis=-1),(251,204,154),'ribbon')
for side in [-1,1]:
    t,v=np.meshgrid(np.linspace(0,TAU,100),np.linspace(-1,1,20),indexing='ij'); x=side*(.08+.48*(1-np.cos(t))); y=-2.84+.25*np.sin(t)+.10*v; z=.60+.20*np.sin(t)**2+.08*v
    surface(np.stack([x,y,z],axis=-1),(250,204,151),'ribbon')
    t,v=np.meshgrid(np.linspace(0,1,55),np.linspace(-1,1,18),indexing='ij'); x=side*(.12+.40*t)+.12*v; y=-2.87-.78*t+.10*v*t; z=.61-.11*t+.06*np.sin(t*5)
    surface(np.stack([x,y,z],axis=-1),(250,204,151),'ribbon')

P,C,G=(np.concatenate([part[i] for part in PARTS]) for i in range(3))

def butterfly(t):
    dest=[]; ang=-2*t+.55; center=np.array([2.9*np.cos(ang),1.35+.63*np.sin(3*t),2.9*np.sin(ang)])
    # The body follows the orbit tangent; the wings flap in real 3D.
    forward=unit([np.sin(ang),.23*np.cos(3*t),-np.cos(ang)]); right=unit(np.cross([0,1,0],forward)); up=np.cross(forward,right)
    def local(x,y,z): return center+x[...,None]*right+y[...,None]*up+z[...,None]*forward
    flap=.24+1.0*np.sin(12*t)
    for side in [-1,1]:
        for hind in [False,True]:
            u,v=np.meshgrid(np.linspace(0,1,35),np.linspace(-1,1,45),indexing='ij')
            span=(.70 if hind else .93)*u
            width=(.36 if hind else .43)*np.sin(np.pi*u)**.6
            zz=(-.25-.36*u if hind else .08+.42*u)+v*width
            p=local(side*span*np.cos(flap),span*np.sin(flap)+.08*(1-v*v)*u,zz)
            surface(p,(78,205,255) if not hind else (127,137,255),'morpho' if not hind else 'fly',int(hind),gradient=.65+.35*np.sin(np.pi*u),dest=dest)
            # dark blue margin at both ends of wing, light specks
            for vv in [-1,1]:
                pp=local(side*span*np.cos(flap),span*np.sin(flap)+.08*(1-vv*vv)*u,(-.25-.36*u if hind else .08+.42*u)+vv*width+v*.013)
                surface(pp,(104,156,246),'morpho',dest=dest)
    a,b=np.meshgrid(np.linspace(-.45,.48,35),np.linspace(0,TAU,16),indexing='ij')
    surface(local(.068*np.cos(b),.068*np.sin(b),a),(200,222,247),'fly',dest=dest)
    for s in [-1,1]:
        a=np.linspace(0,1,30); surface(local(s*.17*a,.11*a,.42+.28*a),(206,224,255),'.',shade=False,dest=dest)
    return tuple(np.concatenate([q[i] for q in dest]) for i in range(3))

def render(t):
    ct,st=np.cos(t),np.sin(t)
    p=P@np.array([[ct,0,st],[0,1,0],[-st,0,ct]])
    bp,bc,bg=butterfly(t); p=np.concatenate([p,bp]); colors=np.concatenate([C,bc]); glyphs=np.concatenate([G,bg]);
    # Camera tilts down from above; perspective and z-buffer occlusion.
    tilt=.34; x=p[:,0]; y=p[:,1]*np.cos(tilt)-p[:,2]*np.sin(tilt); z=p[:,1]*np.sin(tilt)+p[:,2]*np.cos(tilt)
    fac=15/(15-z); xx=np.rint(W/2+x*fac*12.7).astype(int); yy=np.rint(H/2-1-y*fac*8.4).astype(int)
    valid=(xx>=0)&(xx<W)&(yy>=0)&(yy<H); ix=np.flatnonzero(valid); cells=yy[ix]*W+xx[ix]
    order=np.lexsort((z[ix],cells)); sorted_cells=cells[order]; last=np.r_[sorted_cells[1:]!=sorted_cells[:-1],True]; ix=ix[order[last]]; cells=sorted_cells[last]
    chars=np.full(W*H,' ',dtype='<U1'); rgb=np.zeros((W*H,3),np.uint8); chars[cells]=glyphs[ix]; rgb[cells]=colors[ix]
    return chars.reshape(H,W),rgb.reshape(H,W,3)

def get_font(size):
    for path in [os.environ.get('ASCII_FONT',''),'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf','C:/Windows/Fonts/consola.ttf','/System/Library/Fonts/Menlo.ttc']:
        if path and os.path.exists(path): return ImageFont.truetype(path,size)
    try: return ImageFont.truetype('DejaVuSansMono.ttf',size)
    except OSError: return ImageFont.load_default(size=size)

FONT=get_font(13); SMALL=get_font(12)
MASK={}
for ch in set('rose lily bloom paper stem leaf ribbon morpho fly *|.'):
    mask=Image.new('L',(CW,CH)); d=ImageDraw.Draw(mask); d.text((CW/2,CH/2),ch,font=FONT,fill=255,anchor='mm'); MASK[ch]=mask

def frame(t):
    chars,rgb=render(t); im=Image.new('RGB',(W*CW,H*CH+58),BG); d=ImageDraw.Draw(im)
    d.text((W*CW//2,13),'F L O R E S   Q U E   N U N C A   S E   M A R C H I T A N',font=SMALL,anchor='mt',fill=(222,185,197))
    for y,x in zip(*np.where(chars!=' ')):
        c=chars[y,x]; im.paste(tuple(rgb[y,x]),(x*CW, y*CH+28,(x+1)*CW,(y+1)*CH+28),MASK[c])
    d.text((W*CW//2,H*CH+36),'R O S E  /  L I L Y  /  P A P E R  /  M O R P H O',font=SMALL,anchor='mt',fill=(145,133,156))
    return im

def terminal():
    sys.stdout.write('\x1b[2J\x1b[?25l'); start=time.monotonic()
    try:
        while True:
            t=(time.monotonic()-start)*TAU/8; chars,rgb=render(t); lines=[]
            for row,colors in zip(chars,rgb):
                lines.append(''.join(f'\x1b[38;2;{r};{g};{b}m{ch}' if ch!=' ' else ' ' for ch,(r,g,b) in zip(row,colors)))
            sys.stdout.write('\x1b[H'+'\n'.join(lines)+'\x1b[0m'); sys.stdout.flush(); time.sleep(.045)
    except KeyboardInterrupt: pass
    finally: sys.stdout.write('\x1b[0m\x1b[?25h\n')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--gif',default='ramo_ascii.gif'); ap.add_argument('--terminal',action='store_true'); ap.add_argument('--frames',type=int,default=96); ap.add_argument('--preview'); args=ap.parse_args()
    if args.terminal: terminal(); return
    if args.preview: frame(0.35).save(args.preview); return
    frames=[frame(TAU*i/args.frames) for i in range(args.frames)]
    frames[0].save(args.gif,save_all=True,append_images=frames[1:],duration=80,loop=0,disposal=2,optimize=False)
    print(f'Created {args.gif}: {len(frames)} frames')
if __name__=='__main__': main()
