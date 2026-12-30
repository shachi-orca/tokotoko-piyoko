import sys,time; sys.path.insert(0,'.')
import kit as K; from kit import *
def chick_head(c,r,col,beakc='#F08A1E'):
    pass
# ---------- eggs
def eggmesh(crack=False,cut=None,flip=False):
    n,mm=260,420; u=np.linspace(0.0,np.pi,n); w=np.linspace(0,2*np.pi,mm,endpoint=False); U,W=np.meshgrid(u,w,indexing='ij'); rr=.40*np.sin(U)*(1-.13*np.cos(U)); z=.52-np.cos(U)*-.52
    p=np.stack([rr*np.cos(W),rr*np.sin(W),z],-1).reshape(-1,3); base=lin('#F6E7D2'); c=np.tile(base,(len(p),1)); s=noise(p,13,2)+.6*noise(p,29,5); c=np.where((s>.95)[:,None],lin('#C79A70')*.6+c*.4,c); c*= (1+.05*noise(p,4))[:,None]
    ang=W.ravel(); zz=.6+.075*(2*np.abs((ang*9/(2*np.pi))%1-.5)*2-1)+.02*np.sin(ang*23)
    if crack:
        d=np.abs(p[:,2]-zz)*.75; 
        for a0,sg in((4.2,1),(5.0,-1),(5.7,1),(3.5,-1)):
            zq=p[:,2]-.6; b=np.abs(ang-(a0+.18*np.sin(zq*26)+zq*sg*.5))*.35; b=np.where((zq*sg>0)&(np.abs(zq)<.26),b+np.abs(zq)*.012,9); d=np.minimum(d,b)
        k=np.clip(1-d/.0085,0,1)[:,None]; c=c*(1-k)+lin('#3a2316')*k; nn=nrm(p-V(0,0,.5)); p=p-nn*k*.018; p=p+nn*np.where(p[:,2]>zz,.007,0)[:,None]
    I=np.arange(n*mm).reshape(n,mm); f=np.stack([I[:-1],np.roll(I[:-1],-1,1),np.roll(I[1:],-1,1),I[1:]],-1).reshape(-1,4)
    if cut is not None: f=f[(p[f][:,:,2].max(1)<zz[f].min(1)+cut)]
    o=addmesh(p,f,c,mat('shell',.42,coat=.12,sss=.25,bump=('n',60,.12)))
    if cut is not None: md=o.modifiers.new('s','SOLIDIFY'); md.thickness=.022
def egg(): begin(1,0); eggmesh()
def egg_crack(): begin(1,0); eggmesh(True)
Y='#FFD23C'; Y2='#FFE27A'
def chickprims(body=(0,0,.45),br=(.38,.34,.34),head=(.2,0,.86),hr=.25,fur=.075,col=Y,hc=Y2):
    b,h=V(*body),V(*head); return [ball(b,br,col,fur=fur,flow=(-1,0,-.5)),P(b+V(.08,0,.1),h-V(.02,0,.05),.27,.2,col,k=.15,fur=fur,flow=(-.6,0,-1)),ball(h,hr,hc,k=.12,fur=fur*.75,flow=(-1,0,-.25))]
def face(h,hr,iris='#2a1206',er=.05,bk='#F28C1F',bl=.17,yy=.72):
    h=V(*h)
    for s in(1,-1): eye(h+V(hr*.62,s*hr*yy,hr*.18),er,(.45,s,.1),iris,.62)
    beak(h+V(hr*.88,0,-hr*.12),h+V(hr*.88+bl,0,-hr*.3),.062,bk)
def eyeh(h,hr,er=.05,yy=.72): return [(V(*h)+V(hr*.62,s*hr*yy,hr*.18),er*1.35) for s in(1,-1)]
def chickcol(p,n,c): return c*(1+.10*noise(p,5))[:,None]*np.where(n[:,2]>.4,.95,1.03)[:,None]
def half():
    begin(3,-24); eggmesh(False,cut=-.12); pr=chickprims((0,0,.42),(.33,.33,.3),(.05,0,.8),.29,.07)
    furry(pr,100000,colfn=chickcol,lift=.55,jit=.32,holes=eyeh((.05,0,.8),.29,.058)); face((.05,0,.8),.29,er=.058)
def hiyoko():
    begin(4,-26); pr=chickprims()
    pr+=mir(lambda s:P((.08,s*.31,.5),(-.22,s*.36,.42),.10,.05,'#FFC01F',k=.05,fur=.075,flow=(-1,0,-.15))); pr+=[P((-.3,0,.5),(-.46,0,.58),.12,.04,Y,k=.1,fur=.08,flow=(-1,0,.3))]
    furry(pr,120000,colfn=chickcol,lift=.55,jit=.32,holes=eyeh((.2,0,.86),.25,.056)); face((.2,0,.86),.25,er=.056); legs_bird([(.02,-.13,.2),(.02,.13,.2)],[(.14,-.14,.0),(-.12,.14,.05)])
def hane():
    begin(5,-26); pr=chickprims((0,0,.5),(.42,.33,.35),(.27,0,.98),.24,.07,'#FFC52A','#FFD95A'); furry(pr,120000,colfn=chickcol,lift=.5,jit=.3,holes=eyeh((.27,0,.98),.24,.054)); face((.27,0,.98),.24,er=.054)
    for s in(1,-1): wing((.12,s*.3,.62),(-.0,s*.5,.80),(.06,s*.66,1.0),(.04,s*.74,1.12),(-1,s*.12,-.1),'#FFF1C4','#FFE08A','#FFC93A',L=.46,width=.05,n1=6,n2=7,tipc='#FFFFFF',up=(0,s,-.6))
    fan((-.36,0,.6),(-1,0,.55),'side',7,.5,.3,.05,'#FFE08A','#FFF6D8'); legs_bird([(.02,-.13,.24),(.02,.13,.24)],[(.16,-.14,.0),(-.14,.14,.06)])
