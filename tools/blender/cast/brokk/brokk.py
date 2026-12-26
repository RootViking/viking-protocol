# BROKK, THE SMITH. Same skeleton landmarks as the Warden; mass is added around the bones.
import sys,os,time;sys.path.insert(0,'.')
import bpy,bmesh
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils;addon_utils.enable('cycles',default_set=True)
from garment import *
from scipy.ndimage import maximum_filter1d
bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2
T0=time.time();log=lambda *a:print('%5.1f'%(time.time()-T0),*a,flush=True);pi=math.pi;RNG=np.random.default_rng(7)
# ---------------- materials ----------------
def scorched(c,worn,ro=.5,hem=None,spots=.55):
    def f(nt,b):
        n=N(nt);w=n.m('MULTIPLY',n.edge(.515,.59),n.ramp(n.noise(26),.35,.7));base=n.mix(n.ramp(n.noise(4.5,8),.3,.72),(*[x*.50 for x in c],1),(*[x*1.45 for x in c],1));col=n.mix(w,base,(*worn,1))
        col=n.mix(n.m('MULTIPLY',n.ramp(n.noise(11,9,.62),.52,.66),spots),col,(.010,.008,.007,1))      # soot and spark burns
        sp=n.ramp(n.vor(34,'F1'),.10,.17,(1,1,1,1),(0,0,0,1));col=n.mix(n.m('MULTIPLY',sp,n.m('MULTIPLY',n.ramp(n.noise(3.1),.50,.58),.85)),col,(.006,.005,.005,1))
        if hem:
            s=n.n('ShaderNodeSeparateXYZ');n.l(n.co,s.inputs[0]);h=n.m('ADD',s.outputs[2],n.m('MULTIPLY',n.m('SUBTRACT',n.noise(9,8,.65),.5),.30));ch=n.ramp(h,hem[0],hem[1],(1,1,1,1),(0,0,0,1));rim=n.ramp(h,hem[1]-.02,hem[1]+.05,(1,1,1,1),(0,0,0,1));col=n.mix(n.m('MULTIPLY',rim,.55),col,(.055,.020,.007,1));col=n.mix(ch,col,(.0065,.0055,.005,1))
        n.l(col,b.inputs['Base Color']);n.l(n.m('ADD',n.m('MULTIPLY',n.noise(18,8),.34),ro-.16),b.inputs['Roughness'])
        h=n.bump(n.ramp(n.vor(260),0,.18),.22,.0008);h=n.bump(n.ramp(n.vor(62),0,.05),.22,.0012,h);h=n.bump(n.noise(40,8),.35,.0018,h);n.l(h,b.inputs['Normal']);b.inputs['Specular IOR Level'].default_value=.30
    return mat('leather',f)
def skinmat(c,burn):
    def f(nt,b):
        n=N(nt);col=n.mix(n.ramp(n.noise(14,8),.3,.7),(*[x*.74 for x in c],1),(*[min(1,x*1.18) for x in c],1));col=n.mix(n.m('MULTIPLY',n.ramp(n.noise(5,4),.5,.75),.35),col,(c[0]*1.05,c[1]*.62,c[2]*.55,1))
        col=n.mix(n.ramp(n.n('ShaderNodeNewGeometry').outputs['Pointiness'],.44,.50,(.75,.75,.75,1),(0,0,0,1)),col,(c[0]*.38,c[1]*.26,c[2]*.22,1))
        m=n.m('MULTIPLY',n.ramp(n.noise(7.5,7,.58),.555,.60),burn);web=n.ramp(n.vor(46),0,.13);sc=n.mix(web,(.40,.215,.165,1),(.235,.070,.045,1));col=n.mix(m,col,sc)
        col=n.mix(n.m('MULTIPLY',n.ramp(n.noise(9,9,.7),.56,.74),.6),col,(.030,.022,.018,1))                                     # forge soot
        n.l(col,b.inputs['Base Color']);n.l(n.m('SUBTRACT',n.m('ADD',n.m('MULTIPLY',n.noise(40,6),.22),.38),n.m('MULTIPLY',m,.12)),b.inputs['Roughness']);b.inputs['Subsurface Weight'].default_value=.12;b.inputs['Subsurface Radius'].default_value=(.008,.003,.0015)
        h=n.bump(n.noise(420,4),.14,.0006);h=n.bump(n.noise(60,6),.22,.0015,h);h=n.bump(n.m('MULTIPLY',m,web),.55,.0022,h);n.l(h,b.inputs['Normal'])
    return mat('skin',f)
def hair():
    def f(nt,b):
        n=N(nt);uv=n.n('ShaderNodeUVMap',uv_map='h').outputs[0];mp=n.n('ShaderNodeVectorMath',operation='MULTIPLY');n.l(uv,mp.inputs[0]);mp.inputs[1].default_value=(26,14,1);st=n.noise(1.,5,.6,mp.outputs[0])
        col=n.mix(n.ramp(st,.36,.68),(.028,.0072,.0030,1),(.165,.046,.0135,1));col=n.mix(n.m('MULTIPLY',n.ramp(n.noise(6),.5,.8),.5),col,(.085,.050,.032,1));col=n.mix(n.edge(.44,.52),(.010,.0035,.0020,1),col)
        n.l(col,b.inputs['Base Color']);n.l(n.m('ADD',n.m('MULTIPLY',st,.25),.48),b.inputs['Roughness']);n.l(n.bump(st,.55,.0022),b.inputs['Normal']);b.inputs['Specular IOR Level'].default_value=.22
    return mat('cloth',f)
def wool(c,quilt=False):
    def f(nt,b):
        n=N(nt);w=n.ramp(n.noise(5,8),.3,.75);col=n.mix(w,(*[x*.55 for x in c],1),(*[x*1.5 for x in c],1));col=n.mix(n.m('MULTIPLY',n.edge(.51,.60),.5),col,(*[x*3 for x in c],1));n.l(col,b.inputs['Base Color']);b.inputs['Roughness'].default_value=.88
        wv=n.n('ShaderNodeTexWave',i_Scale=190,i_Distortion=3.);n.l(n.co,wv.inputs['Vector']);h=n.bump(wv.outputs[1],.25,.0008);h=n.bump(n.noise(260,4),.35,.0010,h)
        if quilt:
            s=n.n('ShaderNodeSeparateXYZ');n.l(n.co,s.inputs[0]);an_=n.m('ARCTAN2',s.outputs[0],n.m('ADD',s.outputs[1],.02));q=n.m('ABSOLUTE',n.m('SINE',n.m('ADD',n.m('MULTIPLY',an_,14.),n.m('MULTIPLY',n.noise(6),.5))));q=n.ramp(q,0,.42);h=n.bump(q,.9,.0055,h);b0=b.inputs['Base Color'].links[0].from_socket;n.l(n.mix(q,(*[x*.30 for x in c],1),b0),b.inputs['Base Color'])
        n.l(h,b.inputs['Normal'])
    return mat('cloth',f)
APRON=scorched((.056,.026,.0125),(.21,.12,.062),.50,(.46,.61),.8);APRONF=scorched((.044,.021,.0105),(.18,.10,.055),.50,(.73,.82),.8);BIB=scorched((.056,.026,.0125),(.21,.12,.062),.50,None,.8);SKIRT=scorched((.028,.0155,.0095),(.13,.080,.048),.52,(.50,.64),.7)
STRAP=scorched((.036,.019,.011),(.20,.12,.07),.44,None,.3);BELT=scorched((.026,.015,.010),(.17,.10,.06),.40,None,.3);GAUNT=scorched((.050,.027,.015),(.22,.135,.08),.46,None,.7);BOOT=scorched((.026,.018,.014),(.15,.10,.07),.42,None,.4)
IRON=metal((.105,.106,.112),(.55,.56,.58),.38,(.115,.048,.022));PLATE=metal((.115,.115,.120),(.55,.55,.57),.50,(.13,.050,.020));BRONZE=metal((.36,.195,.070),(.90,.62,.30),.32,(.05,.045,.03));STEEL=metal((.30,.30,.31),(.8,.8,.82),.32,(.10,.045,.02))
SKIN=skinmat((.235,.110,.064),1.);FACE=skinmat((.235,.110,.064),.30);HAIR=hair();WOOL=wool((.026,.025,.026),True);CLOTH=wool((.018,.017,.018));GLOW=glow((1,.13,.008),2.0);STITCH=scorched((.135,.085,.045),(.34,.24,.14),.6,None,.3)
# ---------------- body ----------------
def torso(q):
    d=ell(q,(0,1.355,-.004),(.198,.225,.150));d=smin(d,ell(q,(.098,1.425,.076),(.108,.076,.066)),.030);d=smin(d,ell(q,(.128,1.375,-.060),(.098,.160,.072)),.05);d=smin(d,cone(q,(.06,1.530,-.014),(.224,1.510,-.006),.060,.076),.05);d=smin(d,cone(q,(.040,1.690,-.044),(.195,1.565,-.022),.050,.054),.045);d=smin(d,ell(q,(.030,1.585,-.078),(.120,.120,.062)),.05);d=smin(d,ell(q,(0,1.135,.016),(.180,.185,.150)),.07);return smin(d,ell(q,(0,1.0,-.004),(.182,.12,.142)),.06)
