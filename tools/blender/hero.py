import sys;sys.path.insert(0,'.')
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import addon_utils;addon_utils.enable('cycles',default_set=True)
from garment import *
import core,herohead as hh
T0=time.time();log=lambda *a:print('%5.1f'%(time.time()-T0),*a,flush=True);pi=math.pi
SHO=V(.200,1.494,-.02)
COAT=leather((.0125,.0120,.0125),(.085,.080,.075),.34);LAP=leather((.016,.015,.015),(.10,.09,.08),.30,.8);STRAP=leather((.026,.017,.012),(.16,.11,.07),.42,1.4);BOOT=leather((.014,.013,.013),(.10,.09,.08),.30);SHIRT=cloth((.012,.012,.014));CLOTH=cloth((.011,.011,.012));IRON=metal((.11,.112,.12),(.55,.56,.58),.32);BRASS=metal((.50,.34,.13),(1.,.78,.42),.26)
v,_=hh.L[0];sk=v['c'][v['c'][:,3]==1][:,:3].mean(0)/255;SKC=tuple((sk**2.2).tolist());print('skin',sk)
def skf(nt,b):n=N(nt);n.l(n.mix(n.ramp(n.noise(30,8),.3,.7),(*[x*.80 for x in SKC],1),(*[min(1,x*1.12) for x in SKC],1)),b.inputs['Base Color']);b.inputs['Roughness'].default_value=.48;b.inputs['Subsurface Weight'].default_value=.15;b.inputs['Subsurface Radius'].default_value=(.008,.003,.0015);n.l(n.bump(n.noise(420,4),.12,.0005,n.bump(n.noise(70,5),.15,.0012)),b.inputs['Normal'])
SKIN=mat('skin',skf)
def torso(q):
    d=ell(q,(0,1.345,-.010),(.150,.20,.106));d=smin(d,ell(q,(.076,1.405,.030),(.086,.066,.066)),.035);d=smin(d,ell(q,(.098,1.385,-.055),(.078,.14,.054)),.05);d=smin(d,cone(q,(.045,1.512,-.022),(.194,1.492,-.020),.048,.060),.05);d=smin(d,cone(q,(.030,1.585,-.024),(.140,1.530,-.022),.032,.036),.045);d=smin(d,ell(q,(0,1.13,-.004),(.120,.15,.084)),.07);return smin(d,ell(q,(0,1.0,-.010),(.140,.11,.100)),.06)
def arm(q):
    d=cone(q,SHO,SHO+AD*.276,.060,.046);d=smin(d,ell(q,SHO+AD*.14+V(0,0,.016),(.048,.060,.042)),.03);d=smin(d,cone(q,SHO+AD*.276,SHO+AD*.35,.046,.049),.03);return smin(d,cone(q,SHO+AD*.35,SHO+AD*.58,.049,.032),.03)
def leg(q):
    d=cone(q,(.088,.98,-.010),(.100,.55,.002),.090,.056);d=smin(d,ell(q,(.100,.78,.02),(.056,.15,.054)),.04);d=smin(d,cone(q,(.100,.55,.002),(.10,.10,-.008),.052,.040),.04);return smin(d,ell(q,(.10,.38,-.03),(.050,.11,.048)),.04)
body=lambda p:smin(smin(torso(ab(p)),arm(ab(p)),.045),leg(ab(p)),.03)
field('shirt',(-.24,.96,-.20),(.24,1.62,.20),.0075,lambda p:smax(smax(smin(torso(ab(p)),cone(p,(0,1.48,-.020),(0,1.60,-.002),.074,.069),.03)-.005-.0022*np.sin(p[...,1]*46+5*np.sin(p[...,0]*17))*ss(1.30,1.08,p[...,1]),np.maximum(ab(p)[...,0]-.125,np.minimum(-.035-p[...,2],1.50-p[...,1])),.01),p[...,1]-1.592,.004),SHIRT)
tube('shirt_hem',np.stack([np.sin(np.linspace(0,2*pi,41)[:-1])*.0745,1.590+0*np.linspace(0,1,40),-.004+np.cos(np.linspace(0,2*pi,41)[:-1])*.0745],-1),.0046,SHIRT,True)
field('trousers',(-.23,.05,-.2),(.23,1.06,.2),.008,lambda p:smax(leg(ab(p))-.007-.0035*np.sin(p[...,1]*70+4*np.sin(p[...,0]*30))*ss(.75,.5,p[...,1]),p[...,1]-1.03,.02),CLOTH)
# ---------------- coat, upper ----------------
off=.021
def upper(p):
    q=ab(p);t=(q-SHO)@AD;sl=arm(q)-.0125-.0125*ss(.1,.45,t);d=smin(smin(torso(q)-off,rbox(q,(0,1.17,-.004),(.070,.13,.036),.085),.05),sl,.030);d=d+(.0030*np.sin(q[...,1]*95+3.2*np.sin(q[...,0]*21+1)+2*np.sin(p[...,2]*17))*np.exp(-((q[...,1]-1.115)/.055)**2))*ss(.14,.0,t);d=smax(d,1.0-p[...,1],.004);d=smax(d,-cone(p,(0,1.605,-.02),(0,1.8,-.02),.098,.104),.006);return smax(d,t-.545,.004)