def niwatori():
    begin(6,-24); W='#F7F1E6'
    pr=[ball((0,0,.62),(.44,.32,.33),W,fur=.055),P((-.2,0,.66),(-.5,0,.92),.24,.11,W,k=.14,fur=.06,flow=(-1,0,.7)),P((.22,0,.72),(.40,0,1.12),.24,.13,'#FFF8EA',k=.14,fur=.055,flow=(-.35,0,-1)),ball((.43,0,1.2),(.145,.125,.14),'#FFF8EA',k=.08,fur=.028,flow=(-1,0,-.4))]
    pr+=mir(lambda s:P((.05,s*.17,.42),(.03,s*.16,.27),.13,.06,W,k=.06,fur=.05,flow=(0,0,-1))); plumage(pr,3600,.085,lift=.14,edge=1.0)
    for s in(1,-1):
        n=11;t=np.linspace(0,1,n)[:,None]; 
        for r,(L,z,x) in enumerate([(.5,.0,0),(.36,.05,.04),(.24,.1,.08)]): feathers(V(.2+x,s*(.30+.012*r),.74+z*.6)+t*V(-.16,s*.02,-.2),np.tile(V(-1,s*.05,-.12),(n,1))+t*V(0,0,-.12),np.tile(V(0,s,.15),(n,1)),L*(1-.25*t[:,0]),np.full(n,.05),lin(W),lin('#E8D9BE'),.12,None,10)
    for L,sp,x in[(.74,.62,0),(.56,.72,.04)]: fan((-.44+x,SIDE()*x,.9),(-.8,0,.85),'vert',9,sp,L,.085,'#E9DFCB','#FFFFFF',bend=.12,curl=.22)
    red=mat('comb',.38,coat=.25,sss=.35,bump=('n',45,.5)); r='#D3161B'
    solid([P((.32,0,1.31),(.54,0,1.31),.04,.035,r)]+[P((x,0,1.31),(x-.035,0,1.31+h),.042,.02,r,k=.04) for x,h in((.55,.08),(.48,.15),(.41,.17),(.34,.13))],red,110)
    solid(mir(lambda s:P((.55,s*.045,1.13),(.55,s*.055,1.0),.03,.045,r,k=.02))+mir(lambda s:ball((.48,s*.105,1.2),(.075,.03,.07),r,k=.03)),red,110)
    for s in(1,-1): eye((.49,s*.125,1.225),.03,(.35,s,.1),'#E06A10',.5)
    beak((.55,0,1.19),(.70,0,1.15),.045,'#EFA52E',hook=.02); legs_bird([(.03,-.16,.3),(.03,.16,.3)],[(.16,-.16,0),(-.1,.16,.04)],'#EDB43A',.03)
# ---------- raptors & fantasy birds
def raptorbird(body,head,wingc,belly,L=.85,size=.08,eyec='#FFC21A',bk='#F2A91C',bktip='#3a3230',up=.95,m=None,mc=None,tailc=None,legc='#F0B429',tipc=None,extra=None,colfn=None,hook=.07,beakL=.2,band=None,brow=True,emitEye=0,wsp=.05,headr=.17,fierce=False,browc=None,legr=.032,splay=.15,gape=0):
    pr=[P((-.32,0,.62),(.2,0,.78),.17,.25,body,k=.1,fur=.05,flow=(-1,0,-.3)),P((.2,0,.8),(.42,0,1.02),.22,.15,body,k=.14,fur=.05,flow=(-.7,0,-1)),ball((.47,0,1.08),(headr*1.12,headr*.92,headr*.95),head,k=.1,fur=.036,flow=(-1,0,-.35))]
    pr+=mir(lambda s:P((-.05,s*.14,.58),(.06,s*.15,.38),.14,.06,body,k=.07,fur=.05,flow=(.1,0,-1)))
    if extra: pr+=extra
    def cf(p,n,c):
        if belly is not None: k=np.clip((p[:,0]*.75-(p[:,2]-.72)*1.1-.1)*5,0,1)*np.clip((.98-p[:,2])*9,0,1); c=c*(1-k[:,None])+lin(belly)*k[:,None]
        return colfn(p,n,c) if colfn else c
    plumage(pr,3600,size,colfn=cf,m=mc)
    for s in(1,-1): wing((.16,s*.18,.9),(.06,s*.42,.9+.32*up),(.18,s*.68,.9+.72*up),(.08,s*.86,.9+1.02*up),(-1,s*.12,-.28),wingc[0],wingc[1],wingc[2],L=L,width=wsp,m=m,mc=mc,up=(0,-s,1) if 0 else (0,s,-.3),tipc=tipc,band=band)
    fan((-.42,0,.6),(-1,0,-.12),'side',11,.42,.66,.085,tailc or wingc[0],tipc or tailc or wingc[1],m=m,band=band)
    h=V(.47,0,1.08)
    for s in(1,-1):
        if fierce=='mask': continue # 目と眉は仮面側で作る
        if fierce: # つり上がった細い目：前下がりの太い眉で上半分を隠す
            eye(h+V(headr*.60,s*headr*.70,headr*.12),headr*.27,(.9,s*.9,-.05),eyec,.34,True,emitEye,ring='#050202')
            solid([P(h+V(-headr*.25,s*headr*.98,headr*.72),h+V(headr*.55,s*headr*.92,headr*.40),headr*.07,headr*.17,browc or head,k=.03),P(h+V(headr*.55,s*headr*.92,headr*.40),h+V(headr*1.12,s*headr*.42,headr*.10),headr*.17,headr*.12,browc or head,k=.03)],mat('brow',.45,coat=.2),70)
            continue
        eye(h+V(headr*.52,s*headr*.76,headr*.16),headr*.25,(.75,s,.02),eyec,.48,emit=emitEye)
        if brow: solid([P(h+V(headr*.15,s*headr*.86,headr*.47),h+V(headr*1.0,s*headr*.55,headr*.28),.032*headr/.17,.018*headr/.17,np.array(lin(head))*.75,k=.02)],mc or FM(),60)
    beak(h+V(headr*.85,0,-headr*.05),h+V(headr*.85+beakL,0,-headr*.2),headr*(.50 if fierce else .42),bk,hook=hook,tipcol=bktip,gape=gape)
    legs_bird([(.06,-.15,.42),(.02,.15,.42)],[(.18,-.15,.08),(.06,.15,.04)],legc,legr,claw='#1a1414',splay=splay)
