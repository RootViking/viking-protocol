# Ylva, the Huntress: hood, bone half-mask, raven-feather mantle. Same skeleton landmarks as the Warden
import sys,time;sys.path.insert(0,'.')
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils;addon_utils.enable('cycles',default_set=True)
from core import *
from garment import *
from scipy.ndimage import map_coordinates
T0=time.time();log=lambda *a:print('%5.1f'%(time.time()-T0),*a,flush=True)
S=bpy.context.scene;S.render.threads_mode='FIXED';S.render.threads=2
rng=np.random.default_rng(11);pi=math.pi;DOWN=V(0,-1,0)
_L=np.random.default_rng(5).random((24,24,24))
def vn(p,s,o=0.):  # smooth value noise, -1..1. s: frequency per axis
    q=(p*np.asarray(s,float)+o)%24;return map_coordinates(_L,np.moveaxis(q,-1,0).reshape(3,-1),order=2,mode='grid-wrap').reshape(q.shape[:-1])*2-1
def wool(c,hi,scale=1.,band=None):
    def f(nt,b):
        n=N(nt);w=n.edge(.50,.62);fine=n.noise(420*scale,3);big=n.noise(6,5);base=n.mix(n.ramp(big,.32,.70),(*[x*.62 for x in c],1),(*[x*1.25 for x in c],1));base=n.mix(n.m('MULTIPLY',n.ramp(fine,.45,.75),.45),base,(*hi,1));h2=None
        base=n.mix(n.m('MULTIPLY',w,.55),base,(*hi,1))
        if band:   # woven border near the hem, from the cloth's own coordinates
            uv=n.n('ShaderNodeTexCoord').outputs['UV'];sp=n.n('ShaderNodeSeparateXYZ');n.l(uv,sp.inputs[0]);u,v=sp.outputs[0],sp.outputs[1]
            tri=n.m('ABSOLUTE',n.m('SUBTRACT',n.m('FRACT',n.m('MULTIPLY',u,46.)),.5));t=n.m('MULTIPLY',n.m('SUBTRACT',v,.875),16.67)  # 0..1 over the band
            ins=n.m('MULTIPLY',n.m('GREATER_THAN',t,0.),n.m('LESS_THAN',t,1.));z1=n.m('LESS_THAN',n.m('ABSOLUTE',n.m('SUBTRACT',n.m('ABSOLUTE',n.m('SUBTRACT',t,.5)),n.m('MULTIPLY',tri,.62))),.075)
            ln_=n.m('MAXIMUM',n.m('LESS_THAN',n.m('ABSOLUTE',n.m('SUBTRACT',t,.06)),.045),n.m('LESS_THAN',n.m('ABSOLUTE',n.m('SUBTRACT',t,.94)),.045));k=n.m('MULTIPLY',ins,n.m('MAXIMUM',z1,ln_));base=n.mix(n.m('MULTIPLY',ins,.6),base,(*[x*.35 for x in c],1));base=n.mix(n.m('MULTIPLY',k,.85),base,(*band,1));h2=k
        n.l(base,b.inputs['Base Color']);b.inputs['Roughness'].default_value=.88;h=n.bump(fine,.35,.0010);h=n.bump(n.noise(70*scale,5),.30,.0016,h)
        if h2 is not None:h=n.bump(h2,.35,.0008,h)
        n.l(h,b.inputs['Normal'])
    return mat('cloth',f)
def plume(c,sheen,edge,nb=46.,ro=.40):
    def f(nt,b):
        n=N(nt);uv=n.n('ShaderNodeTexCoord').outputs['UV'];sp=n.n('ShaderNodeSeparateXYZ');n.l(uv,sp.inputs[0]);u,v=sp.outputs[0],sp.outputs[1];a=n.m('ABSOLUTE',n.m('SUBTRACT',u,.5));ph=n.m('SUBTRACT',n.m('MULTIPLY',v,nb),n.m('MULTIPLY',a,nb*.42))
        bar=n.m('ABSOLUTE',n.m('SUBTRACT',n.m('FRACT',ph),.5));cb=n.n('ShaderNodeCombineXYZ');n.l(ph,cb.inputs[0]);n.l(n.m('MULTIPLY',a,1.2),cb.inputs[1]);n.l(n.m('MULTIPLY',n.n('ShaderNodeObjectInfo').outputs['Random'],50.),cb.inputs[2]);st=n.noise(.55,3,.6,cb.outputs[0]);rnd=n.n('ShaderNodeObjectInfo').outputs['Random']
        base=n.mix(n.ramp(st,.38,.66),(*c,1),(*sheen,1));base=n.mix(n.m('MULTIPLY',n.ramp(a,.24,.50),n.ramp(v,.25,.95)),base,(*edge,1));base=n.mix(n.m('MULTIPLY',rnd,.45),base,(*[x*.5 for x in c],1));shf=n.ramp(a,.018,.040,(1,1,1,1),(0,0,0,1));base=n.mix(n.m('MULTIPLY',shf,.7),base,(*[min(1,x*1.5) for x in edge],1));n.l(base,b.inputs['Base Color'])
        n.l(n.m('ADD',n.m('MULTIPLY',st,.25),ro-.10),b.inputs['Roughness']);h=n.bump(bar,.35,.0007);h=n.bump(st,.5,.0012,h);h=n.bump(shf,.5,.0012,h);n.l(h,b.inputs['Normal'])
    return mat('cloth',f)
def hair(c,hi):
    def f(nt,b):
        n=N(nt);uv=n.n('ShaderNodeTexCoord').outputs['UV'];mp=n.n('ShaderNodeMapping');n.l(uv,mp.inputs[0]);mp.inputs['Scale'].default_value=(26,5,1);s=n.noise(1.,4,.65,mp.outputs[0]);base=n.mix(n.ramp(s,.30,.70),(*[x*.35 for x in c],1),(*hi,1));base=n.mix(n.edge(.42,.52),(*[x*.12 for x in c],1),base);n.l(base,b.inputs['Base Color']);b.inputs['Roughness'].default_value=.42;n.l(n.bump(s,.9,.0022),b.inputs['Normal'])
    return mat('cloth',f)