def arm(q):
    k=q-SHO;l=np.stack([k@AD,k@UP,k[...,2]],-1);d=cone(l,(0,0,0),(.30,0,0),.064,.052);dl=smin(cone(l,(-.005,.022,0),(.150,.040,.002),.066,.022),smin(cone(l,(-.01,.004,.036),(.135,.036,.014),.050,.020),cone(l,(-.01,.004,-.036),(.135,.036,-.012),.050,.020),.012),.012);d=smin(d,dl,.012);d=smin(d,ell(l,(.185,-.012,.034),(.092,.043,.040)),.012);d=smin(d,ell(l,(.165,-.002,-.036),(.110,.048,.040)),.014);d=smin(d,ell(l,(.225,.036,.002),(.070,.024,.026)),.014);d=smin(d,cone(l,(.30,0,0),(.385,.004,0),.054,.068),.030);d=smin(d,cone(l,(.385,.004,0),(.575,0,0),.068,.044),.03);return smin(d,cone(l,(.245,.034,.020),(.40,.022,.020),.024,.040),.018)
def leg(q):
    d=cone(q,(.100,.98,-.004),(.103,.56,.004),.118,.076);d=smin(d,ell(q,(.112,.78,.034),(.074,.16,.068)),.04);d=smin(d,cone(q,(.103,.56,.004),(.10,.10,-.008),.070,.054),.04);return smin(d,ell(q,(.10,.38,-.036),(.066,.12,.062)),.04)
body=lambda p:smin(smin(torso(ab(p)),arm(ab(p)),.035),leg(ab(p)),.03)
AT=lambda t,u=0,z=0:SHO+AD*t+UP*u+V(0,0,z)
def trous(p):
    q=ab(p);y=q[...,1];blouse=.016*np.exp(-((y-.415)/.045)**2);return smax(smax(leg(q)-.008-blouse-.0052*np.sin(y*88+5*np.sin(q[...,0]*26)+3*np.sin(q[...,2]*21))*ss(.72,.52,y),y-1.02,.02),.30-y,.01)
field('trousers',(-.27,.28,-.2),(.27,1.05,.2),.0085,trous,CLOTH)
NH=V(math.cos(.38),-math.sin(.38),0);UH=V(math.sin(.38),math.cos(.38),0);HC=SHO+V(-.010,0,0);HP=lambda q:(q-HC)@NH
field('armskin',(.13,1.05,-.14),(.60,1.68,.15),.0068,lambda p:smax(smax(smin(arm(p),torso(p)+.012,.03),arm(p)-.022,.01),np.maximum((p-SHO)@AD-.43,-.034-HP(p)),.006),SKIN,True)
# ---------------- head and neck: shaved skull, thick neck ----------------
def skull(p):
    q=ab(p);d=ell(q,(0,1.853,-.016),(.0815,.096,.103));d=smin(d,ell(q,(0,1.800,.016),(.068,.095,.078)),.035);d=smin(d,cone(q,(.052,1.752,.010),(.012,1.722,.066),.026,.027),.030);d=smin(d,ell(q,(.048,1.794,.050),(.022,.018,.022)),.018)
    e=smax(ell(q,(.0865,1.812,-.016),(.0095,.0300,.0185)),-ell(q,(.0965,1.814,-.012),(.0085,.018,.0100)),.003);return smin(d,e,.007)
def necks(p):
    q=ab(p);y=p[...,1];d=cone(p,(0,1.50,-.030),(0,1.775,-.024),.100,.080);d=smin(d,cone(q,(.066,1.775,-.030),(.022,1.58,.058),.018,.018),.022);d=smin(d,cone(q,(.026,1.80,-.075),(.055,1.60,-.066),.030,.036),.022);d-=.0022*np.exp(-((y-1.70-.25*(p[...,2]+.09))/.004)**2)*ss(-.05,-.08,p[...,2])*-1;return smax(smin(d,torso(q)-.002,.03),np.maximum(1.50-y,np.hypot(p[...,0],p[...,2]+.02)-.158),.005)
hs=lambda p:smin(skull(p),necks(p),.018)
field('neck',(-.17,1.49,-.20),(.17,1.97,.13),.0046,hs,FACE)
# ---------------- tunic: expanded cloth settles over the body ----------------
off=.020
def upper(p):
    q=ab(p);t=(q-SHO)@AD;h=HP(q);sl=arm(q)-.0085;d=smin(smax(torso(q)-off,np.minimum(h,q[...,1]-1.362),.004),smax(sl,h,.004),.030)+.0036*np.sin(q[...,1]*62+7*np.sin(q[...,0]*13+1)+2*np.sin(p[...,2]*15))*ss(.0,-.06,h);d=smax(d,1.0-p[...,1],.004);return smax(d,np.minimum(h,q[...,1]-1.362)-.0015,.003)
up=field('coat_upper',(-.42,.98,-.26),(.42,1.70,.26),.0125,upper,WOOL)
def kill(c,n):
    g=V(abs(c[0]),c[1],c[2]);m=V(math.copysign(1,c[0])*n[0],n[1],n[2]);h=HP(g)
    return (c[1]<1.004 and n[1]<-.8) or (c[1]>1.355 and h>-.006 and m@NH>.75) or (abs(c[1]-1.362)<.007 and n[1]>.75 and h>-.01) or (math.hypot(c[0],c[2]+.026)<.122 and c[1]>1.55 and c[2]>-.026) or (math.hypot(c[0]/.122,(c[2]+.026)/.100)<1 and c[1]>1.55)
cut(up,kill)
col=field('collide',(-.62,.30,-.25),(.62,1.70,.25),.020,lambda p:body(p)-.006,None);collider(col,.004,12)
def pins(p):
    g=ab(p);h=HP(g);return np.maximum.reduce([ss(1.05,1.02,g[:,1]),ss(-.035,-.006,h)*(g[:,1]>1.34),ss(.155,.13,np.hypot(g[:,0],(g[:,2]+.026)*np.where(g[:,2]<-.026,1.2,1)))*(g[:,1]>1.5),.85*ss(-.10,-.03,h)*(g[:,1]>1.42)])
pin(up,pins);sim(up,20,.25,1.0,-.060,False,5);smooth_near(up,lambda g:ss(.15,.07,np.hypot(np.abs(g[:,0])-.215,g[:,1]-1.385))*.85+.12+.7*ss(-.09,-.03,HP(ab(g)))*(g[:,1]>1.40)*ss(.0,-.012,HP(ab(g))));push_out(up,body,.0075,2,1);log('tunic',len(up.data.vertices))
# ---------------- skirt: heavy split leather, same grid and angles as the Warden ----------------
nu,nv=124,56;u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');a=np.radians(-14+u*372);lap=.010*(u-.5)
jag=gf(RNG.uniform(-1,1,nu),1.0,mode='wrap')*.030+gf(RNG.uniform(-1,1,nu),4,mode='wrap')*.060;L=.545+jag[:,None]*1.0+.020*np.cos(a*2)
pl=np.sin(a*9+1.1)*.011*v**.7+np.sin(a*4)*.008*v;P=np.stack([np.sin(a)*(.214+lap+.105*v**.9+pl),1.055-L*v,np.cos(a)*(.180+lap+.110*v**.9+pl)+.004],-1)
CUTS=(25,64,103)
f=[(i*nv+j,(i+1)*nv+j,(i+1)*nv+j+1,i*nv+j+1) for i in range(nu-1) for j in range(nv-1) if not(i in CUTS and j>(13 if i!=64 else 22))]
sk=obj('coat_skirt',P.reshape(-1,3),[g[::-1] for g in f],SKIRT);pin(sk,lambda g:(g[:,1]>1.030)*1.)
dressform(.203,.170,.275,.245,1.045,.40,.002,.008)
bpy.ops.object.effector_add(type='WIND',location=(.3,-3,.6),rotation=(math.radians(-82),0,math.radians(8)));w=bpy.context.object;w.field.strength=1.5;w.field.noise=1.
sim(sk,30,.45,2.4,-.008,q=6);bpy.data.objects.remove(w);smooth_near(sk,lambda g:ss(.62,.80,g[:,1])*ss(1.045,1.02,g[:,1])*.8+.12,10);log('skirt')
for o in(up,sk):mod(o,'SOLIDIFY',thickness=.0042 if o is up else .0055,offset=1);mod(o,'SUBSURF',levels=1,render_levels=2)
# ---------------- laying things on surfaces ----------------
def grad(f,p,e=8e-4):d=f(p);g=np.stack([(f(p+e*np.eye(3)[k])-d)/e for k in range(3)],-1);return d,g
def proj(f,p,gap=0.,it=7):
    p=np.array(p,float)
    for _ in range(it):d,g=grad(f,p);p=p-(np.clip(d-gap,-.03,.03)/np.maximum((g*g).sum(-1),.3))[...,None]*g
    return p