def washi(): begin(7,-30); raptorbird('#4A2C1B','#FFF9EE',('#2C1A12','#3A2417','#5A3822'),None,tailc='#F7F1E6',L=.9)
def fukurou():
    begin(8,-52); B='#A98B66'
    pr=[ball((0,0,.58),(.30,.31,.42),B,fur=.05,flow=(-.2,0,-1)),ball((.06,0,1.05),(.27,.31,.26),'#B89A74',k=.12,fur=.036,flow=(-1,0,-.3))]
    pr+=mir(lambda s:P((.04,s*.17,1.24),(.0,s*.26,1.42),.075,.015,'#7A5C3E',k=.06,fur=.05,flow=(-.1,s*.5,1))); pr+=mir(lambda s:P((.04,s*.13,.28),(.08,s*.13,.12),.12,.06,'#E8D8BC',k=.05,fur=.045,flow=(0,0,-1)))
    def cf(p,n,c):
        k=np.clip(p[:,0]*6-.3,0,1)*np.clip((.92-p[:,2])*8,0,1); c=c*(1-k[:,None])+lin('#F0E2C8')*k[:,None]; s=np.sin(p[:,2]*62+np.sin(p[:,1]*24)*1.2); return np.where((s>.72)[:,None],c*.42,c)
    plumage(pr,4200,.075,colfn=cf,lift=.15)
    for s in(1,-1):
        c=V(.255,s*.135,1.07); a=np.linspace(0,2*np.pi,70,endpoint=False); N=nrm(V(1,s*.42,.05)); A=nrm(np.cross(N,V(0,0,1))); Bx=np.cross(A,N); d=np.cos(a)[:,None]*A+np.sin(a)[:,None]*Bx
        for r,(l,cc) in enumerate([(.17,'#8A6A48'),(.145,'#F5EAD6'),(.115,'#D9BE96')]): feathers(c+N*(.012*r-.03)+d*.03,d+N*.12,np.tile(N,(70,1)),np.full(70,l),np.full(70,.016),lin(cc),None,.15,None,5)
        eye(c+N*.005,.082,(1,s*.35,.03),'#FF9E12',.55)
        wing((.0,s*.29,.86),(-.04,s*.55,1.02),(.05,s*.85,1.3),(.0,s*1.02,1.5),(-.35,s*.12,-1),'#8C6D4B','#9B7A55','#7A5C3E',L=.72,width=.07,band=('#E9D6B4',21,.75),up=(1,0,.2))
    beak((.33,0,1.0),(.40,0,.93),.042,'#4A4038',hook=.05,low=False); fan((-.2,0,.3),(-.5,0,-1),'side',9,.4,.42,.06,'#8C6D4B',band=('#E9D6B4',21,.75)); legs_bird([(.08,-.13,.14),(.08,.13,.14)],[(.12,-.13,0),(.12,.13,0)],'#D9C9A8',.03,claw='#1a1414')
RB=['#FF2A4A','#FF8A00','#FFE000','#17D86B','#08A8FF','#5A35FF','#D012E8']
def rainbow(t): t=np.clip(t,0,.999)*6; i=t.astype(int); f=(t-i)[:,None]; C=np.stack([lin(x) for x in RB]); return C[i]*(1-f)+C[i+1]*f
def nanairo():
    begin(9,-28); m=mat('irid',.3,coat=.5,metal=.25,sheen=.4)
    pr=[ball((0,0,.62),(.36,.28,.29),'#17D86B',fur=.05),P((.14,0,.72),(.3,0,1.0),.23,.15,'#17D86B',k=.14,fur=.045,flow=(-.6,0,-1)),ball((.34,0,1.07),(.18,.155,.16),'#17D86B',k=.1,fur=.032,flow=(-1,0,-.3)),P((-.2,0,.6),(-.42,0,.62),.2,.09,'#5A35FF',k=.12)]
    pr+=mir(lambda s:P((0,s*.12,.44),(.02,s*.12,.3),.1,.05,'#5A35FF',k=.05,fur=.04,flow=(0,0,-1)))
    plumage(pr,3800,.07,colfn=lambda p,n,c:rainbow((1.22-p[:,2]-p[:,0]*.25)/.95),m=m)
    for s in(1,-1):
        S,E,W,T=V(.1,s*.22,.82),V(.0,s*.42,1.1),V(.12,s*.62,1.42),V(.04,s*.74,1.66); n=20; t=np.linspace(0,1,n); path=lambda q:np.stack([np.interp(q,[0,.33,.7,1],[a[i] for a in(S,E,W,T)]) for i in range(3)],1); nr=nrm(np.cross(V(-1,0,-.3),nrm(W-S))*s)*s; nr=nr if nr[1]*s>0 else -nr; K.GROUP='w+' if s>0 else 'w-'; K.PIV[K.GROUP]=S
        solid([P(S,E,.05,.045,RB[4],k=.05),P(E,W,.045,.035,RB[3],k=.05),P(W,T,.035,.012,RB[2],k=.05)],m,60)
        for r,(L,k) in enumerate([(.72,0),(.42,.02),(.24,.035),(.12,.05)]): d=nrm(V(-1,s*.1,-.35)+t[:,None]**2*V(.25,s*.45,1.7)); cc=rainbow((1-t)*.75+.07*r); feathers(path(t)+nr*k,d,np.tile(nr,(n,1)),L*(.8+.3*t),np.full(n,.055-.007*r),cc,rainbow(np.clip((1-t)*.75+.25,0,1)),.12,m,12)
    K.GROUP=None
    for i,c in enumerate(RB): a=(i-3)/3; feathers(V(-.4,.03*a,.62)[None],V(-1,a*.2,.1+.55*a)[None],V(-.1,SIDE(),.3)[None],np.array([1.0-.12*abs(a)]),np.array([.075]),lin(c),lin(RB[(i+2)%7]),.1,m,16,curl=.25*SIDE())
    for i in range(5): feathers(V(.32-.03*i,0,1.2)[None],V(-.35-.2*i,0,1)[None],V(-1,0,-.3)[None],np.array([.26]),np.array([.022]),lin(RB[(i*2)%7]),lin(RB[(i*2+1)%7]),-.35,m)
    for s in(1,-1): eye((.42,s*.13,1.1),.042,(.5,s,.08),'#3a1206',.6)
    beak((.49,0,1.05),(.66,0,1.0),.05,'#FFB81C',hook=.02); legs_bird([(.02,-.12,.32),(.02,.12,.32)],[(.14,-.12,0),(-.1,.12,.05)],'#FF9100',.027)