COAT=leather((.026,.020,.0155),(.080,.058,.040),.52);STRAP=leather((.066,.036,.018),(.16,.095,.05),.50,1.4);DARK=leather((.016,.0135,.012),(.055,.042,.032),.50,1.2);BOOT=leather((.036,.024,.016),(.095,.066,.042),.52);BRASS=metal((.36,.21,.085),(.90,.64,.32),.32);IRON=metal((.105,.108,.115),(.55,.56,.58),.36)
HOOD=wool((.056,.060,.046),(.125,.130,.105));TUNIC=wool((.030,.031,.029),(.075,.077,.070));MOSS=wool((.026,.037,.016),(.070,.090,.048),1.,(.26,.21,.12));SCARF=wool((.022,.021,.021),(.075,.072,.068));CLOTH=wool((.034,.030,.025),(.075,.068,.058));PAD=wool((.010,.010,.012),(.03,.032,.036))
RAVEN=plume((.0065,.0070,.0090),(.018,.022,.034),(.062,.068,.082));FLET=plume((.22,.20,.16),(.42,.39,.32),(.50,.46,.38),30.,.6);FLETD=plume((.05,.012,.008),(.12,.028,.016),(.16,.05,.03),30.,.6);WOOD=wool((.11,.070,.036),(.20,.14,.08));HAIR=hair((.27,.19,.105),(.52,.41,.26));BONE=bone();GLOW=glow((.55,1,.35),2.6)
def umesh(name,P,F,UV,m,sub=2,cre=None):
    o=obj(name,P,F,m);l=o.data.uv_layers.new(name='uvh');li=np.empty(len(o.data.loops),int);o.data.loops.foreach_get('vertex_index',li);l.data.foreach_set('uv',np.asarray(UV,float)[li].ravel())
    if sub:mod(o,'SUBSURF',levels=sub,render_levels=sub)
    return o
# ---------------- body: lean ----------------
def torso(q):
    d=ell(q,(0,1.36,-.006),(.146,.20,.104));d=smin(d,ell(q,(.066,1.385,.050),(.070,.070,.058)),.045);d=smin(d,ell(q,(.094,1.40,-.046),(.076,.135,.054)),.05);d=smin(d,cone(q,(.05,1.525,-.012),(.218,1.508,-.004),.046,.054),.05);d=smin(d,cone(q,(.035,1.605,-.022),(.165,1.545,-.016),.029,.034),.04);d=smin(d,ell(q,(0,1.13,0),(.104,.15,.080)),.07);return smin(d,ell(q,(0,1.0,-.008),(.146,.105,.106)),.06)
def arm(q):
    d=cone(q,SHO,SHO+AD*.29,.053,.040);d=smin(d,ell(q,SHO+AD*.10+V(0,0,.006),(.047,.066,.046)),.03);d=smin(d,cone(q,SHO+AD*.29,SHO+AD*.37,.040,.043),.03);d=smin(d,cone(q,SHO+AD*.37,SHO+AD*.57,.043,.030),.03);return d
def leg(q):
    d=cone(q,(.084,.98,-.004),(.10,.56,.004),.079,.050);d=smin(d,ell(q,(.102,.77,.022),(.051,.15,.051)),.04);d=smin(d,cone(q,(.10,.56,.004),(.10,.10,-.008),.047,.034),.04);return smin(d,ell(q,(.10,.38,-.026),(.044,.11,.042)),.04)
body=lambda p:smin(smin(torso(ab(p)),arm(ab(p)),.045),leg(ab(p)),.03)
field('trousers',(-.25,.05,-.2),(.25,1.08,.2),.008,lambda p:smax(leg(ab(p))-.005-.0045*vn(p,(16,34,16)),p[...,1]-1.05,.02),CLOTH)
# ---------------- fitted leather coat, upper ----------------
off=.015;OV=.0275
def upper(p):
    q=ab(p);t=(q-SHO)@AD;sl=arm(q)-off-.006*ss(.0,.12,t)+.015*ss(.24,.36,t);d=smin(torso(q)-off,sl,.05);d=smax(d,1.0-p[...,1],.004)
    d=smax(d,-cone(p,(0,1.612,-.02),(0,1.8,-.02),.090,.098),.006);return smax(d,t-.50,.004)
up=field('coat_upper',(-.70,.98,-.24),(.70,1.68,.24),.0125,upper,TUNIC)
cut(up,lambda g,n:(g[1]<1.004 and n[1]<-.8) or ((V(abs(g[0]),g[1],g[2])-SHO)@AD>.494 and V(math.copysign(1,g[0])*n[0],n[1],n[2])@AD>.8) or abs(math.hypot(g[0],min(0,g[1]-1.612),g[2]+.02)-.091)<.0072)
col=field('collide',(-.72,.05,-.25),(.72,1.66,.25),.016,lambda p:body(p)-.003,None);collider(col,.004,12)
def pw(g):
    a=ab(g);t=(a-SHO)@AD;w=np.maximum.reduce([ss(1.05,1.02,a[:,1]),ss(.31,.36,t),ss(.175,.145,a[:,0]),ss(.120,.100,ln(a*V(1,0,1)+V(0,0,.02)))*(a[:,1]>1.5),.85*ss(.13,.04,t)]);return np.maximum(w,.10*ss(.2,0,abs(t-.02)))
