import sys,time;sys.path.insert(0,'.')
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils;addon_utils.enable('cycles',default_set=True)
from core import *
T0=time.time();log=lambda *a:print('%5.1f'%(time.time()-T0),*a,flush=True)
COAT=leather((.018,.017,.018),(.13,.115,.10),.40);STRAP=leather((.030,.019,.013),(.17,.11,.07),.44,1.4);IRON=metal((.105,.108,.115),(.55,.56,.58),.36,(.10,.045,.022));BRASS=metal((.42,.27,.10),(.95,.72,.36),.30);BOOT=leather((.020,.017,.016),(.12,.10,.085),.36);BONE=bone();CLOTH=cloth((.014,.014,.016));GLOW=glow((1,.055,.004),2.6);STEEL=metal((.42,.43,.45),(.85,.86,.88),.24)
# ---------------- body ----------------
def torso(q):
    d=ell(q,(0,1.36,-.004),(.172,.21,.122));d=smin(d,ell(q,(.086,1.43,.046),(.098,.072,.072)),.035);d=smin(d,ell(q,(.112,1.40,-.052),(.092,.145,.062)),.05);d=smin(d,cone(q,(.05,1.525,-.012),(.222,1.508,-.004),.054,.070),.05);d=smin(d,cone(q,(.035,1.605,-.022),(.165,1.553,-.018),.034,.040),.04);d=smin(d,ell(q,(0,1.13,0),(.128,.15,.094)),.07);return smin(d,ell(q,(0,1.0,-.006),(.152,.11,.112)),.06)
def arm(q):
    d=cone(q,SHO,SHO+AD*.29,.068,.051);d=smin(d,ell(q,SHO+AD*.15+V(0,0,.02),(.053,.064,.046)),.03);d=smin(d,cone(q,SHO+AD*.29,SHO+AD*.37,.051,.055),.03);d=smin(d,cone(q,SHO+AD*.37,SHO+AD*.57,.055,.038),.03);return d
def leg(q):
    d=cone(q,(.093,.98,-.004),(.10,.56,.004),.100,.060);d=smin(d,ell(q,(.106,.78,.03),(.062,.15,.058)),.04);d=smin(d,cone(q,(.10,.56,.004),(.10,.10,-.008),.055,.042),.04);return smin(d,ell(q,(.10,.38,-.03),(.052,.11,.05)),.04)
body=lambda p:smin(smin(torso(ab(p)),arm(ab(p)),.045),leg(ab(p)),.03)
field('trousers',(-.25,.05,-.2),(.25,1.08,.2),.008,lambda p:smax(leg(ab(p))-.006-.0035*np.sin(p[...,1]*70+4*np.sin(p[...,0]*30))*ss(.75,.5,p[...,1]),p[...,1]-1.05,.02),CLOTH)
field('neck',(-.12,1.5,-.13),(.12,1.80,.11),.007,lambda p:cone(p,(0,1.5,-.022),(0,1.76,-.012),.074,.066)-.0025*np.sin(p[...,1]*330),CLOTH)
# ---------------- coat, upper: expanded cloth settles into folds over the body ----------------
off=.027
def upper(p):
    q=ab(p);t=(q-SHO)@AD;sl=arm(q)-off-.006*ss(.1,.45,t);d=smin(np.minimum(torso(q)-off,smin(torso(q)-off,rbox(q,(0,1.17,.002),(.088,.13,.050),.085),.06)),sl,.05);d=smax(d,1.0-p[...,1],.004)
    d=smax(d,-cone(p,(0,1.50,-.02),(0,1.8,-.02),.100,.112),.006);return smax(d,t-.50,.004)
def shellf(p):d=upper(p);return np.maximum(d,-(d+.006))
up=field('coat_upper',(-.70,.98,-.24),(.70,1.68,.24),.0135,upper,COAT)
# open the caps so it is a hollow garment
import bmesh
bm=bmesh.new();bm.from_mesh(up.data);kill=[]
for f in bm.faces:
    c=f.calc_center_median();g=V(abs(c.x),c.z,-c.y);n=V(math.copysign(1,c.x)*f.normal.x,f.normal.z,-f.normal.y)
    if (g[1]<1.004 and n[1]<-.8) or ((g-SHO)@AD>.494 and n@AD>.8) or (ln(V(g[0],0,g[2]+.02))<.112 and g[1]>1.50 and n[1]*0+(-(g[0]*n[0]+(g[2]+.02)*n[2]))>.02):kill.append(f)