def bolt(a,b,n,j,r,c,m):
    a,b=V(*a),V(*b); t=np.linspace(0,1,n)[:,None]; q=a+(b-a)*t; q[1:-1]+=K.R.normal(0,j,(n-2,3)); qq=[];
    for i in range(n-1): qq.append(np.stack([q[i]+(q[i+1]-q[i])*x for x in(0,.33,.66,1)]))
    hairs(np.stack(qq),np.tile(lin(c),(n-1,1)),r,m,taper=.75); return q
def raichou():
    begin(10,-30); m=mat('th',.32,coat=.4,metal=.3,sheen=.3); gl=mat('glow',.5,emit=5)
    raptorbird('#12398F','#1B57C4',('#0B2266','#1546B0','#2B7DE8'),'#CFEFFF',L=.95,eyec='#FFE100',bk='#FFC21A',bktip='#8a5200',m=m,mc=m,tipc='#4FD8FF',tailc='#0E2C86',legc='#E9B52C',emitEye=1.5)
    for i,(x,z,l) in enumerate([(.46,1.24,.42),(.40,1.24,.36),(.34,1.2,.3)]): feathers(V(x,0,z)[None],V(-.9,0,.75-.2*i)[None],V(-.6,0,-1)[None],np.array([l]),np.array([.035]),lin('#FFD400'),lin('#FFF59D'),.25,mat('crest',.4,emit=.9))
    for s in(1,-1):
        K.GROUP='w+' if s>0 else 'w-'
        for a,b in[((.1,s*.5,1.45),(-.65,s*.55,1.0)),((.18,s*.7,1.65),(-.6,s*.95,1.75)),((-.1,s*.3,.75),(-.95,s*.3,.62))]: q=bolt(a,b,9,.045,.0085,'#7FE9FF',gl); bolt(q[4],q[4]+V(-.12,0,-.22),5,.03,.005,'#D8FAFF',gl)
    K.GROUP=None
def flames(p,pts,cols,r,m):
    for g,k in(('w+',p[:,1]>.24),('w-',p[:,1]<-.24),(None,np.abs(p[:,1])<=.24)):
        with K.grp(g):
            if k.any(): hairs(pts[k],cols[k],r,m,.1)
def fushichou():
    begin(11,-30); m=mat('ph',.38,emit=.22,sheen=.25,coat=.15); hot=mat('hot',.4,emit=.7)
    def cf(p,n,c): # 背は黒みのある深紅、胸は燃える橙
        k=np.clip((p[:,0]*.8-(p[:,2]-.75)*.9)*3,0,1)[:,None]; return lin('#6E0608')*(1-k)+lin('#FF5A0A')*k
    raptorbird('#8E0A0A','#B3120C',('#7A0508','#C41A08','#8E0A0A'),None,L=1.32,eyec='#FFE23A',bk='#2A0E0A',bktip='#120404',m=m,mc=m,tipc='#FFC61A',tailc='#7A0508',legc='#3A1410',colfn=cf,emitEye=4,wsp=.066,up=1.12,headr=.205,beakL=.27,hook=.12,fierce=True,browc='#3A0406',legr=.045,splay=.24,gape=.13)
    side=SIDE()
    for i in range(11): # 長くしなる尾羽
        a=(i-5)/5; L=1.95-.55*abs(a)
        feathers(V(-.42,.04*a,.6)[None],V(-1,a*.2,-.32+.62*a)[None],V(-.1,side,.3)[None],np.array([L]),np.array([.075]),lin('#8E0A0A'),lin('#FFB414'),.1,m,22,curl=.30*side*(-1)**i)
        feathers(V(-.44,.04*a+side*.03,.6)[None],V(-1,a*.2,-.32+.62*a)[None],V(-.1,side,.3)[None],np.array([L*.9]),np.array([.022]),lin('#FF4A00'),lin('#FFC030'),.1,hot,22,curl=.30*side*(-1)**i)
    for i in range(9): # 王冠のような逆立つ冠羽
        feathers(V(.55-.045*i,(i%2-.5)*.05,1.24-.004*i*i)[None],V(-.75-.10*i,(i%2-.5)*.3,1.05-.05*i)[None],V(-1,0,-.4)[None],np.array([.62-.025*i]),np.array([.045]),lin('#C41A08'),lin('#FFE04A'),-.32,hot if i%3==0 else m)
    fl=mat('flame',.6,emit=3.2); q=1500
    p=np.concatenate([o for o in K.PTS if len(o)>1500 and len(o)<40000]); p=p[(p[:,0]<.12)&(p[:,2]>.6)]; p=p[K.R.choice(len(p),q)]; s=np.linspace(0,1,8); ln=K.R.uniform(.10,.42,q); ph=K.R.random(q)*6
    pts=p[:,None]+s[None,:,None]*ln[:,None,None]*V(-.9,0,.6)+(np.sin(s*7+ph[:,None])*.025*s)[...,None]*V(.5,1,.6); flames(p,pts,np.stack([lin(x) for x in K.R.choice(['#FF3A06','#FF7A10','#FFC21A'],q)]),.0075,fl)