up=field('coat_upper',(-.66,.98,-.24),(.66,1.64,.24),.0130,upper,COAT)
wedge=lambda y:np.interp(y,[1.0,1.06,1.30,1.46,1.54],[.034,.034,.060,.082,.10])
cut(up,lambda c,n:(c[1]<1.004 and n[1]<-.8) or ((V(abs(c[0]),c[1],c[2])-SHO)@AD>.539 and V(math.copysign(1,c[0])*n[0],n[1],n[2])@AD>.8) or abs(math.hypot(c[0],min(0,c[1]-1.605),c[2]+.02)-.099)<.0065 or (abs(c[0])<wedge(c[1]) and c[2]>.02))
col=field('collide',(-.66,.05,-.25),(.66,1.66,.25),.020,lambda p:body(p)-.007,None);collider(col,.004,12)
def pins(p):
    g=ab(p);t=(g-SHO)@AD;w=np.maximum.reduce([ss(1.05,1.02,g[:,1]),ss(.49,.53,t),ss(.130,.112,np.hypot(g[:,0],g[:,2]+.02))*(g[:,1]>1.48),ss(.030,.006,np.abs(g[:,0]-wedge(g[:,1])))*(g[:,2]>.02)*(g[:,0]<.13),1.*ss(.13,.04,t)]);return w
