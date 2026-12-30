"""背景素材の生成。使い方: python scenery.py <画質> <名前...>（出力先は bg/）"""
import sys,time,json
import kit as K; from kit import *
from chars import rock as _rock
OUT='bg'
def pn(x,y,per,seed):  # xがper周期のパーリン風ノイズ
    r=np.random.default_rng(seed); A=r.random((per,64))*2*np.pi; xi,yi=np.floor(x).astype(int),np.floor(y).astype(int); fx,fy=x-xi,y-yi; s=lambda t:t*t*t*(t*(t*6-15)+10)
    g=lambda i,j:np.cos(A[(xi+i)%per,(yi+j)%64])*(fx-i)+np.sin(A[(xi+i)%per,(yi+j)%64])*(fy-j)
    u,v=s(fx),s(fy); return (g(0,0)*(1-u)+g(1,0)*u)*(1-v)+(g(0,1)*(1-u)+g(1,1)*u)*v
def fbm(x,y,per,seed,o=5,ridge=False):
    t=0;a=1;f=1;w=1
    for i in range(o):
        n=pn(x*f,y*f,per*f,seed+i)*1.5
        if ridge: n=(1-np.abs(n)*1.9)**2; t=t+a*n*w; w=np.clip(n*1.3,0,1)
        else: t=t+a*n
        a*=.5; f*=2
    return t
def leaves(c,r,n,cols,L=.075,seed=0):
    d=nrm(K.R.normal(size=(n,3))); p=V(*c)+d*(r*K.R.uniform(.72,1.05,n))[:,None]*V(1,1,.82); a=nrm(d+K.R.normal(0,.55,(n,3))+V(0,0,-.35)); nr=nrm(d*.7+V(0,0,.6)+K.R.normal(0,.4,(n,3)))
    C=np.stack([lin(x) for x in cols])[K.R.integers(0,len(cols),n)]*(.62+.5*np.clip(d[:,2]*.6+.5,0,1))[:,None]; return p,a,nr,L*K.R.uniform(.7,1.25,n),C
def crown(blobs,n,cols,L=.075):
    q=[leaves(c,r,int(n*r*r/sum(b[1]**2 for b in blobs)),cols,L) for c,r in blobs]; p,a,nr,l,C=[np.concatenate(x) for x in zip(*q)]
    solid([ball(c,r*.74,np.array(lin(cols[0]))*.25,k=.1) for c,r in blobs],mat('core',.9),50); feathers(p,a,nr,l,l*.36,C,np.clip(C*1.25,0,1),.12,mat('leaf',.45,sheen=.2,sss=.0),3,shaft=.15,pointy=.9)
GREEN=['#3F8A2B','#56A336','#2F7426','#74B545']; AUT=['#D9661A','#E88C22','#C2431A','#F0AE36']; SAK=['#F3A6C4','#F9C6DA','#E888B0','#FFE0EC']
BARK='#6A4A34'
def tree(cols,seed,L=.075):
    begin(seed,0); r=K.R; blobs=[((0,0,1.75),.62),((-.48,.05,1.42),.46),((.5,-.05,1.40),.48),((.12,-.35,1.38),.44),((-.12,.35,1.5),.42),((.22,.1,2.12),.36),((-.26,-.05,2.08),.36)]
    blobs=[(V(*c)+r.normal(0,.07,3),q*r.uniform(.9,1.1)) for c,q in blobs]
    pr=[P((0,0,0),(.03,0,.9),.12,.085,BARK,k=.05),P((-.16,-.05,.0),(0,0,.2),.03,.08,BARK,k=.08),P((.17,-.03,.0),(0,0,.22),.03,.08,BARK,k=.08)]+[P((.03,0,.78),c,.07,.02,BARK,k=.05) for c,q in blobs]
    solid(pr,mat('bark',.9,bump=('n',22,1.0)),110); crown(blobs,15000,cols,L)