pin(up,pw);log('body',len(up.data.vertices));sim(up,20,.25,1.0,-.060,False,5);log('upper coat')
smooth_near(up,lambda g:ss(.15,.07,np.hypot(abs(g[:,0])-.205,g[:,1]-1.385))*.85+.12+.6*ss(1.50,1.55,g[:,1])*ss(.24,.20,abs(g[:,0])),8)
def vestf(p):
    q=ab(p);y=p[...,1];x=q[...,0];d=smin(torso(q)-OV-.009*ss(1.13,1.06,y),arm(q)-OV+.005,.032);d-=.0050*vn(p,(7,32,7),1.)*ss(1.24,1.16,y)*ss(1.03,1.09,y)+.0012*vn(p,(16,16,16),4.)
    for xs,sg in((np.interp(y,[1.0,1.13,1.30,1.42,1.55],[.066,.058,.082,.092,.120]),2),(np.interp(y,[1.0,1.13,1.35,1.55],[.060,.052,.085,.105]),-1)):d+=.0032*np.exp(-((x-xs)/.0036)**2)*(p[...,2]*sg>0)*(sg<2)
    ac=.090+.035*ss(1.50,1.56,y)-cone(p*V(0,1,1)+V(1,0,0)*x[...,None],SHO-V(.03,.0,0),SHO+AD*.34+V(.02,0,0),0,0.);nk=.092-cone(p,(0,1.600,-.012),(0,1.8,.02),0,0)
    e=np.maximum(ac,nk);d-=.0032*np.exp(-((e+.0075)/.0062)**2);return smax(smax(smax(d,-(d+.0090),.002),e,.006),1.0-y,.003)
field('vest',(-.30,.98,-.22),(.30,1.64,.22),.0050,vestf,COAT);vo=S.objects['vest'];qb=bmesh.new();qb.from_mesh(vo.data);seen=set();parts_=[]
for v0 in qb.verts:
    if v0 in seen:continue
    st_=[v0];seen.add(v0);cc=[]
    while st_:
        x_=st_.pop();cc.append(x_)
        for e_ in x_.link_edges:
            y_=e_.other_vert(x_)
            if y_ not in seen:seen.add(y_);st_.append(y_)
    parts_.append(cc)
big=max(parts_,key=len);[bmesh.ops.delete(qb,geom=c_,context='VERTS') for c_ in parts_ if c_ is not big];qb.to_mesh(vo.data);qb.free();vo.data.update();smooth_near(vo,lambda g:.5+0*g[:,0],3)
# ---------------- skirt: short moss-green panels ----------------
nu,nv=124,56;u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');a=np.radians(-14+u*372)
lap=.010*(u-.5);pl=np.sin(a*13+1.1)*.019*v**.55+np.sin(a*5)*.010*v
rx=.151+lap+.130*v**.6+pl;rz=.124+lap+.125*v**.75+pl
Lh=.500-.045*np.cos(a)+.030*np.abs(np.sin(2*a))**.8;P=np.stack([np.sin(a)*rx,1.055-Lh*v,np.cos(a)*rz-.008],-1)
cuts={int(round((x+14)/372*(nu-1))):j for x,j in((88,14),(180,18),(272,14))}
f=[(i*nv+j,(i+1)*nv+j,(i+1)*nv+j+1,i*nv+j+1) for i in range(nu-1) for j in range(nv-1) if not(i in cuts and j>cuts[i])]
sk=umesh('coat_skirt',P.reshape(-1,3),[g[::-1] for g in f],np.stack([u,v],-1).reshape(-1,2),MOSS,0);form=dressform(.150,.116,.236,.198,1.045,.44,-.010,.010)
pin(sk,lambda g:(np.tile(np.arange(nv),nu)<3).astype(float))
bpy.ops.object.effector_add(type='WIND',location=(.3,-3,.6),rotation=(math.radians(-82),0,math.radians(8)));w=bpy.context.object;w.field.strength=2.5;w.field.noise=1.5;w.field.flow=.4
sim(sk,32,.35,1.6,-.01,True,6);bpy.data.objects.remove(w);smooth_near(sk,lambda g:ss(.70,.86,g[:,1])*ss(1.045,1.02,g[:,1])*.9+.07,9);log('skirt')
for o in(up,sk):mod(o,'SOLIDIFY',thickness=.0042,offset=1);mod(o,'SUBSURF',levels=1,render_levels=2)
q=np.array([(*p.co,) for p in sk.data.vertices]).reshape(nu,nv,3);g=np.stack([q[...,0],q[...,2],-q[...,1]],-1)
for e in(g[0],g[-1]):tube('piping',e,.0030,STRAP)
# ---------------- laying trim on the body ----------------
Tco=field('tc',(-.32,.98,-.24),(.32,1.66,.24),.012,lambda p:torso(ab(p))-OV,None);Tco.hide_render=True;BC=bvh(Tco);Dr=Drape(BC,bvh(sk),.25,.014);DrS=Drape(bvh(sk),None);DrV=Drape(bvh(S.objects['vest']),None)
ringp=lambda y,k=0,ph=0:[(x,y+k*math.cos(x-ph)) for x in np.linspace(0,2*pi,121)[:-1]]
Dr.strap('belt',ringp(1.050,.004),.050,STRAP,.0055,120,close=True,ex=.007);DrS.strap('belt2',ringp(1.004,-.030,.9),.026,STRAP,.0045,120,close=True,ex=.0185)
# leather coat tails below the belt, laid over the skirt
for k,(a0,a1,ln_) in enumerate(((20,78,.150),(92,150,.170),(154,206,.195),(210,268,.170),(282,340,.150))):
    def flap(u,v,a0=a0,a1=a1,L=ln_):
        x=u*2-1;aa=a0+(a1-a0)*(.5+(u-.5)*(1+.03*v));y=1.046-v*L*(1-.16*np.abs(x)**2.2);out=np.zeros(u.shape+(3,))
        for i in np.ndindex(u.shape):out[i]=DrS.hit(math.radians(aa[i]),y[i],.0085+.004*v[i])
        return gf(gf(out,2,axis=0,mode='nearest'),1.5,axis=1,mode='nearest')
    shell('flap%d'%k,flap,22,14,COAT,.0045,.0014,1,STRAP,.0026,'bcd')