# ---------- mammals
def quad(col,belly,H=.52,Lh=.42,ch=.25,hipr=.21,legr=.075,leg=None,neck=(.60,.72),head=(.78,.86),hr=.17,snout=.24,sr=(.10,.055),ears='tri',earL=.2,earc=None,tail=None,fur=.055,n=130000,colfn=None,eyec='#C77A1A',slit=False,nose='#120c0c',rad=.003,eyer=.036,stance=1,mouth=None,emitEye=0,lift=.32,clump=.4,cheek=.6,whisk=False):
    leg=leg or col; hx,hz=head; q=0 if K.WALK else stance
    pr=[P((Lh,0,H+.02),(-Lh+.05,0,H+.03),ch,hipr,col,k=.1,fur=fur),P((.1,0,H-.05),(-.1,0,H-.03),ch*.9,ch*.8,col,k=.1,fur=fur),P((Lh,0,H+.08),(hx-.05,0,hz-.04),ch*.8,hr*.82,col,k=.14,fur=fur*1.25,flow=(-.8,0,-.8)),ball((hx,0,hz),(hr*1.06,hr,hr*.92),col,k=.08,fur=fur*.42,flow=(-1,0,-.15)),P((hx+hr*.45,0,hz-hr*.25),(hx+hr*.55+snout,0,hz-hr*.5),sr[0],sr[1],col,k=.08,fur=fur*.18)]
    pr+=mir(lambda s:ball((hx-.01,s*hr*.62,hz-hr*.35),hr*cheek,belly or col,k=.07,fur=fur*.8,flow=(-1,s*.4,-.55)))
    legpr=[]
    for s in(1,-1):
        f=q*(.17 if s<0 else -.13); b=q*(-.17 if s<0 else .15); y=s*ch*.55; up1=.10*q if f>0 else .0; up2=.10*q if b>0 else 0
        a0=(Lh-.02,y,H-.05); a1=(Lh+f*.45-.02,y,H*.55); a2=(Lh+f,y,H*.22+up1); a3=(Lh+f+.05,y,.045+up1*.8)
        pr+=[P(a0,a1,legr*1.75,legr*1.05,col,k=.07,fur=fur*.7,flow=(-.2,0,-1)),P(a1,a2,legr*1.05,legr*.75,leg,k=.03,fur=fur*.35,flow=(0,0,-1)),P(a2,a3,legr*.75,legr*.8,leg,k=.03,fur=fur*.3,flow=(0,0,-1)),P(a3,V(*a3)+V(.05,0,-.005),legr*.75,legr*.6,leg,k=.03,fur=fur*.25,flow=(.5,0,-1))]; legpr.append((True,s,a0,a1,pr[-4:-3],pr[-3:]))
        c0=(-Lh+.04,y,H-.03); c1=(-Lh+.08+b*.5,y,H*.58); c2=(-Lh-.09+b,y,H*.34+up2); c3=(-Lh-.03+b*1.1,y,.045+up2*.7)
        pr+=[P(c0,c1,legr*2.3,legr*1.35,col,k=.08,fur=fur*.8,flow=(-.3,0,-1)),P(c1,c2,legr*1.35,legr*.72,leg,k=.04,fur=fur*.45,flow=(-.3,0,-1)),P(c2,c3,legr*.72,legr*.78,leg,k=.03,fur=fur*.3,flow=(0,0,-1)),P(c3,V(*c3)+V(.055,0,-.005),legr*.75,legr*.6,leg,k=.03,fur=fur*.25,flow=(.5,0,-1))]; legpr.append((False,s,c0,c1,pr[-4:-3],pr[-3:]))
        if ears=='tri': e0=V(hx-.045,s*hr*.62,hz+hr*.6); pr+=[P(e0,e0+V(-.03,s*earL*.25,earL),hr*.42,.012,earc or col,k=.035,fur=fur*.3,flow=(-.1,0,1),sq=(.6,1,1))]
        elif ears=='round': pr+=[ball((hx-.05,s*hr*.75,hz+hr*.78),(.04,earL*.42,earL*.45),earc or col,k=.03,fur=fur*.4,flow=(-.2,s*.4,1))]
        elif ears=='flop': e0=V(hx-.07,s*hr*.75,hz+hr*.65); pr+=[P(e0,e0+V(-.05,s*.06,.08),.055,.045,earc or col,k=.04,fur=fur*.35,flow=(0,s,.2)),P(e0+V(-.05,s*.06,.08),e0+V(.04,s*.12,-.03),.045,.02,earc or col,k=.02,fur=fur*.35,flow=(.3,s*.3,-1))]
    if tail:
        for i in range(len(tail)-1): (a,ra,ca),(b,rb,cb)=tail[i],tail[i+1]; fl=V(*b)-V(*a); pr+=[P(a,b,ra,rb,cb,k=.05,fur=fur*(1.0+ra*9),flow=tuple(fl))]
    bl=lin(belly) if belly else None
    ids={id(x) for l in legpr for x in l[4]+l[5]}; body=[x for x in pr if id(x) not in ids]
    for fr,s,h,kn,u,lo in legpr: K.LEGS.append(dict(front=fr,hip=V(*h),knee=V(*kn),up=u,lo=lo,body=body,ph=0 if fr==(s>0) else math.pi))
    def cf(p,nn,c):
        if bl is not None:
            tl=p[:,0]<-Lh-.12; k=np.clip((H-.10-p[:,2])*10,0,1)*(np.abs(p[:,1])<ch*.62)*(p[:,2]>H*.52)+np.clip((p[:,0]-Lh+.02)*5,0,1)*np.clip((hz-hr*.42-p[:,2])*16-np.abs(p[:,1])*3,0,1)*(p[:,2]>H*.62); k=(np.clip(k,0,1)*~tl)[:,None]; c=c*(1-k)+bl*k
        e=(p[:,2]>hz+hr*.75)&(nn[:,0]>.35)&(p[:,0]>hx-.2)&(ears=='tri'); c=np.where(e[:,None],lin('#D99A8C')*.7,c)
        c=c*(1+.12*noise(p,7))[:,None]; return colfn(p,nn,c) if colfn else c
    furry(pr,n,130,cf,lift,clump,rad,holes=[(V(hx+hr*.66,s*hr*.62,hz+hr*.16),eyer*1.3) for s in(1,-1)])
    t=V(hx+hr*.55+snout+sr[1]*.75,0,hz-hr*.5+sr[1]*.45); solid([ball(t,(sr[1]*.62,sr[1]*.72,sr[1]*.55),nose)],mat('nose',.22,coat=.7,bump=('v',60,.3)),50)
    for s in(1,-1):
        e=V(hx+hr*.66,s*hr*.62,hz+hr*.16); eye(e,eyer,(.8,s*.85,.05),eyec,.5,slit,emitEye,ring='#0a0606')
    if mouth: mouth(V(hx,0,hz))
    w=[]
    if not whisk: return t
    for s in(1,-1):
        for k in range(7): b=t+V(-.05,s*sr[1]*.8,-.02+.006*(k%3)); d=V(-.15-.05*k,s,.42-.14*k)*.24; u=np.linspace(0,1,6)[:,None]; w.append(b+d*u+V(0,0,-.04)*u**2)
    hairs(np.stack(w),np.tile(lin('#F5F0E8' if nose!='#F' else nose),(14,1)),.0017,mat('wh',.4),.2)
    return t
ENY=180+30
def kitsune():
    begin(12,ENY); O='#D9621B'; quad(O,'#FBF1E2',leg='#2A1712',ears='tri',earL=.24,earc='#3a1c10',tail=[((-.42,0,.64),.06,O),((-.66,0,.66),.12,O),((-.92,0,.74),.14,O),((-1.1,0,.84),.09,'#FFFFFF'),((-1.2,0,.92),.03,'#FFFFFF')],legr=.058,ch=.215,hipr=.18,snout=.25,sr=(.085,.036),H=.62,head=(.78,.95),fur=.06,eyec='#E89A1C',slit=True,eyer=.042)