def tree_a(): tree(GREEN,31)
def tree_b(): tree(GREEN[1:]+['#8CC152'],36)
def tree_autumn_a(): tree(AUT,31)
def tree_autumn_b(): tree(['#C2431A','#D9661A','#A83218','#E88C22'],36)
def tree_sakura_a(): tree(SAK,31,.066)
def tree_sakura_b(): tree(SAK[:3]+['#D86FA0'],36,.066)
def tree_dead_a(seed=41):
    begin(seed,0); r=K.R; m=mat('dead',.95); lv=[(V(0,0,0),V(.05,0,1),.95,.062)]
    for g in range(6):
        nx=[]; P_=[]
        for a,d,l,w in lv:
            t=np.linspace(0,1,7)[:,None]; w1=nrm(np.cross(d,r.normal(size=3))); q=a+d*l*t+w1*np.sin(t*5)*l*.05; P_.append(q)
            if g<5:
                for _ in range(2 if g else 4): i=r.integers(3,7) if g else r.integers(4,7); nx.append((q[i],nrm(d*.75+nrm(r.normal(size=3))*.75+V(0,0,.12)),l*r.uniform(.55,.78),w*.62))
        hairs(np.stack(P_),np.tile(lin('#3A2A26'),(len(P_),1)),lv[0][3],m,taper=.6); lv=nx
def tree_dead_b(): tree_dead_a(47)
def pine(cols,seed,H=2.6):
    begin(seed,0); r=K.R; solid([P((0,0,0),(0,0,H*.96),.085,.012,'#5A4030')],mat('bark',.9,bump=('n',22,1)),90); base=[];dr=[]
    for h in np.linspace(.32,H*.97,30):
        L=(1-h/H)**.85*.86+.05; n=int(7+9*(1-h/H))
        for a in r.random(n)*2*np.pi:
            o=V(math.cos(a),math.sin(a),0); t=np.sort(r.random(int(170*L+22)))[:,None]; ln=L*r.uniform(.82,1.1); p=V(0,0,h)+o*ln*t+V(0,0,1)*(-.30*t**1.3+.12*t**3)*ln; base.append(p); dr.append(np.tile(o,(len(t),1)))
    p=np.concatenate(base); o=np.concatenate(dr); p=np.repeat(p,5,0); o=np.repeat(o,5,0); n=len(p); d=nrm(o*.8+r.normal(0,.62,(n,3))+V(0,0,-.12)); l=r.uniform(.05,.105,n); s=np.linspace(0,1,3)
    C=np.stack([lin(x) for x in cols])[r.integers(0,len(cols),n)]*(.55+.75*np.clip(np.hypot(p[:,0],p[:,1])/(.9*(1-p[:,2]/H)+.1),0,1))[:,None]; hairs(p[:,None]+d[:,None]*(s[None,:,None]*l[:,None,None]),C,.0052,mat('needle',.55,hair=True),.4)
def pine_a(): pine(['#1F5A34','#2C7040','#3C8248'],51)
def pine_b(): pine(['#2A6238','#3E7F3E','#4F8F46'],52,2.2)
def bush(cols=GREEN,seed=61): begin(seed,0); crown([((0,0,.3),.36),((-.36,0,.2),.27),((.38,-.03,.22),.28),((.1,-.2,.2),.26)],7000,cols,.07)
def bush_autumn(): bush(AUT)
def bush_sakura(): bush(['#C04C86','#E07AA8','#8A9A4A','#F0A0C4'])
def rock_a(): _rock(18)
def rock_b(): _rock(23)
def blades(p,H,cols,w=.017,seg=6,spread=.35,m=None):
    n=len(p); a=K.R.random(n)*2*np.pi; o=np.stack([np.cos(a),np.sin(a),0*a],1); s=np.linspace(0,1,seg); h=H*K.R.uniform(.55,1.1,n); b=K.R.uniform(.05,spread,n)
    pts=p[:,None]+V(0,0,1)*(s*(1-.18*s))[None,:,None]*h[:,None,None]+o[:,None]*((s**2)[None,:]*(b*h)[:,None])[...,None]; C=np.stack([lin(x) for x in cols])[K.R.integers(0,len(cols),n)]; hairs(pts,C*K.R.uniform(.75,1.2,(n,1)),w,m or mat('blade',.5,hair=True),.12)