def nrm(f,p):g=grad(f,p)[1];return g/np.maximum(ln(g),1e-6)[...,None]
def lift(P,Nn,tree,gap,reach=.045,sg=1.5,close=False):   # raise a strip off the settled cloth, smoothly
    e=np.zeros(P.shape[:2])
    for i in np.ndindex(e.shape):
        o=P[i]+Nn[i]*reach;h=tree.ray_cast(Vector(B(o)),Vector(B(-Nn[i])),reach+.02)
        if h[0] is not None:e[i]=max(0,reach-h[3]+gap)
    m=e.max(1);md='wrap' if close else 'nearest';m=gf(maximum_filter1d(m,5,mode=md),sg,mode=md);return P+Nn*m[:,None,None]
def gstrap(name,pts,f,gap,w,m,th=.005,n=80,close=False,tree=None,trim=None,tr=.0026,nw=5,stitch=None,bev=.0014,reach=.045):
    pts=np.array(pts,float);
    if close:pts=np.r_[pts,pts[:1]]
    for _ in range(3):
        s=np.r_[0,np.cumsum(ln(np.diff(pts,axis=0)))];t=np.linspace(0,s[-1],n+1 if close else n);t=t[:-1] if close else t;C=np.stack([np.interp(t,s,pts[:,k]) for k in range(3)],-1);C=gf(C,2.5,axis=0,mode='wrap' if close else 'nearest');C=proj(f,C,gap);pts=np.r_[C,C[:1]] if close else C
    tg=(np.roll(C,-1,0)-np.roll(C,1,0)) if close else np.gradient(C,axis=0);tg/=ln(tg)[:,None];nn=nrm(f,C);sd=np.cross(tg,nn);sd/=ln(sd)[:,None];X=np.linspace(-1,1,nw);w=np.broadcast_to(w,(len(C),));P=C[:,None]+sd[:,None]*(X[None,:]*w[:,None]/2)[...,None];P=proj(f,P,gap,3);Nn=nrm(f,P)
    if tree is not None:P=lift(P,Nn,tree,gap,reach,close=close)
    shell(name,lambda u,v:P,n,nw,m,th,bev,1,trim,tr,'ab',close=close)
    if stitch:
        for k,q in((0,.16),(-1,.16)):
            j=1 if k==0 else -2;E=P[:,k]*(1-stitch)+P[:,j]*stitch;stitches(E+Nn[:,k]*(th/2+.0008),name)
    return P,Nn,tg
def lathe(prof,base,ax,upv,nth=14):   # little domes etc: prof=[(r,h)]
    zz=np.cross(ax,upv);a=np.linspace(0,2*pi,nth+1)[:-1];return [base+ax*h+(np.cos(a)[:,None]*upv+np.sin(a)[:,None]*zz)*r for r,h in prof]
def merge(name,parts,m):
    vs=[];fs=[];k=0
    for v,f in parts:vs+=list(v);fs+=[tuple(i+k for i in g) for g in f];k+=len(v)
    return obj(name,vs,fs,m)
def rivets(name,C,Nn,r,m):
    parts=[]
    for c,n in zip(np.atleast_2d(C),np.atleast_2d(Nn)):
        n=n/ln(n);up_=V(0,1,0) if abs(n[1])<.8 else V(0,0,1);x=np.cross(n,up_);x/=ln(x);R_=lathe([(r,-.12*r),(r*1.0,.15*r),(r*.80,.52*r),(r*.42,.74*r)],c,n,x,12);v=np.concatenate(R_+[c[None]+n*.80*r]);f=[(i*12+j,i*12+(j+1)%12,(i+1)*12+(j+1)%12,(i+1)*12+j) for i in range(3) for j in range(12)]+[(36+j,36+(j+1)%12,48) for j in range(12)];parts.append((v,f))
    return merge(name,parts,m)
def stitches(E,name,l=.0115,gap=.0075,r=.0019):   # high-model only (name d<layer>_): baked into the light mesh
    s=np.r_[0,np.cumsum(ln(np.diff(E,axis=0)))];k=int(s[-1]/(l+gap));parts=[]
    for i in range(k):
        t=np.linspace(i*(l+gap),i*(l+gap)+l,4);C=np.stack([np.interp(t,s,E[:,j]) for j in range(3)],-1);tg=C[-1]-C[0];tg/=max(ln(tg),1e-6);x=np.cross(tg,V(.31,.9,.3));x/=ln(x);R_=[lathe([(r*q,0)],c,tg,x,6)[0] for c,q in zip(C,(.35,1,1,.35))];parts.append((np.concatenate(R_),[(a*6+b,a*6+(b+1)%6,(a+1)*6+(b+1)%6,(a+1)*6+b) for a in range(3) for b in range(6)]))
    if parts:merge('d%d_stitch_%s'%(DL.get(name,2),name),parts,STITCH)
DL={'sstrap':4,'sash':5,'collar':2,'bib':2,'apron':2,'coat_skirt':1,'belt':3,'bracer':3,'hstrap':4,'boots':0}
BU=bvh(up);BS=bvh(sk);RX=lambda p,rx,rz,z=0:(np.hypot(p[...,0]/rx,(p[...,2]-z)/rz)-1)*min(rx,rz)
Ts=lambda p:torso(ab(p))-off
# stitched skirt edges
q=np.array([(*p.co,) for p in sk.data.vertices]).reshape(nu,nv,3);g=np.stack([q[...,0],q[...,2],-q[...,1]],-1);ce=[(1.*g[i,14 if i in(25,26,103,104) else 23 if i in(64,65) else 2:],i) for i in(0,25,26,64,65,103,104,123)]
for e,i in ce:
    j=i+(1 if i in(0,26,65,104) else -1);e2=g[j,-len(e):];o_=e2*V(1,0,1);o_/=ln(o_)[:,None];tube('piping',e+o_*.003,.0036,STRAP);stitches(e2+(e2-e)*.15+o_*.0065,'coat_skirt')
# ---------------- apron: front panel and bib ----------------
an,am=46,40
def apr():
    U,W=np.meshgrid(np.linspace(-1,1,an),np.linspace(0,1,am),indexing='ij');A=U*np.radians(43)*(1-.10*W);jg=gf(RNG.uniform(-1,1,an),.7)*.020+gf(RNG.uniform(-1,1,an),3)*.050;Y=1.040-(.660+jg[:,None]-.050*np.abs(U)**5)*W;r=np.full(A.shape,np.nan)
    for i in np.ndindex(A.shape):
        d=V(math.sin(A[i]),0,math.cos(A[i]));o=V(0,Y[i],0)+d*.6;h=BS.ray_cast(Vector(B(o)),Vector(B(-d)))[0]
        if h is not None and h.y<0:r[i]=math.hypot(h.x,h.y)
    for i in range(an):
        ok=~np.isnan(r[i]);r[i]=np.interp(np.arange(am),np.arange(am)[ok],r[i][ok])
        k=np.where(ok)[0][-1];sl=(r[i,k]-r[i,k-8])/8;r[i,k+1:]=r[i,k]+sl*.5*np.arange(1,am-k)
    r=np.maximum(gf(gf(r,1.6,axis=0,mode='nearest'),1.6,axis=1,mode='nearest'),gf(r,.6,axis=0,mode='nearest')-.004)+.0130+.004*np.sin(A*13+.5)*W;return np.stack([np.sin(A)*r,Y,np.cos(A)*r],-1)
AP=apr();shell('apron',lambda u,v:AP,an,am,APRON,.0060,.0016,1);No=AP*V(1,0,1);No/=ln(No)[...,None]
for i in(0,-1):e=AP[i]+No[i]*.001;tube('apron_edge',e,.0042,STRAP)
for i,j in((1,2),(-2,-3)):stitches(.4*AP[i,2:-2]+.6*AP[j,2:-2]+No[i,2:-2]*.0040,'apron')
ApT=(lambda P:BVHTree.FromPolygons([Vector(B(p)) for p in P.reshape(-1,3)],[(i*am+j,(i+1)*am+j,(i+1)*am+j+1,i*am+j+1) for i in range(an-1) for j in range(am-1)]))(AP+No*.003)
bn,bm_=30,34
U,W=np.meshgrid(np.linspace(-1,1,bn),np.linspace(0,1,bm_),indexing='ij');hw=np.interp(W,[0,.45,.70,.86,1],[.150,.158,.142,.122,.112]);Y=1.045+.405*W-.020*(1-U**2)*W**6-.010*np.abs(U)**8*W**8;P=np.stack([U*hw,Y,.16+0*U],-1)
for _ in range(8):d,gg=grad(Ts,P);P[...,2]-=np.clip((d-.009)/np.maximum(gg[...,2],.35),-.03,.03)
Nn=nrm(Ts,P);e=np.zeros(P.shape[:2])
for i in np.ndindex(e.shape):
    h=BU.ray_cast(Vector(B(P[i]+V(0,0,.05))),Vector(B(V(0,0,-1.))),.08);e[i]=0 if h[0] is None else max(0,.05-h[3]+.009)