C,sd,ou=Dr.strap('sash',[(-.80,1.525),(-.45,1.41),(0,1.265),(.55,1.13),(1.0,1.040)],.036,STRAP,.0048,80,ex=.007)
Dr.strap('sashb',[(-.80,1.525),(-1.2,1.555),(-2.2,1.47),(-2.9,1.33),(-3.7,1.18),(-4.6,1.09),(-5.2,1.07)],.036,STRAP,.0048,90,ex=.006)
def buckle(name,c,s,t,o,w,h,m):  # small rounded frame with a tongue
    k=np.linspace(0,2*pi,33)[:-1];e=lambda x:np.sign(x)*np.abs(x)**.55;tube(name,c+e(np.cos(k))[:,None]*s*w+e(np.sin(k))[:,None]*t*h+o*.004,.0032,m,True);tube(name,[c-t*h+o*.004,c+t*h*1.05+o*.0065],.0022,m)
i=30;tg=C[i+1]-C[i-1];tg/=ln(tg);buckle('sashring',C[i]+ou[i]*.004,sd[i],tg,ou[i],.024,.016,BRASS)
c=Dr.hit(.16,1.050,.013);buckle('buckle',c,V(0,1,0),V(math.cos(.16),0,-math.sin(.16)),V(math.sin(.16),0,math.cos(.16)),.031,.022,BRASS)
# laced front
ys=np.linspace(1.478,1.100,10)
for s in(1,-1):
    Dr.strap('placket',[(s*.155,1.50),(s*.150,1.40),(s*.135,1.28),(s*.165,1.17),(s*.160,1.078)],.022,DARK,.004,60,ex=.0045)
E_=np.array([[Dr.hit(s*np.interp(y,[1.078,1.17,1.28,1.40,1.50],[.160,.165,.135,.150,.155]),y,.0095) for y in ys] for s in(1,-1)])
for i in range(10):
    for s in(0,1):
        o=E_[s,i]*V(1,0,1);o/=ln(o);r=np.cross(o,V(0,1,0));k=np.linspace(0,2*pi,13)[:-1];tube('eyelet',E_[s,i]+np.cos(k)[:,None]*r*.0045+np.sin(k)[:,None]*V(0,.0045,0),.0018,BRASS,True)
    if i<9:
        for s in(0,1):A,Bz=E_[s,i],E_[1-s,i+1];tube('lace',[A,A*.7+Bz*.3+V(0,0,.004),A*.3+Bz*.7+V(0,0,.005+.003*s),Bz],.0023,STRAP)
# seams that shape the bodice
for s in(1,-1):
    pth=[(s*.78,1.47),(s*.62,1.38),(s*.60,1.25),(s*.70,1.13),(s*.66,1.08)];k=np.linspace(0,1,5);t=np.linspace(0,1,50);tube('seam',gf(np.array([DrV.hit(a_,y_,.0012) for a_,y_ in zip(np.interp(t,k,[x[0] for x in pth]),np.interp(t,k,[x[1] for x in pth]))]),2,axis=0,mode='nearest'),.0027,DARK)
# pouch and small talisman on the belt
PC=DrS.hit(-1.207,.952,.026)
def pouch(p):c=PC;q=p-c;ca,sa=math.cos(1.15),math.sin(1.15);l=np.stack([q[...,0]*ca+q[...,2]*sa,q[...,1],-q[...,0]*sa+q[...,2]*ca],-1);d=rbox(l,(0,0,0),(.026,.032,.010),.012);d=smin(d,ell(l,(0,-.012,.008),(.036,.036,.018)),.01);fl=rbox(l,(0,.022,.006),(.033,.018,.017),.004);return np.minimum(d,smax(fl,-(l[...,1]-.004-.006*np.cos(l[...,0]*60)),.003))
field('pouch',(-.25,.88,-.02),(-.09,1.03,.15),.0042,pouch,DARK)
log('straps')
# ---------------- limbs ----------------
def lame(c,ax,upv,t0,t1,r0,r1,p0,p1,bulge=0,dip=0,sq=1.):
    zz=np.cross(ax,upv)
    def fn(u,v):
        a=np.radians(p0+(p1-p0)*u);t=t0+(t1-t0)*v+dip*np.cos(a)*v;r=r0+(r1-r0)*v+bulge*np.sin(v*pi);return c+t[...,None]*ax+(np.cos(a)*r)[...,None]*upv+(np.sin(a)*r*sq)[...,None]*zz
    return fn
def band(name,tree,c0,ax,U,path,w,m,th=.003,ex=.003,n=90,sm=2.):
    W_=np.cross(ax,U);path=np.array(path,float);k=np.linspace(0,1,len(path));t=np.linspace(0,1,n);A=np.interp(t,k,path[:,0]);Y=np.interp(t,k,path[:,1]);R_=np.cos(A)[:,None]*U+np.sin(A)[:,None]*W_;rr=[]
    for i in range(n):
        o=c0+ax*Y[i]+R_[i]*.16;h=tree.ray_cast(Vector(B(o)),Vector(B(-R_[i])))[3];rr.append(.05 if h is None else .16-h)
    C=c0+ax*Y[:,None]+R_*(gf(np.array(rr),sm,mode='nearest')+ex)[:,None];tg=np.gradient(C,axis=0);tg/=ln(tg)[:,None];sd=np.cross(tg,R_);sd/=ln(sd)[:,None];P=np.stack([C+sd*x*w/2-R_*abs(x)*.0006 for x in(-1,0,1)],1);shell(name,lambda u,v:P,n,3,m,th,.0008,1,mirror=True)
def both(name,fn,*k,**q):shell(name,fn,*k,mirror=True,**q)
both('bracer',lame(SHO,AD,UP,.350,.548,.0555,.0425,-172,172,.0025,-.006),48,14,DARK,.0042,.0014,1,STRAP,.0026,'ab')
b=bpy.data.objects['bracer'];bpy.context.view_layer.update();tb=bvh(b)
for s in(1,-1):band('bracer_cord',tb,SHO,AD,UP,[(s*(-2.6+x*13.2),.372+.150*x) for x in np.linspace(0,1,40)],.0065,STRAP,.0030,.0045,130,1.)
for t in(.372,.524):band('bracer_band',tb,SHO,AD,UP,[(x,t) for x in np.linspace(-pi,pi,40)],.0115,STRAP,.0030,.0050,60,1.)
# right shoulder: two slim leather lames, stitched edge
for k in range(3):
    fn=lame(SHO+V(-.010,-.004,0),AD,UP,-.045+.044*k,.034+.047*k,.0915-.0045*k,.0945-.0060*k,-80+k*7,80-k*7,.004,.014);g_=(lambda F:lambda u,v:F(u,v)[::-1]*V(-1,1,1))(fn);shell('slim%d'%k,g_,36,8,DARK,.0045,.0016,1,BRASS if k==2 else STRAP,.0026,'b')