GR=['#4E9A32','#62AE3E','#3B8229','#86C04A']
def disc(n,r): a=K.R.random(n)*2*np.pi; q=np.sqrt(K.R.random(n))*r; return np.stack([q*np.cos(a),q*np.sin(a)*.6,0*a],1)
def flower(c,col,cc,r=.085,n=8):
    N=nrm(V(.15,-.75,.65)+K.R.normal(0,.15,3)); A=nrm(np.cross(N,V(0,0,1))); B=np.cross(A,N); a=np.linspace(0,2*np.pi,n,endpoint=False)+K.R.random(); d=np.cos(a)[:,None]*A+np.sin(a)[:,None]*B
    feathers(V(*c)+d*.012,d+N*.18,np.tile(N,(n,1)),np.full(n,r),np.full(n,r*.34),np.clip(lin(col)*.8,0,1),lin(col),.25,mat('petal',.5,sss=.1),6,shaft=.1,pointy=.35); solid([ball(V(*c)+N*.012,r*.27,cc)],mat('pollen',.8,bump=('v',90,.8)),40)
def clump(seed,col=None,cc='#F2B21C',k=3):
    begin(seed,0); blades(disc(170,.24),.40,GR,.011)
    if col:
        for i in range(k): x=(i-(k-1)/2)*.19+K.R.normal(0,.03); z=.36+.09*K.R.random(); y=-.12*K.R.random(); hairs((V(x*.6,y,0)+(V(x,y-.03,z)-V(x*.6,y,0))*np.linspace(0,1,6)[:,None])[None],lin('#4E8A32')[None],.009,mat('stem',.5),.8); flower((x,y-.03,z),col,cc)
def grass_a(): clump(71)
def grass_b(): begin(72,0); blades(disc(260,.32),.5,GR+['#B8C86A'],.010,spread=.6)
def flower_white(): clump(73,'#FFFFFF')
def flower_pink(): clump(74,'#FF7FB0','#FFE07A')
def flower_yellow(): clump(75,'#FFCE1F','#B8620E')
def flower_blue(): clump(76,'#6A86FF','#FFF3B0',4)
# ---- 左右がつながる帯・タイル
def strip(path,x0,x1,v0,v1,ppu,samples,elev=6,sun=(-.55,-.55,.62),se=3.6,amb=.55,alpha=True,top=False,**meta):
    import mathutils; setup(64,samples); s=bpy.context.scene
    for o in [o for o in s.collection.objects if o.type=='LIGHT']: bpy.data.objects.remove(o)
    l=bpy.data.lights.new('s','SUN'); l.energy=se; l.angle=.03; l.color=(1,.95,.86); o=bpy.data.objects.new('s',l); s.collection.objects.link(o); o.rotation_euler=(-mathutils.Vector(sun)).to_track_quat('-Z','Y').to_euler(); next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND').inputs[1].default_value=amb
    w,h=round((x1-x0)*ppu),round((v1-v0)*ppu); s.render.resolution_x,s.render.resolution_y=w,h; s.render.film_transparent=alpha; s.render.threads=2
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=max(w,h)/ppu; c.clip_end=200; o=bpy.data.objects.new('c',c); s.collection.objects.link(o); s.camera=o; e=math.radians(elev); mx,my=(x0+x1)/2,(v0+v1)/2
    if top: o.location=(mx,my,50); o.rotation_euler=(0,0,0)
    else: o.rotation_euler=(math.pi/2-e,0,0); o.location=V(mx,0,0)+V(0,math.sin(e),math.cos(e))*my-V(0,math.cos(e),-math.sin(e))*60
    s.render.filepath=f'{OUT}/{path}_0.png'; bpy.ops.render.render(write_still=True); json.dump(dict(w=w,h=h,n=1,u=ppu,ax=0,ay=round(v1*ppu,1),cy=0),open(f'{OUT}/{path}.json','w'))