def tanuki():
    begin(13,ENY); B='#8A6F55'
    def cf(p,n,c): m=(p[:,0]>.68)&(np.hypot((np.abs(p[:,1])-.135)*.85,(p[:,2]-.70+(np.abs(p[:,1])-.1)*.5)*1.25)<.085); c=np.where(m[:,None],lin('#1B1210'),c); b=(p[:,2]>.62)&(p[:,0]<.5); return np.where(b[:,None],c*.6,c)
    quad(B,'#E9DCC6',leg='#241814',H=.44,ch=.29,hipr=.27,legr=.07,head=(.74,.69),hr=.19,snout=.15,sr=(.095,.045),ears='round',earL=.17,earc='#2b1d17',tail=[((-.42,0,.48),.09,B),((-.64,0,.46),.14,B),((-.86,0,.46),.14,'#5a4433'),((-1.0,0,.5),.07,'#1f1512')],fur=.08,colfn=cf,eyec='#6a3a18',cheek=.72,eyer=.044)
def itachi():
    begin(14,ENY); B='#A8642C'; quad(B,'#FBEFD2',leg='#8a4e20',H=.30,Lh=.56,ch=.155,hipr=.15,legr=.048,head=(.86,.52),hr=.125,snout=.11,sr=(.065,.034),ears='round',earL=.1,tail=[((-.58,0,.32),.05,B),((-.82,0,.36),.065,B),((-1.05,0,.46),.06,'#7a421a'),((-1.24,0,.56),.025,'#1c0e08')],fur=.036,eyec='#160a06',eyer=.028,nose='#5a2a24',n=140000)
def neko():
    begin(15,ENY); G='#8E9299'
    def cf(p,n,c): s=np.sin(p[:,0]*34+np.sin(p[:,2]*9)*1.5+np.where(p[:,0]>.62,0,0)); k=((s>.35)&(p[:,2]>.34)&(p[:,0]<.62))|((p[:,0]>.62)&(p[:,2]>.93)&(np.sin(p[:,1]*85)>.2)&(p[:,2]<1.02))|((p[:,2]<.34)&(np.sin(p[:,2]*70)>.5)); return np.where(k[:,None],c*.28,c)
    quad(G,'#ECEBE8',H=.52,ch=.205,hipr=.19,legr=.054,head=(.70,.86),hr=.175,snout=.055,sr=(.082,.045),ears='tri',earL=.19,tail=[((-.42,0,.58),.05,G),((-.62,0,.72),.052,G),((-.72,0,.95),.05,G),((-.66,0,1.16),.045,G),((-.54,0,1.24),.03,'#4a4c50')],fur=.042,colfn=cf,eyec='#A6D81E',slit=True,eyer=.055,nose='#C9696A',whisk=True)
def yaken():
    begin(16,ENY); B='#96703F'
    def fangs(h): solid(mir(lambda s:P(h+V(.27,s*.045,-.13),h+V(.285,s*.047,-.205),.014,.002,'#FFF6E0',k=.004)),mat('tooth',.2,coat=.6),60); solid([P(h+V(.08,0,-.17),h+V(.26,0,-.215),.055,.03,'#3a2a20',k=.02)],mat('jaw',.6),60); solid([P(h+V(.1,0,-.14),h+V(.25,0,-.165),.045,.028,'#8c1f22',k=.02)],mat('mouth',.3,coat=.5),50)
    def cf(p,n,c): b=np.clip((p[:,2]-.72)*7,0,1)*(p[:,0]<.64); return c*(1-.75*b[:,None])
    quad(B,'#CDB08A',leg='#8a6842',H=.68,ch=.235,hipr=.16,legr=.056,head=(.84,.96),hr=.16,snout=.27,sr=(.088,.052),ears='tri',earL=.17,earc='#33251b',tail=[((-.42,0,.72),.05,B),((-.62,0,.70),.065,B),((-.84,0,.62),.055,'#33251b'),((-1.0,0,.55),.02,'#33251b')],fur=.055,colfn=cf,eyec='#FF2A12',emitEye=1.6,eyer=.034,mouth=fangs,clump=.6)
# ---------- other enemies
def hebi():
    begin(17,ENY-6); t=np.linspace(0,1,46); x=-1.15+t*1.75; y=.20*np.sin(t*13)*(1-t*.55); z=np.full(46,.10); r=.03+.085*np.sin(np.clip(t*1.25,0,1)*np.pi/2)**.8; z=r+.42*np.clip((t-.72)/.28,0,1)**1.5; x=x-.10*np.clip((t-.8)/.2,0,1); q=np.stack([x,y,z],1)
    G='#4C8C2B'; pr=[P(q[i],q[i+1],r[i],r[i+1],G,k=.03) for i in range(45)]; r2=.092; h=q[-1]+V(.09,0,.045); pr+=[P(q[-1],h,.09,.11,G,k=.05),ball(h+V(.05,0,0),(.15,.125,.078),G,k=.05),ball(h+V(.17,0,-.012),(.10,.075,.052),G,k=.05)]
    tr=cKDTree(q)
    def cf(p,n,c):
        _,i=tr.query(p); s=np.sin(i*1.05); top=n[:,2]>.1; c=np.where(((s>.3)&(n[:,2]>-.15))[:,None],lin('#1C3A16'),c); c=np.where(((np.abs(s-.3)<.22)&top)[:,None],lin('#C9C23A'),c); return np.where((n[:,2]<-.35)[:,None],lin('#E9E3B0'),c)
    for a in pr: a.fur=.05; a.flow=V(-1,0,-.2)
    plumage(pr,9000,.036,colfn=cf,lift=.02,res=190,m=mat('scale',.42,coat=.12),wid=.5,segs=4,edge=1.35,bend=.05)
    for s in(1,-1): eye(h+V(.10,s*.092,.034),.027,(.6,s,.15),'#F2B705',.55,True)
    a=h+V(.26,0,-.03); hairs(np.stack([np.linspace(a,a+V(.12,0,.0),6),np.linspace(a+V(.12,0,0),a+V(.2,.035,.03),6),np.linspace(a+V(.12,0,0),a+V(.2,-.035,.03),6)]),np.tile(lin('#D3142A'),(3,1)),.007,mat('tg',.3,coat=.5),.5)