bmesh.ops.delete(bm,geom=kill,context='FACES');bm.to_mesh(up.data);bm.free();up.data.update()
col=field('collide',(-.72,.05,-.25),(.72,1.66,.25),.022,lambda p:body(p)-.006,None);col.hide_render=True;mod(col,'COLLISION');col.collision.thickness_outer=.004;col.collision.cloth_friction=12
gw=up.vertex_groups.new(name='pin')
for v in up.data.vertices:
    g=V(abs(v.co.x),v.co.z,-v.co.y);t=(g-SHO)@AD;w=max(ss(1.05,1.02,g[1]),ss(.45,.49,t),ss(.135,.115,ln(V(g[0],0,g[2]+.02)))*(g[1]>1.5),.0)
    w=max(w,.10*ss(.2,.0,abs(t-.02)))
    gw.add([v.index],float(w),'REPLACE')
def sim(o,frames,mass,bend,shrink,ext=None,self_=True,q=8):
    c=o.modifiers.new('cloth','CLOTH');s=c.settings;s.quality=q;s.mass=mass;s.tension_stiffness=s.compression_stiffness=40;s.shear_stiffness=18;s.bending_stiffness=bend;s.vertex_group_mass='pin';s.pin_stiffness=4;s.shrink_min=s.shrink_max=shrink;s.air_damping=2;s.tension_damping=s.compression_damping=12
    c.collision_settings.collision_quality=3;c.collision_settings.distance_min=.004;c.collision_settings.use_self_collision=self_;c.collision_settings.self_distance_min=.003;c.point_cache.frame_end=frames;sc=bpy.context.scene
    for f in range(1,frames+1):sc.frame_set(f);(f%5==0) and log(o.name,'frame',f)
    dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();old=o.data;o.data=me;bpy.data.meshes.remove(old);sc.frame_set(1)
log('body',len(up.data.vertices))
sim(up,20,.25,1.0,-.055,self_=False,q=5);log('upper coat')
# ---------------- coat, skirt ----------------
me=up.data;co=np.array([v.co[:] for v in me.vertices]);ed=np.array([e.vertices[:] for e in me.edges]);dist=np.hypot(np.abs(co[:,0])-.205,co[:,2]-1.385);wt=ss(.15,.07,dist)[:,None]*.85+.12
for _ in range(7):
    a_=np.zeros_like(co);n_=np.zeros(len(co));np.add.at(a_,ed[:,0],co[ed[:,1]]);np.add.at(a_,ed[:,1],co[ed[:,0]]);np.add.at(n_,ed.ravel(),1);co=co+(a_/np.maximum(n_,1)[:,None]-co)*wt*.6
me.vertices.foreach_set('co',co.ravel());me.update()
nu,nv=124,56;u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');a=np.radians(-14+u*372)  # wraps past the front and overlaps
rise=ss(0,1,v)*.0;lap=.010*(u-.5);wx=.178+lap;wz=.146+lap;pl=np.sin(a*11+1.1)*.016*v**.6+np.sin(a*5)*.012*v
rx=wx+.175*v**.9+pl;rz=wz+.185*v**.9+pl;y=1.055-.835*v;P=np.stack([np.sin(a)*rx,y,np.cos(a)*rz-.006],-1)
vent=lambda i:abs(a[i,0]-math.pi)<.02
f=[(i*nv+j,(i+1)*nv+j,(i+1)*nv+j+1,i*nv+j+1) for i in range(nu-1) for j in range(nv-1)]
cut=nu//2;f=[g for k,g in enumerate(f) if not(g[0]//nv==cut and g[0]%nv>20)]
sk=obj('coat_skirt',P.reshape(-1,3),[g[::-1] for g in f],COAT);fa=np.linspace(0,2*math.pi,49)[:-1];fv=np.linspace(0,1,24);FA,FV=np.meshgrid(fa,fv,indexing='ij');lob=.010*np.sin(FA*7+.6)*FV+.012*np.sin(FA*3)*FV
fp=np.stack([np.sin(FA)*(.168+.100*FV+lob),1.045-.88*FV,np.cos(FA)*(.136+.125*FV+lob)-.006-.018*FV],-1);form=obj('form',fp.reshape(-1,3),[(i*24+j,i*24+j+1,((i+1)%48)*24+j+1,((i+1)%48)*24+j) for i in range(48) for j in range(23)],None);form.hide_render=True
fb=form.data.polygons[0];
import bmesh as _b
q=_b.new();q.from_mesh(form.data);_b.ops.recalc_face_normals(q,faces=q.faces)
if sum(f.normal.dot(f.calc_center_median()*Vector((1,1,0))) for f in q.faces)<0:_b.ops.reverse_faces(q,faces=q.faces)
q.to_mesh(form.data);q.free();mod(form,'COLLISION');form.collision.thickness_outer=.006;form.collision.cloth_friction=18
gw=sk.vertex_groups.new(name='pin')
for i in range(nu):
    for j in range(nv):gw.add([i*nv+j],1. if j<3 else 0.,'REPLACE')