P[...,2]+=gf(gf(e,2,axis=0,mode='nearest'),2,axis=1,mode='nearest')+.3*e;BP=P;shell('bib',lambda u,v:BP,bn,bm_,BIB,.0060,.0016,1,STRAP,.0036,'bcd');Bn=Nn
for E in(BP[1]*.5+BP[2]*.5,BP[-2]*.5+BP[-3]*.5,BP[:,-2]):stitches(E+V(0,0,.0042),'bib')
BB=BVHTree.FromPolygons([Vector(B(p)) for p in (BP+Bn*.003).reshape(-1,3)],[(i*bm_+j,(i+1)*bm_+j,(i+1)*bm_+j+1,i*bm_+j+1) for i in range(bn-1) for j in range(bm_-1)])
class Both:
    def __init__(s,*t):s.t=t
    def ray_cast(s,o,d,m=9):h=[x.ray_cast(o,d,m) for x in s.t];h=[x for x in h if x[0] is not None];return min(h,key=lambda x:x[3]) if h else(None,None,None,None)
UB=Both(BU,BB)
for s in(1,-1):   # shoulder straps, crossing at the back, iron rings on the bib corners
    c=V(s*.100,1.428,0);pts=[(s*.100,1.425,.17),(s*.118,1.50,.13),(s*.138,1.58,.06),(s*.150,1.63,-.02),(s*.140,1.60,-.10),(s*.110,1.53,-.15),(s*.045,1.40,-.17),(-s*.03,1.25,-.17),(-s*.11,1.04,-.16)];gstrap('sstrap',pts,Ts,.0075,.040,STRAP,.0055,80,tree=UB,stitch=.3,reach=.08)
    q=proj(Ts,V(s*.100,1.425,.16)[None],.0205)[0];h=BB.ray_cast(Vector(B(q+V(0,0,.05))),Vector(B(V(0,0,-1.))))
    if h[0] is not None:q[2]=-h[0].y+.013
    n_=nrm(Ts,q[None])[0];x=np.cross(n_,V(0,1,0));x/=ln(x);y=np.cross(x,n_);tube('bibring',ringpts(q,n_,y,.021,28),.0040,IRON,True);rivets('riv_chest',[q+y*.0+n_*-.001],[n_],.0085,BRONZE)
for s in(1,-1):
    fa,fm=30,26;U,W=np.meshgrid(np.linspace(0,1,fa),np.linspace(0,1,fm),indexing='ij');A=np.radians(s*(100+66*U));jg=gf(RNG.uniform(-1,1,fa),.8)*.018;Y=1.035-(.250+jg[:,None]+.045*np.sin(U*pi))*W;r=np.zeros(A.shape)
    for i in np.ndindex(A.shape):
        d=V(math.sin(A[i]),0,math.cos(A[i]));h=BS.ray_cast(Vector(B(V(0,Y[i],0)+d*.6)),Vector(B(-d)))[0];r[i]=.25 if h is None else math.hypot(h.x,h.y)
    r=gf(gf(r,1.5,axis=0,mode='nearest'),1.5,axis=1,mode='nearest')+.013+.003*np.sin(A*17)*W;FP=np.stack([np.sin(A)*r,Y,np.cos(A)*r],-1);FP=FP if s>0 else FP[::-1];fo=FP*V(1,0,1);fo/=ln(fo)[...,None];shell('apronflap',lambda u,v:FP,fa,fm,APRONF,.0055,.0016,1)
    for i in(0,-1):tube('apronflap_edge',FP[i],.0036,STRAP)
    for e,o_ in((.5*(FP[1]+FP[2]),fo[1]),(.5*(FP[-2]+FP[-3]),fo[-2]),(FP[:,-3],fo[:,-3])):stitches(e+o_*.004,'apron')
log('apron')
# ---------------- belts, forged buckle ----------------
Bt=lambda p:smin(Ts(p),RX(p,.226,.196,.004),.02);cy=lambda r:[(math.sin(x)*r,0,math.cos(x)*r) for x in np.linspace(0,2*pi,65)[:-1]]
SA=Both(BS,BB,ApT,BU)
W1,N1,_=gstrap('belt',[V(x,1.052,z) for x,_,z in cy(.21)],Bt,.010,.104,BELT,.0070,120,True,tree=SA,nw=7,stitch=.45)
W2,N2,_=gstrap('belt2',[V(x,1.050-.004*math.cos(3*math.atan2(x,z)),z) for x,_,z in cy(.22)],Bt,.022,.050,STRAP,.0060,120,True,trim=None,nw=5)
bz=max(W1[...,2].max(),W2[...,2].max());c=V(0,1.050,bz+.009)
def frame(w,h,k,a):a=np.asarray(a);x,y=np.cos(a),np.sin(a);r=(np.abs(x/w)**k+np.abs(y/h)**k)**(-1/k);return np.stack([c[0]+x*r,c[1]+y*r,0*a],-1)
def buck(p):   # hammered octagonal plate with a sunk field and a raised hammer mark
    x,y=p[...,0],p[...,1]-c[1];z=p[...,2]-c[2]+.9*x*x;ax_,ay=np.abs(x),np.abs(y);o=np.maximum(np.maximum(ax_-.066,ay-.054),(ax_+ay)*.7071-.0745);d=smax(o,np.abs(z)-.0075,.004);d=smax(d,-np.maximum(o+.0125,.0005-z),.003)
    d=smin(d,smax(np.maximum(ax_-.0068,np.abs(y+.012)-.028),np.abs(z-.001)-.0065,.003),.002);hd=np.maximum(ax_-.031+.0*y,np.abs(y-.018)-.0125+.10*ax_);d=smin(d,smax(hd,np.abs(z-.002)-.0085,.003),.002);return d-.0005*np.sin(p[...,0]*120+1)*np.sin(p[...,1]*105)
field('buckle',c-V(.075,.062,.022),c+V(.075,.062,.022),.0022,buck,IRON)
rivets('riv_belt',[c+V(sx*.0535,sy*.0405,.0045) for sx in(1,-1) for sy in(1,-1)],[V(0,0,1)]*4,.0062,BRONZE)
bi=[i for i in range(0,120,8) if abs((i-W1[:,3,2].argmax()+60)%120-60)>9 or 1]
rv=[(W2[i,2]+N2[i,2]*.0035,N2[i,2]) for i in bi if not(abs(W2[i,2,0])<.085 and W2[i,2,2]>0)];rivets('riv_belt',[x[0] for x in rv],[x[1] for x in rv],.0072,BRONZE)
# ---------------- hip loop with tongs, small hammer and a pouch ----------------
def onhip(deg,y,ex):
    d=V(math.sin(math.radians(deg)),0,math.cos(math.radians(deg)));h=SA.ray_cast(Vector(B(V(0,y,0)+d*.6)),Vector(B(-d)));r=.22 if h[0] is None else math.hypot(h[0].x,h[0].y);return V(0,y,0)+d*(r+ex),d
