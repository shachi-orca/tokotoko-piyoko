import bpy, numpy as np, math
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
V=lambda *a:np.array(a,float)
def lin(h):
    if not isinstance(h,str): return np.array(h,float)
    c=np.array([int(h[i:i+2],16)/255 for i in(1,3,5)]); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def nrm(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def noise(p,f,seed=0):
    p=p*f+seed*7.3; r=0
    for i,(a,b,c) in enumerate([(1,.7,-.4),(-.6,1.1,.8),(.5,-.9,1.2),(1.3,.4,.9)]):
        r=r+np.sin(p[:,0]*a*2+p[:,1]*b*2+p[:,2]*c*2+i*1.7+np.sin(p[:,(i+1)%3]*2.3+i))
    return r/4
# ---- SDF prims
class P:
    def __init__(s,a,b,ra,rb,col,k=.06,fur=.05,flow=None,sq=None): s.a,s.b,s.ra,s.rb,s.col,s.k,s.fur,s.sq=V(*a),V(*b),ra,rb,lin(col),k,fur,sq; s.flow=None if flow is None else V(*flow)
    def d(s,p):
        q,a,b=p,s.a,s.b
        if s.sq is not None: m=(a+b)/2; sq=np.array(s.sq); q=(p-m)/sq+m; a=(a-m)/sq+m; b=(b-m)/sq+m
        ab=b-a; t=np.clip(((q-a)@ab)/(ab@ab+1e-12),0,1)
        d=np.linalg.norm(q-a-t[:,None]*ab,axis=1)-(s.ra+(s.rb-s.ra)*t)
        return d*(min(s.sq) if s.sq is not None else 1)
def ball(c,r,col,**kw):  # r may be tuple -> ellipsoid
    if np.isscalar(r): return P(c,c,r,r,col,**kw)
    m=max(r); return P(c,c,m,m,col,sq=[x/m for x in r],**kw)
def mir(f): return [f(1),f(-1)]
def sdf(pr,p):
    d=None
    for q in pr:
        e=q.d(p)
        if d is None: d=e
        else: h=np.maximum(q.k-np.abs(d-e),0)/q.k; d=np.minimum(d,e)-h*h*q.k/4
    return d
def attrs(pr,p):
    D=np.stack([q.d(p) for q in pr]); w=np.exp(-(D-D.min(0))/.022); w/=w.sum(0)
    col=(w.T@np.stack([q.col for q in pr])); fur=w.T@np.array([q.fur for q in pr])
    fl=w.T@np.stack([V(-1,0,-.35) if q.flow is None else q.flow for q in pr]); return col,fur,fl
def meshsdf(pr,res=120):
    lo=np.min([np.minimum(q.a-q.ra,q.b-q.rb) for q in pr],0)-.06; hi=np.max([np.maximum(q.a+q.ra,q.b+q.rb) for q in pr],0)+.06
    h=(hi-lo).max()/res; n=np.ceil((hi-lo)/h).astype(int)+1
    g=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*h for i in range(3)],indexing='ij'),-1).reshape(-1,3)
    v,f,_,_=marching_cubes(sdf(pr,g).reshape(n),0); v=v*h+lo; return v,f[:,::-1]
def grad(pr,p,e=.004):
    return nrm(np.stack([sdf(pr,p+np.eye(3)[i]*e)-sdf(pr,p-np.eye(3)[i]*e) for i in range(3)],1))