R=np.stack([UP,-AD,V(0,0,1)])
def hand(p):
    q=(p-SHO)@R.T+V(.232,1.51,0);k_=.92;cc=V(.250,.892,.004);q=(q-cc)/k_+cc;P=lambda a,y,z:(.232+a,y,z);d=ell(q,P(.010,.925,.001),(.029,.050,.050));d=smin(d,rbox(q,P(.016,.918,.001),(.008,.020,.030),.013),.014)
    for k in range(4):z=.0355-k*.0228;L=(0,.004,.002,-.006)[k];d=smin(d,cone(q,P(.024,.906,z),P(.026,.874-L,z),.0122,.0112),.0055);d=smin(d,cone(q,P(.026,.874-L,z),P(-.010,.862-L,z),.0112,.0102),.0055);d=smin(d,cone(q,P(-.010,.862-L,z),P(-.020,.886,z),.0099,.0090),.004)
    d=smin(d,cone(q,P(-.006,.938,.042),P(-.026,.905,.036),.0128,.0100),.006);d=smin(d,cone(q,P(-.026,.905,.036),P(-.030,.880,.018),.0100,.0090),.004);return smin(d,cone(q,P(0,.945,0),P(0,1.0,0),.028,.034),.02)*k_
h0=SHO+AD*.62;field('glove',h0-V(.12,.12,.09),h0+V(.12,.12,.09),.0042,hand,DARK,True)
def boot(p):
    q=ab(p);d=cone(q,(.10,.50,.002),(.10,.12,-.008),.058,.044);d=smin(d,ell(q,(.10,.38,-.027),(.052,.12,.050)),.03);d-=.0045*vn(p,(18,46,18),3.)*ss(.50,.10,q[...,1])*ss(.05,.12,q[...,1]);f=smin(ell(q,(.103,.044,.062),(.045,.046,.112)),ell(q,(.10,.080,-.018),(.043,.070,.056)),.04);d=smin(d,f,.03);d=smax(d,q[...,1]-.50,.006);sole=smax(smin(ell(q,(.104,.02,.066),(.0475,.3,.114)),ell(q,(.10,.02,-.022),(.0435,.3,.060)),.05),np.abs(q[...,1]-.010)-.010,.004);heel=rbox(q,(.10,.010,-.042),(.026,.008,.020),.007);return np.minimum(smax(d,.010-q[...,1],.004),np.minimum(sole,heel))
bo=field('boots',(-.2,-.02,-.14),(.2,.53,.24),.0056,boot,BOOT)
def half(o):
    m=o.data;return BVHTree.FromPolygons([x.co.copy() for x in m.vertices],[list(p.vertices) for p in m.polygons if p.center.x>0])
tl=half(bo);ax=V(0,-1,0);c0=V(.10,0,-.006)
for s in(1,-1):band('bootwrap',tl,c0,ax,V(0,0,1),[(s*(.35+x*4.35*pi),-(.445-.315*x)) for x in np.linspace(0,1,80)],.0165,STRAP,.0034,.0032,190,1.6)
for y in(.455,.118):band('bootwrap',tl,c0,ax,V(0,0,1),[(x,-y) for x in np.linspace(-pi,pi,50)],.018,DARK,.0036,.0050,60,1.6)
def bcuff(u,v):a=u*2*pi;r=.0600+.0085*np.sin(v*pi)+.003*np.sin(a*3+1)*v;y=.512-.052*v-.010*np.cos(a)*(1-v)+.004*np.sin(a*5)*v;return np.stack([.10+np.sin(a)*r,y,-.004+np.cos(a)*(r+.004)],-1)
both('boots_cuff',bcuff,40,8,HOOD,.006,.002,1,close=True)
log('limbs')
# ---------------- feather mantle: every feather runs down the body surface from the neck, like shingles ----------------
def Dm(p):q=ab(p);return smin(torso(q)-.030,arm(q)-.024,.06)
def grad(p):e=1e-3;d=Dm(p[None])[0];g=np.array([(Dm((p+e*V(*r))[None])[0]-d)/e for r in((1,0,0),(0,1,0),(0,0,1))]);return d,g/max(ln(g),1e-6)
NK=V(.068,1.590,-.020)
def march(th,L,st=.008):
    p=NK.copy()
    for _ in range(6):d,n=grad(p);p=p-n*d
    di=V(math.sin(th),0,math.cos(th));pts=[p];ns=[n];s=0
    while s<L:
        dd=di+DOWN*.12*min(1,s/.2);dd=dd-n*(dd@n);dd/=ln(dd);p=p+dd*st;d,n=grad(p);p=p-n*d;pts.append(p);ns.append(n);s+=st
    return np.array(pts),gf(np.array(ns),3,axis=0,mode='nearest')
def armf(p):return .62*ss(-.24,.06,(V(abs(p[0]),p[1],p[2])-SHO)@AD)*(p[0]>0)
TS=np.array([0,.07,.22,.42,.60,.76,.88,.96,1.])
def feather(name,P,Nn,s0,L,W,lift,flick,tw,m=RAVEN,skew=0.):
    ss_=s0+TS*L;st=.008;idx=np.arange(len(P))*st;C=np.stack([np.interp(ss_,idx,P[:,k]) for k in range(3)],-1);n=np.stack([np.interp(ss_,idx,Nn[:,k]) for k in range(3)],-1);n/=ln(n)[:,None];tg=np.gradient(C,axis=0);tg/=ln(tg)[:,None];sd=np.cross(tg,n);sd/=ln(sd)[:,None]
    wd=W*1.12*np.array([.10,.45,.86,1.,.99,.88,.70,.46,.18]);C=C+n*(lift+flick*TS**2)[:,None]+sd*(skew*L*TS**2)[:,None]
    ca,sa=np.cos(tw*TS),np.sin(tw*TS);s2=sd*ca[:,None]+n*sa[:,None];n2=n*ca[:,None]-sd*sa[:,None];h=.0022
    V_=[];U_=[]
    for i in range(9):
        cb=.22*wd[i];V_+=[C[i]-s2[i]*wd[i]-n2[i]*cb,C[i]+n2[i]*h,C[i]+s2[i]*wd[i]*.92-n2[i]*cb,C[i]-n2[i]*(h*.6)];U_+=[(0,TS[i]),(.5,TS[i]),(1,TS[i]),(.5,TS[i])]
    F=[(4*i+k,4*i+(k+1)%4,4*i+4+(k+1)%4,4*i+4+k) for i in range(8) for k in range(4)]+[(3,2,1,0),(32,33,34,35)]
    return umesh(name,V_,F,U_,m,2)