def loc(o,d):x=np.cross(V(0,1,0),d);return x
o1,d1=onhip(62,.955,.030);o1b,_=onhip(62,.90,.030);o1=d1*max(o1@d1,o1b@d1)+V(0,.93,0);x1=loc(o1,d1)
fr=lambda p:np.stack([(p-o1)@x1,p[...,1]-o1[1],(p-o1)@d1],-1)
def pouch(p):l=fr(p);d=rbox(l,(0,-.012,.000),(.036,.044,.010),.012);d=smin(d,ell(l,(0,-.030,.010),(.040,.036,.022)),.014);return d
def flap(p):l=fr(p);x=np.abs(l[...,0]);d=np.maximum(pouch(p)-.0062,-(pouch(p)-.0008));return smax(d,-(l[...,1]-.004+.022*np.cos(np.clip(x/.052,0,1)*pi/2)-.004),.002)
lo,hi=o1-V(.09,.09,.09),o1+V(.09,.09,.09);field('pouch',lo,hi,.0042,pouch,GAUNT);field('pouchflap',lo,hi,.0034,flap,BELT)
q=o1+d1*.0325+V(0,-.012,0);rivets('riv_belt',[q],[d1],.0080,BRONZE);tube('pouchloop',[o1+V(0,.03,0)+d1*.012,o1+V(0,.075,0)+d1*.012,o1+V(0,.12,0)+d1*.004],.0065,STRAP)
o2,d2=onhip(97,.93,.018);o2b,_=onhip(97,.80,.018);x2=loc(o2,d2);S2=lambda x,y,z:o2+x2*x+V(0,y,0)+d2*z
rr=max(0,(o2b-o2)@d2);TL=lambda x,y,z:S2(x,y,z+rr*max(0,min(1,(-y)/.13))**1)   # leans out along the skirt
def ang2(cx,w):return [TL(cx-w,.070,.004),TL(cx-w,.052,.022),TL(cx-w*.4,.046,.034),TL(cx+w*.4,.046,.034),TL(cx+w,.052,.022),TL(cx+w,.070,.004)]
for cx,w in((-.028,.024),(.030,.022)):tube('pouchloop',ang2(cx,w),.0058,STRAP);tube('pouchloop',[p-V(0,.011,0) for p in ang2(cx,w)],.0058,STRAP)
for s in(1,-1):tube('tong',[TL(-.028+s*.017,.150,.018),TL(-.028+s*.014,.06,.016+.003*s),TL(-.028+s*.004,-.060,.016+.004*s),TL(-.028-s*.006,-.085,.016+.004*s),TL(-.028-s*.021,-.115,.016),TL(-.028-s*.017,-.150,.016),TL(-.028-s*.003,-.172,.016)],[.0052,.0055,.0065,.0085,.0070,.0065,.0050],STEEL)
rivets('riv_belt',[TL(-.028,-.073,.025)],[d2],.0085,IRON)
tube('tong',[TL(.030,.085,.017),TL(.030,.0,.016),TL(.030,-.150,.016)],[.0095,.0085,.0100],STRAP)
hc=TL(.030,.100,.017)
def mhead(p):l=np.stack([(p-hc)@x2,p[...,1]-hc[1],(p-hc)@d2],-1);d=rbox(l,(-.004,0,0),(.024,.0115,.0115),.0035);return smin(d,smax(cone(l,(.02,0,0),(.048,0,0),.0165,.0045),np.abs(l[...,2])-.0135,.002),.004)
field('tonghead',hc-V(.06,.06,.06),hc+V(.06,.06,.06),.0030,mhead,STEEL)
log('belt')
# ---------------- plates around the limb axis ----------------
def lame(c,ax,upv,t0,t1,r0,r1,p0,p1,bulge=0,dip=0,sq=1.,flare=0,dent=0,seed=0):
    zz=np.cross(ax,upv);rg=np.random.default_rng(seed);ph=rg.uniform(0,6.3,6)
    def fn(u,v):
        a=np.radians(p0+(p1-p0)*u);t=t0+(t1-t0)*v+dip*np.cos(a)*v;r=r0+(r1-r0)*v+bulge*np.sin(v*pi)+flare*ss(.6,1,v)+dent*(np.sin(a*7+ph[0]+3*v)*np.sin(v*7+ph[1])+.6*np.sin(a*13+ph[2])*np.sin(v*11+ph[3]+a*2));return c+t[...,None]*ax+(np.cos(a)*r)[...,None]*upv+(np.sin(a)*r*sq)[...,None]*zz
    return fn
def pt(fn,u,v):u=np.atleast_1d(np.asarray(u,float));v=np.broadcast_to(np.asarray(v,float),u.shape);p=fn(u,v);a=fn(u+1e-3,v)-p;b=fn(u,v+1e-3)-p;n=np.cross(a,b);n/=ln(n)[:,None];return p,n
CP=SHO+V(-.010,-.004,-.002)
SPL=[lame(CP,AD,UP,.050+.044*k,.112+.044*k,.112-.0045*k,.118-.0065*k,-100+k*6,100-k*6,.0045,.016,1.05,.006,.0011,k) for k in range(4)]
for k in (3,2,1,0):
    shell('pauldron%d'%k,SPL[k],52,9,PLATE,.0055,.0018,1,PLATE,.0036,'b');p,n=pt(SPL[k],np.linspace(.07,.93,7 if k<3 else 5),.80);n*=np.sign((n*(p-CP-((p-CP)@AD)[:,None]*AD)).sum(1))[:,None];rivets('riv_paul',p+n*.003,n,.0058,BRONZE if k==3 else IRON)
def dome(u,v):   # hammered shoulder cop with a raised spine
    a=u*2*pi;b=.02+v*pi*.50;ax=UP*.80-AD*.60;s=AD*.80+UP*.60;d=(np.cos(b))[...,None]*ax+(np.sin(b)*np.cos(a))[...,None]*s+(np.sin(b)*np.sin(a))[...,None]*V(0,0,1);z=np.sin(b)*np.sin(a);r=.1185+.006*np.exp(-(z/.075)**2)+.0012*np.sin(a*5+1)*np.sin(b*9)+.0010*np.sin(a*9+2)*np.sin(b*13+1)+.006*ss(.80,1,v);return CP+V(.0,-.004,0)+d*r[...,None]*V(1,1,1.04)
shell('paul_cap',dome,64,13,PLATE,.0060,.0018,1,PLATE,.0042,'b',close=True)
p,n=pt(dome,(np.arange(12)+.5)/12,.86);n*=np.sign((n*(p-CP)).sum(1))[:,None];rivets('riv_paul',p+n*.003,n,.0066,IRON);p,n=pt(dome,[0.],.0);n0=UP*.80-AD*.60;rivets('paul_boss',[CP-V(0,.004,0)+n0*.1225],[n0],.0190,PLATE)
def haute(u,v):  # upright neck guard on the cop
    a=np.radians(-84+168*u);ax=UP*.80-AD*.60;s=-(AD*.80+UP*.60);r=.080+.004*v;h=.082+.040*v*(np.cos(a)**.6);return CP+V(0,-.004,0)+ax*h[...,None]+(np.cos(a)*r)[...,None]*s+(np.sin(a)*r*1.05)[...,None]*V(0,0,1)
shell('paul_haute',haute,34,6,PLATE,.0055,.0018,1,PLATE,.0040,'bcd')
gstrap('sash',[(.165,1.545,.09),(.12,1.47,.17),(.0,1.36,.18),(-.12,1.25,.17),(-.21,1.20,.03),(-.17,1.24,-.12),(0,1.36,-.17),(.12,1.47,-.15),(.17,1.545,-.09)],Ts,.0165,.034,STRAP,.0055,130,tree=UB,stitch=.35)
# ---------------- gauntlets: leather to the elbow, iron bands ----------------
gr=lambda t:np.interp(t,[.265,.30,.38,.46,.555],[.101,.0905,.0890,.0745,.0605])
def gaunt(u,v):a=u*2*pi;t=.270+.290*v+.020*np.cos(a)*(1-v)**2*-1;r=gr(t)+.0012*np.sin(t*150+2*np.sin(a*2))*ss(.0,.3,v)*ss(1.,.7,v);return SHO+t[...,None]*AD+(np.cos(a)*r)[...,None]*UP+(np.sin(a)*r*.97)[...,None]*V(0,0,1)
shell('bracer',gaunt,56,22,GAUNT,.0062,.0020,1,STRAP,.0050,'a',mirror=True,close=True)
E=gaunt(np.linspace(0,1,90),np.full(90,.055));
for s in(1,-1):e=(E-SHO-((E-SHO)@AD)[:,None]*AD);e/=ln(e)[:,None];stitches((E+e*.0038)*V(s,1,1),'bracer')
def band(t0,w,ex,dent,seed):
    ph=np.random.default_rng(seed).uniform(0,6,2)
    def fn(u,v):a=u*2*pi;t=t0+w*(v-.5);r=gr(t0)+(gr(t0+.01)-gr(t0-.01))/.02*(t-t0)+ex+dent*np.sin(a*9+ph[0])*np.sin(v*5+ph[1]);return SHO+t[...,None]*AD+(np.cos(a)*r)[...,None]*UP+(np.sin(a)*r*.97)[...,None]*V(0,0,1)
    return fn
for k,(t,w) in enumerate(((.335,.030),(.415,.028),(.492,.026))):
    fn=band(t,w,.0062,.0008,k);shell('bracerband',fn,52,5,IRON,.0050,.0016,1,mirror=True,close=True);p,n=pt(fn,np.arange(8)/8+.0625,.5);r_=p-SHO-((p-SHO)@AD)[:,None]*AD;n=r_/ln(r_)[:,None]
    for s in(1,-1):rivets('riv_brac',(p+n*.0024)*V(s,1,1),n*V(s,1,1),.0062,BRONZE if k==1 else IRON)