bpy.ops.object.effector_add(type='WIND',location=(.3,-3,.6),rotation=(math.radians(-82),0,math.radians(8)));w=bpy.context.object;w.field.strength=2.5;w.field.noise=1.5;w.field.flow=.4
sim(sk,34,.35,1.6,-.01,q=6);bpy.data.objects.remove(w)
me=sk.data;co=np.array([v.co[:] for v in me.vertices]);ed=np.array([e.vertices[:] for e in me.edges]);wt=(ss(.62,.80,co[:,2])*ss(1.045,1.02,co[:,2])*.9+.10)[:,None]
for _ in range(16):
    a_=np.zeros_like(co);n_=np.zeros(len(co));np.add.at(a_,ed[:,0],co[ed[:,1]]);np.add.at(a_,ed[:,1],co[ed[:,0]]);np.add.at(n_,ed.ravel(),1);co=co+(a_/np.maximum(n_,1)[:,None]-co)*wt*.6
me.vertices.foreach_set('co',co.ravel());me.update();log('skirt')
for o in(up,sk):mod(o,'SOLIDIFY',thickness=.0042,offset=1);mod(o,'SUBSURF',levels=1,render_levels=2)
# piping along the skirt's front edges and hem
q=np.array([(*p.co,) for p in sk.data.vertices]).reshape(nu,nv,3);g=np.stack([q[...,0],q[...,2],-q[...,1]],-1)
for e in(g[0],g[-1],g[:,-1]):tube('piping',e,.0036,STRAP)
# ---------------- surfaces to lay trim on ----------------
from mathutils.bvhtree import BVHTree
def bvh(*os):
    vs=[];fs=[]
    for o in os:k=len(vs);vs+=[v.co.copy() for v in o.data.vertices];fs+=[[i+k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs,fs)
Tco=field('tc',(-.32,.98,-.24),(.32,1.66,.24),.012,lambda p:np.minimum(torso(ab(p))-off-.002,rbox(ab(p),(0,1.17,.002),(.088,.13,.050),.085)),None);BT=bvh(up,sk);BC=bvh(Tco);Tco.hide_render=True
def hit(ang,y,extra=0,tree=None,c=(0,0)):
    d=V(math.sin(ang),0,math.cos(ang));o=V(c[0],y,c[1])+d*.6;h=(tree or BC).ray_cast(Vector(B(o)),Vector(B(-d)));p=h[0]
    if p is None:return V(c[0],y,c[1])+d*.16
    p=V(p.x,p.z,-p.y);r=ln(p-V(c[0],y,c[1]));
    if tree is None:
        h=BT.ray_cast(Vector(B(o)),Vector(B(-d)))[0]
        if h is not None and abs(h.x)<.27:r=max(r,min(ln(V(h.x,h.z,-h.y)-V(c[0],y,c[1])),r+.02))
    return V(c[0],y,c[1])+d*(r+extra)
def strap(name,path,w,m,th=.004,n=90,trim=None,close=False,ex=.004):
    path=np.array(path,float);k=np.linspace(0,1,len(path));t=np.linspace(0,1,n);A=np.interp(t,k,path[:,0]);Y=np.interp(t,k,path[:,1])
    from scipy.ndimage import gaussian_filter1d as gf;A=gf(A,3,mode='nearest');Y=gf(Y,3,mode='nearest') if not close else Y
    C=np.array([hit(a,y,ex) for a,y in zip(A,Y)]);C=gf(C,2.2,axis=0,mode='wrap' if close else 'nearest');tg=np.gradient(C,axis=0);tg/=ln(tg)[:,None];out=C-np.stack([0*Y,Y,0*Y],-1);out[:,1]=0;out/=ln(out)[:,None];s=np.cross(tg,out);s/=ln(s)[:,None]
    P=np.stack([C+s*x*w/2 for x in np.linspace(-1,1,5)],1);
    def fn(u,v):return P
    shell(name,fn,n,5,m,th,.0012,1,trim,.0026,'ab',close=close);return C,s,out
pi=math.pi
strap('belt',[(x,1.045+.006*math.cos(x)) for x in np.linspace(0,2*pi,121)[:-1]],.062,STRAP,.006,120,close=True,ex=.007)
C,_,_=strap('belt2',[(x,1.000-.034*math.cos(x-.9)) for x in np.linspace(0,2*pi,121)[:-1]],.034,STRAP,.005,120,close=True,ex=.016)
strap('sash',[(-.72,1.515),(-.45,1.40),(0,1.255),(.55,1.12),(.85,1.065)],.040,STRAP,.005,80,ex=.006);strap('sashb',[(-.72,1.515),(-1.2,1.55),(-2.2,1.46),(-2.9,1.33),(-3.7,1.18),(-4.6,1.08)],.040,STRAP,.005,90,ex=.006)
# front closure: overlapping panel edge with iron toggles
edge=[(.62,1.50),(.52,1.42),(.42,1.30),(.33,1.18),(.26,1.075)];C,s,out=strap('placket',edge,.030,COAT,.005,70,ex=.005);tube('placket_pipe',C+s*.0155+out*.002,.0030,STRAP);tube('placket_pipe',C-s*.0155+out*.002,.0024,STRAP)
for k in(10,24,38,52,64):
    c=C[k]+out[k]*.007;h=s[k]*V(1,1,1);tube('toggle',[c-h*.030,c-h*.024,c+h*.024,c+h*.030],[.0045,.0068,.0068,.0045],IRON);
    for z in(-.018,.018):tube('loop',[c+h*z-out[k]*.006,c+h*z+out[k]*.0085,c+h*z-out[k]*.004+V(0,.006,0)],.0022,BRASS)
# buckle: iron ring with a woven knot
c=hit(0,1.045,.018);r=lambda a,q:np.stack([c[0]+np.sin(a)*q,c[1]+np.cos(a)*q,c[2]+0*a],-1);a_=np.linspace(0,2*pi,49)[:-1];tube('buckle',r(a_,.043),.0062,IRON,True);tube('buckle_b',r(a_,.0345),.0022,BRASS,True)
kn=np.linspace(0,2*pi,121)[:-1];tube('knot',np.stack([c[0]+.0105*(np.sin(kn)+2*np.sin(2*kn)),c[1]+.0105*(np.cos(kn)-2*np.cos(2*kn)),c[2]+.002-.0035*np.sin(3*kn)],-1),.0040,BRASS,True)
P=lambda u,v:np.stack([c[0]+np.sin(u*2*pi)*.040*v,c[1]+np.cos(u*2*pi)*.040*v,c[2]-.006+.002*(1-v)],-1);shell('buckle_plate',P,40,5,IRON,.004,0,1,close=True)
log('straps')
# ---------------- collar ----------------
def collar(u,v):
    a=np.radians(24+u*312);back=.5-.5*np.cos(a);h=.098+.085*back;r=.108+.012*v+.020*v*v*(1-back);y0=1.552+.018*back-.022*(1-back);fl=.030*ss(.16,0,np.minimum(u,1-u))*v
    return np.stack([np.sin(a)*(r+fl)*1.06,y0+h*v+.012*np.sin(a*1)*0,-.018+np.cos(a)*(r+fl*.3)],-1)
shell('collar',collar,90,12,COAT,.0065,.002,1,STRAP,.0034,'bcd')
def gor(u,v):a=np.radians(-125+u*250);r=.118+.052*v**1.3;return np.stack([np.sin(a)*r*(1.08+.25*v),1.590-.085*v-.012*np.cos(a)*v,-.014+np.cos(a)*r*.98],-1)
shell('gorget',lambda u,v:gor(u,v)*V(1,1,1),70,10,IRON,.005,.0016,1,BRASS,.0034,'ab')
# ---------------- plates around a limb axis ----------------
def lame(c,ax,upv,t0,t1,r0,r1,p0,p1,bulge=0,dip=0,sq=1.):
    zz=np.cross(ax,upv)
    def fn(u,v):
        a=np.radians(p0+(p1-p0)*u);t=t0+(t1-t0)*v+dip*np.cos(a)*v;r=r0+(r1-r0)*v+bulge*np.sin(v*pi);return c+t[...,None]*ax+(np.cos(a)*r)[...,None]*upv+(np.sin(a)*r*sq)[...,None]*zz
    return fn
def both(name,fn,*k,**q):shell(name,fn,*k,mirror=True,**q)
# left shoulder: heavy layered plates; right: a single slim plate
for k in range(5):shell('pauldron%d'%k,lame(SHO+V(-.004,.006,0),AD,UP,-.035+.036*k,.022+.036*k,.092-.0035*k,.108-.0045*k,-88+k*3,88-k*3,.004,.010),44,8,IRON,.0045,.0014,1,BRASS if k in(0,4) else IRON,.0030,'b')
def cap(u,v):a=u*2*pi;b=v*pi*.46;d=(np.cos(b))[...,None]*(UP*.86-AD*.50)+(np.sin(b)*np.cos(a))[...,None]*(AD*.86+UP*.50)+(np.sin(b)*np.sin(a))[...,None]*V(0,0,1);return SHO+V(-.012,.004,0)+d*(.100+.004*np.cos(a*6)*np.sin(b)**4)[...,None]
shell('paul_cap',cap,60,10,IRON,.0045,.0014,1,BRASS,.0034,'b',close=True)
for k in range(2):
    fn=lame(SHO+V(-.012,-.010,0),AD,UP,-.03+.045*k,.052+.045*k,.088-.004*k,.093-.005*k,-70+k*6,70-k*6,.003,.012);g=(lambda F:lambda u,v:F(u,v)[::-1]*V(-1,1,1))(fn);shell('slim%d'%k,g,40,8,IRON,.004,.0014,1,BRASS if k else None,.0026,'b')
# forearms: fitted guards with straps, and a flared coat cuff
AX=AD;both('bracer',lame(SHO,AX,UP,.365,.545,.070,.052,-128,128,.004,-.012),56,14,IRON,.004,.0014,1,BRASS,.0030,'ab');both('bracer_ridge',lame(SHO,AX,UP,.375,.535,.0765,.0575,-16,16,.003,-.010),10,12,IRON,.005,.0020,1)
for t in(.395,.455,.512):
    a_=np.linspace(0,2*pi,41)[:-1];r=.0745-(t-.365)*.10+.003
    for s in(1,-1):tube('bstrap',(SHO+AD*t+np.cos(a_)[:,None]*UP*r+np.sin(a_)[:,None]*V(0,0,r))*V(s,1,1),.0048,STRAP,True)
# ---------------- gloved fists, modelled hanging and turned onto the arm ----------------
R=np.stack([UP,-AD,V(0,0,1)])  # bind frame (x,y,z) -> raised
def hand(p):
    q=p*V(1,1,1);q=(q-SHO)@R.T+V(.232,1.51,0);P=lambda a,y,z:(.232+a,y,z);d=ell(q,P(.010,.925,.001),(.031,.050,.052));d=smin(d,rbox(q,P(.016,.918,.001),(.008,.020,.032),.014),.014);
    for k in range(4):z=.0355-k*.0228;L=(0,.004,.002,-.006)[k];d=smin(d,cone(q,P(.024,.906,z),P(.026,.874-L,z),.0128,.0118),.0065);d=smin(d,cone(q,P(.026,.874-L,z),P(-.010,.862-L,z),.0118,.0108),.0065);d=smin(d,cone(q,P(-.010,.862-L,z),P(-.020,.886,z),.0105,.0095),.004)
    d=smin(d,cone(q,P(-.006,.938,.042),P(-.026,.905,.036),.0135,.0105),.006);d=smin(d,cone(q,P(-.026,.905,.036),P(-.030,.880,.018),.0105,.0095),.004);return smin(d,cone(q,P(0,.945,0),P(0,.99,0),.030,.037),.02)
h0=SHO+AD*.62;field('glove',h0-V(.12,.12,.09),h0+V(.12,.12,.09),.0042,hand,STRAP,True)
K=(V(.232+.034,.915,0)-V(.232,1.51,0))@R+SHO
for s in(1,-1):
    for z in(.0355,.0127,-.0101,-.0329):
        c=((V(.262,.908,z)-V(.232,1.51,0))@R+SHO)*V(s,1,1);bpy.ops.mesh.primitive_uv_sphere_add(radius=.0095,location=B(c),segments=16,ring_count=10);o=bpy.context.object;o.data.materials.append(IRON);bpy.ops.object.shade_smooth()
# ---------------- boots ----------------
def boot(p):
    q=ab(p);d=cone(q,(.10,.50,.002),(.10,.12,-.008),.068,.054);d=smin(d,ell(q,(.10,.38,-.03),(.060,.12,.058)),.03);d-=.004*np.sin(q[...,1]*62+3*np.sin(q[...,2]*28))*ss(.34,.10,q[...,1])*ss(.05,.12,q[...,1]);f=smin(ell(q,(.104,.058,.065),(.052,.050,.122)),ell(q,(.10,.085,-.02),(.050,.075,.064)),.04);d=smin(d,f,.03);d=smax(d,q[...,1]-.50,.006);sole=rbox(q,(.103,.012,.040),(.040,.008,.128),.010);sole=smax(sole,ell(q,(.103,.0,.040),(.062,.4,.150)),.006);heel=rbox(q,(.10,.014,-.045),(.036,.014,.030),.008);return np.minimum(smax(d,.010-q[...,1],.004),np.minimum(sole,heel))
field('boots',(-.2,-.02,-.14),(.2,.53,.24),.0058,boot,BOOT)
G=lambda y:V(.10,y,-.002);Y=V(0,-1,0);both('greave',lame(V(.10,.545,-.006),Y,V(0,0,1),.03,.33,.078,.066,-78,78,.004,-.02),44,16,IRON,.0045,.0015,1,BRASS,.0032,'o');both('knee',lame(V(.10,.60,-.004),Y,V(0,0,1),-.02,.085,.072,.082,-66,66,.012,.022),36,10,IRON,.0045,.0015,1,BRASS,.0030,'ab')
for y in(.42,.32,.235):
    a_=np.linspace(0,2*pi,41)[:-1];r=.070+(y-.2)*.05
    for s in(1,-1):tube('bootstrap',np.stack([s*(.10+np.sin(a_)*r),y+0*a_,-.012+np.cos(a_)*(r+.012)],-1),.0052,STRAP,True)
log('armour')
# ---------------- head: close iron helm and a smooth carved mask ----------------
def helm(p):
    q=ab(p);d=ell(q,(0,1.838,-.020),(.098,.114,.122));d=smin(d,ell(q,(0,1.76,-.035),(.090,.10,.092)),.05);d-=.009*np.exp(-(q[...,0]/.010)**2)*ss(1.80,1.86,q[...,1]);d-=.0035*np.exp(-((q[...,1]-1.862-.10*(q[...,2]+.02)**1)/.007)**2);d=smax(d,1.700-.25*(q[...,2]+.02)-q[...,1],.006);return smax(d,q[...,2]-.066+.35*np.maximum(q[...,1]-1.86,0),.006)
field('helm',(-.13,1.62,-.18),(.13,2.0,.13),.0040,helm,IRON)
def cap2(x,y,a,b,r):
    a=V(*a);b=V(*b);d=b-a;px=x-a[0];py=y-a[1];t=np.clip((px*d[0]+py*d[1])/(d@d),0,1);return np.hypot(px-t*d[0],py-t*d[1])-r
def mask(p):
    q=ab(p);x,y,z=q[...,0],q[...,1],q[...,2];d=ell(q,(0,1.812,.018),(.080,.118,.088));d=smin(d,ell(q,(0,1.742,.036),(.057,.056,.060)),.030);d=smin(d,cone(q,(0,1.728,.074),(0,1.706,.076),.024,.017),.028);d=smin(d,ell(q,(.050,1.782,.060),(.022,.022,.024)),.026)
    d=smin(d,cone(q,(.002,1.842,.106),(.064,1.866,.072),.0105,.0075),.010);d=smin(d,cone(q,(0,1.848,.100),(0,1.782,.115),.0060,.0090),.012)
    d=smax(d,-(ell(q,(.036,1.818,.112),(.026,.0125,.020))),.008)
    d=smax(d,-np.maximum(cap2(x,y,(.019,1.8155),(.055,1.8270),.0036),.04-z),.0024)
    d=smax(d,-np.maximum(cap2(x,y,(.036,1.803),(.041,1.722),.0013),ell(q,(0,1.812,.018),(.2,.2,.2))*0-(d+.0028)),.0012)
    for k in range(4):d=smax(d,-np.maximum(cap2(x,y,(.006+.0125*k,1.748+.0015*k),(.006+.0125*k,1.720+.004*k),.0021),.045-z),.0016)   # breathing slits, cut right through
    for a,b in(((0,1.915),(0,1.868)),((0,1.905),(.015,1.920)),((0,1.889),(.015,1.904))):d=smax(d,-np.maximum(cap2(x,y,a,b,.0014),-(d+.0028)),.0012)
    inner=smin(ell(q,(0,1.812,.006),(.070,.108,.082)),ell(q,(0,1.742,.028),(.048,.048,.052)),.03);return smax(smax(d,-inner,.003),.016-z+.10*np.abs(y-1.81),.004)
field('mask',(-.10,1.66,.0),(.10,1.96,.15),.0020,mask,BONE)
ed=[];
for s in(1,-1):
    for y,z in((1.845,.040),(1.765,.036)):c=V(s*(.081 if y>1.8 else .077),y,z);bpy.ops.mesh.primitive_uv_sphere_add(radius=.0062,location=B(c),segments=14,ring_count=8);o=bpy.context.object;o.data.materials.append(BRASS);bpy.ops.object.shade_smooth()
    tube('eye',np.array([(.018,1.8152,.084),(.036,1.8208,.080),(.055,1.8268,.066)])*V(s,1,1),[.0045,.0062,.0045],GLOW)
field('void',(-.09,1.68,-.03),(.09,1.93,.10),.007,lambda p:ell(p,(0,1.80,.0),(.062,.110,.070)),CLOTH)
for k in ():
    def ng(u,v,k=k):a=np.radians(108+u*144);r=.086+.004*k+.010*v;return np.stack([np.sin(a)*r,1.735-.030*k-.036*v,-.026+np.cos(a)*r*1.02],-1)
    shell('neck%d'%k,ng,40,6,IRON,.004,.0012,1,BRASS if k==2 else None,.0026,'b')
# sword, carried in the right hand (hanging frame, turned with the arm)
def rf(q):q=np.asarray(q,float);return (((q-V(.232,1.51,0))@R)+SHO)*V(-1,1,1)
bl=[];L=1.02
for t in np.linspace(0,1,40):
    w=(.0215-.006*t)*(1 if t<.93 else max(.02,(1-t)/.07));th=.0042*(1-.5*t);z=.075+L*t
    bl+=[(.250,.892+w,z),(.250+th,.892,z),(.250,.892-w,z),(.250-th,.892,z)]
F=[(4*i+k,4*i+(k+1)%4,4*i+4+(k+1)%4,4*i+4+k) for i in range(39) for k in range(4)];o=obj('blade',rf(bl),F,STEEL,False)
tube('grip',rf([(.250,.892,-.13),(.250,.892,0),(.250,.892,.062)]),[.0135,.0150,.0140],STRAP);tube('guard',rf([(.250,.815,.082),(.250,.850,.070),(.250,.892,.066),(.250,.934,.070),(.250,.969,.082)]),[.006,.0085,.0095,.0085,.006],IRON);tube('pommel',rf([(.250,.892,-.158),(.250,.892,-.150),(.250,.892,-.132)]),[.010,.019,.015],BRASS)
log('head',len(bpy.data.objects));bpy.ops.wm.save_as_mainfile(filepath='warden.blend',compress=True)