rows=[(.190,.205,.0300,16),(.150,.185,.0290,16),(.112,.165,.0265,15),(.078,.140,.0240,12)]  # root distance, length, half width, count
nf=0
for r,(s0,L,W,cnt) in enumerate(rows):
    for k in range(cnt):
        x=(k+.5*(r%2)+rng.uniform(-.12,.12))/(cnt-.5);th=math.radians(24+x*200);reach=.62+.38*ss(20,85,24+x*200)+.16*ss(120,190,24+x*200);s=s0*reach;l=L*rng.uniform(.90,1.12)*(.80+.20*reach)
        P,n=march(th,s+l+.02);i=int(s/.008);f=armf(P[min(i+4,len(P)-1)]);nf+=1;side=ss(40,80,math.degrees(th))*ss(160,110,math.degrees(th))
        feather('feather%02d'%int(round(f*100)),P,n,s,l,W*rng.uniform(.90,1.10),.004+.0052*r+rng.uniform(0,.002),rng.uniform(.004,.012)+.024*side*(r<3),rng.uniform(-.22,.22),skew=rng.uniform(-.05,.05));bpy.context.object
        o=S.objects[-1];o['row']=(r*3+k)%4
log('feathers',nf)
def mantle():
    th=np.radians(np.linspace(16,230,34));G=np.zeros((34,9,3))
    for i,t in enumerate(th):
        dg=math.degrees(t);reach=.62+.38*ss(20,85,dg)+.16*ss(120,190,dg);P,n=march(t,.30);q=np.linspace(.0,.285*reach,9)/.008
        for j in range(9):k=min(int(q[j]),len(P)-1);G[i,j]=P[k]+n[k]*.0025
    return G
G_=mantle();shell('mantle',lambda u,v:G_,34,9,PAD,.004,0,1)
# ---------------- quiver and arrows ----------------
q0,q1=V(.085,1.045,-.176),V(-.112,1.520,-.214);qa=(q1-q0);qL=ln(qa);qa/=qL;qz=V(0,0,-1);qz=qz-qa*(qz@qa);qz/=ln(qz);qx=np.cross(qa,qz)
def qv(u,v):a=u*2*pi;r=(.034+.013*v+.0012*np.sin(v*9));return q0+qa*(v*qL)[...,None]+(np.cos(a)*r*1.12)[...,None]*qx+(np.sin(a)*r*.82)[...,None]*qz
ring=lambda t,ex,n=40:qv(np.linspace(0,1,n+1)[:-1],np.full(n,t))+(lambda a:(np.cos(a)[:,None]*qx+np.sin(a)[:,None]*qz)*ex)(np.linspace(0,2*pi,n+1)[:-1])
shell('quiver',qv,40,16,DARK,.0045,0,1,close=True);tube('quiver_rim',ring(1,.001),.0052,BRASS,True);tube('quiver_rim',ring(0,.001),.0050,BRASS,True)
shell('quiver_base',lambda u,v:q0-qa*.004+((np.cos(u*2*pi)*.036*v)[...,None]*qx+(np.sin(u*2*pi)*.026*v)[...,None]*qz)-qa*(.010*(1-v*v))[...,None],30,5,DARK,.004,0,1,close=True)
shell('quiver_in',lambda u,v:q1-qa*.022+(np.cos(u*2*pi)*.048*v)[...,None]*qx+(np.sin(u*2*pi)*.035*v)[...,None]*qz,24,4,PAD,.003,0,0,close=True)
for t0,t1,m in((.10,.16,STRAP),(.66,.73,STRAP),(.86,.90,BRASS)):shell('quiver_band',lambda u,v:qv(u,t0+(t1-t0)*v)+((np.cos(u*2*pi))[...,None]*qx+(np.sin(u*2*pi))[...,None]*qz)*.0042,40,4,m,.0036,.001,1,close=True)
tt=np.linspace(.18,.64,60)
for ph in(0,pi):aa_=.25+.055*np.sin(tt*2*pi*4.35+ph);tube('quiver_line',qv(aa_,tt)+qz*.0030,.0021,BRASS)
for k,(ax_,az_,ex_,m) in enumerate(((-.030,.004,.150,FLET),(-.014,-.016,.185,FLETD),(.004,.012,.165,FLET),(.020,-.012,.200,FLET),(.034,.008,.150,FLETD),(-.002,-.004,.225,FLET),(.016,.016,.180,FLET))):
    a0=q1-qa*.10+qx*ax_*.8+qz*az_*.8;dr=qa+qx*ax_*2.2+qz*(az_*2.0+.03);dr/=ln(dr);a1=a0+dr*(.10+ex_);tube('arrow',[a0,a0*.5+a1*.5,a1-dr*.004,a1],[.0034,.0034,.0034,.0040],WOOD);tube('arrownock',[a1-dr*.010,a1+dr*.004],.0046,BONE if k%3 else DARK);tube('arrownock',[a1-dr*.098,a1-dr*.090],.0042,STRAP)
    e1=np.cross(dr,V(0,0,1));e1/=ln(e1);e2=np.cross(dr,e1);ph=rng.uniform(0,2)
    for j in range(3):
        an=ph+j*2*pi/3;e=e1*math.cos(an)+e2*math.sin(an);nn=np.cross(dr,e);ts=np.array([0,.30,.68,.90,1.]);hh=np.array([.0015,.0085,.0148,.0150,.0070]);base=a1-dr*.088
        V_=[];U_=[]
        for i in range(5):
            b0=base+dr*(.074*ts[i]);b1=b0+e*(hh[i]+.003)+dr*(-.004*(i<4))
            V_+=[b0+nn*.0011,b0-nn*.0011,b1-nn*.0005,b1+nn*.0005];U_+=[(.5,ts[i]),(.5,ts[i]),(1,ts[i]),(1,ts[i])]
        umesh('fletch',V_,[(4*i+p,4*i+(p+1)%4,4*i+4+(p+1)%4,4*i+4+p) for i in range(4) for p in range(4)]+[(3,2,1,0),(16,17,18,19)],U_,m,0)