fn=lame(SHO,AD,UP,.318,.505,.0985,.0755,-26,26,.004,0,.97,0,.0008,5);shell('bracerplate',fn,16,14,PLATE,.0055,.0018,1,PLATE,.0030,'o',mirror=True)
# ---------------- fists: gloved, closed, same place as the Warden's ----------------
R=np.stack([UP,-AD,V(0,0,1)]);WR=V(.236,.966,0);SC=1.13
hq=lambda p:((p-SHO)@R.T+SHO-WR)/SC
FZ=(.0335,.0115,-.0105,-.0315);LEN=(.0,.0045,.0025,-.006)
def fingers(q):
    d=np.full(q.shape[:-1],9.)
    for k,z in enumerate(FZ):
        L_=LEN[k];a=(.012,-.052,z);b=(.0265,-.074-L_*.5,z*1.03);c_=(.013,-.0925-L_,z*1.02);e=(-.009,-.088-L_*.8,z*.98);g=(-.0165,-.0705-L_*.3,z*.95);r=(1.,1.04,1.,.90)[k]*1.04
        f=cone(q,a,b,.0108*r,.0102*r);f=smin(f,cone(q,b,c_,.0101*r,.0096*r),.002);f=smin(f,cone(q,c_,e,.0095*r,.0088*r),.002);f=smin(f,cone(q,e,g,.0087*r,.0078*r),.003);f=smin(f,ell(q,(.0285,-.073-L_*.5,z*1.03),(.0088,.0092,.0092)),.003);d=smin(d,f,.0016)
    th=cone(q,(-.004,-.022,.026),(-.016,-.046,.040),.0160,.0132);th=smin(th,cone(q,(-.016,-.046,.040),(-.026,-.066,.030),.0126,.0108),.003);th=smin(th,cone(q,(-.026,-.066,.030),(-.027,-.080,.014),.0106,.0086),.003);return smin(d,th,.003)
def palm(q):d=ell(q,(.006,-.036,.001),(.0225,.038,.043));d=smin(d,rbox(q,(.008,-.046,.001),(.004,.012,.026),.012),.014);d=smin(d,cone(q,(0,-.012,0),(0,.05,0),.0285,.034),.018);d=smin(d,ell(q,(-.006,-.038,.026),(.017,.026,.018)),.012);return d
def hand(p):q=hq(p);d=smin(palm(q),fingers(q),.006);d-=.0010*np.sin(q[...,1]*420+4*np.sin(q[...,2]*60))*ss(-.030,-.005,q[...,1]);return d*SC
h0=SHO+AD*.62;lo,hi=h0-V(.13,.13,.09),h0+V(.13,.13,.09);field('glove',lo,hi,.0037,hand,GAUNT,True)
def kn(p):   # riveted iron plate over the knuckles and the back of the hand
    q=hq(p);d=hand(p)-.0048;x,y,z=q[...,0],q[...,1],q[...,2];return smax(smax(d,.012-x,.003),np.maximum(np.abs(y+.040)-.0215-.10*np.abs(z)*0,np.abs(z-.001)-.037),.004)
field('knuckle',lo,hi,.0036,kn,PLATE,True)
F2=lambda q:((q*SC+WR-SHO)@R)+SHO
for s in(1,-1):
    c_=np.array([F2(V(.0365,-.050,z*.95)) for z in FZ]+[F2(V(.0345,-.028,z)) for z in(-.022,.024)]);c_=proj(kn,c_,.0,5);n=nrm(kn,c_);rivets('stud',c_*V(s,1,1),n*V(s,1,1),.0060,IRON)
# armring on the bare right arm
def aring(u,v):a=u*2*pi;t=.175+.020*(v-.5);r=.0885+.0025*np.sin(v*pi)+.0*a;p=SHO+t[...,None]*AD+(np.cos(a)*r)[...,None]*UP+(np.sin(a)*r)[...,None]*V(0,0,1);return p
AR=proj(lambda p:arm(p),aring(*np.meshgrid(np.linspace(0,1,45)[:-1],np.linspace(0,1,5),indexing='ij')),.0028,6);AR=gf(AR,1.5,axis=0,mode='wrap');M=V(-1,1,1)
shell('armring',lambda u,v:(AR*M)[::-1],44,5,BRONZE,.0055,.0015,1,BRONZE,.0026,'ab',close=True)
log('arms')
# ---------------- boots: heavy, iron capped ----------------
def boot0(p):
    q=ab(p);d=cone(q,(.10,.37,-.004),(.10,.13,-.010),.082,.066);d=smin(d,ell(q,(.10,.33,-.036),(.066,.09,.064)),.03);d-=.0050*np.sin(q[...,1]*58+3*np.sin(q[...,2]*28)+2*np.sin(q[...,0]*30))*ss(.33,.12,q[...,1])*ss(.05,.12,q[...,1]);f=smin(ell(q,(.106,.052,.070),(.058,.052,.128)),ell(q,(.10,.095,-.022),(.060,.084,.072)),.04);d=smin(d,f,.03);return smax(d,q[...,1]-.375,.006)
def boot(p):
    q=ab(p);d=boot0(p);sole=smax(rbox(q,(.105,.014,.045),(.050,.012,.138),.010),ell(q,(.105,.0,.045),(.072,.4,.160)),.006);heel=rbox(q,(.10,.016,-.050),(.044,.016,.034),.008);return np.minimum(smax(d,.016-q[...,1],.004),np.minimum(sole,heel))
field('boots',(-.2,-.02,-.15),(.2,.40,.26),.0060,boot,BOOT)
cuffr=lambda s:np.array([(s*(.10+math.sin(x)*.0885),.368-.012*math.cos(x),-.006+math.cos(x)*.0905) for x in np.linspace(0,2*pi,41)[:-1]])
def tcap(p):q=ab(p);d=boot0(p)-.0055-.0030*np.exp(-((q[...,0]-.106)/.010)**2)-.0030*np.exp(-((p[...,2]-.100-.10*(q[...,1]-.05))/.007)**2);return smax(smax(d,.088+.30*(q[...,0]-.106)**2*18*.1-p[...,2]+.10*(q[...,1]-.05),.003),.026-q[...,1],.003)
def hcap(p):q=ab(p);d=boot0(p)-.0050;return smax(smax(d,p[...,2]+.040+.35*(q[...,1]-.03),.003),np.maximum(.030-q[...,1],q[...,1]-.120),.003)
for s in(1,-1):
    lo,hi=V(min(s*.02,s*.19),.0,-.12),V(max(s*.02,s*.19),.16,.23);field('toecap',lo,hi,.0050,tcap,PLATE);field('toecap',lo,hi,.0052,hcap,PLATE);tube('bootcuff',cuffr(s),.0085,STRAP,True)
    q=np.stack([s*(.106+np.sin(np.linspace(-1.15,1.15,6))*.055),.075+0*np.arange(6.),.102+0*np.arange(6.)],-1);q[:,1]=.030+.075*np.cos(np.linspace(-1.15,1.15,6))**.7;q=proj(boot0,q,.0055,6);rivets('riv_foot',q,nrm(boot0,q),.0062,IRON)
    for y_,sl in((.275,.010),(.165,.030)):
        pts=np.array([(s*(.10+math.sin(x)*.075),y_+sl*math.cos(x),-.012+math.cos(x)*.08) for x in np.linspace(0,2*pi,33)[:-1]]);bf=lambda p:smin(boot0(p),cone(ab(p),(.10,.35,-.008),(.10,.14,-.006),.079,.068),.01);Pk,Nk,_=gstrap('bootstrap',pts,bf,.005,.028,STRAP,.0055,44,True,nw=3)
        i=int(np.argmax(Pk[:,1,0]*s+.25*Pk[:,1,2]));cc,nn=Pk[i,1],Nk[i,1];xx=np.cross(V(0,1,0),nn);xx/=ln(xx);yy=np.cross(nn,xx);bx=[cc+nn*.006+xx*.017*a_+yy*.019*b_ for a_,b_ in((-1,-1),(1,-1),(1,1),(-1,1))];tube('bootbuckle',bx,.0034,IRON,True);tube('bootbuckle',[cc+nn*.0075-xx*.017,cc+nn*.0085+xx*.018],.0026,IRON)
log('boots')
# ---------------- faceplate ----------------
def poly(x,y,pts):
    pts=np.array(pts,float);d=np.full(x.shape,9.);ins=np.zeros(x.shape,bool);n=len(pts)
    for i in range(n):
        a,b=pts[i],pts[(i+1)%n];e=b-a
        if not(a[0]<0 and b[0]<0):w0,w1=x-a[0],y-a[1];t=np.clip((w0*e[0]+w1*e[1])/(e@e),0,1);d=np.minimum(d,np.hypot(w0-t*e[0],w1-t*e[1]))
        c1=(a[1]>y)!=(b[1]>y);ins^=c1&(x<(b[0]-a[0])*(y-a[1])/((b[1]-a[1]) or 1e-9)+a[0])
    return np.where(ins,-d,d)