# ---- materials
def mat(name,rough=.5,coat=0,sss=0,emit=0,hair=False,sheen=0,bump=None,metal=0,spec=.5):
    m=bpy.data.materials.new(name); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    a=N.new('ShaderNodeAttribute'); a.attribute_name='Col'; c=a.outputs['Color']
    if hair:
        hi=N.new('ShaderNodeHairInfo'); mr=N.new('ShaderNodeMapRange'); L.new(hi.outputs['Intercept'],mr.inputs['Value']); mr.inputs['To Min'].default_value=.68; mr.inputs['To Max'].default_value=1.3
        vm=N.new('ShaderNodeVectorMath'); vm.operation='SCALE'; L.new(c,vm.inputs[0]); L.new(mr.outputs[0],vm.inputs['Scale']); c=vm.outputs[0]
    L.new(c,b.inputs['Base Color'])
    for k,v in dict(Roughness=rough,Metallic=metal).items(): b.inputs[k].default_value=v
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.04; b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Specular IOR Level'].default_value=spec
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Scale'].default_value=.08
    if emit: L.new(c,b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    if bump:
        kind,sc,st=bump; tc=N.new('ShaderNodeTexCoord'); t=N.new('ShaderNodeTexVoronoi' if kind=='v' else 'ShaderNodeTexNoise'); t.inputs['Scale'].default_value=sc; L.new(tc.outputs['Object'],t.inputs['Vector'])
        if kind=='n': t.inputs['Detail'].default_value=8
        bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=st; bp.inputs['Distance'].default_value=.02; bp.invert=(kind=='v'); L.new(t.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    return m
REC=[]; GROUP=None; PIV={}; LEGS=[]; TINT=None; WALK=False
class grp:  # この中で作った部品を同じ可動グループに入れる
    def __init__(s,g,piv=None): s.g=g; s.p=piv
    def __enter__(s):
        global GROUP; s.o=GROUP; GROUP=s.g
        if s.p is not None: PIV[s.g]=np.array(s.p,float)
    def __exit__(s,*a):
        global GROUP; GROUP=s.o
def tinted(col,m):
    if TINT is None or m.name.split('.')[0] not in('fur','feather','skin'): return col
    l=(np.asarray(col)@V(.3,.6,.1))[:,None]; return np.clip(lin(TINT[0])*(l/TINT[1]),0,1)
def link(o): bpy.context.scene.collection.objects.link(o); o.parent=ROOT; return o
def addmesh(v,f,col,m,smooth=True):
    col=tinted(np.broadcast_to(col,v.shape),m); me=bpy.data.meshes.new('m'); me.from_pydata(v.tolist() if len(v)<200000 else v,[],f.tolist()); at=me.attributes.new('Col','FLOAT_COLOR','POINT')
    c=np.ones((len(v),4),'f'); c[:,:3]=np.clip(col,0,20); at.data.foreach_set('color',c.ravel()); me.materials.append(m)
    if smooth: me.shade_smooth()
    PTS.append(v); o=link(bpy.data.objects.new('m',me)); REC.append((o,v,v,GROUP)); return o
def solid(pr,m,res=90,colfn=None):
    v,f=meshsdf(pr,res); c,_,_=attrs(pr,v)
    if colfn: c=colfn(v,grad(pr,v),c)
    return addmesh(v,f,c,m)
def sample(v,f,n):
    a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1); i=R.choice(len(f),n,p=ar/ar.sum()); u,w=R.random((2,n)); s=np.sqrt(u)
    return a[i]*(1-s)[:,None]+b[i]*(s*(1-w))[:,None]+c[i]*(s*w)[:,None]
def furry(pr,n=90000,res=110,colfn=None,lift=.35,clump=.4,rad=.0032,L=1,emit=0,jit=.22,m=None,holes=()):
    v,f=meshsdf(pr,res); c,_,_=attrs(pr,v); g=grad(pr,v)
    if colfn: c=colfn(v,g,c)
    addmesh(v,f,c*.6,mat('skin',.8))
    p=sample(v,f,n); c,fur,fl=attrs(pr,p); g=grad(pr,p)
    if colfn: c=colfn(p,g,c)
    t=nrm(fl-(fl*g).sum(1,keepdims=True)*g); ln=fur*L*(.65+.6*R.random(n))
    d=nrm(t+g*lift+R.normal(0,jit,(n,3))); keep=ln>.004
    for hc,hr in holes: hc=V(*hc); x=np.minimum(np.linalg.norm(p-hc,axis=1),np.linalg.norm(p+d*ln[:,None]*.8-hc,axis=1)); keep&=x>hr
    p,c,g,t,ln,d=[x[keep] for x in(p,c,g,t,ln,d)]; n=len(p); K=6
    s=np.linspace(0,1,K); pts=p[:,None]+d[:,None]*(s[None,:,None]*ln[:,None,None])+(t*.35-g*.12+V(0,0,-.08))[:,None]*((s**2)[None,:,None]*ln[:,None,None])
    seeds=R.choice(n,max(1,n//35),False); _,j=cKDTree(p[seeds]).query(p); tip=pts[seeds[j]]
    pts+= (tip-pts)*(clump*(s**1.6))[None,:,None]*np.clip(.05/(ln+.02),.3,1)[:,None,None]
    c=c*(.82+.36*R.random((n,1))); hairs(pts,c,rad,m or mat('fur',.55,hair=True,sheen=.3,emit=emit,spec=.35))
def hairs(pts,c,rad,m,taper=.15):
    c=tinted(c,m); n,K,_=pts.shape; cu=bpy.data.hair_curves.new('h'); cu.add_curves([K]*n); cu.attributes['position'].data.foreach_set('vector',pts.astype('f').ravel())
    r=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT'); r.data.foreach_set('value',np.tile(rad*(1-(1-taper)*np.linspace(0,1,K)**1.5),n).astype('f'))
    a=cu.attributes.new('Col','FLOAT_COLOR','CURVE'); cc=np.ones((n,4),'f'); cc[:,:3]=np.clip(c,0,20); a.data.foreach_set('color',cc.ravel()); cu.materials.append(m); PTS.append(pts.reshape(-1,3)); o=link(bpy.data.objects.new('h',cu)); REC.append((o,pts.reshape(-1,3),np.repeat(pts[:,0],K,0),GROUP))
# ---- feathers (vectorised vanes). base,dir,normal:(n,3) L,W:(n)
def feathers(b,d,nr,Ls,Ws,c0,c1=None,bend=.15,m=None,segs=10,tip=.0,shaft=.25,pointy=.6,band=None,curl=0):
    n=len(b); d=nrm(d); nr=nrm(nr-(nr*d).sum(1,keepdims=True)*d); sd=np.cross(d,nr); c0=np.broadcast_to(c0,(n,3)); c1=c0 if c1 is None else np.broadcast_to(c1,(n,3))
    s=np.linspace(0,1,segs+1); u=np.array([-1,-.5,0,.5,1]); prof=(np.minimum(1,s*4+.2)**.7)*np.clip(1-s**(3/pointy+1.5),0,1)**.55; prof[-1]=.02
    S,U=np.meshgrid(s,u,indexing='ij'); w=prof[:,None]*U
    v=b[:,None,None]+d[:,None,None]*((S-.18*np.abs(U)*prof[:,None])[None,...,None]*Ls[:,None,None,None])+sd[:,None,None]*(w[None,...,None]*Ws[:,None,None,None])+nr[:,None,None]*((-bend*S**2)[None,...,None]*Ls[:,None,None,None]-(.22*U**2*prof[:,None])[None,...,None]*Ws[:,None,None,None])+sd[:,None,None]*((curl*S**2)[None,...,None]*Ls[:,None,None,None])
    mixv=np.clip((S-.35)/.65,0,1)[None,...,None]; c=c0[:,None,None]*(1-mixv)+c1[:,None,None]*mixv
    if band is not None: c=np.where((np.sin(S*band[1])>.35)[None,...,None],c*(1-band[2])+lin(band[0])*band[2],c)
    c=c*(1-shaft*(np.abs(U)[None,...,None]**2)+shaft*.8*(U==0)[None,...,None])*(.88+.24*R.random((n,1,1,1)))
    a=segs+1; I=np.arange(a*5).reshape(a,5); q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); f=(q[None]+np.arange(n)[:,None,None]*a*5).reshape(-1,4)
    addmesh(v.reshape(-1,3),f,c.reshape(-1,3),m or FM())
def FM(emit=0,rough=.5,metal=0): return mat('feather',rough,sheen=.25,emit=emit,metal=metal,spec=.4)
def plumage(pr,n=2600,size=.09,colfn=None,lift=.12,res=100,m=None,wid=.42,segs=5,L=1,edge=1.25,bend=.12):
    v,f=meshsdf(pr,res); c,_,_=attrs(pr,v); g=grad(pr,v)
    if colfn: c=colfn(v,g,c)
    addmesh(v,f,c*.5,mat('skin',.8)); p=sample(v,f,n*4); keep=[]; t=cKDTree(p); dead=np.zeros(len(p),bool); r=size*.3
    for i in range(len(p)):
        if not dead[i]: keep.append(i); dead[t.query_ball_point(p[i],r)]=True
    p=p[keep]; c,fur,fl=attrs(pr,p); g=grad(pr,p)
    if colfn: c=colfn(p,g,c)
    T=nrm(fl-(fl*g).sum(1,keepdims=True)*g); ln=size*(fur/.05)*(.85+.3*R.random(len(p)))*L; k=ln>.01
    feathers(p[k]-T[k]*ln[k,None]*.2,(T+g*lift+R.normal(0,.05,T.shape))[k],g[k],ln[k],ln[k]*wid,c[k],np.clip(c[k]*edge,0,1),bend,m,segs,pointy=.9)
def wing(S,*a,**kw):
    with grp('w+' if S[1]>0 else 'w-',S): _wing(S,*a,**kw)
def _wing(S,E,W,T,back,c_pri,c_sec,c_cov,L=.75,width=.055,m=None,mc=None,n1=10,n2=12,tipc=None,up=None,bend=.1,band=None):
    S,E,W,T,back=map(lambda x:np.array(x,float),(S,E,W,T,back)); out=nrm(T-W); back=nrm(back); nr=np.cross(back,nrm(W-S)); nr=nrm(nr); 
    if up is not None and nr@V(*up)<0: nr=-nr
    def row(base,d,ln,w,c,cc,k,b,bd=None): feathers(base+nr*k,d,np.tile(nr,(len(base),1)),ln,w,lin(c),lin(cc or c),b,m if k<.02 else (mc or m),12,band=bd)
    t=np.linspace(0,1,n1)[:,None]; row(W+(T-W)*t,nrm(back*(1-t)*1.0+out*(.35+1.1*t)),L*(.78+.26*np.sin(t[:,0]*2.4)),np.full(n1,width*1.45),c_pri,tipc,0,bend,band)
    def arm(k): 
        k=np.asarray(k)[:,None]*2; return np.where(k<1,S+(E-S)*k,E+(W-E)*(k-1))
    t=np.linspace(0,1,n2); row(arm(t),nrm(back+out*(.35*t[:,None]-.1)),L*(.62+.14*t),np.full(n2,width*1.5),c_sec,tipc,.004,bend,band)
    path=lambda k:np.where(k[:,None]<.7,arm(np.minimum(k/.7,1)),W+(T-W)*((k[:,None]-.7)/.3))
    for r,(q,le,kk) in enumerate([(22,.40,.022),(26,.26,.036),(32,.16,.05),(36,.1,.06)]):
        t=np.linspace(0,1,q); cc=lin(c_cov)*(1+.12*r); d=nrm(back+out*(.55*t[:,None]-.1)); feathers(path(t)+nr*kk-back*.02*r,d,np.tile(nr,(q,1)),L*le*(1+.15*R.random(q)),np.full(q,width*(1.15-.15*r)),cc,np.clip(cc*1.3,0,1),.1,mc or m,8)
    bone=[P(S,E,.05,.045,c_cov),P(E,W,.045,.035,c_cov),P(W,T,.035,.015,c_cov)]
    bk=nr*.03
    for q in bone:q.a=q.a+bk;q.b=q.b+bk
    solid(bone,mc or m or FM(),60)
def SIDE(): return -1 if abs(begin.yaw)<90 else 1
def fan(base,d,nr,n,spread,L,w,c0,c1=None,m=None,axis=None,bend=.1,arch=.15,band=None,curl=0):
    if nr=='side': nr=(-.15,SIDE()*.85,.5)
    if nr=='vert': nr=(0,SIDE(),.1)
    base,d,nr=V(*base),nrm(V(*d)),nrm(V(*nr)); sd=np.cross(d,nr); a=np.linspace(-1,1,n)[:,None]
    o=np.argsort(-np.abs(a[:,0])); a=a[o]
    feathers(base+sd*a*.05+nr*(.012*(1-np.abs(a))),d*np.cos(a*spread)+sd*np.sin(a*spread),np.tile(nr,(n,1)),L*(1-arch*np.abs(a[:,0])),np.full(n,w),lin(c0),lin(c1 or c0),bend,m,12,band=band,curl=curl*SIDE())
def eye(c,r,look,iris='#1a0d05',pupil=.5,slit=False,emit=0,ring=None):
    c=np.array(c,float); look=nrm(V(*look)); u=np.linspace(0,np.pi,90); w=np.linspace(0,2*np.pi,120,endpoint=False); U,Wd=np.meshgrid(u,w,indexing='ij')
    a=nrm(np.cross(look,V(0,0,1))); b=np.cross(a,look); q=np.cos(U)[...,None]*look+np.sin(U)[...,None]*(np.cos(Wd)[...,None]*a+np.sin(Wd)[...,None]*b); q=q.reshape(-1,3)
    ang=np.arccos(np.clip(q@look,-1,1)); ang2=np.hypot((q@a)*(2.6 if slit else 1),(q@b)*(.85 if slit else 1)); ir=lin(iris)*(.65+.7*np.clip(ang/1.1,0,1))[:,None]*(1+.18*np.sin(np.arctan2(q@b,q@a)*26))[:,None]
    col=np.where((ang2<pupil)[:,None]&(ang<1.4)[:,None],lin('#050304'),ir); col=np.where((ang>1.12)[:,None],lin(ring or '#120a08'),col)
    N=len(w); I=np.arange(90*N).reshape(90,N); f=np.stack([I[:-1],np.roll(I[:-1],-1,1),np.roll(I[1:],-1,1),I[1:]],-1).reshape(-1,4)
    addmesh(c+q*r,f,col,mat('eye',.12,coat=1,emit=emit))
def legs_bird(hips,foot,*a,**kw):
    if WALK: foot=[(h[0]+.05,h[1],0) for h in hips]
    PIV['leg']=np.array(hips[0],float)
    with grp('leg'): _legs(hips,foot,*a,**kw)
def _legs(hips,foot,col='#E8912D',r=.028,claw='#3a2a20',splay=.13,shin=None):
    pr=[];cl=[]
    for (h,ft) in zip(hips,foot):
        h,ft=V(*h),V(*ft); kn=(h+ft)/2+V(-.05,0,.0)
        pr+=[P(h,kn,r*1.15,r*.95,col,k=.02),P(kn,ft,r*.95,r*.9,col,k=.02)]
        for a in(-.55,0,.55,math.pi):
            l=splay*(.7 if a==math.pi else 1); d=V(math.cos(a),math.sin(a),0); m=ft+d*l*.55+V(0,0,.012); e=ft+d*l-V(0,0,.012)
            pr+=[P(ft,m,r*.8,r*.72,col,k=.025),P(m,e,r*.72,r*.55,col,k=.02)]; cl+=[P(e,e+d*r*1.7-V(0,0,r*.7),r*.5,.003,claw,k=.005)]
    solid(pr,mat('leg',.45,bump=('v',55,.5)),130); solid(cl,mat('claw',.25,coat=.5),130)
def beak(base,tip,r,col,hook=0,low=True,gape=0,tipcol=None,sq=.8):
    b,t=V(*base),V(*tip); d=nrm(t-b); L=np.linalg.norm(t-b); up=V(0,0,1); m=b+(t-b)*.6+up*r*.25
    e=t-up*hook; pr=[P(b,m,r,r*.62,col,k=.04),P(m,t-up*hook*.35,r*.62,r*.28,tipcol or col,k=.04)]
    if hook: pr+=[P(t-up*hook*.35,e,r*.28,r*.08,tipcol or col,k=.03)]
    solid(pr,mat('beak',.3,coat=.4,sss=.1),80)
    if low: g=up*(-r*.55); solid([P(b+g,b+g+d*L*.72-up*gape,r*.62,r*.16,np.array(lin(col))*.8,k=.03)],mat('beak2',.35,coat=.3),60)
def begin(seed=1,yaw=-28):
    global ROOT,PTS,R
    bpy.ops.wm.read_factory_settings(use_empty=True); R=np.random.default_rng(seed); PTS=[]; REC.clear(); PIV.clear(); LEGS.clear()
    ROOT=bpy.data.objects.new('root',None); bpy.context.scene.collection.objects.link(ROOT); ROOT.rotation_euler=(0,0,math.radians(yaw)); begin.yaw=yaw
def setup(size,samples):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.samples=samples; c.use_denoising=True; c.max_bounces=5; c.transparent_max_bounces=4; s.cycles_curves.shape='RIBBONS'; s.render.film_transparent=True
    s.render.resolution_x=s.render.resolution_y=size; s.view_settings.view_transform='Standard'; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'; s.render.threads_mode='FIXED'; s.render.threads=2
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(.62,.76,1,1); bg.inputs[1].default_value=.62
    def area(loc,size,e,col):
        l=bpy.data.lights.new('l','AREA'); l.size=size; l.energy=e; l.color=col; o=bpy.data.objects.new('l',l); o.location=loc; s.collection.objects.link(o); import mathutils; o.rotation_euler=(-mathutils.Vector(loc)+mathutils.Vector((0,0,.6))).to_track_quat('-Z','Y').to_euler()
    area((-3.2,-3.6,5),2.2,520,(1,.93,.82)); area((3.5,-3,1.5),4,60,(.75,.85,1)); area((2.5,4,4),2,330,(1,.96,.9))
def finish(path,size=640,samples=48,elev=9,pad=1.06):
    setup(size,samples); s=bpy.context.scene
    y=math.radians(begin.yaw); p=np.concatenate(PTS); q=np.stack([p[:,0]*math.cos(y)-p[:,1]*math.sin(y),p[:,0]*math.sin(y)+p[:,1]*math.cos(y),p[:,2]],1); e=math.radians(elev)
    sx=q[:,0]; sy=q[:,2]*math.cos(e)+q[:,1]*math.sin(e); lo=lambda a:(np.percentile(a,.02)+np.percentile(a,99.98))/2; wd=max(np.ptp(sx),np.ptp(sy))*pad
    cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=wd; o=bpy.data.objects.new('c',cam); s.collection.objects.link(o); s.camera=o
    cx,cy=(sx.min()+sx.max())/2,(sy.min()+sy.max())/2; o.rotation_euler=(math.pi/2-e,0,0); upv=V(0,math.sin(e),math.cos(e)); fw=V(0,math.cos(e),-math.sin(e)); o.location=V(1,0,0)*cx+upv*cy-fw*20; cam.clip_end=60
    s.render.filepath=path; bpy.ops.render.render(write_still=True)

def rot(p,piv,th,ax=(0,2)):
    a,b=ax; q=p.copy(); d0,d1=p[:,a]-piv[a],p[:,b]-piv[b]; q[:,a]=piv[a]+d0*np.cos(th)-d1*np.sin(th); q[:,b]=piv[b]+d1*np.cos(th)+d0*np.sin(th); return q
def skin_weights(root):
    pr=[q for L in LEGS for q in L['up']+L['lo']]+LEGS[0]['body']; D=np.stack([q.d(root) for q in pr]); w=np.exp(-(D-D.min(0))/.03); w/=w.sum(0); out=[]; i=0
    for L in LEGS: a=len(L['up']); b=len(L['lo']); out.append((w[i:i+a+b].sum(0),w[i+a:i+a+b].sum(0))); i+=a+b
    return out
def pose(p,root,g,ph,o,W):
    tp=2*np.pi; f=ph*tp; bob=o.get('bob',.02)*math.cos(2*f)
    if g in('w+','w-'):
        s=1 if g=='w+' else -1; S=PIV[g]; r=np.hypot(p[:,1]-S[1],p[:,2]-S[2]); a=math.radians(o.get('flap',95))*(.5-.5*np.cos(f-.55*r)); q=rot(p,S,-a*s,(1,2)); q[:,2]+=o.get('lift',0)*math.cos(f); return q
    if g=='leg':
        q=p.copy(); S=PIV['leg']
        if 'tuck' in o: q=rot(p,S,-math.radians(o['tuck'])-.08*math.sin(f)); q[:,2]+=o.get('lift',0)*math.cos(f); return q
        for sg in(1,-1):
            m=root[:,1]*sg>0; t=f+(0 if sg>0 else math.pi); sw=math.radians(o.get('stride',28))*math.sin(t); z=max(0,math.cos(t))
            h=rot(p[m],V(S[0],0,S[2]*.5),-.9*z*o.get('knee',1)); up=np.clip((S[2]*.62-p[m][:,2])/(S[2]*.25),0,1)[:,None]; x=p[m]*(1-up)+h*up; q[m]=rot(x,S,sw)
        return q
    q=p.copy()
    if LEGS:
        tot=np.zeros(len(p))
        for L,(wa,wl) in zip(LEGS,W):
            t=f+L['ph']; z=max(0,math.cos(t)); k=rot(q,L['knee'],-math.radians(o.get('kneeA',55))*z*(1 if L['front'] else .8)); q=q+(k-q)*wl[:,None]; h=rot(q,L['hip'],math.radians(o.get('stride',26))*math.sin(t)); q=q+(h-q)*wa[:,None]; tot+=wl
        tx=np.clip(o['tailx']-root[:,0],0,2); keep=(1-np.clip(tot*1.5,0,1)); q[:,2]+=(bob+.10*tx*np.sin(f-2.2*tx))*keep; q[:,1]+=.12*tx*np.cos(f-2*tx)*keep
        hd=np.clip((root[:,0]-.55)*4,0,1)*np.clip((root[:,2]-.3)*5,0,1); q[:,2]+=.018*np.sin(2*f)*hd
    elif 'snake' in o: t=np.clip((.42-root[:,0])*2.2,0,1); q[:,1]+=o['snake']*t*np.sin(f+root[:,0]*7.2); q[:,0]+=.03*(1-t)*np.sin(f)
    else:
        q[:,2]+=bob+o.get('lift',0)*math.cos(f); r=o.get('roll',0)
        if r: q=rot(q,V(0,0,.35),math.radians(r)*math.sin(f),(1,2))
        n=o.get('nod',0)
        if n: h=np.clip((root[:,2]-o['nodz'])*5,0,1)*np.clip(root[:,0]*6,0,1); q[:,0]+=n*np.sin(2*f)*h
    return q
def animate(name,ppu,n,o,samples=28,elev=9,cx=0.,cz=.8,out='s'):
    import json; setup(64,samples); s=bpy.context.scene; W=[skin_weights(r) if LEGS and g is None else None for _,_,r,g in REC]
    fr=[[pose(p,r,g,i/n,o,w) if n>1 else p for (_,p,r,g),w in zip(REC,W)] for i in range(n)]
    y=math.radians(begin.yaw); e=math.radians(elev)
    def pj(p): qx=p[:,0]*math.cos(y)-p[:,1]*math.sin(y); qy=p[:,0]*math.sin(y)+p[:,1]*math.cos(y); return qx,p[:,2]*math.cos(e)+qy*math.sin(e)
    b=np.array([[a.min(),a.max(),c.min(),c.max()] for f in fr for p in f for a,c in[pj(p)]]); x0,x1,y0,y1=b[:,0].min(),b[:,1].max(),b[:,2].min(),b[:,3].max()
    pw,ph=[int(math.ceil((v)*ppu/2)*2+6) for v in(x1-x0,y1-y0)]; s.render.resolution_x,s.render.resolution_y=pw,ph
    cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=max(pw,ph)/ppu; ob=bpy.data.objects.new('c',cam); s.collection.objects.link(ob); s.camera=ob; mx,my=(x0+x1)/2,(y0+y1)/2
    ob.rotation_euler=(math.pi/2-e,0,0); ob.location=V(1,0,0)*mx+V(0,math.sin(e),math.cos(e))*my-V(0,math.cos(e),-math.sin(e))*20; cam.clip_end=60
    for i,f in enumerate(fr):
        for (obj,_,_,_),p in zip(REC,f):
            d=obj.data
            if obj.type=='MESH': d.vertices.foreach_set('co',p.astype('f').ravel()); d.update()
            else: d.attributes['position'].data.foreach_set('vector',p.astype('f').ravel())
            d.update_tag()
        s.render.filepath=f'{out}/{name}_{i}.png'; bpy.ops.render.render(write_still=True)
    a=pj(np.array([[cx,0,0],[cx,0,cz]])); X=lambda v:round((v-mx)*ppu+pw/2,1); Yy=lambda v:round(ph/2-(v-my)*ppu,1)
    json.dump(dict(w=pw,h=ph,n=n,u=ppu,ax=X(a[0][0]),ay=Yy(a[1][0]),cy=Yy(a[1][1])),open(f'{out}/{name}.json','w'))