def rock(seed=18,moss=True):
    begin(seed,20); n,mm=300,420; u=np.linspace(0,np.pi,n); w=np.linspace(0,2*np.pi,mm,endpoint=False); U,W=np.meshgrid(u,w,indexing='ij'); d=np.stack([np.sin(U)*np.cos(W),np.sin(U)*np.sin(W),np.cos(U)],-1).reshape(-1,3)
    f1=1+.20*noise(d,1.0,seed)+.10*noise(d,2.2,seed+1)+.045*noise(d,5,seed+2)+.02*noise(d,12,3); fa=nrm(np.random.default_rng(seed).normal(size=(22,3))); cut=np.min(np.where(d@fa.T>.05,.93/np.maximum(d@fa.T,.05),9),1); rr=-np.log(np.exp(-14*f1)+np.exp(-14*cut*1.0))/14; p=d*rr[:,None]*V(.62,.5,.5); p[:,2]=np.maximum(p[:,2]+.3,0)
    c=lin('#8D8A86')*(1+.28*noise(p,6,1)+.16*noise(p,19,4))[:,None]; k=np.clip((d[:,2]-.35+.5*noise(p,5,7))*2.2,0,1)[:,None]*(.85 if moss else 0); c=c*(1-k)+lin('#5E8A2C')*(1+.3*noise(p,30,2))[:,None]*k; I=np.arange(n*mm).reshape(n,mm); f=np.stack([I[:-1],I[1:],np.roll(I[1:],-1,1),np.roll(I[:-1],-1,1)],-1).reshape(-1,4)
    addmesh(p,f,np.clip(c,0,1),mat('rock',.85,bump=('n',14,.9)))
def karasu(): begin(19,ENY); m=mat('cr',.42,coat=.15,metal=.1,sheen=.1); raptorbird('#15161E','#12131A',('#0B0C12','#12141F','#1E2236'),None,L=.85,eyec='#C81414',bk='#2B2B30',bktip='#17171b',m=m,mc=m,legc='#26262b',hook=.03,beakL=.26,brow=False,tipc='#232A48',emitEye=.8)
def moukin():
    begin(20,ENY); cf=lambda p,n,c:np.where(((np.sin(p[:,2]*75)>.55)&(p[:,0]*.75-(p[:,2]-.72)*1.1>.12)&(p[:,2]<.95))[:,None],lin('#4a4c55'),c)
    raptorbird('#5E7183','#3B4856',('#38444F','#4D5D6C','#6E8294'),'#F3EEE2',L=.95,colfn=cf,band=('#A9B6C0',26,.45),wsp=.043,bk='#F7C431',hook=.06,beakL=.15,up=.75)
def toukei():
    begin(21,ENY); pr=[ball((0,0,.68),(.38,.27,.29),'#7A2C12',fur=.05),P((-.18,0,.7),(-.44,0,.86),.2,.1,'#1c2a20',k=.12,fur=.05,flow=(-1,0,.4)),P((.2,0,.78),(.36,0,1.2),.22,.105,'#E0801C',k=.12,fur=.075,flow=(-.35,0,-1)),ball((.4,0,1.28),(.12,.1,.11),'#C95A14',k=.07,fur=.026,flow=(-1,0,-.4))]
    pr+=mir(lambda s:P((.04,s*.15,.48),(.04,s*.15,.32),.13,.055,'#241512',k=.06,fur=.05,flow=(0,0,-1))); m=mat('gc',.32,coat=.3,metal=.2,sheen=.3); plumage(pr,3600,.08,m=m,edge=1.5)
    for s in(1,-1):
        n=11;t=np.linspace(0,1,n)[:,None]
        for r,(L,z,x,c,d) in enumerate([(.5,0,0,'#5a1f0e','#C46A1E'),(.34,.05,.04,'#0F4A3A','#1FA07A'),(.22,.1,.08,'#B5401A','#F08A28')]): feathers(V(.18+x,s*(.26+.013*r),.80+z*.6)+t*V(-.14,s*.02,-.2),np.tile(V(-1,s*.05,-.1),(n,1))+t*V(0,0,-.14),np.tile(V(0,s,.15),(n,1)),L*(1-.25*t[:,0]),np.full(n,.046),lin(c),lin(d),.12,m,10)
    for L,sp,x,a,b in[(1.05,.5,0,'#0C3B34','#1FB08A'),(.85,.62,.03,'#123A5A','#2A8FC0'),(.6,.7,.06,'#0F5A48','#5FD0A0')]: fan((-.4+x,SIDE()*x,.86),(-.75,0,.9),'vert',7,sp,L,.065,a,b,m=m,bend=.12,curl=.5)
    red=mat('comb',.38,coat=.25,sss=.35,bump=('n',45,.5)); r='#D3161B'; solid([P((.32,0,1.37),(.5,0,1.37),.035,.03,r)]+[P((x,0,1.37),(x-.04,0,1.37+h),.036,.012,r,k=.035) for x,h in((.51,.07),(.45,.13),(.38,.15),(.32,.11))]+mir(lambda s:P((.49,s*.035,1.2),(.48,s*.045,1.08),.026,.038,r,k=.02))+mir(lambda s:ball((.45,s*.083,1.28),(.065,.028,.06),r,k=.03)),red,120)
    for s in(1,-1): eye((.455,s*.105,1.305),.027,(.5,s,.05),'#FFB000',.42)
    beak((.5,0,1.27),(.64,0,1.22),.04,'#E8B040',hook=.035); legs_bird([(.04,-.15,.36),(.04,.15,.36)],[(.2,-.15,.05),(-.1,.15,0)],'#E0A82E',.032,splay=.16); solid([P((x-.05,s*.15,.14),(x-.16,s*.14,.17),.018,.002,'#EFE2C0') for x,s in((.18,-1),(-.06,1))],mat('spur',.3,coat=.4),70)