OUT=[(-.02,1.922),(.0,1.922),(.034,1.917),(.066,1.900),(.090,1.872),(.094,1.838),(.091,1.806),(.078,1.780),(.056,1.764),(.034,1.774),(.019,1.752),(0,1.744),(-.02,1.744)]
DT=[(-.012,1.888,.0020,.007),(-.070,1.866,.0026,.008),(.030,1.806,.0018,.007),(.068,1.815,.0022,.007),(-.050,1.890,.0040,.012),(.036,1.884,.0030,.010),(.062,1.802,.0034,.011),(-.060,1.800,.0028,.009),(.010,1.902,.0022,.008),(-.028,1.872,.0024,.008),(-.036,1.788,.0024,.008)]
def fsurf(p):   # forged from two leaves meeting on a centre ridge; breaks back below the slit
    q=ab(p);x,y,z=q[...,0],q[...,1],q[...,2];d=ell(q,(0,1.830,-.002),(.099,.142,.121));A=math.radians(33);d=smax(d,x*math.sin(A)+z*math.cos(A)-.1030+.16*np.maximum(y-1.862,0)+.17*np.maximum(1.815-y,0),.010)
    d=smin(d,cone(q,(0,1.822,.112),(0,1.752,.124),.0055,.0115),.014)
    for a,b,h,r in DT:d=d+h*np.exp(-((p[...,0]-a)**2+(y-b)**2)/r**2)
    return d+.0005*np.sin(p[...,0]*170+2+2*np.sin(p[...,1]*60))*np.sin(p[...,1]*160+1+2*np.sin(p[...,0]*60))
def cap2(x,y,a,b,r):a=V(*a);b=V(*b);d=b-a;px=x-a[0];py=y-a[1];t=np.clip((px*d[0]+py*d[1])/(d@d),0,1);return np.hypot(px-t*d[0],py-t*d[1])-r
def mask(p):
    q=ab(p);x,y,z=q[...,0],q[...,1],q[...,2];S=fsurf(p);o=poly(x,y,OUT);d=smax(np.abs(S+.0028)-.0034,o,.0022)
    rim=smax(np.abs(S)-.0050,np.abs(o+.0040)-.0040,.002);d=smin(d,rim,.002)                                      # rolled border
    ye=1.8515+.150*x-1.05*x*x;br=smax(smax(np.abs(S-.0035)-.0085,np.abs(y-ye)-.0085+.045*x,.0025),x-.0915,.002);br=smax(br,S+1.1*(ye-.0085-y)-.010,.002);d=smin(d,br,.0025)
    o2=poly(p[...,0],y,[(-.082,1.812),(-.050,1.816),(-.034,1.800),(-.044,1.779),(-.076,1.786)]);d=smin(d,smax(np.abs(S-.0015)-.0036,o2,.0014),.0008)   # riveted repair patch
    d=smax(d,-np.maximum(cap2(x,y,(0,1.8285),(.068,1.8345),.0042),.02-z),.0020)
    return smax(d,.004-z,.003)
field('mask',(-.11,1.73,-.0),(.11,1.935,.15),.0021,mask,PLATE)
q=np.array([(.079,1.866,.05),(.050,1.892,.08),(.018,1.908,.10),(.079,1.803,.05),(.055,1.778,.075)]);q=np.r_[q,q[:4]*M,[(-.0745,1.8055,.06),(-.047,1.808,.08),(-.047,1.7855,.08),(-.071,1.7905,.06)]]
q=np.r_[q,[(s_*x_,1.8515+.150*x_-1.05*x_*x_,.10) for s_ in(1,-1) for x_ in(.026,.052,.076)]];q=np.array([proj(fsurf,k[None],0,6)[0] for k in q]);q[13:]+=nrm(fsurf,q[13:])*.0105;q[9:13]+=nrm(fsurf,q[9:13])*.0045;rivets('riv_head',q+nrm(fsurf,q)*.0008,nrm(fsurf,q),.0048,BRONZE)
# embers behind the slit
s_=np.linspace(-1,1,25);ex=s_*.066;ez=[-.02]*25;E=gf(proj(fsurf,np.stack([ex,1.8285+.0045*np.abs(s_),.12-.06*np.abs(s_)],-1),-.0135,6),2,axis=0,mode='nearest');tube('eye',E,.0006+.0050*np.exp(-((np.abs(s_)-.52)/.19)**4),GLOW)
field('void',(-.09,1.79,.0),(.09,1.88,.12),.0065,lambda p:smax(np.abs(fsurf(p)+.0205)-.003,np.maximum(np.abs(p[...,1]-1.835)-.030,.01-p[...,2]),.002),CLOTH)
# strap that holds the plate
HS=lambda p:skull(p)
gstrap('hstrap',[(.088,1.858,.030),(.090,1.866,-.02),(.075,1.862,-.075),(.030,1.850,-.118),(-.030,1.850,-.118),(-.075,1.862,-.075),(-.090,1.866,-.02),(-.088,1.858,.030)],HS,.0030,.024,STRAP,.0045,60,nw=3)
gstrap('hstrap',[(0,1.918,.082),(0,1.952,.02),(0,1.950,-.03),(0,1.915,-.10),(0,1.850,-.120)],HS,.0030,.020,STRAP,.0045,40,nw=3)
q=proj(HS,V(0,1.851,-.12)[None],.0085)[0];n=nrm(HS,q[None])[0];tube('hring',ringpts(q,n,V(1,0,0),.0165,24),.0032,BRONZE,True)
q=proj(HS,np.array([(.080,1.866,-.055),(-.080,1.866,-.055),(0,1.945,.045),(0,1.92,-.092)]),.0055);rivets('riv_head',q,nrm(HS,q),.0050,BRONZE)
log('faceplate')
# ---------------- beard: locks gathered into three thick plaits ----------------
from scipy.interpolate import CubicSpline
def curve(pts,n):pts=np.array(pts,float);s=np.r_[0,np.cumsum(ln(np.diff(pts,axis=0)))];return CubicSpline(s,pts)(np.linspace(0,s[-1],n))
def strand(C,r,ref,flat=.8,gro=7,dep=.13,tw=1.5,nth=22,ph=0.,pt_=(0.25,.25)):
    n=len(C);tg=np.gradient(C,axis=0);tg/=ln(tg)[:,None];x=np.zeros_like(C);x[0]=ref
    x0=np.asarray(ref,float)
    for i in range(n):x0=x0-(x0@tg[i])*tg[i];x0=x0/ln(x0);x[i]=x0
    y=np.cross(tg,x);th=np.linspace(0,2*pi,nth+1)[:-1];s=np.linspace(0,1,n);r=np.broadcast_to(r,(n,))
    g=1+dep*np.cos(gro*(th[None]+tw*s[:,None])+ph)+.5*dep*np.cos((2*gro+3)*(th[None]-.6*tw*s[:,None])+2*ph);P=C[:,None]+(r[:,None]*g)[...,None]*(np.cos(th)[None,:,None]*x[:,None]+flat*np.sin(th)[None,:,None]*y[:,None]);v=np.r_[P.reshape(-1,3),C[:1]-tg[:1]*r[0]*.3,C[-1:]+tg[-1:]*r[-1]*.6];f=[];uv=[];K=n*nth;ls=np.r_[0,np.cumsum(ln(np.diff(C,axis=0)))]
    for i in range(n-1):
        for j in range(nth):f.append((i*nth+j,i*nth+(j+1)%nth,(i+1)*nth+(j+1)%nth,(i+1)*nth+j));uv+=[(j/nth+ph,ls[i]),((j+1)/nth+ph,ls[i]),((j+1)/nth+ph,ls[i+1]),(j/nth+ph,ls[i+1])]
    for j in range(nth):f.append((K,(j+1)%nth,j));uv+=[(ph,0)]*3;f.append((K+1,K-nth+j,K-nth+(j+1)%nth));uv+=[(ph,ls[-1])]*3
    return v,f,uv
def hairobj(name,parts):
    o=merge(name,[(v,f) for v,f,_ in parts],HAIR);l=o.data.uv_layers.new(name='h');l.data.foreach_set('uv',np.concatenate([np.array(u) for _,_,u in parts]).ravel().astype(np.float32));return o
FS=lambda p:np.minimum(Ts(p),1)      # the plaits lie on the bib and tunic
CH=Both(BB,BU)
def rest(p,r):   # keep a point off chest and bib
    p=np.array(p,float);h=CH.ray_cast(Vector(B(V(p[0],p[1],.5))),Vector(B(V(0,0,-1.))));z=-1 if h[0] is None else -h[0].y;p[2]=max(p[2],z+r);return p