pin(up,pins);sim(up,20,.25,1.,-.050,False,5);log('fit',body(np.array([[v.co.x,v.co.z,-v.co.y] for v in up.data.vertices])).min());smooth_near(up,lambda g:ss(.15,.07,np.hypot(np.abs(g[:,0])-.178,g[:,1]-1.375))*.85+.12);push_out(up,lambda p:body(p),.0095,2,1);cut(up,lambda c,n:abs(c[0])<wedge(c[1])-.010 and c[2]>.0);log('upper')
# ---------------- skirt: open at the front, split at the back ----------------
nu,nv=128,58;u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');A0,A1=16,344;a=np.radians(A0+u*(A1-A0));pl=np.sin(a*11+1.1)*.015*v**.6+np.sin(a*5)*.012*v;rx=.168+.165*v**.9+pl;rz=.132+.185*v**.9+pl;y=1.055-.855*v;P=np.stack([np.sin(a)*rx,y,np.cos(a)*rz-.008-.02*v],-1)
f=[(i*nv+j,(i+1)*nv+j,(i+1)*nv+j+1,i*nv+j+1) for i in range(nu-1) for j in range(nv-1) if not(i==nu//2 and j>20)]
sk=obj('coat_skirt',P.reshape(-1,3),[g[::-1] for g in f],COAT);pin(sk,lambda g:(g[:,1]>1.055-.855*2.6/57)*1.)
dressform(.158,.122,.262,.262,1.045,.155,-.035,.013)
bpy.ops.object.effector_add(type='WIND',location=(.3,-3,.6),rotation=(math.radians(-82),0,math.radians(8)));w=bpy.context.object;w.field.strength=2.5;w.field.noise=1.5;sim(sk,34,.35,1.6,-.01,q=6);bpy.data.objects.remove(w);smooth_near(sk,lambda g:ss(.62,.80,g[:,1])*ss(1.045,1.02,g[:,1])*.9+.10,16);log('skirt')
for o in(up,sk):mod(o,'SOLIDIFY',thickness=.004,offset=1);mod(o,'SUBSURF',levels=1,render_levels=2)
q=np.array([(*p.co,) for p in sk.data.vertices]).reshape(nu,nv,3);g=np.stack([q[...,0],q[...,2],-q[...,1]],-1)
for e in(g[0],g[-1],g[:,-1]):tube('piping',e,.0030,LAP)
Tc=field('tc',(-.30,.98,-.24),(.30,1.64,.24),.012,lambda p:np.minimum(torso(ab(p))-off-.002,rbox(ab(p),(0,1.17,-.004),(.070,.13,.036),.085)),None);Tc.hide_render=True;D=Drape(bvh(Tc),bvh(up),.22,.018)
Ts=field('ts',(-.24,.96,-.20),(.24,1.62,.20),.012,lambda p:torso(ab(p))-.007,None);Ts.hide_render=True;DS=Drape(bvh(Ts))
# ---------------- lapels and turned collar ----------------
for s in(1,-1):
    Y=np.linspace(1.045,1.500,46);wd=np.interp(Y,[1.045,1.12,1.26,1.375,1.392,1.44,1.50],[.012,.026,.056,.088,.066,.052,.040]);nvv=9;P=np.zeros((46,nvv,3))
    for i,yy in enumerate(Y):
        x0=wedge(yy)-.006
        for j in range(nvv):
            t=j/(nvv-1);x=x0+wd[i]*t;yj=yy+.020*t*ss(1.30,1.375,yy)*(yy<1.385)-.004*t;z=.12
            for _ in range(5):a_=math.atan2(x,z);h=D.hit(a_,yj,.0065+.007*math.sin(pi*min(1,t*1.15))*(1-t)+.0015);z=h[2]
            P[i,j]=(x*s,yj,z)
    P=gf(P,1.2,axis=0,mode='nearest');shell('lapel',(lambda q:lambda u,v:q)(P if s>0 else P[::-1]),46,nvv,LAP,.0042,.0014,1,LAP,.0026,'b')
def turn(u,v):
    a=np.radians(38+u*284);bk=.5-.5*np.cos(a);pr=np.interp(v,[0,.30,.46,.60,1.],[0,1,2,3,4]);r=np.interp(pr,[0,1,2,3,4],[.092,.093,.100,.108,.140]);yy=np.interp(pr,[0,1,2,3,4],[0,.050,.060,.052,.006]);fr=ss(.12,0,np.minimum(u,1-u));return np.stack([np.sin(a)*(r+.004*fr*v),1.538+.016*bk+yy*(1-.25*fr)-.030*fr*v,-.018+np.cos(a)*(r*1.02)+.004*fr],-1)
shell('turncollar',turn,84,14,LAP,.0050,.0016,1,LAP,.0028,'bcd')
# ---------------- shirt harness, belt, knot buckle ----------------
DS.strap('belt',[(x,1.030) for x in np.linspace(0,2*pi,121)[:-1]],.048,STRAP,.005,120,close=True,ex=.006)
for s in(1,-1):DS.strap('harness',[(s*.62,1.49),(s*.60,1.38),(s*.62,1.25),(s*.70,1.10)],.026,STRAP,.0042,60,ex=.004)
DS.strap('harness',[(-.60,1.330),(-.2,1.318),(.2,1.318),(.60,1.330)],.022,STRAP,.0042,40,ex=.0045)
c=DS.hit(0,1.030,.015);knot(c,.034,IRON,BRASS,'buckle');c=DS.hit(0,1.318,.010);knot(c,.015,IRON,BRASS,'clasp')
h=D.hit(math.radians(37),1.405,.026);knot(h,.0135,BRASS,BRASS,'pin')
D.strap('halfbelt',[(pi-.75,1.075),(pi,1.068),(pi+.75,1.075)],.040,LAP,.005,40,ex=.010)
for s in(1,-1):
    h=D.hit(pi+s*.60,1.074,.018);bpy.ops.mesh.primitive_uv_sphere_add(radius=.0095,location=B(h),segments=16,ring_count=8);o=bpy.context.object;o.name='button';o.scale=(1,.5,1);o.data.materials.append(BRASS);bpy.ops.object.shade_smooth()
# ---------------- sleeves: shoulder yoke, forearm guard, turned cuffs ----------------
def lame(c,ax,upv,t0,t1,r0,r1,p0,p1,bulge=0,dip=0):
    zz=np.cross(ax,upv)
    def fn(u,v):a=np.radians(p0+(p1-p0)*u);t=t0+(t1-t0)*v+dip*np.cos(a)*v;r=r0+(r1-r0)*v+bulge*np.sin(v*pi);return c+t[...,None]*ax+(np.cos(a)*r)[...,None]*upv+(np.sin(a)*r)[...,None]*zz
    return fn
for k in ():shell('yoke%d'%k,lame(SHO+V(-.010,-.006,0),AD,UP,-.030+.030*k,.014+.030*k,.0765-.002*k,.0830-.0035*k,-84+k*8,84-k*8,.003,.012),44,8,LAP,.0046,.0015,1,BRASS if k==2 else STRAP,.0024,'b',mirror=True)
shell('cuff',lame(SHO,AD,UP,.455,.560,.0625,.0655,0,360,.002,-.006),60,8,LAP,.0045,.0015,1,BRASS,.0026,'a',mirror=True,close=True)
for t in(.485,.52):
    for s in(1,-1):tube('cuffband',ringpts(SHO+AD*t,AD,UP,(.0690 if t<.5 else .0700))*V(s,1,1),.0030,BRASS,True)
# ---------------- hands: skin fingers, fingerless gloves ----------------
R=np.stack([UP,-AD,V(0,0,1)]);W=V(.200,.923,-.02)
def hq(p):return (p-SHO)@R.T+SHO-W        # wrist-centred, hanging frame: x outwards, y up, z forward
FZ=(.0335,.0115,-.0105,-.0315);LEN=(.0,.0045,.0025,-.006)
def fingers(q):
    d=np.full(q.shape[:-1],9.)
    for k,z in enumerate(FZ):
        L=LEN[k];a=(.012,-.052,z);b=(.0265,-.074-L*.5,z*1.03);c_=(.013,-.0925-L,z*1.02);e=(-.009,-.088-L*.8,z*.98);g=(-.0165,-.0705-L*.3,z*.95);r=(1.,1.04,1.,.88)[k]
        f=cone(q,a,b,.0108*r,.0100*r);f=smin(f,cone(q,b,c_,.0099*r,.0092*r),.003);f=smin(f,cone(q,c_,e,.0091*r,.0082*r),.003);f=smin(f,cone(q,e,g,.0081*r,.0068*r),.003);f=smin(f,ell(q,(.0285,-.073-L*.5,z*1.03),(.0082,.0088,.0088)),.004);d=smin(d,f,.0022)
    th=cone(q,(-.004,-.022,.026),(-.016,-.046,.040),.0150,.0125);th=smin(th,cone(q,(-.016,-.046,.040),(-.026,-.066,.030),.0118,.0100),.004);th=smin(th,cone(q,(-.026,-.066,.030),(-.027,-.080,.014),.0098,.0076),.004);return smin(d,th,.004)
def palm(q):d=ell(q,(.006,-.036,.001),(.0205,.038,.043));d=smin(d,rbox(q,(.008,-.046,.001),(.004,.012,.026),.011),.014);d=smin(d,cone(q,(0,-.012,0),(0,.05,0),.0265,.031),.018);d=smin(d,ell(q,(-.006,-.038,.026),(.016,.026,.018)),.012);return d
full=lambda q:smin(palm(q),fingers(q),.007);h0=SHO+AD*.635;lo,hi=h0-V(.11,.11,.08),h0+V(.11,.11,.08)
field('hand',lo,hi,.0033,lambda p:full(hq(p)),SKIN,True)
def glove(p):q=hq(p);d=full(q)-.0024;d=smax(d,-(q[...,1]+.0605+.10*np.maximum(q[...,0],0)*0),.0016);d=smax(d,-(.013-np.hypot(q[...,2]-.034,(q[...,1]+.060)*1.)),.002);return smax(d,-(full(q)+.002),.001)
field('glove',lo,hi,.0033,glove,STRAP,True)
for s in(1,-1):
    for k,z in enumerate(FZ):
        c=((V(.0305,-.050,z*.95)+W-SHO)@R+SHO)*V(s,1,1);bpy.ops.mesh.primitive_uv_sphere_add(radius=.0048,location=B(c),segments=10,ring_count=6);o=bpy.context.object;o.name='stud';o.data.materials.append(BRASS);bpy.ops.object.shade_smooth()
# ---------------- boots ----------------
def boot(p):
    q=ab(p);d=cone(q,(.10,.49,.002),(.10,.12,-.008),.0635,.051);d=smin(d,ell(q,(.10,.38,-.03),(.057,.12,.055)),.03);d-=.0035*np.sin(q[...,1]*62+3*np.sin(q[...,2]*28))*ss(.36,.10,q[...,1])*ss(.05,.12,q[...,1]);f=smin(ell(q,(.103,.056,.062),(.048,.046,.118)),ell(q,(.10,.085,-.02),(.047,.072,.061)),.04);d=smin(d,f,.03);d=smax(d,q[...,1]-.49,.006);sole=smax(rbox(q,(.102,.012,.038),(.036,.008,.124),.010),ell(q,(.102,.0,.038),(.058,.4,.146)),.006);heel=rbox(q,(.10,.016,-.045),(.032,.016,.028),.008);return np.minimum(smax(d,.012-q[...,1],.004),np.minimum(sole,heel))
field('boots',(-.2,-.02,-.14),(.2,.52,.24),.0056,boot,BOOT)
for y_ in(.43,.345,.26,.175):
    a_=np.linspace(0,2*pi,41)[:-1];r=.0625+max(0,y_-.2)*.05
    for s in(1,-1):
        tube('bootstrap',np.stack([s*(.10+np.sin(a_)*r),y_+0*a_,-.011+np.cos(a_)*(r+.010)],-1),.0055,STRAP,True);bpy.ops.mesh.primitive_cube_add(size=1,location=B(V(s*(.10+r+.004),y_,-.008)));o=bpy.context.object;o.name='bootbuckle';o.scale=(.005,.020,.018);o.data.materials.append(IRON);mod(o,'BEVEL',width=.002,segments=2)
# ---------------- the approved head, untouched ----------------
from PIL import Image
t=hh.tail;fuv=np.frombuffer(t,'<f4',8).reshape(2,4);pal=np.frombuffer(t,np.uint8,768,32).reshape(256,3);ix=np.frombuffer(t,np.uint8,512*640,800).reshape(640,512);Image.fromarray(pal[ix]).save('facetex.png')
vh,ih=hh.L[0];Ph=vh['p'][:,:3]*2.2/32767;mh=vh['c'][:,3];keep=(mh==7)|(mh==8)|(mh==11)|((mh==2)&(Ph[:,1]>1.62));fk=keep[ih].all(1);use=np.unique(ih[fk]);rm=-np.ones(len(vh),int);rm[use]=np.arange(len(use))
def hm(nt,b):
    n=N(nt);vc=n.n('ShaderNodeVertexColor',layer_name='c');g=n.n('ShaderNodeGamma',i_Gamma=2.2);nt.links.new(vc.outputs[0],g.inputs[0]);im=n.n('ShaderNodeTexImage');im.image=bpy.data.images.load('//facetex.png' if 0 else __import__('os').path.abspath('facetex.png'));im.extension='EXTEND';uvn=n.n('ShaderNodeUVMap',uv_map='uv');nt.links.new(uvn.outputs[0],im.inputs[0]);w=n.n('ShaderNodeVertexColor',layer_name='w');s=n.n('ShaderNodeSeparateColor');nt.links.new(w.outputs[0],s.inputs[0]);nt.links.new(n.mix(s.outputs[0],g.outputs[0],im.outputs[0]),b.inputs['Base Color']);nt.links.new(s.outputs[1],b.inputs['Metallic']);nt.links.new(s.outputs[2],b.inputs['Roughness'])
HM=mat('head',hm);ho=obj('headkeep',Ph[use],rm[ih[fk]],HM);me=ho.data;ca=me.color_attributes.new('c','FLOAT_COLOR','POINT');wa=me.color_attributes.new('w','FLOAT_COLOR','POINT');cc=np.c_[vh['c'][use][:,:3]/255.,np.ones(len(use))];cc[mh[use]==8]=(.02,.025,.025,1);ca.data.foreach_set('color',cc.ravel());m_=mh[use];ww=np.c_[np.where(m_==11,np.clip(vh['i'][use][:,3]/40,0,1),0),(m_==2)*1.,np.select([m_==8,m_==7,m_==2],[.06,.55,.25],.5),np.ones(len(use))];wa.data.foreach_set('color',ww.ravel());uvl=me.uv_layers.new(name='uv');li=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',li);p4=np.c_[Ph[use],np.ones(len(use))];U=p4@fuv.T;uvl.data.foreach_set('uv',np.c_[U[li,0],1-U[li,1]].ravel())
log('done',len(bpy.data.objects));bpy.ops.wm.save_as_mainfile(filepath='hero.blend',compress=True)