log('quiver')
# ---------------- hood, scarf, mask, braid ----------------
rim=lambda y:.058+.58*(np.maximum(y,1.735)-1.80)+.25*np.maximum(1.735-y,0)
hcut=lambda p:smin(p[...,2]-rim(p[...,1]),p[...,1]-1.652-.10*np.abs(p[...,0]),.03)
def hoodf(p):
    x,y,z=p[...,0],p[...,1],p[...,2];d=ell(p,(0,1.842,-.036),(.110,.128,.140));d=smin(d,cone(p,(0,1.888,-.03),(0,1.880,.112),.074,.037),.05);d=smin(d,cone(p,(0,1.900,-.09),(.016,1.775,-.222),.068,.014),.075);d=smin(d,cone(p,(0,1.77,-.030),(0,1.650,-.012),.097,.127),.05)
    d=smin(d,ell(p,(0,1.582,-.022),(.196,.082,.162)),.055);an=np.arctan2(x,z+.03);w=vn(p,(8,8,8),2.)
    tu=np.sin(y*88+4.6*np.cos(an-.4)+3.*w);d-=.0105*np.sign(tu)*np.abs(tu)**1.2*ss(1.74,1.67,y)*ss(1.535,1.575,y);d-=.0065*np.sin(an*8+3.*w+y*9)*ss(1.64,1.55,y)
    s_=np.hypot((y-1.90)/.12,(z+.09)/.16);an2=np.arctan2(y-1.715,-(z-.045));g=np.sin(an2*9+2.6*w+3.0*vn(p,(5,5,5),9.));d-=.0092*g*np.abs(g)**.3*(.72+.28*vn(p,(6,6,6),13.))*ss(.02,.06,np.abs(x))*ss(.05,.12,np.hypot(y-1.715,z-.045))*ss(1.70,1.78,y)*ss(.07,.02,z);d-=.0040*w
    r_=hcut(p);d-=.0045*np.exp(-((r_+.008)/.0070)**2);d-=.0020*np.exp(-(x/.0035)**2)*ss(1.70,1.80,y);return d
def hood(p):
    y=p[...,1];o=hoodf(p);d=smax(o,-(o+.0105),.002);d=smax(d,hcut(p),.007)
    hem=1.545+.018*np.sin(np.arctan2(p[...,0],p[...,2])*3+1.)+.05*ss(.02,.15,p[...,2])*0;return smax(d,hem-y,.004)
field('hood',(-.25,1.50,-.25),(.25,2.03,.17),.0042,hood,HOOD);smooth_near(S.objects['hood'],lambda g:.35+.55*ss(.018,.008,abs(hcut(g))),4)
field('void',(-.10,1.62,-.13),(.10,1.95,.09),.008,lambda p:ell(p,(0,1.80,-.02),(.084,.125,.082)),PAD)
def scarff(p):
    y=p[...,1];d=smin(ell(p,(0,1.750,.010),(.062,.075,.076)),cone(p,(0,1.70,-.01),(0,1.60,-.016),.070,.082),.03);best=d
    for y0,rx_,rz_,cz,tz,tx,h,r in((1.766,.0615,.0735,.010,.10,.10,.027,.0085),(1.728,.077,.088,.010,-.22,.02,.028,.0100),(1.690,.079,.090,.002,.16,-.14,.026,.0120),(1.650,.084,.096,-.004,-.13,-.10,.026,.0135),(1.612,.088,.100,-.008,.10,-.10,.024,.0140)):
        yy=y-y0-tx*p[...,0]-tz*(p[...,2])*.6;rr=np.sqrt((p[...,0]/rx_)**2+((p[...,2]-cz)/rz_)**2);rho=(rr-1)*min(rx_,rz_);an=np.arctan2(p[...,0],p[...,2]);yy=yy+.004*np.sin(an*3+y0*50);e=np.sqrt((rho/r)**2+(yy/h)**2);b=(e-1)*r;b=b-.0022*np.sin(yy*430+2.5*np.sin(an*2+y0*90)+2*vn(p,(14,14,14),y0*7));best=smin(best,b,.0035)
    return best
field('scarf',(-.14,1.55,-.15),(.14,1.82,.14),.0040,lambda p:smax(scarff(p),1.575-p[...,1],.006),SCARF);smooth_near(S.objects['scarf'],lambda g:.45+0*g[:,0],2)
def cap2(x,y,a,b,r):
    a=V(*a);b=V(*b);d=b-a;px=x-a[0];py=y-a[1];t=np.clip((px*d[0]+py*d[1])/(d@d),0,1);return np.hypot(px-t*d[0],py-t*d[1])-r