def plait(k,pts,R0,R1,turns,tail):
    C=curve(pts,150);s=np.linspace(0,1,150);R_=R0+(R1-R0)*s
    C=np.array([rest(c,r*1.25+.004) for c,r in zip(C,R_)]);C[:,2]=gf(C[:,2],7,mode='nearest');tg=np.gradient(C,axis=0);tg/=ln(tg)[:,None];sd=V(1,0,0)-tg*(tg@V(1,0,0))[:,None];sd/=ln(sd)[:,None];fw=np.cross(sd,tg);fw*=np.sign(fw[:,2:]);phi=2*pi*turns*s;parts=[]
    for j in range(3):
        a=phi+j*2*pi/3;Q=C+sd*(np.sin(a)*R_*.62)[:,None]+fw*(np.sin(2*a)*R_*.34)[:,None];parts.append(strand(Q,R_*.60*(1+.05*np.sin(a*3+j)),V(1,0,0),.80,8,.11,2.2+turns*.4,24,j*1.7))
    hairobj('beardplait%d'%k,parts)
    e=C[-1];t=tg[-1]*.35+V(0,-1,.0)*.65;t/=ln(t);tp=[]
    for j in range(7):
        a=j*2*pi/7;o=(math.cos(a)*V(1,0,0)+math.sin(a)*V(0,0,.7))*R1*.55*(j>0);L_=tail*(.8+.35*((j*37)%10)/10);tp.append(strand(np.stack([rest(p_,.007) for p_ in curve([e-t*.01+o*.5,e+t*L_*.4+o*1.35,e+t*L_*.75+o*1.1,e+t*L_+o*.6],16)]),np.interp(np.linspace(0,1,16),[0,.35,.8,1],[R1*.40,R1*.46,R1*.26,.0012]),V(1,0,0),.75,5,.14,.6,12,j*.9))
    hairobj('beardtail%d'%k,tp);return C,tg,R_
def bring(C,tg,R_,i,w,mul=1.16):
    c_,t=C[i],tg[i];x=V(1,0,0)-t*t[0];x/=ln(x);y=np.cross(t,x);r=R_[i]*mul
    def fn(u,v):a=u*2*pi;return c_+(t*w)[None,None]*(v-.5)[...,None]+(np.cos(a)*r*(1+.05*np.sin(v*pi)))[...,None]*x+(np.sin(a)*r*.90*(1+.05*np.sin(v*pi)))[...,None]*y
    shell('beardring',fn,32,5,BRONZE,.0045,.0012,1,BRONZE,.0030,'ab',close=True)
PC=plait(0,[(0,1.700,.092),(0,1.655,.128),(0,1.590,.165),(0,1.500,.195),(0,1.400,.205),(.004,1.300,.205)],.031,.0215,4.2,.060)
PA=plait(1,[(.034,1.708,.076),(.052,1.660,.108),(.072,1.600,.150),(.092,1.530,.175),(.103,1.460,.180),(.106,1.400,.180)],.0245,.0165,3.6,.046)
PB=plait(2,[(-.034,1.708,.076),(-.052,1.660,.108),(-.070,1.600,.150),(-.087,1.530,.175),(-.096,1.450,.180),(-.096,1.375,.180)],.0245,.0165,3.9,.046)
bring(*PC,64,.024);bring(*PC,143,.030,1.12);bring(*PA,143,.024,1.14);bring(*PB,143,.024,1.14);bring(*PB,70,.018)
# jaw locks: grow from the cheek and jaw line, sweep into the plaits
parts=[];FC=lambda p:np.minimum(skull(p),np.where(p[...,2]>-.02,necks(p)+.004,9))
def flow(p0,p1,p2,p3,r,k,n=22,gap=.35):
    C=curve([p0,p1,p2,p3],n);d=FC(C);C=C+nrm(FC,C)*np.maximum(r*gap+.004-d,0)[:,None];C=gf(C,1,axis=0,mode='nearest');return strand(C,r*np.interp(np.linspace(0,1,n),[0,.18,.6,1],[.45,.95,1.05,.75]),V(.3,.2,1),.62,6,.13,.9,14,k*1.3)
for s in(1,-1):
    K=11
    for i in range(K):
        t=i/(K-1);a=np.radians(8+t*86);sy=1.752+.062*t**1.6;st=proj(skull,V(s*math.sin(a)*.09,sy,math.cos(a)*.085+.004)[None],.001)[0];tgt=(V(s*.010,1.640,.138) if t<.34 else V(s*(.050+.016*t),1.655-.0*t,.112-.030*t));mid=proj(skull,V(s*math.sin(a)*.085,1.716+.030*t,math.cos(a)*.085+.012)[None],.010)[0];parts.append(flow(st,mid,(mid+tgt)/2+V(0,-.004,.006),tgt,.0155-.003*t,i+20*(s>0)))
    for i in range(6):   # second, lower row fills under the jaw
        t=i/5;a=np.radians(14+t*66);st=proj(skull,V(s*math.sin(a)*.075,1.728+.018*t,math.cos(a)*.075)[None],.0)[0];tgt=V(s*(.020+.040*t),1.628+.006*t,.118-.026*t);parts.append(flow(st,st+V(s*.004,-.030,.012),(st+tgt)/2+V(0,-.022,.016),tgt,.0165,i+40+20*(s>0)))
hairobj('beardlock',parts);parts=[]
for s in(1,-1):       # moustache: heavy, swept down either side of the mouth
    for i in range(5):t=i/4;y0=1.7565-.0075*t;parts.append(flow((s*(.002+.004*t),y0+.004,.106-.003*t),(s*(.022+.004*t),y0-.004-.004*t,.107-.004*t),(s*(.043+.006*(1-t)),1.728-.010*t,.094),(s*(.052+.009*(1-t)),1.672-.018*t,.106),.0098-.0010*t,60+i+9*(s>0),24,.6))
hairobj('beardtache',parts)
def bbase(p):q=ab(p);d=smin(cone(q,(0,1.728,.066),(0,1.625,.112),.040,.030),cone(q,(.044,1.742,.040),(.040,1.655,.090),.030,.024),.03);yl=1.800-.055*ss(.03,.09,p[...,2]);d=smin(d,smax(hs(p)-.0065,np.maximum(np.maximum(p[...,1]-yl,1.690+.35*(.05-p[...,2])*(p[...,2]<.05)-p[...,1]),-.004-p[...,2]),.006),.012);return d+.0022*np.sin(p[...,0]*420+5*np.sin(p[...,1]*22))
o=field('beardbase',(-.11,1.57,-.02),(.11,1.80,.17),.0048,bbase,HAIR);l=o.data.uv_layers.new(name='h');lv=[v_ for p_ in o.data.polygons for v_ in p_.vertices];vc=o.data.vertices;l.data.foreach_set('uv',np.array([(vc[i].co.x*7,vc[i].co.z) for i in lv]).ravel())
# low stitched collar on the tunic
def colr(u,v):   # thick stand collar over the raw neckline
    a=np.radians(16+u*328);bk=.5-.5*np.cos(a);r=.148-.030*v+.014*v*v;top=lambda x,z:0
    ys=np.full(a.shape,1.60);zr=np.where(np.cos(a)>0,1,.84);X=np.sin(a)*.140;Z=-.026+np.cos(a)*.140*zr
    for _ in range(14):q=np.stack([X,ys,Z],-1);d,gg=grad(Ts,q);ys=ys-np.clip(d-.002,-.02,.02)/np.maximum(gg[...,1],.45)
    fl=ss(.10,0,np.minimum(u,1-u))*v;return np.stack([np.sin(a)*(r+.010*fl),gf(ys,3,axis=0,mode='nearest')-.016+.004*bk+(.052+.016*bk)*v,-.026+np.cos(a)*(r+.004*fl)*zr],-1)
shell('collar',colr,80,8,BELT,.0085,.0026,1,STRAP,.0042,'bcd')
CPt=colr(np.linspace(0,1,90),np.full(90,.72));e=(CPt-V(0,0,-.026))*V(1,0,1);e/=ln(e)[:,None];stitches(CPt+e*.0052,'collar')
# armhole binding
a_=np.linspace(0,2*pi,61)[:-1];H=np.array([HC-NH*.002+(np.cos(x)*UH+np.sin(x)*V(0,0,1))*.10 for x in a_]);Hf=lambda p:smin(torso(p)-off,arm(p)-.0085,.03)
for _ in range(14):d,gg=grad(Hf,H);gg-=(gg@NH)[:,None]*NH;H=H-(np.clip(d-.002,-.03,.03)/np.maximum((gg*gg).sum(-1),.3))[:,None]*gg
H=gf(H,1.2,axis=0,mode='wrap');H[:,1]=np.maximum(H[:,1],1.360)
for s in(1,-1):tube('armhole',H*V(s,1,1),.0066,STRAP,True)
log('beard',len(bpy.data.objects));bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('brokk.blend'),compress=True)