def terrain(P_,D,nx,ny,hf,colf,m):
    x=np.linspace(-P_*.35,P_*1.35,nx); y=np.linspace(0,D,ny); X,Y=np.meshgrid(x,y,indexing='ij'); Z=hf(X,Y); gx,gy=np.gradient(Z,x,y); nz=1/np.sqrt(1+gx**2+gy**2); C=colf(X,Y,Z,nz); I=np.arange(nx*ny).reshape(nx,ny); f=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); p=np.stack([X,Y,Z],-1).reshape(-1,3)
    addmesh(p,f,C.reshape(-1,3),m); return X,Y,Z
def mountains(sm):
    begin(81,0); P_=14.
    rr=np.random.default_rng(12); pk=[(i*P_/11+rr.uniform(-.4,.4),3.2+rr.uniform(-.9,.9),rr.uniform(.75,1.5),rr.uniform(.8,1.25)) for i in range(11)]
    def hf(X,Y):
        wx=X+.28*fbm(X*14/P_,Y*1.0,14,61,4); wy=Y+.28*fbm(X*14/P_,Y*1.0+9,14,65,4); h=0*X
        for a,b,H,w in pk:
            dx=(wx-a+P_/2)%P_-P_/2; an=np.arctan2(wy-b,dx); d=np.hypot(dx,wy-b)*(1+.13*np.cos(an*5+a)+.08*np.cos(an*9+b*3)); h=np.maximum(h,H*np.exp(-(d/w)**1.15*1.25)) if 0 else np.logaddexp(h*14,H*np.clip(1-d/(w*1.55),0,1)**1.25*14)/14
        return h+.11*fbm(X*28/P_,Y*2,28,71,5)*np.clip(h*2,.15,1)-.06
    def cf(X,Y,Z,nz):
        n=fbm(X*56/P_,Y*4,56,20,4); r=np.array(lin('#77828F'))[None,None]*(1+.45*n)[...,None]; g=np.array(lin('#5F7A52'))[None,None]*(1+.3*n)[...,None]; k=np.clip((.42-Z+.2*n)*4,0,1)[...,None]; c=r*(1-k)+g*k; s=np.clip((Z-.72+.26*n)*6,0,1)*np.clip((nz-.38)*7,0,1); return c*(1-s[...,None])+np.array([.92,.95,1.])*s[...,None]
    terrain(P_,6,1500,420,hf,cf,mat('mt',.9)); strip('mountains',0,P_,-.02,1.95,150,sm,4,(-.8,-.45,.55),4.2,.5)
def hills(sm):
    begin(82,0); P_=14.
    hf=lambda X,Y:np.exp(-((Y-2.4)/1.5)**2)*(.42+.40*fbm(X*4/P_,Y*.3,4,31,4)+.03*fbm(X*42/P_,Y*3,42,35,3))
    X,Y,Z=terrain(P_,5,900,260,hf,lambda X,Y,Z,nz:np.array(lin('#5F9440'))[None,None]*(1+.35*fbm(X*28/P_,Y*2,28,40,4))[...,None],mat('hl',.95))
    n=26000; r=K.R; x=r.uniform(0,P_,n); y=r.uniform(.2,3.4,n); k=fbm(x*14/P_,y,14,50,4)>-.02; x,y=x[k],y[k]; z=hf(x,y); n=len(x); l=r.uniform(.05,.12,n); C=np.stack([lin(c) for c in('#2C6230','#3B7536','#4C8A3C','#24552E')])[r.integers(0,4,n)]*r.uniform(.8,1.2,(n,1)); s=np.linspace(0,1,4)
    for o in(-P_,0,P_): q=np.stack([x+o,y,z-.01],1); m=(q[:,0]>-1.5)&(q[:,0]<P_+1.5); hairs(q[m][:,None]+V(0,0,1)*(s[None,:,None]*l[m][:,None,None]),C[m],.028,mat('fr',.8),.12)
    strip('hills',0,P_,-.02,1.35,150,sm,5,(-.8,-.45,.6),3.8,.5)
def wrap(p,P_,Q=None,m=.4):
    o=[p+V(i*P_,j*(Q or 0),0) for i in(-1,0,1) for j in((-1,0,1) if Q else(0,))]; q=np.concatenate(o); i=np.tile(np.arange(len(p)),len(o)); k=(q[:,0]>-m)&(q[:,0]<P_+m)&((q[:,1]>-m)&(q[:,1]<Q+m) if Q else True); return q[k],i[k]