def mask(p):
    q=ab(p);x,y,z=q[...,0],q[...,1],q[...,2];d=ell(q,(0,1.820,.012),(.0735,.104,.092));d=smin(d,ell(q,(.044,1.792,.064),(.022,.017,.022)),.022)
    d=smin(d,cone(q,(.004,1.846,.108),(.066,1.872,.066),.0095,.0065),.010);d=smin(d,cone(q,(0,1.858,.100),(0,1.790,.122),.0058,.0095),.012);d=smin(d,cone(q,(0,1.790,.122),(0,1.768,.116),.0095,.0035),.006)
    d=smax(d,-ell(q,(.036,1.820,.112),(.027,.0140,.019)),.007);d=smax(d,-np.maximum(cap2(x,y,(.0185,1.8150),(.0555,1.8300),.0046),.04-z),.0022)
    lines=[((0,1.925),(0,1.872)),((0,1.915),(.016,1.928)),((0,1.897),(.020,1.915)),((0,1.879),(.024,1.900)),((.030,1.793),(.060,1.806)),((.030,1.785),(.058,1.795)),((.034,1.778),(.054,1.784)),((.034,1.892),(.060,1.892)),((.040,1.904),(.056,1.904))]
    for a,b in lines:d=smax(d,-np.maximum(cap2(x,y,a,b,.0013),-(d+.0026)),.0011)
    inner=ell(q,(0,1.820,.004),(.066,.104,.086));low=1.766+.016*ss(.008,.026,x)-.020*ss(.040,.066,x)
    return smax(smax(smax(d,-inner,.003),low-y,.0035),.012-z,.003)
field('mask',(-.09,1.73,.0),(.09,1.95,.15),.0019,mask,BONE)
for s in(1,-1):tube('eye',np.array([(.0175,1.8148,.088),(.036,1.8222,.082),(.0565,1.8302,.066)])*V(s,1,1),[.0055,.0074,.0055],GLOW)
# braid: three strands woven over one another, from the hood's right side down the chest
bp=np.array([(-.060,1.715,.062),(-.078,1.672,.098),(-.092,1.625,.128),(-.098,1.575,.146),(-.097,1.52,.150),(-.094,1.46,.152),(-.088,1.39,.158),(-.083,1.32,.156),(-.080,1.26,.146),(-.078,1.205,.134),(-.077,1.160,.127)]);kk=np.linspace(0,1,len(bp));tt=np.linspace(0,1,110);from scipy.interpolate import CubicSpline
bc=CubicSpline(kk,bp)(tt)
for i in range(len(bc)):   # rest on the coat, never inside it
    if bc[i,1]<1.56:
        an=math.atan2(bc[i,0],bc[i,2]);h=Dr.hit(an,bc[i,1],.022);bc[i]=np.where([1,0,1],h,bc[i])
bc=gf(bc,3,axis=0,mode='nearest');tg=np.gradient(bc,axis=0);tg/=ln(tg)[:,None];out=bc*V(1,0,1);out/=ln(out)[:,None];out=out-tg*(out*tg).sum(1)[:,None];out/=ln(out)[:,None];sd=np.cross(tg,out);wdt=.0175*(1-.45*tt)
for k in range(3):
    ph=tt*2*pi*6.2+k*2*pi/3;c=bc+sd*(np.sin(ph)*wdt)[:,None]+out*(np.sin(2*ph)*wdt*.42)[:,None];t2=np.gradient(c,axis=0);t2/=ln(t2)[:,None];s2=np.cross(t2,out);s2/=ln(s2)[:,None];o2=np.cross(s2,t2);V_=[];U_=[];m_=10;r=.0122*(1-.42*tt)
    for i in range(110):
        for j in range(m_):an=2*pi*j/m_;V_.append(c[i]+s2[i]*math.cos(an)*r[i]+o2[i]*math.sin(an)*r[i]*.78);U_.append((abs(j/m_*2-1),tt[i]))
    umesh('braid%d'%k,V_,[(i*m_+j,i*m_+(j+1)%m_,(i+1)*m_+(j+1)%m_,(i+1)*m_+j) for i in range(109) for j in range(m_)]+[tuple(range(m_))[::-1],tuple(109*m_+j for j in range(m_))],U_,HAIR,1)
def tuft(u,v):a=u*2*pi;r=.0105*np.sin(np.clip(v*.86+.14,0,1)*pi)**.7*(1+.10*np.sin(a*5))+.0008;return bc[-1]+(V(0,-1,0)*.055+tg[-1]*.012)*v[...,None]+(np.cos(a)*r)[...,None]*sd[-1]+(np.sin(a)*r*.8)[...,None]*out[-1]
u_,v_=np.meshgrid(np.linspace(0,1,13)[:-1],np.linspace(0,1,9),indexing='ij');Pt=tuft(u_,v_);umesh('braidtuft',Pt.reshape(-1,3),[(i*9+j,((i+1)%12)*9+j,((i+1)%12)*9+j+1,i*9+j+1) for i in range(12) for j in range(8)],np.stack([np.abs(u_*2-1),v_],-1).reshape(-1,2),HAIR,1)
for i,m in((108,BRASS),(104,DARK),(66,BRASS)):
    r=(.0205 if i<100 else .0165);an=np.linspace(0,2*pi,25)[:-1];tube('braidring',bc[i]+np.cos(an)[:,None]*sd[i]*r*1.05+np.sin(an)[:,None]*out[i]*r*.80,.0036,m,True)
# brooch that holds the mantle
P,n=march(math.radians(30),.16);bc_=P[12]+n[12]*.030;ez=n[12];ex=np.cross(V(0,1,0),ez);ex/=ln(ex);ey=np.cross(ez,ex);disc=lambda a,r,z=0:bc_+(np.cos(a)*r)[...,None]*ex+(np.sin(a)*r)[...,None]*ey+ez*z
an=np.linspace(0,2*pi,41)[:-1];tube('brooch',disc(an,.0235),.0036,BRASS,True);shell('brooch_plate',lambda u,v:disc(u*2*pi,.023*v,0)+ez*(.004*(1-v*v)-.002)[...,None],30,5,IRON,.003,0,1,close=True)
for k in range(3):   # three crossed wing curves
    t=np.linspace(-1,1,16);r=.017;aa=k*2*pi/3+t*1.15;rr=r*(1-.62*t*t+.10*t);tube('brooch_line',disc(aa,rr,.0045),.0020*(1.1-.5*t*t),BRASS)
log('head',len(S.objects));bpy.ops.wm.save_as_mainfile(filepath='ylva.blend',compress=True);log('saved')