def akuryo():
    begin(22,ENY+8); m=mat('ak',.36,coat=.25,metal=.15,sheen=.25); pg=mat('pg',.5,emit=4); bone=mat('bone',.55,coat=.1,sss=.1,bump=('n',14,.5)); B='#CFC2A6'; core=mat('core',.4,emit=5)
    raptorbird('#120B1C','#0D0815',('#07040C','#160826','#1C0C30'),None,L=1.45,eyec='#FF1206',bk='#B9AB8C',bktip='#3a0a12',m=m,mc=m,legc='#2a1f2c',hook=.17,beakL=.46,tipc='#8A22E8',tailc='#0E0718',emitEye=9,headr=.27,wsp=.075,up=1.15,fierce='mask',browc=B,legr=.055,splay=.30,gape=.2)
    # 下側のもう一対の翼
    for s in(1,-1): wing((-.02,s*.18,.78),(-.20,s*.46,.82),(-.14,s*.74,1.02),(-.30,s*.94,1.14),(-1,s*.16,-.5),'#07040C','#160826','#1C0C30',L=1.05,width=.065,m=m,mc=m,up=(0,s,-.3),tipc='#B02BFF')
    h=V(.47,0,1.08); R_=.27
    # 骨の仮面：額・頬・鼻筋
    solid([ball(h+V(.06,0,.10),(R_*.98,R_*.80,R_*.80),B,k=.04)]+[P(h+V(.18,0,.17),h+V(.42,0,.06),.10,.07,B,k=.06)]+mir(lambda s:P(h+V(.16,s*.17,-.06),h+V(.30,s*.10,-.07),.05,.05,B,k=.08)),bone,120)
    for s in(1,-1): # 眼窩の奥で燃える目
        e=h+V(R_*.80,s*R_*.62,R_*.14); solid([ball(e+V(.0,s*.012,-.005),(.088,.045,.066),'#0A0206')],mat('sock',.9),60); eye(e+V(.012,s*.036,-.012),.036,(.8,s,0),'#FF1206',.2,True,9,ring='#FF3A10')
        solid([P(e+V(-.12,s*.035,.11),e+V(.11,-s*.01,.030),.034,.030,B,k=.02)],bone,60)
        # 後ろへ反る角
        c=[V(.46,s*.13,1.26),V(.40,s*.27,1.44),V(.30,s*.37,1.64),V(.24,s*.40,1.86),V(.30,s*.36,2.06)]; w=[.066,.056,.042,.026,.004]
        solid([P(c[i],c[i+1],w[i],w[i+1],['#6E6252','#5A4E44','#3E3436','#241C24'][i],k=.03) for i in range(4)],bone,110)
        for k in range(3): solid([P(h+V(.40+.09*k,s*.07,-.12-.012*k),h+V(.41+.09*k,s*.072,-.20-.012*k),.016,.002,'#EFE6D0',k=.004)],mat('tooth',.25,coat=.5),40)
    # 胸の裂け目からのぞく燃える核
    solid([P((.55,0,.90),(.45,0,.66),.055,.03,'#E060FF',sq=(1,1.5,1))]+mir(lambda s:P((.54,s*.02,.82),(.42,s*.19,.90),.026,.004,'#C030FF',k=.02))+mir(lambda s:P((.50,s*.02,.74),(.38,s*.18,.68),.024,.004,'#C030FF',k=.02)),core,110)
    for i in range(9): a=(i-4)/4; feathers(V(.36-.03*abs(a),a*.12,1.26)[None],V(-.6,a*.7,1)[None],V(-1,0,-.5)[None],np.array([.66-.16*abs(a)]),np.array([.036]),lin('#12081f'),lin('#B02BFF'),-.25,mat('cr',.35,emit=.7))
    n=1800; p=np.concatenate([o for o in K.PTS if 1500<len(o)<40000]); p=p[(p[:,0]<.12)&(p[:,2]>.5)]; p=p[K.R.choice(len(p),n)]; s=np.linspace(0,1,8); ln=K.R.uniform(.10,.46,n); ph=K.R.random(n)*6; pts=p[:,None]+s[None,:,None]*ln[:,None,None]*V(-.45,0,1)+(np.sin(s*6+ph[:,None])*.035*s)[...,None]*V(.7,1,0); flames(p,pts,np.stack([lin(x) for x in K.R.choice(['#7A1FD0','#C04CFF','#4A0FA0'],n)]),.006,pg)

FLY=dict(flap=78,lift=.05,bob=0,stride=30); AIR=dict(flap=105,lift=.09,bob=0,tuck=62); Q=dict(tailx=-.5)
# 名前: (1単位あたりのゲーム内px, コマ数, 動き, 基準x, 基準z)
SPEC=dict(egg=(33,1,{},0,.5),egg_crack=(33,1,{},0,.5),half=(35,1,{},0,.5),
 hiyoko=(42,8,dict(roll=5,bob=.025,stride=30),.02,.5),hane=(42,8,dict(roll=4,bob=.025,stride=30,flap=62),.05,.5),niwatori=(37,8,dict(nod=.035,nodz=.95,bob=.015,stride=30),.05,.6),
 washi=(46,8,FLY,.1,.75),fukurou=(44,8,dict(FLY,flap=66,stride=18),0,.6),nanairo=(46,8,FLY,.05,.65),raichou=(46,8,FLY,.1,.75),fushichou=(60,8,FLY,.1,.75),
 rock=(38,1,{},0,.3),hebi=(32,8,dict(snake=.1),-.2,.2),tanuki=(29,8,dict(Q,stride=22),.2,.4),kitsune=(28,8,dict(Q,stride=30),.22,.55),itachi=(24,8,dict(Q,stride=32,bob=.035),.1,.3),neko=(28,8,Q,.15,.5),
 karasu=(31,8,AIR,.1,.8),toukei=(29,8,dict(nod=.035,nodz=1.05,bob=.015,stride=30),.05,.7),yaken=(29,8,dict(Q,stride=34),.25,.6),moukin=(30,8,AIR,.1,.8),akuryo=(80,8,dict(AIR,tuck=25,flap=85),.1,.85))
TINTS={'kuro':('#30343C',.42),'sakura':('#FFAAC6',.72)}
if __name__=='__main__':
    sm=int(sys.argv[1])
    for key in sys.argv[2:]:
        t=time.time(); n,_,tn=key.partition('@')
        try:
            u,fr,o,cx,cz=SPEC[n]; K.WALK=fr>1 and 'tuck' not in o; K.TINT=TINTS.get(tn); globals()[n](); K.animate(key.replace('@','_'),u*(4.4 if n=='hiyoko' else 2.4),fr,o,sm,cx=cx,cz=cz); print('OK',key,round(time.time()-t,1),flush=True)
        except Exception: import traceback; traceback.print_exc()