def turf(sm):  # 真上から見た草地 512x256
    begin(83,0); r=K.R; P_,Q=10.24,5.12; n=170000; p=np.stack([r.uniform(0,P_,n),r.uniform(0,Q,n),np.zeros(n)],1); l=r.uniform(.05,.16,n); a=r.random(n)*2*np.pi; o=np.stack([np.cos(a),np.sin(a)],1); s=np.linspace(0,1,4)
    t2=lambda q,f,sd:pn(q[:,0]*f/P_,q[:,1]*(f/2)/Q,f,sd) if 0 else np.sin(2*np.pi*(q[:,0]/P_*f+sd))*np.sin(2*np.pi*(q[:,1]/Q*max(1,f//2)+sd*2))
    v=.4*t2(p,2,.1)+.35*t2(p,5,.37)+.3*t2(p,9,.71); C=np.stack([lin(c) for c in('#5AA236','#6FB444','#478C2E','#8FBE52')])[r.integers(0,4,n)]*(1+.16*v+r.normal(0,.10,n))[:,None]
    q,i=wrap(p,P_,Q,.25); pts=np.stack([np.stack([q[:,0]+o[i,0]*l[i]*u**1.5,q[:,1]+o[i,1]*l[i]*u**1.5,l[i]*.9*u],1) for u in s],1); hairs(pts,C[i],.0125,mat('tf',.7,hair=True),.2)
    g=V(-1,-1,0); addmesh(np.array([[-1,-1,0],[P_+1,-1,0],[P_+1,Q+1,0],[-1,Q+1,0]],float),np.array([[0,1,2,3]]),np.tile(lin('#4A7A2A'),(4,1)),mat('gd',1)); strip('turf',0,P_,0,Q,125,sm,sun=(-.5,.2,.8),se=2.6,amb=.8,alpha=False,top=True)
def dirt(sm):
    begin(84,0); r=K.R; P_,Q=10.24,2.1; nx,ny=1600,330; x=np.linspace(-.4,P_+.4,nx); y=np.linspace(-.2,Q+.2,ny); X,Y=np.meshgrid(x,y,indexing='ij'); f=lambda k,sd,o:fbm(X*k/P_,Y*k/P_,k,sd,o)
    rut=np.exp(-((Y-.6)/.17)**2)+np.exp(-((Y-1.5)/.17)**2); Z=.05*f(14,3,5)-.035*rut+.012*f(90,8,3); c=np.array(lin('#C39A68'))[None,None]*(1+.28*f(12,5,5)-.12*rut)[...,None]; I=np.arange(nx*ny).reshape(nx,ny); addmesh(np.stack([X,Y,Z],-1).reshape(-1,3),np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4),c.reshape(-1,3),mat('dt',.95))
    n=700; p=np.stack([r.uniform(0,P_,n),r.uniform(0,Q,n),np.full(n,.0)],1); R_=r.gamma(2,.0052,n)+.006; cc=np.stack([lin(q) for q in('#A9988A','#8C7A68','#C9B79E')])[r.integers(0,3,n)]; q,i=wrap(p,P_,None,.2); u=np.linspace(0,np.pi,7); w=np.linspace(0,2*np.pi,9,endpoint=False); U,W=np.meshgrid(u,w,indexing='ij'); S=np.stack([np.sin(U)*np.cos(W)*1.25,np.sin(U)*np.sin(W),np.cos(U)*.7],-1).reshape(-1,3); J=np.arange(63).reshape(7,9); F=np.stack([J[:-1],np.roll(J[:-1],-1,1),np.roll(J[1:],-1,1),J[1:]],-1).reshape(-1,4)
    v=(q[:,None]+S[None]*R_[i][:,None,None]).reshape(-1,3); addmesh(v,(F[None]+np.arange(len(q))[:,None,None]*63).reshape(-1,4),np.repeat(cc[i],63,0),mat('pb',.8)); strip('dirt',0,P_,0,Q,125,sm,sun=(-.6,.3,.6),se=2.8,amb=.75,alpha=False,top=True)
def fringe(sm):
    begin(85,0); r=K.R; P_=10.24; n=9000; x=r.uniform(0,P_,n); d=.5+.5*np.sin(x*2*np.pi*5/P_)*np.sin(x*2*np.pi*13/P_+1); p=np.stack([x,r.uniform(-.06,.10,n),0*x],1); H=.09+.13*d*r.random(n); a=r.uniform(-1,1,n); s=np.linspace(0,1,5); C=np.stack([lin(c) for c in GR])[r.integers(0,4,n)]*r.uniform(.8,1.2,(n,1)); q,i=wrap(p,P_)
    hairs(np.stack([np.stack([q[:,0]+a[i]*H[i]*.55*u*u,q[:,1],H[i]*u],1) for u in s],1),C[i],.012,mat('fg',.6,hair=True),.1); strip('fringe',0,P_,-.01,.27,125,sm,4,(-.5,-.6,.7),3.2,.8)
def cloud(name,seed):  # 体積雲を簡易レイマーチ
    from PIL import Image; r=np.random.default_rng(seed); nx,ny,nz=230,90,100; x,y,z=np.meshgrid(np.linspace(-1.15,1.15,nx),np.linspace(-.45,.45,ny),np.linspace(-.2,.8,nz),indexing='ij'); p=np.stack([x,y,z],-1).reshape(-1,3); d=np.full(len(p),9.)
    for _ in range(17): cx=r.normal(0,.40); R_=.31*math.exp(-(cx/.75)**2)*r.uniform(.7,1.05)+.05; d=np.minimum(d,np.linalg.norm((p-V(cx,r.normal(0,.09),R_*.55+r.uniform(-.03,.26)*math.exp(-(cx/.4)**2)))*V(1,1.1,1),axis=1)-R_)
    n=0;a=.12;f=3.2
    for o in range(5): A=nrm(r.normal(size=(6,3))); ph=r.random(6)*6; n=n+a*np.abs(sum(np.sin(p@(A[i]*f*2)+ph[i]) for i in range(6))/2.4); a*=.56; f*=1.95
    den=np.clip(-(d-n+.12)*14,0,1).reshape(nx,ny,nz)*np.clip((z+.16)*4,0,1); T=np.zeros_like(den); acc=np.zeros((nx,ny))
    for k in range(nz-1,-1,-1): T[:,:,k]=acc; acc=np.roll(acc,1,0)+den[:,:,k]; acc[0]=0
    L=np.exp(-T*.085)*.8+np.exp(-T*.02)*.2; tr=np.ones((nx,nz)); C=np.zeros((nx,nz,3)); lo,hi=np.array([.60,.68,.80]),np.array([1.,.99,.96])
    for j in range(ny): e=np.exp(-den[:,j]*.17); C+=(tr*(1-e))[...,None]*(lo+(hi-lo)*L[:,j][...,None]); tr*=e
    al=1-tr; rgb=np.clip(C/np.maximum(al,1e-3)[...,None],0,1); im=np.concatenate([rgb,al[...,None]],-1).transpose(1,0,2)[::-1]; I=Image.fromarray((im*255).astype('uint8'),'RGBA').resize((460,200),Image.LANCZOS); I.save(f'{OUT}/{name}_0.png'); json.dump(dict(w=460,h=200,n=1,u=2,ax=230,ay=170,cy=100),open(f'{OUT}/{name}.json','w'))
STR=dict(mountains=mountains,hills=hills,turf=turf,dirt=dirt,fringe=fringe)
if __name__=='__main__':
    sm=int(sys.argv[1])
    for n in sys.argv[2:]:
        t=time.time()
        try:
            if n in STR: STR[n](sm)
            elif n.startswith('cloud'): cloud(n,{'a':91,'b':95,'c':99}[n[-1]])
            else: globals()[n](); K.animate(n,{'tree':115,'pine':115,'bush':115,'rock':115}.get(n.split('_')[0],200),1,{},sm,out=OUT)
            print('OK',n,round(time.time()-t,1),flush=True)
        except Exception: import traceback; traceback.print_exc()
